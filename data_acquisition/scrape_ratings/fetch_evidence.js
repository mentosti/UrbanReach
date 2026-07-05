/**
 * STAGE 1 — evidence fetcher (run locally, Windows PowerShell, logged-in Chrome).
 *
 * Navigates Google Maps for each POI and stores the RAW candidate evidence
 * (every result card / the place panel) as JSONL. It makes NO match decision —
 * that is Stage 2 (match_ratings.js), which runs offline in seconds and can be
 * re-run after any rule change without re-scraping.
 *
 *     node fetch_evidence.js --login          # sign into Google once (saved to ./.gmaps-profile)
 *     node fetch_evidence.js --test           # sanity check on a known place
 *     node fetch_evidence.js                  # fetch all of data/poi_ratings_input.csv (resumable)
 *     node fetch_evidence.js --limit 200      # first N pending
 *     node fetch_evidence.js --retry          # re-fetch timeout/blocked/error/no_candidates rows
 *     node fetch_evidence.js --input X --evidence Y --profile PATH --min-delay --max-delay
 *
 * Robustness (each of these failed us before and produced junk or stalls):
 *   - browser/page crash  -> relaunch Chrome, RETRY the same POI (never logged as NaN)
 *   - page recycled every 150 POIs, browser every 1000 (Maps leaks memory over hours)
 *   - CAPTCHA/block       -> exponential backoff (1m/5m/15m/60m), then clean resumable exit
 *   - degraded session    -> if the last 30 fetches all came back empty, restart browser
 *   - fallback query      -> empty result for "Title ward district" retried as "Title address"
 *   - graceful stop       -> create a file named STOP next to this script; run exits cleanly
 *
 * Output: data/ratings/evidence.jsonl — one record per fetch attempt:
 *   { id2, status: ok|no_candidates|timeout|blocked|error, mode, query, query_tag,
 *     attempts, fetched_at, schema, cands: [...] }   (see extract_evidence.js)
 * The LAST record per id2 wins; --retry re-fetches non-ok ids.
 */

const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { connect } = require('puppeteer-real-browser');
const extractEvidence = require('./extract_evidence');

const DATA_DIR = path.resolve(__dirname, '..', '..', 'data');
const args = process.argv.slice(2);
const has = (f) => args.includes(f);
const getOpt = (f, d) => { const i = args.indexOf(f); return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const resolveData = (p) => (path.isAbsolute(p) ? p : path.join(DATA_DIR, p));

const OPT = {
  login: has('--login'),
  test: has('--test'),
  retry: has('--retry'),
  headless: has('--headless'),
  limit: parseInt(getOpt('--limit', '0'), 10),
  minDelay: parseInt(getOpt('--min-delay', '2500'), 10),
  maxDelay: parseInt(getOpt('--max-delay', '5500'), 10),
  scrolls: parseInt(getOpt('--scrolls', '1'), 10),   // feed scroll depth; higher for POI harvesting
  input: resolveData(getOpt('--input', 'poi_ratings_input.csv')),
  evidence: resolveData(getOpt('--evidence', path.join('ratings', 'evidence.jsonl'))),
  profile: path.isAbsolute(getOpt('--profile', '')) ? getOpt('--profile', '')
    : path.join(__dirname, getOpt('--profile', '.gmaps-profile')),
};
const STOP_FILE = path.join(__dirname, 'STOP');
const PAGE_RECYCLE = 150, BROWSER_RECYCLE = 1000, EMPTY_WINDOW = 30;
const SCHEMA = 1;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jitter = () => OPT.minDelay + Math.random() * (OPT.maxDelay - OPT.minDelay);

// puppeteer-real-browser's page controller races on target-close ("Requesting main
// frame too early!") — an async throw must not kill a 15-hour run. The main loop's
// own error handling relaunches Chrome if the browser actually died.
process.on('uncaughtException', (e) => console.log('  [uncaught]', String(e && e.message || e).slice(0, 140)));
process.on('unhandledRejection', (e) => console.log('  [unhandled]', String(e && e.message || e).slice(0, 140)));

// ---------------------------------------------------------------- CSV / JSONL
function parseCSV(text) {
  const rows = []; let f = '', row = [], q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true;
    else if (c === ',') { row.push(f); f = ''; }
    else if (c === '\n') { row.push(f); rows.push(row); f = ''; row = []; }
    else if (c !== '\r') f += c;
  }
  if (f.length || row.length) { row.push(f); rows.push(row); }
  const header = rows.shift().map((h) => h.replace(/^﻿/, '').trim());
  return rows.filter((r) => r.length && r.some((v) => v !== ''))
    .map((r) => Object.fromEntries(header.map((h, i) => [h, r[i] ?? ''])));
}

function loadEvidenceStatus() {
  // last record per id2 wins
  const st = new Map();
  if (!fs.existsSync(OPT.evidence)) return st;
  for (const line of fs.readFileSync(OPT.evidence, 'utf8').split('\n')) {
    if (!line.trim()) continue;
    try { const r = JSON.parse(line); st.set(String(r.id2), r.status); } catch (_) {}
  }
  return st;
}

function appendEvidence(rec) {
  fs.mkdirSync(path.dirname(OPT.evidence), { recursive: true });
  fs.appendFileSync(OPT.evidence, JSON.stringify(rec) + '\n', 'utf8');
}

// ---------------------------------------------------------------- browser
let browser = null, page = null;

async function launch() {
  fs.mkdirSync(OPT.profile, { recursive: true });
  ({ browser, page } = await connect({
    headless: OPT.headless,
    // turnstile:false — the auto-clicker is for Cloudflare checkboxes (Google never
    // serves Turnstile) and it clicks things on Maps' "claim this business" overlays,
    // popping business.google.com tabs open all run long
    turnstile: false,
    args: ['--lang=en-US,en'],
    customConfig: { userDataDir: OPT.profile },
    connectOption: { defaultViewport: { width: 1366, height: 900 } },
    plugins: [],
  }));
  await page.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
}

async function closeBrowser() {
  try { if (browser) await browser.close(); } catch (_) {}
  browser = null; page = null;
}

async function restartBrowser(why) {
  console.log(`   ↻ restarting Chrome (${why})...`);
  await closeBrowser();
  await sleep(3000);
  await launch();
}

async function freshPage() {
  try {
    const p = await browser.newPage();
    await p.setExtraHTTPHeaders({ 'Accept-Language': 'en-US,en;q=0.9' });
    page = p;
    // sweep ALL other tabs, not just the previous one — a close that failed on the
    // rebrowser race would otherwise leak a tab every recycle, for hours
    for (const other of await browser.pages()) {
      if (other !== p) { try { await other.close(); } catch (_) {} }
    }
  } catch (e) { await restartBrowser('newPage failed: ' + e.message); }
}

const isCrashError = (e) => /Target closed|Protocol error|Session closed|browser has disconnected|Navigation failed because browser|net::ERR_ABORTED/i
  .test(e && e.message || '');

// ---------------------------------------------------------------- block handling
async function isBlocked() {
  try {
    if (/\/sorry\//.test(page.url())) return true;
    const body = (await page.evaluate(() => document.body.innerText || '')).toLowerCase();
    return body.includes('unusual traffic') || body.includes('not a robot')
      || body.includes('detected unusual');
  } catch (_) { return false; }
}

async function backoffOnBlock() {
  const waits = [60, 300, 900, 3600];
  for (const w of waits) {
    console.log(`\n⚠️  Google block/CAPTCHA. Waiting ${w}s (solve it in the window to resume sooner)...`);
    for (let t = 0; t < w; t += 10) {
      await sleep(10000);
      if (!(await isBlocked())) { console.log('   ✓ cleared, resuming.'); return true; }
      if (fs.existsSync(STOP_FILE)) return false;
    }
    try { await page.reload({ waitUntil: 'domcontentloaded', timeout: 30000 }); } catch (_) {}
    if (!(await isBlocked())) return true;
  }
  console.log('❌ still blocked after backoff — exiting (run is resumable).');
  return false;
}

async function handleConsent() {
  try {
    await page.evaluate(() => {
      const wants = ['accept all', 'reject all', 'i agree', 'tôi đồng ý', 'chấp nhận tất cả'];
      const hit = [...document.querySelectorAll('button, [role="button"]')]
        .find((b) => wants.some((w) => (b.textContent || '').trim().toLowerCase().includes(w)));
      if (hit) hit.click();
    });
    await sleep(800);
  } catch (_) {}
}

// ---------------------------------------------------------------- one fetch
async function fetchOnce(query) {
  const url = 'https://www.google.com/maps/search/' + encodeURIComponent(query) + '?hl=en';
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 40000 });
  await handleConsent();
  if (await isBlocked()) return { blocked: true };

  try {
    await page.waitForFunction(() => {
      const h1 = document.querySelector('h1');
      const panel = h1 && !/^results$/i.test(h1.textContent.trim()) && document.querySelector('button.DkEaL');
      const feed = document.querySelector('div.Nv2PK');
      const empty = /can't find|không tìm thấy/i.test(document.body.innerText || '');
      return !!(panel || feed || empty);
    }, { timeout: 16000 });
  } catch (_) { return { timeout: true }; }
  await sleep(1200 + Math.random() * 800);

  // Feed cards lazy-render: nudge the list so more candidates materialise.
  let ev = await page.evaluate(extractEvidence);
  if (ev.mode === 'feed') {
    for (let i = 0; i < 3 * OPT.scrolls; i++) {
      await page.evaluate(() => {
        const feed = document.querySelector('[role="feed"], [role="main"]');
        if (feed) feed.scrollBy(0, 600);
      }).catch(() => {});
      await sleep(700);
    }
    ev = await page.evaluate(extractEvidence);
  } else if (ev.mode === 'none') {
    await sleep(2500);
    ev = await page.evaluate(extractEvidence);
  }
  // Panel candidates need coords (the wrong-branch >3km veto and the branch-type
  // pin depend on them). Shortly after the panel renders the URL gains either a
  // /maps/place/…!3d!4d form or an @lat,lng map-center (centred on the place).
  if (ev.mode === 'panel' && ev.cands[0] && ev.cands[0].lat == null) {
    // poll location.href via evaluate — page.url() (CDP frame state) can go stale
    // under the rebrowser patch, and in-page waitForFunction races there too
    for (let i = 0; i < 16; i++) {
      const u = await page.evaluate(() => location.href).catch((e) => 'ERR:' + e.message.slice(0, 60));
      if (process.env.DEBUG_FETCH) console.log(`    [poll ${i}] ${String(u).slice(0, 100)}`);
      if (/\/maps\/place\/|@-?\d+\.\d+,-?\d+\.\d+/.test(u)) break;
      await sleep(500);
    }
    ev = await page.evaluate(extractEvidence);
    if (process.env.DEBUG_FETCH) console.log('    [re-extract]', JSON.stringify(ev.cands[0]).slice(0, 200));
  }
  return { ev };
}

// Fetch with crash recovery. Returns an evidence record (never throws for
// browser-level failures — those relaunch and retry).
async function fetchPoi(p, query, queryTag) {
  for (let attempt = 1; attempt <= 3; attempt++) {
    try {
      const r = await fetchOnce(query);
      if (r.blocked) return { status: 'blocked', mode: '', cands: [], attempts: attempt };
      if (r.timeout) return { status: 'timeout', mode: '', cands: [], attempts: attempt };
      const { ev } = r;
      return {
        status: ev.cands.length ? 'ok' : 'no_candidates',
        mode: ev.mode, cands: ev.cands, attempts: attempt,
      };
    } catch (e) {
      if (isCrashError(e)) { await restartBrowser('crash: ' + e.message.slice(0, 80)); continue; }
      console.log(`  [${p.id2}] error: ${e.message.slice(0, 120)}`);
      return { status: 'error', mode: '', cands: [], attempts: attempt, error: e.message.slice(0, 200) };
    }
  }
  return { status: 'error', mode: '', cands: [], attempts: 3, error: 'crash-loop' };
}

// Street part of the address for the fallback query (house no + street reads best).
const streetPart = (addr) => (addr || '').split(',')[0].trim();

function waitForEnter(msg) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  return new Promise((res) => rl.question(msg, () => { rl.close(); res(); }));
}

// ---------------------------------------------------------------- main
(async () => {
  await launch();

  if (OPT.login) {
    await page.goto('https://www.google.com/maps?hl=en', { waitUntil: 'domcontentloaded' });
    await handleConsent();
    console.log('\nSign into Google in the Chrome window (top-right "Sign in").');
    await waitForEnter('Press Enter when signed in to save the session and exit... ');
    console.log('Session saved to', OPT.profile);
    await closeBrowser();
    process.exit(0);
    return;
  }

  if (OPT.test) {
    const q = 'Siêu Thị Co.opmart Lý Thường Kiệt Quận 10';
    console.log('Self-test:', q);
    const rec = await fetchPoi({ id2: 'test' }, q, 'primary');
    console.log(`status=${rec.status} mode=${rec.mode} candidates=${rec.cands.length}`);
    for (const c of rec.cands.slice(0, 5)) {
      console.log(`  - ${c.name} | ★${c.rating} (${c.n}) | ${c.lines.join(' / ').slice(0, 80)}`);
    }
    const { decideMatch } = require('./match_core');
    console.log('match:', decideMatch({
      Title: 'Siêu Thị Co.opmart Lý Thường Kiệt', poiType: 'SIEU_THI',
      address: '497 Lý Thường Kiệt', lat: 10.7601535, long: 106.6614574,
    }, rec.cands.map((c) => ({ ...c, mode: rec.mode }))));
    await closeBrowser();
    process.exit(0);
    return;
  }

  if (!fs.existsSync(OPT.input)) {
    console.error('Missing input:', OPT.input, '\nRun: python data_acquisition/export_pois_for_rating.py');
    await closeBrowser(); process.exit(1);
  }

  const all = parseCSV(fs.readFileSync(OPT.input, 'utf8'));
  const status = loadEvidenceStatus();
  const RETRYABLE = new Set(['timeout', 'blocked', 'error', 'no_candidates']);
  let pois = all.filter((p) => {
    const s = status.get(String(p.id2));
    if (s === undefined) return true;
    return OPT.retry && RETRYABLE.has(s);
  });
  if (OPT.limit > 0) pois = pois.slice(0, OPT.limit);
  console.log(`To fetch: ${pois.length} POIs (evidence has ${status.size}; input ${all.length})`);

  let ok = 0, empty = 0, bad = 0, emptyStreak = 0, restartedForEmpty = false;
  const t0 = Date.now();

  for (let i = 0; i < pois.length; i++) {
    if (fs.existsSync(STOP_FILE)) { console.log('\nSTOP file found — exiting cleanly (resumable).'); break; }
    if (i > 0 && i % PAGE_RECYCLE === 0) await freshPage();
    if (i > 0 && i % BROWSER_RECYCLE === 0) await restartBrowser('scheduled recycle');
    // close any tab something popped open (claim-flow links etc.) — cheap, every 25
    if (i > 0 && i % 25 === 0) {
      try {
        for (const other of await browser.pages()) {
          if (other !== page) { try { await other.close(); } catch (_) {} }
        }
      } catch (_) {}
    }

    const p = pois[i];
    const primary = [p.Title, p.phuongxa, p.thanhphoquanhuyen].filter(Boolean).join(' ');
    let rec = await fetchPoi(p, primary, 'primary');
    let query = primary, queryTag = 'primary';

    // Empty on the admin-unit query? One more try with the street address (chains
    // and renamed wards resolve far better on "Title house-number street").
    if (rec.status === 'no_candidates' && streetPart(p.address)) {
      await sleep(jitter());
      const alt = `${p.Title} ${streetPart(p.address)} Hồ Chí Minh`;
      const rec2 = await fetchPoi(p, alt, 'address');
      if (rec2.status === 'ok') { rec = rec2; query = alt; queryTag = 'address'; }
    }

    if (rec.status === 'blocked') {
      const cleared = await backoffOnBlock();
      if (!cleared) break;             // resumable — this POI was not written
      i--; continue;                   // redo this POI
    }

    appendEvidence({
      id2: p.id2, status: rec.status, mode: rec.mode, query, query_tag: queryTag,
      attempts: rec.attempts, error: rec.error, fetched_at: new Date().toISOString(),
      schema: SCHEMA, cands: rec.cands,
    });

    if (rec.status === 'ok') { ok++; emptyStreak = 0; }
    else if (rec.status === 'no_candidates') { empty++; emptyStreak++; }
    else { bad++; emptyStreak++; }

    // Degraded-session tripwire: a healthy logged-in session almost never returns
    // 30 empty results in a row — that pattern means Google soft-degraded us.
    if (emptyStreak >= EMPTY_WINDOW) {
      if (!restartedForEmpty) {
        await restartBrowser(`${EMPTY_WINDOW} empty results in a row`);
        restartedForEmpty = true; emptyStreak = 0;
      } else {
        console.log(`\n❌ still empty after restart — session looks degraded. Exiting (resumable).`);
        break;
      }
    }

    const el = (Date.now() - t0) / 1000;
    const eta = Math.round((pois.length - i - 1) * (el / (i + 1)) / 60);
    console.log(`  ${i + 1}/${pois.length} [${p.id2}] ${rec.status}${rec.mode ? '/' + rec.mode : ''} ` +
      `(${rec.cands.length} cands, ${queryTag})  ${p.Title.slice(0, 50)}` +
      (i % 25 === 24 ? `   — ok ${ok} | empty ${empty} | err ${bad} | ETA ${eta}m` : ''));
    await sleep(jitter());
  }

  console.log(`\nDone. ok=${ok} empty=${empty} err=${bad}. Evidence: ${OPT.evidence}`);
  console.log('Next: node match_ratings.js   (offline, instant, re-runnable)');
  await closeBrowser();
  process.exit(0);   // the crash guard keeps node alive on dangling CDP handles otherwise
})();
