"""``python -m tracker serve DATA``: the tracker view in a browser, for when no MCP Apps host is at hand.

The same page and the same three tools as :mod:`tracker.app.mcp`, over plain HTTP on this computer only:

* bound to ``127.0.0.1``, never to the network;
* a random token per run, in the address that is opened and in a header on every call, so another web page or
  another user of the computer cannot drive it;
* the ``Host`` header must name this computer, which defeats DNS-rebinding attacks;
* requests are handled one at a time, so two saves never overlap.
"""

import hmac
import json
import secrets
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

from . import TOOL_NAMES, call_tool, page_html

MAX_BODY = 64 * 1024
CSP = (
    "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; "
    "frame-ancestors 'none'"
)


def make_server(ctx, port=8765, token=None):
    """An ``HTTPServer`` for ``ctx`` (see :func:`tracker.app.call_tool`); ``port=0`` picks a free port."""
    token = token or secrets.token_urlsafe(24)

    class Handler(BaseHTTPRequestHandler):
        server_version = "job-tracker"

        def log_message(self, fmt, *args):  # quiet: the terminal shows the address and errors only
            pass

        def _host_ok(self):
            port_ = self.server.server_address[1]
            return self.headers.get("Host") in (f"127.0.0.1:{port_}", f"localhost:{port_}")

        def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            u = urlparse(self.path)
            if not self._host_ok():
                return self._send(403, '{"error": "wrong host"}')
            if u.path != "/":
                return self._send(404, '{"error": "not found"}')
            if not hmac.compare_digest((parse_qs(u.query).get("t") or [""])[0], token):
                return self._send(403, "Open the address the tracker printed (it carries a one-time key).", "text/plain")
            self._send(200, page_html("http", token), "text/html; charset=utf-8", {"Content-Security-Policy": CSP})

        def do_POST(self):
            port_ = self.server.server_address[1]
            origin = self.headers.get("Origin")
            if (
                not self._host_ok()
                or urlparse(self.path).path != "/api/call"
                or not hmac.compare_digest(self.headers.get("X-Tracker-Token") or "", token)
                or (origin and origin not in (f"http://127.0.0.1:{port_}", f"http://localhost:{port_}"))
                or not (self.headers.get("Content-Type") or "").startswith("application/json")
            ):
                return self._send(403, '{"error": "refused"}')
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._send(413, '{"error": "too large"}')
            try:
                req = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._send(400, '{"error": "not JSON"}')
            if not isinstance(req, dict) or req.get("name") not in TOOL_NAMES:
                return self._send(400, '{"error": "unknown tool"}')
            self._send(200, json.dumps(call_tool(ctx, req["name"], req.get("arguments")), ensure_ascii=False))

    srv = HTTPServer(("127.0.0.1", port), Handler)
    srv.token = token
    return srv


def main(path, opt):
    ctx = {"path": path, "remote": not opt.get("local"), "readonly": bool(opt.get("readonly"))}
    srv = make_server(ctx, int(opt.get("port") or 8765))
    url = f"http://127.0.0.1:{srv.server_address[1]}/?t={srv.token}"
    print(f"Tracker view for {path}{' (read-only)' if ctx['readonly'] else ''}:\n  {url}\nStop with Ctrl+C.")
    sys.stdout.flush()
    if not opt.get("no-open"):
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0
