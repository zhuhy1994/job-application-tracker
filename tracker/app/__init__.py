"""The tracker view: the owner's dashboard page, served by the tracker itself.

The page (``dashboard.html``) is the dashboard the owner built for their own search, kept as it is. It was written
against a small document-database API (``db.collection(name).onSnapshot``, ``db.doc(id).set``). ``bridge.js``
provides that same API on top of three tools, so the page runs unchanged in two places:

* **Inside Antigravity**, as an MCP App: ``python -m tracker mcp DATA`` is a local MCP server (see
  :mod:`tracker.app.mcp`) whose ``open_tracker`` tool shows the page in the side panel or full page.
* **In a browser**, as a fallback: ``python -m tracker serve DATA`` (see :mod:`tracker.app.serve`).

What the page can change is what the owner's page changes: the owner's own status on a posting they did not apply
to (``posting-calls/<posting id>.json`` = ``{s, d, at}``: not a good fit, not applying now, no longer available).
Everything else comes from the Gmail sync, exactly as before.

Every change is one small transaction through the same path a sync uses: take the run lock and pull
(:func:`tracker.gitops.begin`), write the record, refuse if validation finds a new error, rebuild the reports,
commit and push (:func:`tracker.cli.finish_run`). The view keeps no state of its own, so closing it at any moment
loses nothing (Antigravity sends no notice when a view closes).
"""

import datetime as dt
import glob
import json
import os
import re

from .. import __version__, config, gitops, rules
from ..postings import CALL_LABEL
from ..store import _collections, _doc, load, load_leads, load_meta, load_postings, read_json, write_json

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE_URI = "ui://job-tracker/dashboard.html"
PAGE_MIME = "text/html;profile=mcp-app"  # the MCP Apps media type for an HTML view
CHECK_URI = "ui://job-tracker/check.html"  # the view check: which step a blank panel stops at (see check.html)
# The page's one outside resource is its typeface (Inter, from Google Fonts). The browser fallback keeps it. Inside
# Antigravity the links are taken out: its views are default-deny, the panel stayed blank while the page asked for
# them, and a view that loads nothing from outside needs no content-security-policy allowlist at all. The page then
# uses the system font (San Francisco on a Mac).
FONT_LINKS = re.compile(r'<link rel="(?:preconnect|stylesheet)" href="https://fonts\.(?:googleapis|gstatic)\.com[^"]*"[^>]*>\n?')
POSTING_ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")  # posting ids are slugs; nothing else may name a file
CLEAR = "clear"
PANE_TITLE = "Job Application Tracker"


class Refused(Exception):
    """A change the view will not make, with a reason a person can read."""


# ---------------------------------------------------------------- reading
def state(path, readonly=False):
    """Everything the page reads, in the shape its database API returned: ``meta/sync``, each record collection as
    ``[{id, data}]``, and the owner's posting statuses. Collections missing from ``meta/sync`` are found on disk,
    the same rule :mod:`tracker.store` uses, so a data folder without collection lists still shows everything."""
    meta = dict(load_meta(path))
    for key, prefix in (("collections", "roles"), ("lead_collections", "leads"), ("posting_collections", "postings")):
        if not meta.get(key):
            meta[key] = _collections(path, prefix, None)
    cols = {}
    for key in ("collections", "lead_collections", "posting_collections"):
        for c in meta[key]:
            files = sorted(glob.glob(os.path.join(path, c, "*.json")))
            cols[c] = [{"id": os.path.basename(f)[:-5], "data": _doc(f)} for f in files]
    calls = {}
    for f in sorted(glob.glob(os.path.join(path, "posting-calls", "*.json"))):
        d = read_json(f)
        calls[os.path.basename(f)[:-5]] = d.get("data", d) if "s" not in d else d
    return {"meta": meta, "collections": cols, "calls": calls, "readonly": bool(readonly)}


def page_profile():
    """Everything personal the page shows, from the owner's profile: names, the time zone, the tracks in the owner's
    order with their descriptions, the priority groups and the postings sources. Nothing about one owner is written
    into the page itself; a profile that sets none of these gets neutral defaults."""
    desc = config.track_descriptions()
    groups = {str(g["group"]): g.get("label") or "" for g in config.get("priority_groups") or []}
    return {
        "owner": config.get("owner"),
        "gmail_label": config.get("gmail_label"),
        "assistant": config.get("assistant"),
        "utc_offset_hours": config.get("utc_offset_hours"),
        "lang": config.REGION["lang"],
        "tracks": [{"key": k, "label": l, "description": desc.get(k, "")} for k, l in rules.TRACK.items()],
        "priority_groups": groups or None,
        "sources": config.source_labels(),
    }


def _script_json(data):
    """JSON that is safe inside a ``<script>`` element."""
    return json.dumps(data, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")


def page_html(mode, token=""):
    """The page with the bridge in front of its own script. ``mode`` is ``mcp`` (inside an MCP host) or ``http``
    (served by :mod:`tracker.app.serve`, which passes the session token the page sends back with each call)."""
    with open(os.path.join(HERE, "dashboard.html"), encoding="utf-8") as f:
        page = f.read()
    with open(os.path.join(HERE, "bridge.js"), encoding="utf-8") as f:
        bridge = f.read()
    head = (
        "<script>window.__TRACKER_MODE=%s;window.__TRACKER_TOKEN=%s;window.__TRACKER_PROFILE=%s;</script>\n<script>\n%s</script>\n"
        % (_script_json(mode), _script_json(token), _script_json(page_profile()), bridge)
    )
    if mode in ("mcp", "static"):  # self-contained: no request to an outside font service
        page = FONT_LINKS.sub("", page)
    i = page.index("<body>") + len("<body>")
    return page[:i] + "\n" + head + page[i:]



def static_html(path, today=None):
    """The view as one self-contained file with ``path``'s data baked in: the public demo page, written by
    ``python -m tracker site``. Nothing in it calls out: the data is in the page, and a posting status a visitor
    sets stays in their own browser (see bridge.js, "static"). ``today`` pins the page's date so made-up dates read
    the same on every visit. The caller chooses the folder, so this is only ever as public as the data given to it."""
    page = page_html("static")
    extra = "<script>window.__TRACKER_DATA=%s;window.__TRACKER_TODAY=%s;</script>\n" % (
        _script_json(state(path, readonly=False)),
        _script_json(today or ""),
    )
    i = page.index("<body>") + len("<body>")
    page = page[:i] + "\n" + extra + page[i:]
    t = page.index("</title>") + len("</title>")
    return page[:t] + "\n" + DEMO_HEAD + page[t:]


# the demo page's description, link preview and tab icon (a rounded blue square with a tick); only the static demo
# carries them, so the owner's own view stays as it was
DEMO_DESC = (
    "A job search tracker that reads application emails and shows which roles are in talks, waiting or going cold."
    " Demo with made-up data."
)
DEMO_HEAD = (
    '<meta name="description" content="%s">\n'
    '<meta property="og:type" content="website">\n'
    '<meta property="og:title" content="Job application tracker: live demo">\n'
    '<meta property="og:description" content="%s">\n'
    '<meta property="og:image" content="https://raw.githubusercontent.com/zhuhy1994/job-application-tracker/main/'
    'docs/screenshots/dashboard-overview-desktop.png">\n'
    '<meta name="twitter:card" content="summary_large_image">\n'
    '<link rel="icon" href="data:image/svg+xml,%%3Csvg xmlns=%%27http://www.w3.org/2000/svg%%27 viewBox=%%270 0 32 32%%27%%3E'
    '%%3Crect width=%%2732%%27 height=%%2732%%27 rx=%%277%%27 fill=%%27%%231F5FD1%%27/%%3E%%3Cpath d=%%27M9 16.5l5 5 9-11%%27 '
    'fill=%%27none%%27 stroke=%%27white%%27 stroke-width=%%273.2%%27 stroke-linecap=%%27round%%27 stroke-linejoin=%%27round%%27/%%3E%%3C/svg%%3E">\n'
) % (DEMO_DESC, DEMO_DESC)


def check_html():
    """The view check page (``check.html``): four steps, each shown even when the next one fails."""
    with open(os.path.join(HERE, "check.html"), encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- writing
def _errors(path, today):
    from ..cli import issues  # imported here: cli imports this module lazily, for the mcp and serve commands

    rows, meta = load(path)
    leads, postings = load_leads(path, meta), load_postings(path, meta)
    return {x for x in issues(rows, meta, leads, postings, today) if x[0] == "ERROR"}


def set_posting_status(path, posting_id, status, remote=True, today=None, now=None):
    """Set (or with ``status`` = ``clear``, remove) the owner's status on a posting. Returns a dict for the caller;
    raises :class:`Refused` with a plain reason when nothing was saved."""
    from ..cli import finish_run

    today = today or config.today_local()
    if not isinstance(posting_id, str) or not POSTING_ID_RE.match(posting_id):
        raise Refused("posting_id must be a posting's id, like acme-20261130-1")
    if status in (None, "", CLEAR):
        status = None
    elif status not in CALL_LABEL:
        raise Refused(f"status must be one of {sorted(CALL_LABEL)} or {CLEAR}")
    file = os.path.join(path, "posting-calls", posting_id + ".json")
    current = read_json(file) if os.path.exists(file) else None
    if (current or {}).get("s") == status:
        return {"changed": False, "message": "Nothing to change: the posting already has that status."}
    try:
        start = gitops.begin(path, pull=remote, need_remote=remote)  # the run lock, and a pull
    except SystemExit as e:  # lock held, wrong branch, unsaved changes, no network: nothing was touched
        raise Refused(f"Not saved: {e}") from None
    try:
        before = _errors(path, today)
        x = next((p for p in load_postings(path, load_meta(path)) if p["id"] == posting_id), None)
        if x is None:
            raise Refused(f"Not saved: there is no posting {posting_id} in the postings log.")
        if x.get("tracker_id"):
            raise Refused("Not saved: this posting was applied to, so its status comes from the application.")
        if status:
            stamp = now or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            write_json(file, {"s": status, "d": today, "at": stamp})
        else:
            os.remove(file)
        new = sorted(_errors(path, today) - before)
        if new:
            raise Refused("Not saved: the change would break a data check: " + "; ".join(f"{k}: {m}" for _, k, m in new))
        what = CALL_LABEL[status] if status else "status cleared"
        sha = finish_run(path, f"tracker view: {x.get('company')}, {x.get('role')}: {what}", remote, today, recount=False)
    except Refused:
        gitops.abort(path)
        raise
    except SystemExit as e:
        committed = gitops.git(path, "rev-parse", "--short", "HEAD", check=False) not in (start, "")
        gitops.abort(path)  # restores the working tree to the last commit and releases the lock
        if committed:  # the commit is made and kept; only the upload failed (offline, or GitHub moved on)
            return {"changed": True, "pushed": False, "message": f"Saved on this computer, but not uploaded yet: {e}"}
        raise Refused(f"Not saved: {e}") from None
    return {"changed": True, "pushed": bool(remote), "commit": sha, "message": f"Saved: {what}."}


# ---------------------------------------------------------------- tools
TOOLS = [
    {
        "name": "open_tracker",
        "title": "Open the job tracker",
        "description": (
            "Open the owner's job application dashboard: status tiles, weekly activity, monthly outcomes, every "
            "application, the postings log and the key. Use it when the owner asks to open, show or look at their "
            "tracker or dashboard. It reads the data folder; the Gmail sync is still what updates applications."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
        "_meta": {
            "ui": {"resourceUri": PAGE_URI},
            "com.google.antigravity/ui": {
                "entrypoints": [{"type": "aux_pane", "title": PANE_TITLE}, {"type": "global", "title": PANE_TITLE}]
            },
        },
    },
    {
        "name": "check_tracker_view",
        "title": "Check the tracker view",
        "description": (
            "Open a small test page in the side panel that shows which of four steps the tracker view needs are "
            "working: the page loads, its script runs, Antigravity answers it, the data arrives. Use it when the "
            "owner asks to check the tracker view, or when the tracker panel stays blank."
        ),
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
        "_meta": {
            "ui": {"resourceUri": CHECK_URI},
            "com.google.antigravity/ui": {"entrypoints": [{"type": "aux_pane", "title": "Tracker check"}]},
        },
    },
    {
        "name": "tracker_data",
        "title": "Tracker data for the dashboard",
        "description": "The records the dashboard draws (used by the dashboard itself).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
        "_meta": {"ui": {"visibility": ["app"]}},
    },
    {
        "name": "set_posting_status",
        "title": "Set the owner's status on a posting",
        "description": (
            "Mark a posting in the postings log that the owner did not apply to: not_fit (not a good fit), not_now "
            "(not applying now), gone (no longer available), or clear to remove the mark. Only on the owner's own "
            "word. Saved at once: one commit in the data repository, pushed to GitHub."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "posting_id": {"type": "string", "description": "The posting's id, e.g. acme-20261130-1"},
                "status": {"type": "string", "enum": sorted(CALL_LABEL) + [CLEAR]},
            },
            "required": ["posting_id", "status"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
        "_meta": {"ui": {"visibility": ["model", "app"]}},
    },
]
TOOL_NAMES = {t["name"] for t in TOOLS}


def _result(text, data=None, error=False):
    out = {"content": [{"type": "text", "text": text}], "isError": bool(error)}
    if data is not None:
        out["structuredContent"] = data
    return out


def call_tool(ctx, name, args):
    """Run one tool. ``ctx`` = ``{"path", "remote", "readonly"}``. Always returns an MCP ``CallToolResult``; a
    refusal is a result with ``isError`` and the reason as text, never an exception."""
    args = args if isinstance(args, dict) else {}
    path = ctx["path"]
    try:
        if name == "open_tracker":
            s = state(path)
            n = {k: sum(len(s["collections"].get(c, [])) for c in s["meta"][k]) for k in ("collections", "posting_collections")}
            synced = s["meta"].get("synced") or "not yet"
            text = (
                f"Opened the job tracker: {n['collections']} applications and {n['posting_collections']} postings, "
                f"last synced {synced}. It shows in the side panel, and under Plugins as a full page."
            )
            return _result(text, {"applications": n["collections"], "postings": n["posting_collections"], "synced": synced})
        if name == "check_tracker_view":
            return _result(
                "Opened the tracker view check in the side panel. Each of its four steps says passed or failed; the "
                "first failed step is where the tracker panel stops."
            )
        if name == "tracker_data":
            s = state(path, ctx.get("readonly"))
            return _result(f"{sum(len(v) for v in s['collections'].values())} records", s)
        if name == "set_posting_status":
            if ctx.get("readonly"):
                raise Refused("This tracker view is read-only (started with --readonly).")
            r = set_posting_status(path, args.get("posting_id"), args.get("status"), remote=ctx.get("remote", True))
            return _result(r["message"], r)
        return _result(f"Unknown tool {name!r}.", error=True)
    except Refused as e:
        return _result(str(e), {"changed": False, "message": str(e)}, error=True)


def server_info():
    return {"name": "job-tracker", "title": "Job Application Tracker", "version": __version__}
