// Takes the README screenshots from the static demo page (made-up data only).
//
//   python -m tracker site demo/data /tmp/demo-site --as-of 2026-12-01
//   node demo/screenshots.mjs /tmp/demo-site/index.html docs/screenshots
//
// Needs Playwright with Chromium (npm i playwright && npx playwright install chromium).
// Every shot uses the same frozen clock (1 Dec 2026, 10:00), light mode and reduced
// motion, so the pictures only change when the dashboard itself changes.
// Each view is captured twice: desktop 1440x900 at 2x and phone 390x844 at 3x.
import { chromium } from 'playwright';
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const [page_path, out_dir] = process.argv.slice(2);
if (!page_path || !out_dir) {
  console.error('usage: node demo/screenshots.mjs SITE/index.html OUT_DIR');
  process.exit(2);
}
mkdirSync(out_dir, { recursive: true });
const URL_ = pathToFileURL(resolve(page_path)).href;

const SIZES = {
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 },
  mobile: { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
};

// The page area to keep: the union of the boxes of the named elements, in page
// coordinates, with a margin. Items are CSS selectors; `section:` picks the
// nearest card or <section> around that element.
async function boxOf(page, sels, maxHeight, until, my) {
  const box = await page.evaluate(([sels, until]) => {
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
    for (const s of sels) {
      const up = s.startsWith('section:');
      let el = document.querySelector(up ? s.slice(8) : s);
      if (el && up) el = el.closest('section, .card') || el;
      if (!el) throw new Error('missing element: ' + s);
      const r = el.getBoundingClientRect();
      x0 = Math.min(x0, r.left + scrollX); y0 = Math.min(y0, r.top + scrollY);
      x1 = Math.max(x1, r.right + scrollX); y1 = Math.max(y1, r.bottom + scrollY);
    }
    if (until) {
      const u = document.querySelector(until);
      if (!u) throw new Error('missing element: ' + until);
      y1 = u.getBoundingClientRect().bottom + scrollY;
    }
    return { x0, y0, x1, y1, w: document.documentElement.scrollWidth };
  }, [sels, until]);
  // 16 px around the kept area; on a phone the cards sit 14 px apart, so a smaller margin above and below keeps
  // slivers of the neighbouring cards out of the picture.
  const m = 16;
  const x = Math.max(0, box.x0 - m), y = Math.max(0, box.y0 - my);
  const width = Math.min(box.w, box.x1 + m) - x;
  let height = box.y1 + my - y;
  if (maxHeight) height = Math.min(height, maxHeight);
  return { x, y, width, height };
}

// Each view: what to do first, then which elements to keep (per size).
const VIEWS = [
  {
    name: 'overview',
    // on a phone: the first screen, down to the first In talks card (design rule L15)
    keep: { desktop: ['header.top', '#tiles', 'section:#attBody'], mobile: ['header.top', '#tiles', '.conv .active-cell'] },
  },
  {
    name: 'in-talks-panel',
    prepare: async (page) => {
      await page.click('.tile[data-f="active"]');
      await page.click('[data-more="active"]');
    },
    keep: { desktop: ['#tiles', '#tileNote'], mobile: ['#tiles', '#tileNote'] },
  },
  {
    name: 'activity',
    keep: { desktop: ['section:#weekChart', 'section:#cohort'], mobile: ['section:#cohort'] },
  },
  {
    name: 'breakdowns',
    keep: { desktop: ['section.trio'], mobile: ['section:#src'] },
  },
  {
    name: 'search',
    prepare: async (page) => {
      await page.fill('#q', 'Brightlane');
      await page.waitForTimeout(400);
      const steps = page.locator('#groups details.steps').first();
      await steps.evaluate((d) => { d.open = true; });
    },
    keep: { desktop: ['#searchBox', '#groups'], mobile: ['#searchBox', '#groups'] },
    maxHeight: { desktop: 1100, mobile: 1500 },
  },
  {
    name: 'postings',
    prepare: async (page) => {
      // Under "Not applied" each posting has a status menu. A native menu can't be captured
      // open, so the shot shows one the owner set: the first posting becomes "Not a good fit".
      await page.click('#pstF [data-f="seen"]');
      const sel = page.locator('#pstBody select.pcall').first();
      await sel.scrollIntoViewIfNeeded();
      await sel.selectOption('not_fit');
      await page.waitForTimeout(400);
    },
    keep: { desktop: ['section:#pstBody'], mobile: ['section:#pstBody'] },
    // On a phone the whole log is very tall: stop after the first open group, at a card edge.
    until: { mobile: '#pstBody details.mon details[open]' },
    maxHeight: { desktop: 1100 },
  },
  // The three case studies in design/README.md: phone only, one picture each, as the page is today.
  {
    name: 'case-tile-tap',  // I3: tapping a tile says what it did, right under the tiles
    sizes: ['mobile'],
    prepare: async (page) => { await page.click('.tile[data-f="unlikely"]'); },
    keep: { mobile: ['#tiles', '#tileNote'] },
  },
  {
    name: 'case-colours',  // C1: each colour has one job (Sent, reply, rejected, hiring closed)
    sizes: ['mobile'],
    keep: { mobile: ['section:#weekChart'] },
    maxHeight: { mobile: 560 },
  },
  {
    name: 'case-pages',  // L6: pages are filled in order; the last one holds what is left
    sizes: ['mobile'],
    prepare: async (page) => {
      await page.evaluate(() => { document.getElementById('coolBox').open = true; });
      const next = page.locator('[data-pg="cold"][data-d="1"]');
      while (await next.isEnabled()) { await next.click(); await page.waitForTimeout(100); }
    },
    keep: { mobile: ['#coolBox'] },
  },
];

const browser = await chromium.launch();
let written = 0;
for (const [size, opts] of Object.entries(SIZES)) {
  for (const view of VIEWS) {
    if (view.sizes && !view.sizes.includes(size)) continue;
    const ctx = await browser.newContext({ ...opts, colorScheme: 'light', reducedMotion: 'reduce' });
    const page = await ctx.newPage();
    await page.clock.setFixedTime(new Date('2026-12-01T10:00:00Z'));
    const errors = [];
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto(URL_);
    await page.waitForSelector('#tiles .tile');
    // Screenshots carry no notices: the demo banner explains itself on the live page.
    await page.addStyleTag({ content: '#tracker-demo-note{display:none!important} *{caret-color:transparent!important}' });
    if (view.prepare) await view.prepare(page);
    await page.mouse.move(0, 0);
    const clip = await boxOf(page, view.keep[size], view.maxHeight && view.maxHeight[size],
      view.until && view.until[size], size === 'mobile' ? 6 : 16);
    const file = `${out_dir}/dashboard-${view.name}-${size}.png`;
    await page.screenshot({ path: file, clip, fullPage: true });
    if (errors.length) throw new Error(`${file}: page errors: ${errors.join('; ')}`);
    console.log('wrote', file, `${Math.round(clip.width)}x${Math.round(clip.height)}`);
    written++;
    await ctx.close();
  }
}
await browser.close();
console.log(`${written} screenshots in ${out_dir}`);
