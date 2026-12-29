"""The tracker view's handshake with an MCP Apps host, played against a strict host in Node.

The host checks ``ui/initialize`` the way the MCP Apps SDK's types define it (``appInfo``, ``appCapabilities``,
``protocolVersion``) and refuses anything else, as Antigravity did when the bridge sent ``clientInfo``: the view then
stayed blank. Skipped where Node is not installed (the bridge itself needs no Node; the test only borrows its engine).
"""

import json
import os
import shutil
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRIDGE = os.path.join(ROOT, "tracker", "app", "bridge.js")

HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const mode = process.argv[2];               // 'strict' host, or 'refuse' every handshake
const sent = [], handlers = [], body = [];
const parent = { postMessage(msg) { sent.push(msg); setTimeout(() => host(msg), 0); } };
function reply(id, result, error) {
  const data = error ? { jsonrpc: '2.0', id, error } : { jsonrpc: '2.0', id, result };
  handlers.forEach(h => h({ source: parent, data }));
}
let initialized = false;
function host(m) {
  if (m.method === 'ui/initialize') {
    const p = m.params || {};
    const ok = mode === 'strict' && p.appInfo && typeof p.appInfo.name === 'string' &&
      typeof p.appInfo.version === 'string' && p.appCapabilities && typeof p.appCapabilities === 'object' &&
      typeof p.protocolVersion === 'string';
    return ok ? reply(m.id, { protocolVersion: p.protocolVersion, hostInfo: { name: 'host', version: '1' },
                              hostCapabilities: {}, hostContext: {} })
              : reply(m.id, null, { code: -32602, message: 'Invalid params' });
  }
  if (m.method === 'ui/notifications/initialized') { initialized = true; return; }
  if (m.method === 'tools/call') {
    if (!initialized) return reply(m.id, null, { code: -32600, message: 'not initialized' });
    return reply(m.id, { content: [{ type: 'text', text: '1 records' }], isError: false,
      structuredContent: { meta: { synced: '2026-12-15' }, collections: { 'roles-2026': [{ id: 'r1', data: { company: 'Example' } }] },
                           calls: {}, readonly: false } });
  }
}
const el = () => ({ style: {}, setAttribute() {}, parentNode: null, textContent: '' });
const document = {
  body: { firstChild: null, insertBefore(e) { e.parentNode = this; body.push(e); } },
  documentElement: { scrollHeight: 100, clientWidth: 300 },
  addEventListener() {}, getElementById: () => null, createElement: el, hidden: false,
};
const window = { addEventListener(t, h) { if (t === 'message') handlers.push(h); }, parent, console: { warn() {} } };
window.__TRACKER_MODE = 'mcp';
window.__TRACKER_PROFILE = { assistant: 'Codex' };
const ctx = vm.createContext({ window, document, setTimeout, setInterval: () => 0, Promise, console });
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
let docs = null, err = null;
window.claude.use('db').then(db => {
  db.collection('roles-2026').onSnapshot(s => { docs = s.docs.map(d => d.id); }, e => { err = e; });
}, e => { err = e; });
setTimeout(() => {
  console.log(JSON.stringify({ sent: sent.map(m => ({ method: m.method, params: m.params })), docs, err,
                               notices: body.map(e => e.textContent) }));
  process.exit(0);  // the bridge's 10-second "no answer" timer would otherwise keep Node running
}, 50);
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Handshake(unittest.TestCase):
    def run_host(self, mode):
        p = subprocess.run(["node", "-e", HARNESS, BRIDGE, mode], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_a_strict_host_accepts_the_handshake_and_serves_the_data(self):
        out = self.run_host("strict")
        methods = [m["method"] for m in out["sent"]]
        self.assertEqual(methods[:3], ["ui/initialize", "ui/notifications/initialized", "tools/call"])
        init = out["sent"][0]["params"]
        self.assertEqual(set(init), {"appInfo", "appCapabilities", "protocolVersion"})
        self.assertEqual(out["docs"], ["r1"])
        self.assertEqual(out["notices"], [])

    def test_a_refused_handshake_is_shown_not_left_blank(self):
        out = self.run_host("refuse")
        self.assertNotIn("tools/call", [m["method"] for m in out["sent"]])  # nothing is asked before initialize
        self.assertEqual(len(out["notices"]), 1)
        self.assertIn("refused", out["notices"][0])
        self.assertIn("check the tracker view", out["notices"][0])
        # neutral words: the app and the assistant are the owner's, never a product baked into the page
        self.assertIn("Your AI app refused", out["notices"][0])
        self.assertIn("ask Codex", out["notices"][0])
        self.assertNotIn("Antigravity", out["notices"][0])
        self.assertNotIn("Gemini", out["notices"][0])


CHECK = os.path.join(ROOT, "tracker", "app", "check.html")
CHECK_HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const mode = process.argv[2];               // 'answer': a working host; 'silent': a host that never answers
const html = fs.readFileSync(process.argv[1], 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const handlers = [], els = {};
function node(id) {
  return { id, style: {}, kids: [], set innerHTML(v) { this.kids = []; }, appendChild(k) { this.kids.push(k); },
           get text() { return this.kids.map(k => k.textContent).join(''); }, textContent: '' };
}
[1, 2, 3, 4].forEach(n => els['s' + n] = node('s' + n)); els.when = node('when');
const parent = { postMessage(m) { if (mode === 'answer') setTimeout(() => host(m), 0); } };
function reply(id, result) { handlers.forEach(h => h({ source: parent, data: { jsonrpc: '2.0', id, result } })); }
function host(m) {
  if (m.method === 'ui/initialize') return reply(m.id, { protocolVersion: m.params.protocolVersion,
    hostInfo: { name: 'host', version: '2.34.0' }, hostCapabilities: {}, hostContext: {} });
  if (m.method === 'tools/call') return reply(m.id, { isError: false, content: [],
    structuredContent: { collections: { 'roles-2026': [{ id: 'a' }, { id: 'b' }] } } });
}
const document = { getElementById: id => els[id], createElement: () => ({ textContent: '' }),
                   createTextNode: t => ({ textContent: t }) };
const window = { parent, addEventListener(t, h) { if (t === 'message') handlers.push(h); } };
// the page waits 10 seconds for an answer; here that wait is 30 milliseconds
const fast = (f, ms) => setTimeout(f, ms >= 10000 ? 30 : ms);
vm.runInContext(script, vm.createContext({ window, document, setTimeout: fast, Promise, Date }));
setTimeout(() => {
  console.log(JSON.stringify([1, 2, 3, 4].map(n => els['s' + n].text)));
  process.exit(0);
}, 120);
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class ViewCheck(unittest.TestCase):
    """The view check page reports each step, so a blank panel can be traced to the step where it stops."""

    def run_host(self, mode):
        p = subprocess.run(["node", "-e", CHECK_HARNESS, CHECK, mode], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_a_working_host_passes_every_step(self):
        steps = self.run_host("answer")
        self.assertTrue(all(" passed: " in s for s in steps[1:]), steps)
        self.assertIn("host host 2.34.0", steps[2])
        self.assertIn("(2 records)", steps[3])

    def test_a_silent_host_is_named_as_the_step_that_fails(self):
        steps = self.run_host("silent")
        self.assertIn("Step 2 passed", steps[1])
        self.assertIn("Step 3 failed", steps[2])
        self.assertIn("no answer after 10 seconds", steps[2])


LINK_HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const mode = process.argv[2];               // 'open': the host opens links; 'refuse': it answers with an error
const sent = [], handlers = [], clicks = [], copied = [], notes = [];
const parent = { postMessage(m) { sent.push(m); setTimeout(() => host(m), 0); } };
function reply(id, result, error) {
  handlers.forEach(h => h({ source: parent, data: error ? { jsonrpc: '2.0', id, error } : { jsonrpc: '2.0', id, result } }));
}
function host(m) {
  if (m.method === 'ui/initialize') return reply(m.id, { protocolVersion: m.params.protocolVersion,
    hostInfo: { name: 'host', version: '1' }, hostCapabilities: {}, hostContext: {} });
  if (m.method === 'ui/open-link') return mode === 'open' ? reply(m.id, {}) : reply(m.id, null, { code: -32601, message: 'no' });
}
const document = {
  body: { appendChild(e) { notes.push(e); e.parentNode = this; }, removeChild() {} },
  documentElement: { scrollHeight: 100, clientWidth: 300 },
  addEventListener(t, h) { if (t === 'click') clicks.push(h); }, getElementById: () => null,
  createElement: () => ({ style: {}, setAttribute() {}, parentNode: null, textContent: '' }), hidden: false,
};
const navigator = { clipboard: { writeText(t) { copied.push(t); return Promise.resolve(); } } };
const window = { addEventListener(t, h) { if (t === 'message') handlers.push(h); }, parent, console: { warn() {} } };
window.__TRACKER_MODE = 'mcp';
window.__TRACKER_PROFILE = { assistant: 'Codex' };
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'),
  vm.createContext({ window, document, navigator, setTimeout, clearTimeout, setInterval: () => 0, Promise, console }));
let prevented = 0;
const click = href => clicks.forEach(h => h({ target: { closest: () => (href ? { href } : null) },
                                               preventDefault() { prevented++; } }));
click('https://jobs.example.com/view/1');
click('mailto:someone@example.com');      // not a web link: left to the browser
click(null);                              // not a link at all
setTimeout(() => {
  console.log(JSON.stringify({ opened: sent.filter(m => m.method === 'ui/open-link').map(m => m.params.url),
                               prevented, copied, notes: notes.map(e => e.textContent) }));
  process.exit(0);
}, 50);
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Links(unittest.TestCase):
    """Regression: links in the postings log did nothing in Antigravity, whose frame opens no link by itself."""

    def run_host(self, mode):
        p = subprocess.run(["node", "-e", LINK_HARNESS, BRIDGE, mode], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_a_web_link_is_opened_by_the_host(self):
        out = self.run_host("open")
        self.assertEqual(out["opened"], ["https://jobs.example.com/view/1"])
        self.assertEqual(out["prevented"], 1)
        self.assertEqual((out["copied"], out["notes"]), ([], []))

    def test_a_refused_link_is_copied_and_shown(self):
        out = self.run_host("refuse")
        self.assertEqual(out["copied"], ["https://jobs.example.com/view/1"])
        self.assertEqual(len(out["notes"]), 1)
        self.assertIn("https://jobs.example.com/view/1", out["notes"][0])


POLL_HARNESS = r"""
const vm = require('vm'), fs = require('fs');
const handlers = [], timers = [];
let role = 'Analyst', broken = false;
const parent = { postMessage(m) { setTimeout(() => host(m), 0); } };
function reply(id, x) { handlers.forEach(h => h({ source: parent, data: Object.assign({ jsonrpc: '2.0', id }, x) })); }
function host(m) {
  if (m.method === 'ui/initialize') return reply(m.id, { result: { protocolVersion: m.params.protocolVersion,
    hostInfo: { name: 'host', version: '1' }, hostCapabilities: {}, hostContext: {} } });
  if (m.method === 'tools/call') return broken ? reply(m.id, { error: { code: -32000, message: 'stopped' } })
    : reply(m.id, { result: { content: [], isError: false, structuredContent: { meta: {}, calls: {}, readonly: false,
        collections: { 'roles-2026': [{ id: 'r1', data: { role } }] } } } });
}
const document = { body: null, documentElement: { scrollHeight: 100, clientWidth: 300 }, addEventListener() {},
  getElementById: () => null, createElement: () => ({ style: {}, setAttribute() {} }), hidden: false };
const window = { addEventListener(t, h) { if (t === 'message') handlers.push(h); }, parent, console: { warn() {} } };
window.__TRACKER_MODE = 'mcp'; window.__TRACKER_PROFILE = { assistant: 'Codex' };
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), vm.createContext({ window, document, setTimeout, clearTimeout,
  setInterval: (f, ms) => { if (ms === 60000) timers.push(f); return 0; }, Promise, console: { warn() {} } }));
let drawn = 0, failed = 0;
const minute = async () => { timers.forEach(f => f()); await new Promise(r => setTimeout(r, 30)); return [drawn, failed]; };
(async () => {
  const out = {};
  const db = await window.claude.use('db');
  db.collection('roles-2026').onSnapshot(() => { drawn++; }, () => { failed++; });
  await new Promise(r => setTimeout(r, 30)); out.first = [drawn, failed];
  out.same = await minute();
  role = 'Engineer'; out.changed = await minute();
  broken = true; out.broken = await minute();
  broken = false; out.back = await minute();
  console.log(JSON.stringify(out)); process.exit(0);
})();
"""


@unittest.skipUnless(shutil.which("node"), "Node is not installed")
class Reload(unittest.TestCase):
    """Regression: the view reloads its data every minute and drew the page again even when nothing had changed, which
    closed a status menu the owner had just opened."""

    def test_only_a_changed_answer_or_the_first_after_an_error_is_drawn(self):
        p = subprocess.run(["node", "-e", POLL_HARNESS, BRIDGE], capture_output=True, text=True, timeout=30)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout.strip().splitlines()[-1]), {
            "first": [1, 0], "same": [1, 0], "changed": [2, 0], "broken": [2, 1], "back": [3, 1]})


if __name__ == "__main__":
    unittest.main()
