"""``python -m tracker mcp DATA``: the tracker view as a local MCP server, for Antigravity.

A deliberately small server: JSON-RPC 2.0, one message per line on stdin and stdout (the MCP ``stdio`` transport),
standard library only, so it runs on the Python that ships with macOS (3.9). The official MCP Python SDK needs
Python 3.10 or newer and several packages; this server needs neither, and implements only what the view uses:

* ``initialize`` / ``ping``, and the ``notifications/*`` the client sends (ignored);
* ``tools/list`` and ``tools/call`` for the four tools in :data:`tracker.app.TOOLS`;
* ``resources/list`` and ``resources/read`` for the two views (``ui://job-tracker/dashboard.html`` and the view check
  ``ui://job-tracker/check.html``), served with the MCP Apps media type ``text/html;profile=mcp-app``, so a host that
  supports MCP Apps draws them.

A client without MCP Apps support (the Antigravity CLI or IDE) still gets plain-text tool results.

Everything the tracker prints goes to stderr: stdout carries the protocol and nothing else.
"""

import json
import sys

from . import CHECK_URI, PAGE_MIME, PAGE_URI, PANE_TITLE, TOOL_NAMES, TOOLS, call_tool, check_html, page_html, server_info

PROTOCOLS = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")
INSTRUCTIONS = (
    "Job application tracker for the data folder this server was started with. When the owner asks to open, show "
    "or see their tracker or dashboard, call open_tracker. Use set_posting_status only on the owner's own word. "
    "Applications are updated by the Gmail sync, not by this server."
)
UI_EXTENSION = "io.modelcontextprotocol/ui"  # the MCP Apps extension id a host advertises in initialize
# No content-security-policy entry: the views load nothing from outside, so the host's default-deny policy is enough.
RESOURCE_META = {"ui": {"prefersBorder": False}}
# The views this server serves: uri -> (name, title, page builder).
VIEWS = {
    PAGE_URI: ("dashboard", PANE_TITLE, lambda: page_html("mcp")),
    CHECK_URI: ("check", "Tracker check", check_html),
}


def _error(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def handle(msg, ctx):
    """One JSON-RPC message in, one response out (``None`` for a notification)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _error(None, -32600, "invalid request")
    mid, method, params = msg.get("id"), msg.get("method"), msg.get("params") or {}
    if mid is None:  # notifications: initialized, cancelled, roots changed ... nothing to answer
        return None
    if method == "initialize":
        asked = params.get("protocolVersion")
        caps = {"tools": {"listChanged": False}, "resources": {"listChanged": False, "subscribe": False}}
        offered = ((params.get("capabilities") or {}).get("extensions") or {}).keys()
        if UI_EXTENSION in offered:  # say back that this server's tools have views, so the host draws them
            caps["extensions"] = {UI_EXTENSION: {"mimeTypes": [PAGE_MIME]}}
        result = {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[-2],
            "capabilities": caps,
            "serverInfo": server_info(),
            "instructions": INSTRUCTIONS,
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        if params.get("name") not in TOOL_NAMES:
            return _error(mid, -32602, f"unknown tool {params.get('name')!r}")
        result = call_tool(ctx, params["name"], params.get("arguments"))
    elif method == "resources/list":
        result = {
            "resources": [
                {"uri": uri, "name": name, "title": title, "mimeType": PAGE_MIME, "_meta": RESOURCE_META}
                for uri, (name, title, _) in VIEWS.items()
            ]
        }
    elif method == "resources/templates/list":
        result = {"resourceTemplates": []}
    elif method == "resources/read":
        uri = params.get("uri")
        if uri not in VIEWS:
            return _error(mid, -32002, f"resource not found: {uri}")
        result = {"contents": [{"uri": uri, "mimeType": PAGE_MIME, "text": VIEWS[uri][2](), "_meta": RESOURCE_META}]}
    elif method == "prompts/list":
        result = {"prompts": []}
    else:
        return _error(mid, -32601, f"method not found: {method}")
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(ctx, stdin=None, stdout=None):
    """Read requests until stdin closes. Messages are handled one at a time, so two saves never overlap."""
    stdin = stdin or sys.stdin
    out = stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            resp = _error(None, -32700, "parse error")
        else:
            try:
                resp = handle(msg, ctx)
            except Exception as e:  # a bug must not end the session; the client gets the reason
                resp = _error(msg.get("id") if isinstance(msg, dict) else None, -32603, f"internal error: {e}")
        if resp is not None:
            # ASCII on the wire (non-ASCII as \u escapes, which JSON readers decode): the page holds characters such
            # as the ellipsis, and a host that starts this server without a UTF-8 locale would otherwise get a
            # Python encoding error instead of the page.
            out.write(json.dumps(resp, ensure_ascii=True) + "\n")
            out.flush()
    return 0


def main(path, opt):
    proto = sys.stdout
    sys.stdout = sys.stderr  # anything printed by the tracker (sync messages) must not corrupt the protocol
    ctx = {"path": path, "remote": not opt.get("local"), "readonly": bool(opt.get("readonly"))}
    print(f"job-tracker MCP server for {path} ({'read-only' if ctx['readonly'] else 'read and write'})")
    return serve(ctx, sys.stdin, proto)
