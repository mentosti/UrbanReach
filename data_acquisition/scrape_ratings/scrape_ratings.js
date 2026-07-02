/**
 * Google MAPS rating scraper — run locally with a LOGGED-IN Chrome session.
 *
 * Why logged-in: an anonymous Maps session is served a degraded "Results" pack and frequent
 * decoys, which is what made earlier runs untrustworthy. A logged-in session reliably renders
 * either the right-side PLACE PANEL (Google already disambiguated our query) or a clean result
 * FEED whose first cards carry category + address. The extractor (./extract_core.js) parses
 * both and accepts a rating only on strong evidence — close proximity to the POI's known
 * lat/long, a Google place-TYPE matching the POI's category, or a street ADDRESS match —
 * otherwise it leaves NaN. (Validated live against a 14-POI sample before bulk use.)
 *
 * The session is kept in a DEDICATED profile dir (default ./.gmaps-profile) so it persists
 * across runs and never touches your system Chrome profile. Log in once:
 *
 *     npm install
 *     node scrape_ratings.js --login        # opens Maps; sign into Google, then press Enter
 *     node scrape_ratings.js --test         # sanity-check the parser on a known place
 *     node scrape_ratings.js                 # scrape all rows in the input CSV (resumable)
 *     node scrape_ratings.js --retry-missing # re-attempt rows previously left NaN
 *     node scrape_ratings.js --limit 50      # quick trial on the first 50
 *     node scrape_ratings.js --profile PATH  # use a different profile dir (e.g. your real one)
 *
 * Input : ../../data/poi_ratings_input.csv   (from export_pois_for_rating.py)
 * Output: ../../data/poi_ratings.csv
 */

const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { connect } = require('puppeteer-real-browser');
const extractMaps = require('./extract_core');

// ---------------------------------------------------------------------------
// Paths & CLI
// ---------------------------------------------------------------------------
const DATA_DIR = path.resolve(__dirname, '..', '..', 'data');

const args = process.argv.slice(2);
const has = (flag) => args.includes(flag);
const getOpt = (flag, def) => {
  const i = args.indexOf(flag);
  return i >= 0 && args[i + 1] ? args[i + 1] : def;
};

const resolveData = (p) => (path.isAbsolute(p) ? p : path.join(DATA_DIR, p));
const INPUT_CSV = resolveData(getOpt('--input', 'poi_ratings_input.csv'));
const OUTPUT_CSV = resolveData(getOpt('--output', 'poi_ratings.csv'));

const OPT = {
  login: has('--login'),
  test: has('--test'),
  headless: has('--headless'),
  limit: parseInt(getOpt('--limit', '0'), 10),
  retryMissing: has('--retry-missing'),
  minDelay: parseInt(getOpt('--min-delay', '2500'), 10),
  maxDelay: parseInt(getOpt('--max-delay', '5500'), 10),
  // Dedicated, persistent profile so the Google login survives between runs.
  profile: path.isAbsolute(getOpt('--profile', ''))
    ? getOpt('--profile', '')
    : path.join(__dirname, getOpt('--profile', '.gmaps-profile')),
};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jitter = () => OPT.minDelay + Math.random() * (OPT.maxDelay - OPT.minDelay);

// ---------------------------------------------------------------------------
// Minimal CSV read/write (handles quoted fields + commas/newlines)
// ---------------------------------------------------------------------------
function parseCSV(text) {
  const rows = [];
  let field = '', row = [], inQ = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (inQ) {
      if (c === '"') {
        if (text[i + 1] === '"') { field += '"'; i++; }
        else inQ = false;
      } else field += c;
    } else if (c === '"') inQ = true;
    else if (c === ',') { row.push(field); field = ''; }
    else if (c === '\n') { row.push(field); rows.push(row); field = ''; row = []; }
    else if (c === '\r') { /* skip */ }
    else field += c;
  }
  if (field.length || row.length) { row.push(field); rows.push(row); }
  const header = rows.shift().map((h) => h.replace(/^﻿/, '').trim());
  return rows
    .filter((r) => r.length && r.some((v) => v !== ''))
    .map((r) => Object.fromEntries(header.map((h, i) => [h, r[i] ?? ''])));
}

function csvCell(v) {
  const s = v === null || v === undefined ? '' : String(v);
  return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
}

const OUT_HEADER = ['id2', 'rating', 'n_reviews', 'matched_name', 'matched_type',
  'matched_addr', 'matched_dist_m', 'accepted_by', 'mode', 'source', 'query', 'fetched_at'];

function loadDone() {
  const done = new Map();
  if (!fs.existsSync(OUTPUT_CSV)) return done;
  const rows = parseCSV(fs.readFileSync(OUTPUT_CSV, 'utf8'));
  for (const r of rows) done.set(String(r.id2), r);
  return done;
}

function appendRow(obj) {
  const line = OUT_HEADER.map((k) => csvCell(obj[k])).join(',') + '\n';
  fs.appendFileSync(OUTPUT_CSV, line, 'utf8');
}

function ensureOutputHeader() {
  if (!fs.existsSync(OUTPUT_CSV)) {
    fs.writeFileSync(OUTPUT_CSV, OUT_HEADER.join(',') + '\n', 'utf8');
  }
}

// ---------------------------------------------------------------------------
// Consent / CAPTCHA handling
// ---------------------------------------------------------------------------
async function handleConsent(page) {
  try {
    await page.evaluate(() => {
      const wants = ['accept all', 'reject all', 'i agree', 'tôi đồng ý', 'chấp nhận tất cả'];
      const btns = [...document.querySelectorAll('button, [role="button"]')];
      const hit = btns.find((b) => wants.some((w) => (b.textContent || '').trim().toLowerCase().includes(w)));
      if (hit) hit.click();
    });
    await sleep(800);
  } catch (_) {}
}

async function isBlocked(page) {
  if (/\/sorry\//.test(page.url())) return true;
  const body = (await page.evaluate(() => document.body.innerText || '')).toLowerCase();
  return body.includes('unusual traffic') || body.includes('not a robot') ||
         body.includes('detected unusual');
}

async function waitOutBlock(page) {
  console.log('\n⚠️  Google is showing a CAPTCHA / block page. Solve it in the window. Waiting...');
  for (;;) {
    await sleep(5000);
    if (!(await isBlocked(page))) { console.log('   ✓ cleared, resuming.\n'); return; }
  }
}

// ---------------------------------------------------------------------------
// One search — navigate Maps, wait for a parseable state, run the extractor.
// ---------------------------------------------------------------------------
async function fetchRating(page, query, opts) {
  const url = 'https://www.google.com/maps/search/' + encodeURIComponent(query) + '?hl=en';
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 });
  await handleConsent(page);
  if (await isBlocked(page)) await waitOutBlock(page);

  // Wait until Maps has rendered a parseable state: a result-feed card with a rating,
  // or a place panel (a non-"Results" <h1> with a category button).
  try {
    await page.waitForFunction(() => {
      const h1 = document.querySelector('h1');
      const panel = h1 && !/^results$/i.test(h1.textContent.trim()) && document.querySelector('button.DkEaL');
      const feed = document.querySelector('div.Nv2PK .MW4etd');
      return !!(panel || feed);
    }, { timeout: 16000 });
  } catch (_) { /* nothing rendered — extractor will return nulls (NaN) */ }
  await sleep(1200 + Math.random() * 800);

  // Re-extract a few times in case rating chips lazy-render after first paint.
  let res = await page.evaluate(extractMaps, opts);
  for (let i = 0; i < 4 && res.rating === null && res.n_candidates === 0; i++) {
    await page.evaluate(() => {
      const feed = document.querySelector('[role="feed"], [role="main"]');
      if (feed) feed.scrollBy(0, 120);
    }).catch(() => {});
    await sleep(1800);
    res = await page.evaluate(extractMaps, opts);
  }
  return res;
}

// ---------------------------------------------------------------------------
// Launch (puppeteer-real-browser) with a persistent, dedicated profile.
// ---------------------------------------------------------------------------
async function launch() {
  fs.mkdirSync(OPT.profile, { recursive: true });
  const { browser, page } = await connect({
    headless: OPT.headless,
    turnstile: true,                       // auto-clicks Cloudflare Turnstile (not Google reCAPTCHA)
    args: ['--lang=en-US,en'],
    customConfig: { userDataDir: OPT.profile },
    connectOption: { defaultViewport: { width: 1366, height: 900 } },
    plugins: [],
  });
  await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
  return { browser, page };
}

function waitForEnter(msg) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise((res) => rl.question(msg, () => { rl.close(); res(); }));
}

// ---------------------------------------------------------------------------
// Main
// ---------------------------------------------------------------------------
(async () => {
  const { browser, page } = await launch();

  // --login: sign into Google once; the dedicated profile keeps you logged in afterwards.
  if (OPT.login) {
    await page.goto('https://www.google.com/maps?hl=en', { waitUntil: 'domcontentloaded' });
    await handleConsent(page);
    console.log('\nA Chrome window is open. Sign into your Google account (top-right "Sign in").');
    console.log('When you can see Maps as a logged-in user, come back here and press Enter.');
    await waitForEnter('\nPress Enter when signed in to save the session and exit... ');
    console.log('Session saved to', OPT.profile);
    await browser.close();
    return;
  }

  // --test: validate the parser against a known place (the Co.opmart with a co-located bus stop).
  if (OPT.test) {
    const q = 'Siêu Thị Co.opmart Lý Thường Kiệt Quận 10';
    console.log('Self-test:', q, '(expect a Supermarket ~4.2 with thousands of reviews, NOT the 3.x bus stop)');
    const r = await fetchRating(page, q, {
      titleHint: 'Siêu Thị Co.opmart Lý Thường Kiệt', poiType: 'SIEU_THI',
      address: '', lat: 10.7601535, lng: 106.6614574,
    });
    console.log('Parsed:', r);
    await browser.close();
    return;
  }

  if (!fs.existsSync(INPUT_CSV)) {
    console.error('Missing input:', INPUT_CSV,
      '\nRun:  python data_acquisition/export_pois_for_rating.py');
    await browser.close();
    process.exit(1);
  }

  let pois = parseCSV(fs.readFileSync(INPUT_CSV, 'utf8'));
  ensureOutputHeader();
  const done = loadDone();

  pois = pois.filter((p) => {
    const prev = done.get(String(p.id2));
    if (!prev) return true;
    if (OPT.retryMissing && (prev.rating === '' || prev.rating === undefined)) return true;
    return false;
  });
  if (OPT.limit > 0) pois = pois.slice(0, OPT.limit);

  console.log(`To fetch: ${pois.length} POIs  (cache has ${done.size} already)`);

  let ok = 0, miss = 0;
  for (let i = 0; i < pois.length; i++) {
    const p = pois[i];
    // Ward + district narrow the map area; Title + type + address drive disambiguation.
    const query = [p.Title, p.phuongxa, p.thanhphoquanhuyen].filter(Boolean).join(' ');
    const opts = {
      titleHint: p.Title, poiType: p.poiType, address: p.address,
      lat: p.lat, lng: p.long,
    };
    let res = { rating: null, n_reviews: null, matched_name: '', matched_type: '',
      matched_addr: '', dist_m: null, mode: '', accepted_by: '', n_candidates: 0 };
    try {
      res = await fetchRating(page, query, opts);
    } catch (e) {
      console.log(`  [${p.id2}] error: ${e.message}`);
    }
    appendRow({
      id2: p.id2,
      rating: res.rating ?? '',
      n_reviews: res.n_reviews ?? '',
      matched_name: res.matched_name ?? '',
      matched_type: res.matched_type ?? '',
      matched_addr: res.matched_addr ?? '',
      matched_dist_m: res.dist_m ?? '',
      accepted_by: res.accepted_by ?? '',
      mode: res.mode ?? '',
      source: 'google_maps',
      query,
      fetched_at: new Date().toISOString(),
    });
    if (res.rating !== null) { ok++; } else { miss++; }
    const tag = res.rating !== null
      ? `★ ${res.rating} (${res.n_reviews ?? '?'})${res.dist_m != null ? ` @${res.dist_m}m` : ''} [${res.accepted_by}]`
      : '— NaN';
    console.log(`  ${i + 1}/${pois.length}  [${p.id2}] ${tag}  ${p.Title}`);
    await sleep(jitter());
  }

  console.log(`\nDone. ${ok} rated, ${miss} NaN. Cache: ${OUTPUT_CSV}`);
  await browser.close();
})();
