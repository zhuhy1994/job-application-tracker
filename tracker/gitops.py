"""Git as the database's transaction log.

A sync is one transaction: everything an agent changes in the data folder during a run lands in **one commit**, or
nothing does. Three commands wrap a run::

    python -m tracker sync begin  DATA      # safety checks, take the lock, pull
    ... agent edits records with the other commands ...
    python -m tracker sync finish DATA -m "sync: 3 replies, 1 new application"
    python -m tracker sync abort  DATA      # or: throw the run's changes away

``begin`` refuses to start unless the folder is a git work tree on ``main``, with no uncommitted changes, whose
``origin`` is the data repository named in the profile (``data_repo``). It then takes a lock file so two runs (two
agent conversations, say) cannot interleave, and fast-forwards from ``origin``. A diverged history is never merged
automatically; a person decides.

``finish`` checks every changed path against an allow-list (record folders and ``reports/`` only), scans the
changed records for things that must never be stored (email bodies, snippets, very long text), validates the data,
rebuilds the reports, commits and pushes. It never force-pushes. If the push is rejected the commit stays local and
the message says how to recover.

``abort`` restores tracked files and removes untracked files in the data folders, then releases the lock.

These checks exist because the person running the agent is not a developer. Each failure prints what happened and
the one command that fixes it, and none of them can lose committed history.
"""

import datetime as dt
import fnmatch
import json
import os
import re
import subprocess

from . import config
from .store import RECORD_GLOBS, write_json

LOCK = os.path.join(".tracker", "run.lock")
# Top-level paths a sync may change. Anything else (the README, .gitignore, a stray download) is refused.
# issues/: problems an agent found (in the code, or on a job site); rounds/: each search round's report and rows;
# search/: the owner's search method and the notes on what works on each job site.
ALLOWED = tuple(g + "/" for g in RECORD_GLOBS) + ("reports/", "issues/", "rounds/", "search/")
# Keys that would mean email content was copied into a record. The tracker stores facts, never mail text.
FORBIDDEN_KEYS = {"body", "snippet", "html", "raw", "payload", "email_text", "message_text"}
MAX_STRING = 2000  # longer than any note the tracker writes; longer means pasted content


class GitError(SystemExit):
    """A refusal with a plain explanation (exits the CLI with that message)."""


def git(path, *args, check=True):
    """Run ``git -C path args`` and return stdout (stripped). Raises :class:`GitError` on failure when ``check``."""
    r = subprocess.run(["git", "-C", path, *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed: {(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def remote_slug(url):
    """``owner/name`` from an https or ssh remote URL (``.git`` dropped), lower-cased."""
    m = re.search(r"[:/]([^/:]+/[^/]+?)(?:\.git)?/?$", url or "")
    return m.group(1).lower() if m else ""


def preflight(path, need_remote=True):
    """The checks ``begin`` makes before touching anything. Returns a list of problems (empty = safe)."""
    problems = []
    if git(path, "rev-parse", "--is-inside-work-tree", check=False) != "true":
        return [f"{path} is not a git work tree (clone the data repository first)"]
    if os.path.isdir(os.path.join(path, "tracker")) and os.path.exists(os.path.join(path, "tracker", "__init__.py")):
        problems.append("this is the code repository, not a data repository: data must never be committed here")
    branch = git(path, "rev-parse", "--abbrev-ref", "HEAD", check=False)
    if branch != "main":
        problems.append(f"on branch '{branch}', expected 'main' (git switch main)")
    if changed_paths(path):
        problems.append("uncommitted changes from an earlier run (inspect them, or run: sync abort)")
    if need_remote:
        url = git(path, "remote", "get-url", "origin", check=False)
        want = (config.get("data_repo") or "").lower()
        if not url:
            problems.append("no 'origin' remote")
        elif not want:
            problems.append("meta/profile.json has no data_repo (owner/name of the private data repository)")
        elif remote_slug(url) != want:
            problems.append(f"origin is {remote_slug(url)}, but the profile's data_repo is {want}")
    return problems


def lock_path(path):
    return os.path.join(path, LOCK)


def acquire_lock(path, who="agent"):
    """Create the lock file, or refuse if a run is already in progress (or stopped without finishing)."""
    lp = lock_path(path)
    if os.path.exists(lp):
        with open(lp, encoding="utf-8") as f:
            info = f.read().strip()
        raise GitError(f"another run holds the lock ({info}). If no run is active, run: sync abort")
    os.makedirs(os.path.dirname(lp), exist_ok=True)
    with open(lp, "x", encoding="utf-8") as f:
        f.write(f"{who} since {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}\n")


def release_lock(path):
    lp = lock_path(path)
    if os.path.exists(lp):
        os.remove(lp)


def begin(path, pull=True, need_remote=True):
    """Start a run: preflight, lock, fast-forward pull. Returns the commit the run starts from."""
    problems = preflight(path, need_remote)
    if problems:
        raise GitError("sync begin refused:\n  - " + "\n  - ".join(problems))
    acquire_lock(path)
    if pull:
        r = subprocess.run(["git", "-C", path, "pull", "--ff-only", "origin", "main"], capture_output=True, text=True)
        if r.returncode != 0 and "couldn't find remote ref" not in (r.stderr or ""):
            release_lock(path)
            raise GitError(
                "sync begin: could not fast-forward from origin (histories diverged?). A person should look: "
                + r.stderr.strip()
            )
    return git(path, "rev-parse", "--short", "HEAD", check=False) or "(no commits yet)"


def changed_paths(path):
    """Paths changed since the last commit, tracked or not (relative, ``/`` separated). The lock folder is ignored."""
    r = subprocess.run(
        ["git", "-C", path, "status", "--porcelain=v1", "-z", "--untracked-files=all"], capture_output=True, text=True
    )
    entries = r.stdout.split("\0")
    paths = []
    i = 0
    while i < len(entries):
        e = entries[i]
        i += 1
        if len(e) < 4:
            continue
        paths.append(e[3:])
        if e[0] in "RC":  # a rename or copy is followed by its source path, which must be allowed too
            paths.append(entries[i])
            i += 1
    return [p for p in paths if not p.startswith(".tracker/")]


def disallowed(paths):
    """The changed paths outside the allow-list."""
    return [p for p in paths if not any(fnmatch.fnmatch(p, a + "*") for a in ALLOWED)]


def scan_record(obj, where=""):
    """Problems in one record: forbidden keys or over-long strings, found recursively."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                out.append(f"{where}.{k}: email content must not be stored")
            out.extend(scan_record(v, f"{where}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.extend(scan_record(v, f"{where}[{i}]"))
    elif isinstance(obj, str) and len(obj) > MAX_STRING:
        out.append(f"{where}: {len(obj)} characters of text (looks like pasted content)")
    return out


def scan_changes(path, paths):
    """Run :func:`scan_record` over every changed JSON record (reports are generated and skipped)."""
    out = []
    for p in paths:
        full = os.path.join(path, p)
        if p.startswith("reports/") or not p.endswith(".json") or not os.path.exists(full):
            continue
        try:
            with open(full, encoding="utf-8") as f:
                obj = json.load(f)
        except ValueError as e:
            out.append(f"{p}: not valid JSON ({e})")
            continue
        out.extend(p + m for m in scan_record(obj))
    return out


def write_status(path, data_hash, counts, doctor_ok, now=None):
    """``reports/status.json``: what another reader (a second assistant, a dashboard) needs to trust the data
    without re-running anything: the hash it describes, when it was synced, and whether the checks passed."""
    from .store import load_ledger

    now = now or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    gl = load_ledger(path, "gmail-ledger", "threads")
    write_json(
        os.path.join(path, "reports", "status.json"),
        {
            "schema_version": 1,
            "content_hash": data_hash,
            "generated_at": now,
            "last_sync_at": now,
            "last_gmail_sweep_at": gl.get("last_sweep"),
            "doctor_ok": bool(doctor_ok),
            "counts": counts,
            "utc_offset_hours": config.get("utc_offset_hours"),
        },
    )


def data_dirs(path):
    """The top-level folders a sync may change that exist in ``path`` (record folders and ``reports``)."""
    pats = [a.rstrip("/") for a in ALLOWED]
    return [
        d
        for d in sorted(os.listdir(path))
        if os.path.isdir(os.path.join(path, d)) and any(fnmatch.fnmatch(d, g) for g in pats)
    ]


def commit_and_push(path, message, push=True):
    """Stage the allowed paths, make one commit, and push without force. Returns the short commit id, or ``None``
    when nothing changed."""
    paths = changed_paths(path)
    if not paths:
        return None
    git(path, "add", "--all", "--", *data_dirs(path))
    if not git(path, "diff", "--cached", "--name-only", check=False):
        return None
    git(path, "commit", "-q", "-m", message)
    sha = git(path, "rev-parse", "--short", "HEAD")
    if push:
        push_commit(path, sha)
    return sha


def unpushed(path):
    """How many local commits ``origin/main`` does not have (0 when there is no ``origin/main`` to compare)."""
    if not git(path, "rev-parse", "--verify", "-q", "origin/main", check=False):
        return 0
    return int(git(path, "rev-list", "--count", "origin/main..HEAD", check=False) or 0)


REJECTED = ("[rejected]", "non-fast-forward", "fetch first", "Updates were rejected")


def push_commit(path, sha):
    """Push ``HEAD`` to ``main`` without force. A rejection (the repository moved on elsewhere) and any other failure
    (network, sign-in, permission) get different advice: only the second is safe to retry as it stands."""
    r = subprocess.run(["git", "-C", path, "push", "origin", "HEAD:main"], capture_output=True, text=True)
    if r.returncode == 0:
        return sha
    err = (r.stderr or r.stdout).strip()
    if any(w in err for w in REJECTED):
        raise GitError(
            f"committed {sha} locally, but the push was rejected: {err}\n"
            "The data repository changed somewhere else since this run began. Do not force-push: a person should "
            "compare the two histories (git log origin/main) before anything else is pushed."
        )
    raise GitError(
        f"committed {sha} locally, but the push failed: {err}\n"
        "This looks like a network, sign-in or permission problem, not a conflict. Fix it, then run sync finish "
        "again: it pushes the commit that is waiting. The lock stays until then."
    )


def push(path):
    """Push commits left behind by a failed push. Returns the short id of ``HEAD``."""
    return push_commit(path, git(path, "rev-parse", "--short", "HEAD"))


def abort(path):
    """Throw away the run's changes in the data folders and release the lock. Committed history is untouched."""
    present = data_dirs(path)
    has_head = bool(git(path, "rev-parse", "--verify", "-q", "HEAD", check=False))
    for d in present:
        if has_head:
            git(path, "checkout", "HEAD", "--", d, check=False)  # fails harmlessly when d has no tracked files
        git(path, "clean", "-fdq", "--", d, check=False)
    release_lock(path)
    return present
