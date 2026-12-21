"""Reading and writing the data folder.

The data is plain files, one JSON document per record, so it can live in a git repository and every change is a
readable diff::

    DATA/
      roles-2026/<id>.json        one per application
      leads-2026/<id>.json        one per role researched but not (yet) applied to
      postings-2026/<id>.json     one per posting assessed in a search round
      posting-calls/<id>.json     the owner's own status on a posting (optional)
      meta/sync.json              waiting rules, totals, change log
      meta/profile.json           whose search this is (see tracker.config)
      meta/gmail-ledger.json      which Gmail threads were already read (see tracker.sweep)
      meta/chat-ledger.json       which research conversations were already read (see tracker.leads)
      reports/                    generated; never edited by hand

Two properties make git work well as the database:

* **Canonical writes** (:func:`write_json`). Every file is written the same way (sorted keys, two-space indent,
  UTF-8, final newline) and atomically (a temporary file, then a rename). Re-running a command that changes
  nothing leaves the bytes identical, so git sees no change; a crash mid-write never leaves half a file.
* **A content hash** (:func:`content_hash`) replaces a database version number. It is a SHA-256 over every record
  file (path and bytes, in sorted order), excluding generated reports. Reports carry the hash they were built
  from, so ``doctor`` can prove a report matches the data it claims to describe.

A record merged into another (``superseded_by``) is hidden on load when its target exists. Nothing is deleted.
"""

import glob
import hashlib
import json
import os
import tempfile

# Folders whose files are records (hashed, validated, allowed in a data commit).
RECORD_GLOBS = ("roles-*", "leads-*", "postings-*", "posting-calls", "meta")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    return d


def write_json(path, data):
    """Write ``data`` canonically and atomically (see the module docstring)."""
    text = json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    write_text(path, text)


def write_text(path, text):
    """Atomic text write: a temporary file in the same folder, then ``os.replace``."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=os.path.basename(path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _doc(path):
    """A record file's content. Older exports wrap a document as ``{"data": {...}}``; unwrap it."""
    d = read_json(path)
    if isinstance(d, dict) and "data" in d and "company" not in d:
        d = d["data"]
    return dict(d)


def _hide_superseded(docs):
    ids = {d["id"] for d in docs}
    return [
        d for d in docs if not (d.get("superseded_by") and d["superseded_by"] in ids and d["superseded_by"] != d["id"])
    ]


def _collections(path, prefix, named):
    return named or sorted(
        os.path.basename(d) for d in glob.glob(os.path.join(path, prefix + "-*")) if os.path.isdir(d)
    )


def load_meta(path):
    """``meta/sync.json`` (or ``{}``)."""
    mp = os.path.join(path, "meta", "sync.json")
    if not os.path.exists(mp):
        return {}
    meta = read_json(mp)
    return meta.get("data", meta) if isinstance(meta, dict) and "data" in meta and "total" not in meta else meta


def load(path):
    """``(rows, meta)``: every role record (with its ``id``) and ``meta/sync``.

    ``path`` is the data folder, or a ``roles.json`` list with ``meta/sync.json`` beside it."""
    rows = []
    if os.path.isfile(path):
        rows = read_json(path)
        meta = load_meta(os.path.dirname(path))
    else:
        meta = load_meta(path)
        for c in _collections(path, "roles", meta.get("collections")):
            for f in sorted(glob.glob(os.path.join(path, c, "*.json"))):
                d = _doc(f)
                d["id"] = d.get("id") or os.path.basename(f)[:-5]
                rows.append(d)
    return _hide_superseded(rows), meta


def load_leads(path, meta=None):
    """Lead records (``leads-*``), each tagged with its folder in ``_col``; merged ones hidden."""
    out = []
    if not os.path.isdir(path):
        return out
    for c in _collections(path, "leads", (meta or {}).get("lead_collections")):
        for f in sorted(glob.glob(os.path.join(path, c, "*.json"))):
            d = _doc(f)
            d["id"] = d.get("id") or os.path.basename(f)[:-5]
            d["_col"] = c
            out.append(d)
    return _hide_superseded(out)


class PList(list):
    """The postings, plus ``orphan_calls``: owner statuses whose posting is missing (reported by ``check``)."""

    orphan_calls = {}


def load_calls(path):
    """The owner's statuses on postings: ``posting-calls/<posting id>.json`` = ``{s, d, at}``."""
    out = {}
    for f in sorted(glob.glob(os.path.join(path, "posting-calls", "*.json"))):
        d = read_json(f)
        d = d.get("data", d) if "s" not in d else d
        out[os.path.basename(f)[:-5]] = d
    return out


def load_postings(path, meta=None):
    """Posting records (``postings-*``) with the owner's status attached as ``_call`` where one exists."""
    out = PList()
    if not os.path.isdir(path):
        return out
    for c in _collections(path, "postings", (meta or {}).get("posting_collections")):
        for f in sorted(glob.glob(os.path.join(path, c, "*.json"))):
            d = _doc(f)
            d["id"] = d.get("id") or os.path.basename(f)[:-5]
            d["_col"] = c
            out.append(d)
    calls = load_calls(path)
    ids = {x["id"] for x in out}
    for x in out:
        if x["id"] in calls:
            x["_call"] = calls[x["id"]]
    out.orphan_calls = {k: v for k, v in calls.items() if k not in ids}
    return out


def load_ledger(path, name, key):
    """A ledger in ``meta/`` (``gmail-ledger`` or ``chat-ledger``), or ``{}``. ``key`` is a field that only the
    unwrapped form has, used to tell a wrapped export from the real thing."""
    p = os.path.join(path, "meta", name + ".json")
    if not os.path.exists(p):
        return {}
    d = read_json(p)
    return d.get("data", d) if key not in d and "data" in d else d


def save_record(path, collection, doc_id, data):
    """Write one record as ``<collection>/<doc_id>.json`` (the id lives in the file name, not the body)."""
    write_json(os.path.join(path, collection, doc_id + ".json"), {k: v for k, v in data.items() if k != "id"})


def record_files(path):
    """Relative paths of every record file (sorted), i.e. what the content hash covers."""
    out = []
    for pat in RECORD_GLOBS:
        for d in glob.glob(os.path.join(path, pat)):
            if not os.path.isdir(d):
                continue
            for f in glob.glob(os.path.join(d, "**", "*.json"), recursive=True):
                out.append(os.path.relpath(f, path).replace(os.sep, "/"))
    return sorted(out)


def content_hash(path):
    """SHA-256 (first 12 hex digits) over ``relative path, NUL, bytes`` of every record file, in sorted order.
    Any change to any record changes it; rebuilding reports does not."""
    h = hashlib.sha256()
    for rel in record_files(path):
        h.update(rel.encode("utf-8") + b"\0")
        with open(os.path.join(path, rel), "rb") as f:
            h.update(f.read())
        h.update(b"\0")
    return h.hexdigest()[:12]
