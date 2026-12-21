"""The tracker view: the data it serves, the one edit it can make, and the two ways it is served (an MCP server
for Antigravity and a local web page)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tracker import app, config, gitops  # noqa: E402
from tracker.app import mcp, serve  # noqa: E402

DEMO = os.path.join(ROOT, "demo", "data")
TODAY = "2026-12-15"
POSTING = "tessera-cloud-20261130-1"  # a demo posting that was not applied to


def git(path, *a):
    return subprocess.run(["git", "-C", path, *a], capture_output=True, text=True, check=True).stdout.strip()


class DataRepo(unittest.TestCase):
    """A copy of the demo data in a git repository with a local bare remote, as on the owner's computer."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.remote = os.path.join(root, "owner", "job-data.git")
        os.makedirs(self.remote)
        git(self.remote, "init", "-q", "--bare", "-b", "main")
        self.data = os.path.join(root, "clone")
        shutil.copytree(DEMO, self.data)
        prof = os.path.join(self.data, "meta", "profile.json")
        with open(prof) as f:
            p = json.load(f)
        p["data_repo"] = "owner/job-data"
        with open(prof, "w") as f:
            json.dump(p, f, indent=1)
        with open(os.path.join(self.data, ".gitignore"), "w") as f:
            f.write(".tracker/\ninbox/\n")
        git(self.data, "init", "-q", "-b", "main")
        git(self.data, "config", "user.email", "test@example.com")
        git(self.data, "config", "user.name", "Test")
        git(self.data, "remote", "add", "origin", self.remote)
        git(self.data, "add", ".")
        git(self.data, "commit", "-qm", "seed")
        git(self.data, "push", "-q", "origin", "main")
        self.ctx = {"path": self.data, "remote": True, "readonly": False}
        config.activate(config.load_profile(self.data))  # as `python3 -m tracker mcp|serve DATA` does

    def tearDown(self):
        config.activate()
        self.tmp.cleanup()

    def call_file(self):
        return os.path.join(self.data, "posting-calls", POSTING + ".json")

    def quiet(self, fn, *a, **kw):
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*a, **kw)


class Edits(DataRepo):
    def test_set_then_clear_is_two_pushed_commits(self):
        r = self.quiet(app.set_posting_status, self.data, POSTING, "not_fit", today=TODAY, now="2026-12-15T09:00:00+00:00")
        self.assertTrue(r["changed"] and r["pushed"], r)
        with open(self.call_file()) as f:
            self.assertEqual(json.load(f), {"s": "not_fit", "d": TODAY, "at": "2026-12-15T09:00:00+00:00"})
        self.assertEqual(git(self.data, "rev-parse", "HEAD"), git(self.remote, "rev-parse", "main"))
        self.assertIn("tracker view: Tessera Cloud", git(self.data, "log", "-1", "--format=%s"))
        self.assertEqual(git(self.data, "status", "--porcelain"), "")
        self.assertFalse(os.path.exists(gitops.lock_path(self.data)))
        with open(os.path.join(self.data, "reports", "status.json")) as f:
            self.assertTrue(json.load(f)["doctor_ok"])
        r = self.quiet(app.set_posting_status, self.data, POSTING, "clear", today=TODAY)
        self.assertTrue(r["changed"], r)
        self.assertFalse(os.path.exists(self.call_file()))
        self.assertEqual(git(self.remote, "rev-list", "--count", "main"), "3")

    def test_same_status_twice_changes_nothing(self):
        self.quiet(app.set_posting_status, self.data, POSTING, "gone", today=TODAY)
        head = git(self.data, "rev-parse", "HEAD")
        r = app.set_posting_status(self.data, POSTING, "gone", today=TODAY)
        self.assertFalse(r["changed"])
        self.assertEqual(git(self.data, "rev-parse", "HEAD"), head)

    def test_bad_requests_are_refused_and_leave_nothing_behind(self):
        head = git(self.data, "rev-parse", "HEAD")
        for pid, status in [
            ("../meta/sync", "gone"),
            ("Tessera Cloud", "gone"),
            (POSTING, "applied"),
            ("no-such-posting-20261130-1", "gone"),
        ]:
            with self.assertRaises(app.Refused, msg=(pid, status)):
                self.quiet(app.set_posting_status, self.data, pid, status, today=TODAY)
            self.assertEqual(git(self.data, "rev-parse", "HEAD"), head)
            self.assertEqual(git(self.data, "status", "--porcelain"), "")
            self.assertFalse(os.path.exists(gitops.lock_path(self.data)))

    def test_a_running_sync_holds_the_lock_and_the_view_waits(self):
        self.quiet(gitops.begin, self.data, pull=False, need_remote=False)
        with self.assertRaises(app.Refused) as e:
            self.quiet(app.set_posting_status, self.data, POSTING, "gone", today=TODAY)
        self.assertIn("Not saved", str(e.exception))
        self.assertTrue(os.path.exists(gitops.lock_path(self.data)), "the sync's lock must stay")
        self.assertFalse(os.path.exists(self.call_file()))

    def test_readonly_view_refuses_edits(self):
        r = app.call_tool(dict(self.ctx, readonly=True), "set_posting_status", {"posting_id": POSTING, "status": "gone"})
        self.assertTrue(r["isError"])
        self.assertIn("read-only", r["content"][0]["text"])
        s = app.state(self.data, readonly=True)
        self.assertTrue(s["readonly"])

    def test_state_has_what_the_dashboard_reads(self):
        s = app.state(self.data)
        for k in ("collections", "lead_collections", "posting_collections"):
            self.assertIsInstance(s["meta"][k], list, k)
        for c in s["meta"]["collections"] + s["meta"]["posting_collections"]:
            self.assertIn(c, s["collections"])
        rec = s["collections"][s["meta"]["collections"][0]][0]
        self.assertEqual(set(rec), {"id", "data"})


class Page(unittest.TestCase):
    def test_bridge_runs_before_the_page_and_settings_cannot_close_the_script(self):
        html = app.page_html("http", "tok</script><b>")
        body = html.index("<body")
        bridge = html.index("window.__TRACKER_MODE")
        self.assertGreater(bridge, body)
        self.assertLess(bridge, html.index("window.claude.use"))
        self.assertNotIn("tok</script>", html)

    def test_page_reads_labels_from_the_profile_not_the_code(self):
        html = app.page_html("mcp")
        for key in ("PROF.priority_groups", "PROF.gmail_label", "PROF.assistant", "PROF.tracks", "PROF.sources",
                    "PROF.utc_offset_hours"):
            self.assertIn(key, html)
        # Regression: the page carried "Claude" in its source labels and one owner's time zone
        for text in ("<b>Claude-reco</b>", "Platforms-reco", "Asia/Singapore", "Singapore time"):
            self.assertNotIn(text, html)

    def test_profile_names_the_assistant_and_tracks(self):
        from tracker import config

        config.activate(
            {
                "assistant": "Gemini",
                "tracks": {"it": "IT", "admin": {"label": "Admin", "description": "School office roles"}},
                "source_labels": {"reco": {"label": "Platforms-reco"}},
            }
        )
        try:
            prof = app.page_profile()
            self.assertEqual(prof["assistant"], "Gemini")
            self.assertEqual(
                prof["tracks"],
                [
                    {"key": "it", "label": "IT", "description": ""},
                    {"key": "admin", "label": "Admin", "description": "School office roles"},
                ],
            )
            self.assertEqual(prof["sources"]["reco"]["label"], "Platforms-reco")
            self.assertEqual(prof["sources"]["search"]["label"], "Gemini search")
            self.assertIn('"assistant": "Gemini"', app.page_html("mcp"))
        finally:
            config.activate()
        prof = app.page_profile()
        self.assertEqual(prof["assistant"], "Assistant")
        self.assertEqual([t["key"] for t in prof["tracks"]][:2], ["sales", "operations"])  # the generic set
        self.assertIsNone(prof["priority_groups"])


class Mcp(unittest.TestCase):
    def test_initialize_says_back_the_apps_extension_the_host_offers(self):
        from tracker.app.mcp import UI_EXTENSION, handle

        ask = {"protocolVersion": "2025-11-25", "capabilities": {"extensions": {UI_EXTENSION: {}}}}
        caps = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": ask}, {})["result"]["capabilities"]
        self.assertEqual(caps["extensions"][UI_EXTENSION]["mimeTypes"], [app.PAGE_MIME])
        plain = handle({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {}}, {})["result"]["capabilities"]
        self.assertNotIn("extensions", plain)  # a client without MCP Apps is not told about views

    def test_stdio_server_speaks_json_rpc_only(self):
        msgs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": app.PAGE_URI}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "tracker_data", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 5, "method": "no/such"},
        ]
        p = subprocess.run(
            [sys.executable, "-m", "tracker", "mcp", DEMO, "--readonly"],
            input="".join(json.dumps(m) + "\n" for m in msgs),
            capture_output=True, text=True, cwd=ROOT, timeout=60,
        )
        out = [json.loads(x) for x in p.stdout.splitlines()]  # every stdout line must be JSON
        by = {m["id"]: m for m in out}
        self.assertEqual(sorted(by), [1, 2, 3, 4, 5], p.stderr)
        self.assertEqual(by[1]["result"]["protocolVersion"], "2025-06-18")
        tools = {t["name"]: t for t in by[2]["result"]["tools"]}
        self.assertEqual(tools["open_tracker"]["_meta"]["ui"]["resourceUri"], app.PAGE_URI)
        entry = tools["open_tracker"]["_meta"]["com.google.antigravity/ui"]["entrypoints"]
        self.assertEqual([e["type"] for e in entry], ["aux_pane", "global"])
        self.assertEqual(tools["tracker_data"]["_meta"]["ui"]["visibility"], ["app"])
        res = by[3]["result"]["contents"][0]
        self.assertEqual(res["mimeType"], "text/html;profile=mcp-app")
        self.assertIn('__TRACKER_MODE="mcp"', res["text"])
        self.assertTrue(by[4]["result"]["structuredContent"]["readonly"])
        self.assertEqual(by[5]["error"]["code"], -32601)

    def test_views_load_nothing_from_outside(self):
        # A fully white panel means the host never showed the document. The views therefore ask for nothing the
        # host's default-deny policy could block: no outside addresses in the page and no allowlist in _meta.
        for uri in (app.PAGE_URI, app.CHECK_URI):
            r = mcp.handle({"jsonrpc": "2.0", "id": 1, "method": "resources/read", "params": {"uri": uri}}, {"path": DEMO})
            c = r["result"]["contents"][0]
            self.assertEqual((c["uri"], c["mimeType"]), (uri, app.PAGE_MIME))
            self.assertNotIn("csp", c["_meta"]["ui"])
            self.assertEqual(re.findall(r'(?:src|href)\s*=\s*["\']?https?:', c["text"], re.I), [], uri)
        listed = mcp.handle({"jsonrpc": "2.0", "id": 2, "method": "resources/list"}, {})["result"]["resources"]
        self.assertEqual({x["uri"] for x in listed}, {app.PAGE_URI, app.CHECK_URI})
        self.assertIn("fonts.googleapis.com", app.page_html("http"))  # the browser version keeps its typeface

    def test_the_dashboard_shows_text_before_any_script_runs(self):
        # So a blank panel and a blocked script look different: the heading is plain markup.
        page = app.page_html("mcp")
        bare = re.sub(r"<(script|style)[\s\S]*?</\1>", "", page)
        self.assertIn("Job applications</h1>", bare)
        self.assertIn("Waiting for data", bare)

    def test_the_wire_is_ascii(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "resources/read", "params": {"uri": app.PAGE_URI}}]
        p = subprocess.run(
            [sys.executable, "-m", "tracker", "mcp", DEMO, "--readonly"],
            input="".join(json.dumps(m) + "\n" for m in msgs).encode(), capture_output=True, cwd=ROOT, timeout=60,
            env=dict(os.environ, LC_ALL="C", LANG="C", PYTHONIOENCODING="ascii"),  # a host with no UTF-8 locale
        )
        self.assertEqual(p.returncode, 0, p.stderr)
        p.stdout.decode("ascii")  # raises if anything but ASCII went out
        text = json.loads(p.stdout)["result"]["contents"][0]["text"]
        self.assertIn("\u2026", text)  # the page's characters survive the escapes

    def test_the_view_check_has_its_own_side_panel_tool(self):
        tool = next(t for t in app.TOOLS if t["name"] == "check_tracker_view")
        self.assertEqual(tool["_meta"]["ui"]["resourceUri"], app.CHECK_URI)
        self.assertEqual([e["type"] for e in tool["_meta"]["com.google.antigravity/ui"]["entrypoints"]], ["aux_pane"])
        r = app.call_tool({"path": DEMO}, "check_tracker_view", {})
        self.assertFalse(r["isError"])
        page = app.check_html()
        page.encode("ascii")
        self.assertIn("Step 1 passed:</b> your AI app loaded this page.", page)
        self.assertIn("Step 2 failed:</b> scripts on this page did not run.", page)

    def test_plugin_launcher_finds_the_tracker_and_starts_the_server(self):
        plug = os.path.join(ROOT, "antigravity-plugin")
        with open(os.path.join(plug, "plugin.json")) as f:
            self.assertRegex(json.load(f)["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")  # Antigravity requires kebab-case
        with open(os.path.join(plug, "mcp_config.json")) as f:
            self.assertIn("${PLUGIN_ROOT}/scripts/launch.py", json.load(f)["mcpServers"]["tracker"]["args"])
        p = subprocess.run(
            [sys.executable, os.path.join(plug, "scripts", "launch.py"), "--readonly"],
            input=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}) + "\n",
            capture_output=True, text=True, timeout=60, cwd=tempfile.gettempdir(),
            env=dict(os.environ, TRACKER_DATA=DEMO, TRACKER_HOME=""),
        )
        self.assertEqual(json.loads(p.stdout), {"jsonrpc": "2.0", "id": 1, "result": {}}, p.stderr)

    def test_unknown_tool_is_a_protocol_error(self):
        r = mcp.handle({"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "rm"}}, {"path": DEMO})
        self.assertEqual(r["error"]["code"], -32602)


class Web(DataRepo):
    def setUp(self):
        super().setUp()
        self.srv = serve.make_server(self.ctx, 0, "secret")
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def req(self, path, body=None, **headers):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=body, headers=headers)
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def api(self, payload, **headers):
        h = {"Content-Type": "application/json", "X-Tracker-Token": "secret"}
        h.update(headers)
        return self.req("/api/call", json.dumps(payload).encode(), **h)

    def test_page_needs_the_key(self):
        self.assertEqual(self.req("/")[0], 403)
        code, html = self.req("/?t=secret")
        self.assertEqual(code, 200)
        self.assertIn('__TRACKER_MODE="http"', html)

    def test_api_refuses_other_sites_and_missing_key(self):
        self.assertEqual(self.api({"name": "tracker_data"}, **{"X-Tracker-Token": "wrong"})[0], 403)
        self.assertEqual(self.api({"name": "tracker_data"}, Origin="https://evil.example")[0], 403)
        self.assertEqual(self.api({"name": "tracker_data"}, Host="evil.example")[0], 403)
        self.assertEqual(self.api({"name": "delete_everything"})[0], 400)

    def test_api_saves_a_status(self):
        code, body = self.api({"name": "tracker_data"})
        self.assertEqual(code, 200)
        self.assertFalse(json.loads(body)["isError"])
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()):
            code, body = self.api({"name": "set_posting_status", "arguments": {"posting_id": POSTING, "status": "not_now"}})
        self.assertEqual(code, 200, body)
        self.assertFalse(json.loads(body)["isError"], body)
        self.assertTrue(os.path.exists(self.call_file()))
        self.assertEqual(git(self.data, "rev-parse", "HEAD"), git(self.remote, "rev-parse", "main"))



class PluginLauncher(unittest.TestCase):
    def test_finds_the_code_through_a_linked_plugin_folder(self):
        """Antigravity loads local plugins from ~/.gemini/config/plugins/; the guide links the plugin folder there.
        The launcher must follow the link back to the clone wherever it was cloned."""
        import importlib.util
        import tempfile
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with tempfile.TemporaryDirectory() as tmp:
            link = os.path.join(tmp, "job-tracker")
            os.symlink(os.path.join(root, "antigravity-plugin"), link)
            spec = importlib.util.spec_from_file_location("launch_linked", os.path.join(link, "scripts", "launch.py"))
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            old = os.environ.pop("TRACKER_HOME", None)
            try:
                self.assertEqual(os.path.realpath(mod.tracker_home()), os.path.realpath(root))
            finally:
                if old is not None:
                    os.environ["TRACKER_HOME"] = old


if __name__ == "__main__":
    unittest.main()
