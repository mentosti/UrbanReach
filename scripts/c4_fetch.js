// C4 fetcher — Windows-side companion to verify_travel_times_c4.py (WSL cannot
// resolve maps.vietmap.vn). Reads the pair sample, routes each with VietMap
// (vehicle=foot), appends to c4_pairs.csv. Resumable.
//
//   node scripts/c4_fetch.js            (then: python verify_travel_times_c4.py --report-only)
const fs = require('fs');
const path = require('path');
const https = require('https');

const ROOT = path.dirname(__dirname);
const OUT_DIR = path.join(ROOT, 'outputs', 'verification');
const SAMPLE = path.join(OUT_DIR, 'c4_sample.csv');
const PAIRS = path.join(OUT_DIR, 'c4_pairs.csv');
const DELAY_MS = 200;

const constants = fs.readFileSync(path.join(ROOT, 'myPy', 'constants.py'), 'utf8');
const KEY = constants.match(/^vietmapAPIKey = '([0-9a-f]+)'/m)[1];
const WALK_MPS = 5000 / 3600, DETOUR = 1.35;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function get(url) {
  return new Promise((resolve, reject) => {
    https.get(url, { headers: { 'User-Agent': 'UrbanReach/1.0' } }, (res) => {
      let b = '';
      res.on('data', (d) => { b += d; });
      res.on('end', () => {
        if (res.statusCode !== 200) return reject(new Error('HTTP ' + res.statusCode));
        resolve(JSON.parse(b));
      });
    }).on('error', reject);
  });
}

(async () => {
  const rows = fs.readFileSync(SAMPLE, 'utf8').trim().split('\n');
  const header = rows.shift().split(',');
  const idx = Object.fromEntries(header.map((h, i) => [h, i]));

  const done = new Set();
  if (fs.existsSync(PAIRS)) {
    for (const line of fs.readFileSync(PAIRS, 'utf8').trim().split('\n').slice(1)) {
      const c = line.split(',');
      done.add(c[0] + '|' + c[1]);
    }
    console.log(`resume: ${done.size} pairs already fetched`);
  } else {
    fs.writeFileSync(PAIRS, 'hexId,poiId,dist_m,t_api_s,t_est_s\n');
  }

  let fails = 0, n = 0;
  const todo = rows.map((l) => l.split(',')).filter((c) => !done.has(parseInt(c[idx.hexId]) + '|' + c[idx.poiId]));
  console.log(`to fetch: ${todo.length}`);
  for (const c of todo) {
    const [hlat, hlon, plat, plon, dist] = [c[idx.hlat], c[idx.hlon], c[idx.plat], c[idx.plon], parseFloat(c[idx.dist_m])];
    const url = `https://maps.vietmap.vn/api/route?api-version=1.1&apikey=${KEY}` +
      `&point=${hlat},${hlon}&point=${plat},${plon}&vehicle=foot`;
    try {
      const j = await get(url);
      const tApi = Math.round(j.paths[0].time / 1000);
      const tEst = Math.round(dist * DETOUR / WALK_MPS);
      fs.appendFileSync(PAIRS, `${parseInt(c[idx.hexId])},${c[idx.poiId]},${dist.toFixed(0)},${tApi},${tEst}\n`);
    } catch (e) {
      fails++;
      if (fails > 50) { console.error('too many failures:', e.message); process.exit(1); }
    }
    n++;
    if (n % 100 === 0) console.log(`  ${n}/${todo.length} (fails ${fails})`);
    await sleep(DELAY_MS);
  }
  console.log(`done: ${n} fetched, ${fails} failures`);
  console.log('next (WSL): python scripts/verify_travel_times_c4.py --report-only');
})();
