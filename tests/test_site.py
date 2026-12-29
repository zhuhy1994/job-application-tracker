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


OPEN_JS = r"""
// The page left open: a clock the test can move, the page's own once-a-minute timers fired by hand, a phone that turns.
const fs = require('fs');
const { JSDOM, VirtualConsole } = require('jsdom');
const html = fs.readFileSync(process.argv[1], 'utf8');
let now = Date.parse(process.argv[2]), phone = false;
const errs = [], minute = [], turned = [], vc = new VirtualConsole();
vc.on('jsdomError', e => errs.push(String(e && e.message || e)));
const dom = new JSDOM(html, { runScripts: 'dangerously', url: 'https://example.github.io/demo/', virtualConsole: vc,
  pretendToBeVisual: true,
  beforeParse(w) {
    const Real = w.Date;
    w.Date = class extends Real { constructor(...a) { if (a.length) super(...a); else super(now); } static now() { return now; } };
    w.setInterval = (f, ms) => { if (ms === 60000) minute.push(f); return 0; };
    w.matchMedia = q => { const size = /max-width:\s*640px/.test(q);
      return { get matches() { return size && phone; }, addEventListener(t, f) { if (size) turned.push(f); }, removeEventListener() {} }; };
    w.IntersectionObserver = class { observe() {} unobserve() {} disconnect() {} };
    w.HTMLElement.prototype.scrollIntoView = function () {};
  } });
const w = dom.window, d = w.document, wait = () => new Promise(r => setTimeout(r, 60));
const fire = (el, type) => el.dispatchEvent(new w.Event(type, { bubbles: true }));
const future = () => (d.body.textContent.match(/applied is in the future/g) || []).length;
const coldRows = () => d.querySelectorAll('[data-pglist="cold"] li.wait').length;
const turn = to => { phone = to; turned.forEach(f => f({})); };
const aMinute = () => minute.forEach(f => f());
const menu = () => d.querySelector('#pstBody select.pcall');
const STEPS = {
  async midnight(out) {
    out.before = future();
    now += 2 * 60000; aMinute(); await wait(); out.after_minute = future();
  },
  async looked_at_again(out) {
    now += 2 * 60000; fire(d, 'visibilitychange'); await wait(); out.after = future();
  },
  async status_after_midnight(out) {
    d.querySelector('#pstF [data-f="seen"]').click(); await wait();
    now += 2 * 60000;                                    // midnight passed, and no timer has fired yet
    const m = menu(), id = m.dataset.id; m.focus(); m.value = 'not_now'; fire(m, 'change');
    out.title = d.querySelector('#pstBody select.pcall[data-id="' + id + '"]').title;
  },
  async menu(out) {
    d.querySelector('#pstF [data-f="seen"]').click(); await wait();
    let m = menu(); m.focus();
    aMinute(); await wait(); out.kept_after_a_minute = d.contains(m);
    turn(true); await wait(); out.kept_after_turning = d.contains(m) && d.activeElement === m; out.rows_waiting = coldRows();
    // some browsers send no focusout when a focused menu is replaced: the choice alone must release the redraw
    w.addEventListener('focusout', e => e.stopImmediatePropagation(), true);
    fire(m, 'pointerdown'); m.value = 'not_now'; fire(m, 'change'); await wait();
    const again = d.querySelector('#pstBody select.pcall[data-id="' + m.dataset.id + '"]');
    out.choice = again && again.value; out.rows_after_choice = coldRows();
    turn(false); await wait(); out.rows_after_turning_back = coldRows();   // focus is still on the closed menu
  },
  async menu_left(out) {
    d.querySelector('#pstF [data-f="seen"]').click(); await wait();
    const m = menu(); m.focus(); turn(true); await wait(); out.rows_waiting = coldRows();
    m.blur(); await wait(); out.rows_after = coldRows();
  },
};
setTimeout(async () => {
  const out = {}; await STEPS[process.argv[3]](out); out.errors = errs;
  process.stdout.write(JSON.stringify(out)); process.exit(0);
}, 600);
"""


@unittest.skipUnless(node_with_jsdom(), "Node with jsdom is not available")
class LeftOpen(unittest.TestCase):
    """The page left open past midnight, and a posting status menu that is open when the page redraws itself. The
    owner is at UTC+8, and the clock starts at 23:59 on 1 Dec there. In UTC the date does not change in these tests, so
    a page that used UTC, or this computer's own zone, would fail them."""

    @classmethod
    def setUpClass(cls):
        from tracker import config
        from tracker.app import static_html

        cls.tmp = tempfile.mkdtemp()
        data = os.path.join(cls.tmp, "data")
        shutil.copytree(DEMO, data)
        roles = os.path.join(data, "roles-2026")
        with open(os.path.join(roles, sorted(os.listdir(roles))[0]), encoding="utf-8") as f:
            r = json.load(f)
        r.update(company="Example Night Shift", company_key="example-night-shift", applied="2026-12-02", stage="no_reply",
                 first_reply=None, outcome_date=None, steps=[], batch="example-night-shift-20261202")
        r.pop("posting_closed", None)
        with open(os.path.join(roles, "example-night-shift-20261202-1.json"), "w", encoding="utf-8") as f:
            json.dump(r, f)
        cls.page = os.path.join(cls.tmp, "open.html")
        config.activate(dict(config.load_profile(data), utc_offset_hours=8))
        try:
            with open(cls.page, "w", encoding="utf-8") as f:
                f.write(static_html(data))  # no pinned date: today comes from the clock
        finally:
            config.activate()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def play(self, steps):
        r = subprocess.run(["node", "-e", OPEN_JS, self.page, "2026-12-01T15:59:00Z", steps], capture_output=True,
                           text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out.pop("errors"), [])
        return out

    def test_a_new_day_reaches_a_page_in_view(self):
        self.assertEqual(self.play("midnight"), {"before": 1, "after_minute": 0})

    def test_a_new_day_reaches_a_page_looked_at_again(self):
        self.assertEqual(self.play("looked_at_again"), {"after": 0})

    def test_a_status_set_after_midnight_carries_the_new_date(self):
        self.assertEqual(self.play("status_after_midnight"), {"title": "Set 2 Dec"})

    def test_an_open_status_menu_survives_the_minute_and_a_turned_phone(self):
        out = self.play("menu")
        self.assertTrue(out["kept_after_a_minute"], "the once-a-minute reload replaced the menu")
        self.assertTrue(out["kept_after_turning"], "turning the phone replaced the menu")
        self.assertEqual(out["rows_waiting"], 8)
        self.assertEqual(out["choice"], "not_now")
        self.assertEqual(out["rows_after_choice"], 5)  # the redraw that waited runs once the choice is made
        self.assertEqual(out["rows_after_turning_back"], 8)  # and a menu already used holds nothing back

    def test_a_menu_left_without_a_choice_releases_the_redraw(self):
        self.assertEqual(self.play("menu_left"), {"rows_waiting": 8, "rows_after": 5})


if __name__ == "__main__":
    unittest.main()
