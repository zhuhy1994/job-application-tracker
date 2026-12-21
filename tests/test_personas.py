"""Strangers using the tracker: each persona is a different person, in another country and field, working with
another AI tool, whose AI has set up their own profile and filed their own records. Their reports and dashboard
must show their own words and nothing that belongs to the person the tracker was first built for.

Each persona starts from a copy of the fictional demo records, refiled under the persona's own tracks as their AI
would file them. The personas run one after another.

The dashboard check loads the page in jsdom (a browser simulated in Node). It runs when ``node`` is on the path and
``require('jsdom')`` works (set NODE_PATH to a folder where ``npm install jsdom@24`` was run); otherwise only the
reports are checked.
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tracker import app, config  # noqa: E402

DEMO = os.path.join(ROOT, "demo", "data")
TODAY = "2026-12-01"
DEMO_TRACKS = ["sales", "operations", "development", "traineeship", "project_product", "mixed"]

# Words that would only be on a stranger's screen if text from the first owners' setups, or their AI tools, were
# written into the code (the demo's own names included). Each is checked case by case: a persona may still set one of them in its own profile.
FOREIGN = [
    "Claude",
    "Gemini",
    "Singapore",
    "Platforms-reco",
    "-reco-wide",
    "MyCareersFuture",
    "AE, AM",
    "SDR",
    "Big tech",
    "AI in the title",
    "Alex Demo",
    "Demo assistant",
]

PERSONAS = [
    {
        "name": "nurse in Toronto, uses ChatGPT",
        "profile": {
            "owner": "Maya",
            "assistant": "ChatGPT",
            "utc_offset_hours": -5,
            "window_start": "2026-06-01",
            "gmail_label": "Nursing jobs",
            "tracks": {
                "acute": {"label": "Acute care", "description": "Hospital ward and emergency roles"},
                "community": "Community health",
                "education": "Patient education",
            },
            "title_flags": [{"label": "Night shift in the title", "pattern": "night"}],
        },
        "map": {"sales": "acute", "operations": "community", "project_product": "education"},
        "expect": ["Acute care", "Hospital ward and emergency roles", "Community health", "ChatGPT search", "UTC−5",
                   "Nursing jobs"],
    },
    {
        "name": "data analyst in Berlin, uses Mistral, own source names and groups",
        "profile": {
            "owner": "Lukas",
            "assistant": "Mistral",
            "utc_offset_hours": 1,
            "window_start": "2026-06-01",
            "tracks": {"analytics": "Analytics", "bi": "BI / Reporting", "data_eng": "Data engineering"},
            "priority_groups": [
                {"group": "1", "tracks": ["analytics"], "label": "Product analytics"},
                {"group": "2", "title": "report|dashboard", "label": "Reporting"},
            ],
            "target_groups": ["1", "2"],
            "source_labels": {"reco": {"label": "Job alerts", "description": "jobs from my saved alerts"}},
        },
        "map": {"sales": "analytics", "operations": "bi", "project_product": "data_eng"},
        "expect": ["Analytics", "BI / Reporting", "Job alerts", "jobs from my saved alerts", "Mistral search",
                   "Product analytics", "UTC+1"],
    },
    {
        "name": "designer in São Paulo who set almost nothing",
        "profile": {"owner": "Ana", "utc_offset_hours": -3, "window_start": "2026-06-01"},
        "map": {},
        "expect": ["Assistant search", "Recommended", "UTC−3"],
    },
]


def node_with_jsdom():
    """True when node can load jsdom."""
    if not shutil.which("node"):
        return False
    r = subprocess.run(["node", "-e", "require('jsdom')"], capture_output=True, text=True)
    return r.returncode == 0


VIEW_JS = r"""
const fs = require('fs'), path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const dir = process.argv[1];
const html = fs.readFileSync(path.join(dir, 'page.html'), 'utf8');
const res = JSON.parse(fs.readFileSync(path.join(dir, 'state.json'), 'utf8'));
const vc = new VirtualConsole(); const errs = [];
vc.on('jsdomError', e => errs.push(String(e && e.message || e)));
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'http://127.0.0.1/', virtualConsole: vc, pretendToBeVisual: true,
  beforeParse(w) {
    w.fetch = () => Promise.resolve({ json: () => Promise.resolve(JSON.parse(JSON.stringify(res))) });
    w.matchMedia = () => ({ matches: false, addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
    w.HTMLElement.prototype.scrollIntoView = function () {};
  } });
setTimeout(() => {
  const d = dom.window.document;
  d.querySelectorAll('details').forEach(x => x.open = true);
  d.querySelectorAll('script,style,template').forEach(x => x.remove());
  process.stdout.write(JSON.stringify({ errors: errs, text: d.body.textContent.replace(/\s+/g, ' ') }));
  process.exit(0);
}, 1500);
"""


def refile(data, mapping, profile):
    """Refile the demo records under the persona's tracks, as the persona's AI would have filed them."""
    keys = list(profile.get("tracks") or {}) or DEMO_TRACKS
    spare = keys[-1]
    groups = bool(profile.get("priority_groups"))
    for f in glob.glob(os.path.join(data, "*-2026", "*.json")):
        with open(f, encoding="utf-8") as h:
            r = json.load(h)
        if r.get("track") and profile.get("tracks"):
            r["track"] = mapping.get(r["track"], spare)
        if "priority_group" in r and not groups:
            r.pop("priority_group")
        with open(f, "w", encoding="utf-8") as h:
            json.dump(r, h, ensure_ascii=False, indent=1, sort_keys=True)
    with open(os.path.join(data, "meta", "profile.json"), "w", encoding="utf-8") as h:
        json.dump(profile, h, ensure_ascii=False, indent=1)


def tracker(*args):
    env = dict(os.environ, PYTHONPATH=ROOT)
    r = subprocess.run([sys.executable, "-m", "tracker", *args, "--today", TODAY], env=env, cwd=ROOT,
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class Strangers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(config.activate)

    def screens(self, persona):
        """The persona's reports and (when jsdom is there) dashboard text, after a full rebuild."""
        data = os.path.join(self.tmp.name, persona["profile"]["owner"])
        shutil.copytree(DEMO, data)
        shutil.rmtree(os.path.join(data, "reports"))
        refile(data, persona["map"], persona["profile"])
        rc, out = tracker("build", data, "--reports")
        self.assertEqual(rc, 0, out)
        rc, out = tracker("doctor", data)
        self.assertEqual(rc, 0, out)
        texts = {}
        for f in glob.glob(os.path.join(data, "reports", "*")):
            if f.endswith((".md", ".csv")):
                with open(f, encoding="utf-8") as h:
                    texts[os.path.basename(f)] = h.read()
        if node_with_jsdom():
            config.activate(config.load_profile(data))
            page = os.path.join(self.tmp.name, "page-" + persona["profile"]["owner"])
            os.makedirs(page)
            with open(os.path.join(page, "page.html"), "w", encoding="utf-8") as h:
                h.write(app.page_html("http", "t"))
            res = app.call_tool({"path": data, "remote": False, "readonly": True}, "tracker_data", {})
            with open(os.path.join(page, "state.json"), "w", encoding="utf-8") as h:
                json.dump(res, h)
            r = subprocess.run(["node", "-e", VIEW_JS, page], capture_output=True, text=True, timeout=120)
            self.assertEqual(r.returncode, 0, r.stderr)
            seen = json.loads(r.stdout)
            self.assertEqual(seen["errors"], [], persona["name"])
            texts["dashboard"] = seen["text"]
        return texts

    def test_each_stranger_sees_only_their_own_words(self):
        for persona in PERSONAS:  # one after another
            with self.subTest(persona["name"]):
                texts = self.screens(persona)
                own = json.dumps(persona["profile"], ensure_ascii=False)
                for where, text in texts.items():
                    for word in FOREIGN:
                        if word not in own:
                            self.assertNotIn(word, text, f"{persona['name']}: {word!r} in {where}")
                if "dashboard" in texts:
                    board = texts["dashboard"]
                    for word in persona["expect"]:
                        self.assertIn(word, board, persona["name"])
                    for bad in ("undefined", "NaN", "[object Object]"):
                        self.assertNotIn(bad, board, persona["name"])
                    self.assertNotIn("Not in your tracks", board, persona["name"])


if __name__ == "__main__":
    unittest.main()
