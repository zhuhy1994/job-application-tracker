"""``tracker site``: the public demo page, one static file with the demo data baked in.

Why these checks. The demo page is meant to be published, so it must (1) work with no server: the real dashboard,
fed from the data in the page; (2) send nothing anywhere and load nothing from outside; (3) keep a visitor's posting
statuses in their own browser and say so; (4) read the same on every visit when its date is pinned; and (5) be built
only from the demo data in this repository, so no real job search can end up on a public page.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(ROOT, "demo", "data")

PAGE_JS = r"""
const fs = require('fs');
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(process.argv[1], 'utf8'), phone = process.argv[2] === 'phone';
const vc = new VirtualConsole(); const errs = [], fetched = [];
vc.on('jsdomError', e => errs.push(String(e && e.message || e)));
const store = {};
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://example.github.io/demo/', virtualConsole: vc,
  pretendToBeVisual: true,
  beforeParse(w) {
    w.fetch = (u) => { fetched.push(String(u)); return Promise.reject(new Error('no network in the demo')); };
    w.matchMedia = (q) => ({ matches: phone && /max-width:\s*640px/.test(q), addListener() {}, removeListener() {}, addEventListener() {}, removeEventListener() {} });
    w.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
    w.HTMLElement.prototype.scrollIntoView = function () {};
    Object.defineProperty(w, 'localStorage', { value: { getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); }, removeItem: k => { delete store[k]; } } });
  } });
setTimeout(() => {
  const d = dom.window.document;
  const tiles = (d.getElementById('tiles') || {}).textContent || '';
  const note = (d.getElementById('tracker-demo-note') || {}).textContent || '';
  const foot = (d.getElementById('tracker-demo-foot') || {}).textContent || '';
  const footAfterPage = !!d.querySelector('main + #tracker-demo-foot');
  // Going cold: rows on the first page, and each bar's width against its days left
  const cold = [...d.querySelectorAll('[data-pglist="cold"] li.wait')].map(li => ({
    left: +((li.querySelector('.big') || {}).textContent || '').replace(/\D+/g, ''),
    width: parseFloat(((li.querySelector('.meter span') || {}).style || {}).width), soon: li.classList.contains('soon') }));
  // the Unlikely tile's Details panel
  const more = d.querySelector('[data-more="unlikely"]'); if (more) more.click();
  const panel = ((d.getElementById('tilePanel') || {}).textContent || '').replace(/\s+/g, ' ');
  // a visitor marks a posting through the same database API the page uses
  dom.window.claude.use('db').then(db => db.collection('posting-calls').doc('tessera-cloud-20261130-1').set({ s: 'not_fit' }))
    .then(() => {
      process.stdout.write(JSON.stringify({ errors: errs, fetched, tiles: tiles.replace(/\s+/g, ' '), note, foot, footAfterPage, cold, panel,
        stored: store['tracker-demo-calls'] || null }));
      process.exit(0);
    });
}, 1500);
"""


def node_with_jsdom():
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('jsdom')"], capture_output=True).returncode == 0


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        r = subprocess.run([sys.executable, "-m", "tracker", "site", DEMO, cls.tmp, "--as-of", "2026-12-01"],
                           cwd=ROOT, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        with open(os.path.join(cls.tmp, "index.html"), encoding="utf-8") as f:
            cls.html = f.read()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_page_is_self_contained(self):
        self.assertNotIn("fonts.googleapis", self.html)
        self.assertNotRegex(self.html, r'<script[^>]+src=|<link[^>]+href="https?:')
        self.assertIn("window.__TRACKER_MODE=\"static\"", self.html)
        self.assertIn('window.__TRACKER_TODAY="2026-12-01"', self.html)

    def test_page_holds_only_the_demo_data(self):
        data = json.loads(re.search(r"window\.__TRACKER_DATA=(\{.*?\});window\.__TRACKER_TODAY", self.html, re.S).group(1))
        ids = {d["id"] for d in data["collections"]["roles-2026"]}
        demo_ids = {f[:-5] for f in os.listdir(os.path.join(DEMO, "roles-2026"))}
        self.assertEqual(ids, demo_ids)

    def test_publish_workflow_builds_from_demo_data_only(self):
        wf = os.path.join(ROOT, ".github", "workflows", "demo-site.yml")
        if not os.path.isfile(wf):
            self.skipTest("no demo-site workflow")
        with open(wf, encoding="utf-8") as f:
            text = f.read()
        sites = re.findall(r"tracker site (\S+)", text)
        built = set(re.findall(r"demo/generate\.py (\S+)", text))  # folders the demo generator wrote
        self.assertTrue(sites)
        for s in sites:
            self.assertTrue(s == "demo/data" or s in built, f"the page is built from {s}, not from the demo data")

    def test_bad_date_is_refused(self):
        r = subprocess.run([sys.executable, "-m", "tracker", "site", DEMO, self.tmp, "--as-of", "1 Dec"], cwd=ROOT,
                           capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)

    @unittest.skipUnless(node_with_jsdom(), "Node with jsdom is not available")
    def test_page_runs_offline_and_keeps_statuses_in_the_browser(self):
        r = subprocess.run(["node", "-e", PAGE_JS, os.path.join(self.tmp, "index.html")], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["errors"], [])
        self.assertEqual(out["fetched"], [])  # nothing is requested from anywhere
        self.assertIn("In talks", out["tiles"])
        self.assertIn("Demo with made-up data, as of 1 Dec. Changes stay in this browser.", out["note"])
        self.assertIn("See the code on GitHub", out["note"])
        self.assertIn("designed by Huaying, built with Claude", out["foot"])
        self.assertTrue(out["footAfterPage"], "the credit line sits under the page, not above it")
        self.assertEqual(json.loads(out["stored"])["tessera-cloud-20261130-1"]["s"], "not_fit")
        self.assertEqual(len(out["cold"]), 8)  # 8 rows a page above 640 px
        self.assertNotIn("No reply: ", out["panel"])  # the tile shows its own sentence there

    @unittest.skipUnless(node_with_jsdom(), "Node with jsdom is not available")
    def test_phone_pages_at_5_rows_and_bars_show_days_left(self):
        # Under 640 px the short lists page at 5 rows; the tiles drop their sentences, so a tile's Details panel opens
        # with it. Every Going cold bar is its days left on one 31-day scale: equal days left, equal bars, for direct
        # and referral roles alike (the demo has both at 9 days left).
        r = subprocess.run(["node", "-e", PAGE_JS, os.path.join(self.tmp, "index.html"), "phone"], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["errors"], [])
        self.assertEqual(len(out["cold"]), 5)
        self.assertIn("No reply: ", out["panel"])
        for row in out["cold"]:
            self.assertAlmostEqual(row["width"], max(3, min(100, row["left"] / 31 * 100)), places=3)
            self.assertEqual(row["soon"], row["left"] <= 7, row)  # amber only in the last 7 days, as in every list
        lefts = [row["left"] for row in out["cold"]]
        self.assertEqual(lefts, sorted(lefts))  # soonest first, so the bars only grow down the list


if __name__ == "__main__":
    unittest.main()
