/**
 * STAGE 2 — offline matcher. No network, no browser: reads the stored evidence
 * (data/ratings/evidence.jsonl) + the POI input CSV, decides matches with
 * match_core.js, and writes data/poi_ratings.csv. Deterministic and instant —
 * re-run freely after any rule change; only Stage 1 costs scraping time.
 *
 *     node match_ratings.js
 *     node match_ratings.js --evidence X --input Y --output Z
 *     node match_ratings.js --report-only     # stats without rewriting the CSV
 *
 * After per-POI matching, a GLOBAL pass enforces one-listing-one-POI: if several
 * POIs claim the same Google listing (same place key) but are not co-located
 * (>300 m apart), only the closest claimant keeps it; the others fall back to
 * their next eligible candidate or NaN (note=deduped). This is what kills the
 * "30 Circle K stores all wearing the corporate page's rating" failure.
 */

const fs = require('fs');
const path = require('path');
const { decideMatch, placeKey, haversine, MATCHER_VERSION, DEDUPE_COLOC_M } = require('./match_core');

const DATA_DIR = path.resolve(__dirname, '..', '..', 'data');
const args = process.argv.slice(2);
const getOpt = (f, d) => { const i = args.indexOf(f); return i >= 0 && args[i + 1] ? args[i + 1] : d; };
const resolveData = (p) => (path.isAbsolute(p) ? p : path.join(DATA_DIR, p));
const EVIDENCE = resolveData(getOpt('--evidence', path.join('ratings', 'evidence.jsonl')));
const INPUT = resolveData(getOpt('--input', 'poi_ratings_input.csv'));
const OUTPUT = resolveData(getOpt('--output', 'poi_ratings.csv'));
const REPORT = path.join(path.dirname(EVIDENCE), 'match_report.txt');
const REPORT_ONLY = args.includes('--report-only');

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
const csvCell = (v) => {
  const s = v === null || v === undefined ? '' : String(v);
  return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
};

// ---- load POIs + evidence (last record per id2+query_tag wins; merge tags) ----
const pois = parseCSV(fs.readFileSync(INPUT, 'utf8'));
const poiById = new Map(pois.map((p) => [String(p.id2), p]));

const evByPoi = new Map();   // id2 -> { records: {tag: rec}, }
if (!fs.existsSync(EVIDENCE)) { console.error('No evidence file:', EVIDENCE); process.exit(1); }
for (const line of fs.readFileSync(EVIDENCE, 'utf8').split('\n')) {
  if (!line.trim()) continue;
  let r; try { r = JSON.parse(line); } catch (_) { continue; }
  const id = String(r.id2);
  if (!evByPoi.has(id)) evByPoi.set(id, {});
  evByPoi.get(id)[r.query_tag || 'primary'] = r;   // later lines overwrite = latest wins
}

// ---- per-POI decisions ----
const decisions = new Map();  // id2 -> {dec, rec, cands}
const statusCount = {}, acceptedBy = {}, confCount = {};
for (const [id, recs] of evByPoi) {
  const poi = poiById.get(id);
  if (!poi) continue;
  const recList = Object.values(recs);
  const latest = recList.sort((a, b) => (a.fetched_at || '').localeCompare(b.fetched_at || '')).slice(-1)[0];
  // merge candidates across query variants, tagging each with its record's mode
  const seen = new Set();
  const cands = [];
  for (const rec of recList) {
    for (const c of rec.cands || []) {
      const key = c.href || `${c.name}|${c.lat},${c.lng}`;
      if (seen.has(key)) continue;
      seen.add(key);
      cands.push({ ...c, mode: rec.mode });
    }
  }
  const dec = decideMatch(poi, cands);
  decisions.set(id, { dec, rec: latest, cands });
  statusCount[latest.status] = (statusCount[latest.status] || 0) + 1;
}

// ---- global dedupe: one listing, one POI (unless genuinely co-located) ----
const claims = new Map();     // place_key -> [id2]
for (const [id, { dec }] of decisions) {
  if (dec.rating != null && dec.place_key) {
    if (!claims.has(dec.place_key)) claims.set(dec.place_key, []);
    claims.get(dec.place_key).push(id);
  }
}
let dedupes = 0;
const collapsed = [];
for (const [key, ids] of claims) {
  if (ids.length < 2) continue;
  // co-located claimants (POIs within DEDUPE_COLOC_M of each other) may legitimately
  // share a listing (e.g. duplicate POI rows); others must be resolved by distance.
  const withDist = ids.map((id) => ({ id, d: decisions.get(id).dec.dist_m ?? Infinity }));
  withDist.sort((a, b) => a.d - b.d);
  const keeper = withDist[0];
  const keeperPoi = poiById.get(keeper.id);
  for (const { id } of withDist.slice(1)) {
    const poi = poiById.get(id);
    const gap = haversine(+keeperPoi.lat, +keeperPoi.long, +poi.lat, +poi.long);
    if (gap <= DEDUPE_COLOC_M) continue;               // same spot — sharing is fine
    // losing claimant: re-decide without the contested listing
    const d = decisions.get(id);
    const filtered = d.cands.filter((c) => placeKey(c.href) !== key);
    const redo = decideMatch(poiById.get(id), filtered);
    redo.note = (redo.note ? redo.note + ';' : '') + 'deduped';
    decisions.get(id).dec = redo;
    dedupes++;
  }
  collapsed.push(`${key}  claimed by ${ids.length}: ${ids.join(',')}`);
}

for (const { dec } of decisions.values()) {
  if (dec.rating != null) {
    acceptedBy[dec.accepted_by] = (acceptedBy[dec.accepted_by] || 0) + 1;
    confCount[dec.confidence] = (confCount[dec.confidence] || 0) + 1;
  }
}

// ---- write output CSV ----
const HEADER = ['id2', 'rating', 'n_reviews', 'matched_name', 'matched_type', 'matched_addr',
  'matched_dist_m', 'accepted_by', 'confidence', 'place_key', 'place_url', 'mode',
  'status', 'query', 'query_tag', 'note', 'fetched_at', 'matcher_version', 'source'];

if (!REPORT_ONLY) {
  const lines = [HEADER.join(',')];
  for (const p of pois) {
    const d = decisions.get(String(p.id2));
    if (!d) continue;   // not fetched yet — leave out (resume-friendly join)
    const { dec, rec } = d;
    lines.push(HEADER.map((k) => csvCell({
      id2: p.id2,
      rating: dec.rating ?? '',
      n_reviews: dec.n_reviews ?? '',
      matched_name: dec.matched_name,
      matched_type: dec.matched_type,
      matched_addr: dec.matched_addr,
      matched_dist_m: dec.dist_m ?? '',
      accepted_by: dec.accepted_by,
      confidence: dec.confidence,
      place_key: dec.place_key,
      place_url: dec.place_url,
      mode: rec.mode || '',
      status: rec.status,
      query: rec.query,
      query_tag: rec.query_tag || 'primary',
      note: dec.note || '',
      fetched_at: rec.fetched_at,
      matcher_version: MATCHER_VERSION,
      source: 'google_maps',
    }[k])).join(','));
  }
  fs.writeFileSync(OUTPUT, lines.join('\n') + '\n', 'utf8');
}

// ---- report ----
const total = decisions.size;
const rated = [...decisions.values()].filter((d) => d.dec.rating != null).length;
const rep = [];
rep.push(`match_ratings — matcher v${MATCHER_VERSION} — ${new Date().toISOString()}`);
rep.push(`POIs with evidence : ${total} / ${pois.length} input`);
rep.push(`rated              : ${rated} (${(100 * rated / Math.max(1, total)).toFixed(1)}%)`);
rep.push(`NaN                : ${total - rated}`);
rep.push(`fetch status       : ${JSON.stringify(statusCount)}`);
rep.push(`accepted_by        : ${JSON.stringify(acceptedBy)}`);
rep.push(`confidence         : ${JSON.stringify(confCount)}`);
rep.push(`dedupe reassignments: ${dedupes}`);
rep.push(`listings claimed by >1 POI (pre-dedupe): ${collapsed.length}`);
rep.push(...collapsed.slice(0, 30).map((s) => '  ' + s));
const repText = rep.join('\n');
fs.writeFileSync(REPORT, repText + '\n', 'utf8');
console.log(repText);
if (!REPORT_ONLY) console.log(`\nWrote ${OUTPUT}`);
