"""``python -m tracker init DATA``: start a new owner's data folder, so a stranger can begin without a template.

Why this exists. Everything personal lives in the data folder (see :mod:`tracker.config`), and every other command
expects that folder to exist with a profile and its ledgers. Before this command, the setup guide said "clone your
data repository", but nothing created one: a newcomer had to copy an existing owner's folder and strip it. ``init``
writes the empty layout and a profile from a few answers, so the first ``check`` passes and the first sync can run.

What it asks, and why each one matters (every answer can also be given as an option, for scripts and AI agents):

``--owner``      name on the reports
``--tz``         the time zone as hours from UTC (``8``, ``-5``, ``5.5``): "today", email dates and the waiting
                 windows are counted in it, so a wrong zone shifts dates by a day around midnight
``--region``     a region preset (``sg``) or ``none`` (see :mod:`tracker.regions`); asked before the time zone,
                 because a region proposes one
``--label``      the Gmail label that holds job emails
``--assistant``  the AI assistant that runs the syncs ("Claude", "Gemini", "Codex")
``--tracks``     the owner's job families, ``key=Label`` pairs joined by commas; left out, a generic set is used
``--repo``       ``owner/name`` of the private GitHub repository the folder will be pushed to (optional; ``sync``
                 refuses any other remote once it is set)

With ``--yes`` nothing is asked: unanswered settings take their defaults. ``init`` refuses a folder that already holds
a profile, so it can never overwrite an owner's data. It does not run ``git``: the printed next steps say how to make
the folder a private repository, because that step needs the owner's own GitHub account.
"""

import datetime as dt
import os
import re
import sys

from . import config, regions
from .reco import empty as empty_reco_ledger
from .store import write_json

DEFAULT_LABEL = "Job applications"


def parse_tracks(text):
    """``"ops=Operations, it=IT support"`` -> ``{"ops": "Operations", "it": "IT support"}``. Keys are checked by the
    profile's own rules when the profile is activated."""
    out = {}
    for part in [p.strip() for p in str(text or "").split(",") if p.strip()]:
        if "=" not in part:
            raise SystemExit(f"init: track {part!r} must be key=Label, for example ops=Operations")
        k, label = (x.strip() for x in part.split("=", 1))
        out[k] = label
    return out or None


def parse_tz(text):
    try:
        v = float(text)
    except (TypeError, ValueError):
        raise SystemExit(f"init: time zone {text!r} must be hours from UTC, for example 8, -5 or 5.5")
    return int(v) if v == int(v) else v


def _ask(question, default, interactive):
    """One question on the terminal; the default is used when the answer is empty or nobody is there to answer."""
    if not interactive:
        return default
    shown = f" [{default}]" if default not in (None, "") else ""
    ans = input(f"{question}{shown}: ").strip()
    return ans or default


def answers(opt, interactive):
    """The profile settings from the options, asking for the missing ones when ``interactive``."""
    owner = opt.get("owner") or _ask("Your name, as it should appear on the reports", "Owner", interactive)
    region = opt.get("region") or _ask(
        f"Region preset ({', '.join(sorted(regions.PRESETS))}) or none", "none", interactive
    )
    region = None if str(region).lower() in ("", "none", "null") else str(region).lower()
    regions.preset(region)  # refuses an unknown name before anything is written
    tz_default = regions.merged(region)["utc_offset_hours"]
    tz = parse_tz(opt.get("tz") if opt.get("tz") is not None else _ask("Time zone, hours from UTC", tz_default, interactive))
    label = opt.get("label") or _ask("Gmail label that holds your job emails", DEFAULT_LABEL, interactive)
    assistant = opt.get("assistant") or _ask("Name of the AI assistant that will run it", "Assistant", interactive)
    tracks = parse_tracks(
        opt.get("tracks") if "tracks" in opt else _ask("Your job families as key=Label, comma separated (empty: a generic set)", "", interactive)
    )
    repo = opt.get("repo") or _ask("Private GitHub repository for this folder, owner/name (empty: later)", "", interactive)
    if repo and not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise SystemExit(f"init: repository {repo!r} must look like owner/name")
    return dict(owner=owner, region=region, tz=tz, label=label, assistant=assistant, tracks=tracks, repo=repo or None)


def profile_from(a, today):
    """The profile ``init`` writes: only what was answered, so every other key keeps its documented default."""
    prof = {
        "owner": a["owner"],
        "utc_offset_hours": a["tz"],
        "window_start": today,
        "gmail_label": a["label"],
        "assistant": a["assistant"],
    }
    if a["region"]:
        prof["region"] = a["region"]
    if a["tracks"]:
        prof["tracks"] = a["tracks"]
    if a["repo"]:
        prof["data_repo"] = a["repo"]
    return prof


README = """# Job search data ({owner})

This folder is the private data for the job application tracker: one file per application, lead and posting,
the ledgers that say what was already read, and the generated reports. Keep the repository **private**.

Made with `python3 -m tracker init` on {today}. Settings: `meta/profile.json` (keys explained in the tracker's
`docs/manual.md`, section 2).
"""


def init(path, opt, interactive=None):
    """Create the data folder at ``path``. Returns the profile written."""
    if interactive is None:
        interactive = sys.stdin.isatty() and "yes" not in opt
    if os.path.isfile(os.path.join(path, "meta", "profile.json")):
        raise SystemExit(f"init refused: {path} already has meta/profile.json (it is an owner's data folder)")
    a = answers(opt, interactive)
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=a["tz"]))).date().isoformat()
    today = opt.get("today") or today
    prof = profile_from(a, today)
    config.activate(prof)  # the profile's own checks (track keys, time zone range) before anything is written
    year = today[:4]
    for d in ("meta", f"roles-{year}", f"leads-{year}", f"postings-{year}"):
        os.makedirs(os.path.join(path, d), exist_ok=True)
    write_json(os.path.join(path, "meta", "profile.json"), prof)
    write_json(
        os.path.join(path, "meta", "sync.json"),
        {
            "synced": today,
            "total": 0,
            "by_stage": {},
            "fresh_days": 14,
            "ghost_days": 45,
            "ghost_days_referral": 30,
            "conv_days": 30,
            "log": [],
        },
    )
    write_json(
        os.path.join(path, "meta", "gmail-ledger.json"),
        {"window_start": today, "threads": {}, "last_sweep": None, "last_full_sweep": None},
    )
    write_json(os.path.join(path, "meta", "chat-ledger.json"), {"chats": {}})
    write_json(os.path.join(path, "meta", "reco-ledger.json"), empty_reco_ledger())
    for d in (f"roles-{year}", f"leads-{year}", f"postings-{year}"):
        open(os.path.join(path, d, ".gitkeep"), "w").close()  # git keeps no empty folders
    with open(os.path.join(path, "README.md"), "w", encoding="utf-8") as f:
        f.write(README.format(owner=a["owner"], today=today))
    with open(os.path.join(path, ".gitignore"), "w", encoding="utf-8") as f:
        f.write(".tracker/\n")  # the sync lock
    return prof


def next_steps(path, prof):
    """What the owner does next, printed after ``init``."""
    repo = prof.get("data_repo") or "OWNER/DATA-REPO"
    return f"""created {path}: profile, ledgers and empty record folders.

Next steps:
1. Check: python3 -m tracker check {path}
2. On GitHub, create a PRIVATE repository named {repo.split('/')[-1]} (no README), then:
     git -C {path} init -b main && git -C {path} add -A && git -C {path} commit -m "Start my job search data"
     git -C {path} remote add origin https://github.com/{repo}.git && git -C {path} push -u origin main
{'' if prof.get('data_repo') else '   Then add "data_repo": "OWNER/DATA-REPO" (your own) to meta/profile.json.' + chr(10)}3. In Gmail, make the label "{prof['gmail_label']}" and file your job emails under it.
4. Open this code folder in your AI tool and ask it to sync your applications (the guide is AGENTS.md).
"""
