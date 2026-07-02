// Build a sample of N POIs per category from poi_ratings_input.csv for manual verification.
const fs = require('fs');
const path = require('path');
const DATA = path.resolve(__dirname, '..', '..', 'data');
const N = parseInt(process.argv[2] || '2', 10);

function parseCSV(text) {
  const rows = [];
  let field = '', row = [], inQ = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (inQ) {
      if (c === '"') { if (text[i + 1] === '"') { field += '"'; i++; } else inQ = false; }
      else field += c;
    } else if (c === '"') inQ = true;
    else if (c === ',') { row.push(field); field = ''; }
    else if (c === '\n') { row.push(field); rows.push(row); field = ''; row = []; }
    else if (c === '\r') { /* skip */ }
    else field += c;
  }
  if (field.length || row.length) { row.push(field); rows.push(row); }
  const header = rows.shift().map((h) => h.replace(/^﻿/, ''));
  return rows.filter((r) => r.length === header.length)
    .map((r) => Object.fromEntries(header.map((h, i) => [h, r[i]])));
}
const q = (s) => (/[",\n]/.test(s || '') ? '"' + String(s).replace(/"/g, '""') + '"' : (s ?? ''));

const pois = parseCSV(fs.readFileSync(path.join(DATA, 'poi_ratings_input.csv'), 'utf8'));
const byCat = new Map();
for (const p of pois) {
  const k = p.poiCat || '(none)';
  if (!byCat.has(k)) byCat.set(k, []);
  byCat.get(k).push(p);
}
const header = Object.keys(pois[0]);
const out = [header.join(',')];
const picked = [];
for (const [cat, list] of [...byCat.entries()].sort()) {
  for (const p of list.slice(0, N)) {
    out.push(header.map((h) => q(p[h])).join(','));
    picked.push({ cat, id2: p.id2, Title: p.Title, district: p.thanhphoquanhuyen });
  }
}
fs.writeFileSync(path.join(DATA, 'poi_ratings_sample_input.csv'), out.join('\n') + '\n');
console.log(`Categories: ${byCat.size}  |  sampled ${picked.length} POIs (${N}/cat)`);
for (const p of picked) console.log(`  [${p.cat}] ${p.id2}  ${p.Title}  (${p.district})`);
