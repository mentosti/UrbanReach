"""
C4 verification — validate the straight-line walking-time ESTIMATES against real
VietMap API-routed times on a stratified sample of hex->POI pairs in one district.

    (WSL)  python scripts/verify_travel_times_c4.py --test          # 1 API call
           python scripts/verify_travel_times_c4.py                 # sample + fetch + report
           python scripts/verify_travel_times_c4.py --report-only   # re-write report from CSV

Sampling: all (hex, POI-within-2km) pairs of the district, stratified into five
straight-line distance bands (0-400 ... 1600-2000 m), equal draws per band,
seeded (reproducible). Resumable: pairs already in the CSV are skipped.

Outputs:
    outputs/verification/c4_pairs.csv   hexId, poiId, dist_m, t_api_s, t_est_s
    docs/C4_VERIFICATION.md             method + error statistics + verdict
"""
import argparse
import os
import random
import sys
import time

import numpy as np
import pandas as pd
import requests

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root
DATA_DIR = os.path.join(SCRIPT_DIR, 'data')
OUT_DIR = os.path.join(SCRIPT_DIR, 'outputs', 'verification')
DOC_PATH = os.path.join(SCRIPT_DIR, 'docs', 'C4_VERIFICATION.md')
PAIRS_CSV = os.path.join(OUT_DIR, 'c4_pairs.csv')

sys.path.insert(0, os.path.join(SCRIPT_DIR, 'myPy'))
import constants as const  # noqa: E402

WALK_MPS = 5000 / 3600
DETOUR = 1.35
BANDS = [(0, 400), (400, 800), (800, 1200), (1200, 1600), (1600, 2000)]
VIETMAP_BASE = f'https://maps.vietmap.vn/api/route?api-version=1.1&apikey={const.vietmapAPIKey}'
HEADERS = {'User-Agent': 'UrbanReach/1.0'}


def haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(
        (np.radians(lon2) - np.radians(lon1)) / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def vietmap_seconds(lat1, lon1, lat2, lon2, timeout=8):
    url = f'{VIETMAP_BASE}&point={lat1},{lon1}&point={lat2},{lon2}&vehicle=foot'
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return round(r.json()['paths'][0]['time'] / 1000)


def build_sample(district, n_pairs, seed=42):
    df_hex = pd.read_pickle(os.path.join(DATA_DIR, 'hexagonPOIs2km.pkl'))
    df_poi = pd.read_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'))
    plat = df_poi.set_index('id2')['lat'].astype(float)
    plon = df_poi.set_index('id2')['long'].astype(float)

    # district names in the pickle are NFD (combining diacritics); normalise both sides
    import unicodedata
    want = unicodedata.normalize('NFC', district)
    dist_nfc = df_hex['district'].map(lambda s: unicodedata.normalize('NFC', str(s)))
    hexes = df_hex[dist_nfc == want]
    if not len(hexes):
        raise SystemExit(f'no hexes for district {district!r}')
    pool = []
    for _, h in hexes.iterrows():
        ids = [p for p in (h['poisWithin2km'] or []) if p in plat.index]
        if not ids:
            continue
        d = haversine_m(float(h['latitude']), float(h['longitude']),
                        plat[ids].values, plon[ids].values)
        for pid, dm in zip(ids, d):
            pool.append((int(h['hexagon_id']), float(h['latitude']), float(h['longitude']),
                         pid, float(plat[pid]), float(plon[pid]), float(dm)))
    dfp = pd.DataFrame(pool, columns=['hexId', 'hlat', 'hlon', 'poiId', 'plat', 'plon', 'dist_m'])
    print(f'{district}: {len(hexes)} hexes, {len(dfp):,} candidate pairs')

    rng = random.Random(seed)
    per_band = n_pairs // len(BANDS)
    parts = []
    for lo, hi in BANDS:
        band = dfp[(dfp['dist_m'] >= lo) & (dfp['dist_m'] < hi)]
        take = min(per_band, len(band))
        parts.append(band.sample(n=take, random_state=rng.randint(0, 10**9)))
        print(f'  band {lo}-{hi}m: {len(band):,} pairs -> sampled {take}')
    return pd.concat(parts, ignore_index=True)


def fetch(sample, delay):
    os.makedirs(OUT_DIR, exist_ok=True)
    done = set()
    if os.path.exists(PAIRS_CSV):
        prev = pd.read_csv(PAIRS_CSV)
        done = set(zip(prev['hexId'], prev['poiId']))
        print(f'resume: {len(done)} pairs already fetched')
    new_file = not os.path.exists(PAIRS_CSV)
    fails = 0
    with open(PAIRS_CSV, 'a', encoding='utf-8') as f:
        if new_file:
            f.write('hexId,poiId,dist_m,t_api_s,t_est_s\n')
        todo = [r for _, r in sample.iterrows() if (r['hexId'], r['poiId']) not in done]
        for i, r in enumerate(todo):
            try:
                t_api = vietmap_seconds(r['hlat'], r['hlon'], r['plat'], r['plon'])
            except Exception as exc:  # noqa: BLE001
                fails += 1
                if fails > 50:
                    raise SystemExit(f'too many API failures, last: {exc}')
                continue
            t_est = round(r['dist_m'] * DETOUR / WALK_MPS)
            f.write(f"{int(r['hexId'])},{r['poiId']},{r['dist_m']:.0f},{t_api},{t_est}\n")
            if i % 100 == 0:
                f.flush()
                print(f'  {i}/{len(todo)} (api fails: {fails})')
            time.sleep(delay)
    print(f'done; api failures skipped: {fails}')


def report(district, n_requested):
    df = pd.read_csv(PAIRS_CSV)
    df = df[df['t_api_s'] > 0].copy()
    df['err_s'] = df['t_est_s'] - df['t_api_s']
    df['ape'] = (df['err_s'].abs() / df['t_api_s']) * 100
    df['detour'] = (df['t_api_s'] * WALK_MPS) / df['dist_m']
    r = np.corrcoef(df['t_est_s'], df['t_api_s'])[0, 1]

    def band_rows():
        out = []
        for lo, hi in BANDS:
            b = df[(df['dist_m'] >= lo) & (df['dist_m'] < hi)]
            if not len(b):
                continue
            out.append(f"| {lo}–{hi} m | {len(b)} | {b['err_s'].median():+.0f} s | "
                       f"{b['ape'].median():.1f}% | {b['detour'].median():.2f} |")
        return '\n'.join(out)

    within25 = (df['ape'] <= 25).mean() * 100
    within50 = (df['ape'] <= 50).mean() * 100
    med_detour = df['detour'].median()
    q1, q3 = df['detour'].quantile([0.25, 0.75])

    md = f"""# C4 — API-routed verification of travel-time estimates

**Question:** are the straight-line walking-time estimates (distance × {DETOUR} detour
at 5 km/h) consistent with real routed walking times?

**Method:** {len(df):,} hex→POI pairs in **{district}** (stratified sample over five
straight-line distance bands, seed 42, of ~{n_requested:,} requested), each routed with
the **VietMap route API** (`vehicle=foot`) and compared to the estimate for the same pair.
Script: `scripts/verify_travel_times_c4.py`; raw pairs: `outputs/verification/c4_pairs.csv`.

## Results

| Statistic | Value |
|---|---|
| pairs verified | {len(df):,} |
| Pearson r (estimate vs API) | **{r:.3f}** |
| median error (est − API) | {df['err_s'].median():+.0f} s |
| median absolute error | {df['err_s'].abs().median():.0f} s |
| median absolute % error | **{df['ape'].median():.1f}%** |
| within ±25% of API time | {within25:.1f}% of pairs |
| within ±50% of API time | {within50:.1f}% of pairs |
| implied detour factor (median [IQR]) | **{med_detour:.2f}** [{q1:.2f}–{q3:.2f}] (model uses {DETOUR}) |

### By distance band

| band | n | median err | median APE | median implied detour |
|---|---|---|---|---|
{band_rows()}

## Reading

- The estimate is a linear function of distance, so Pearson r measures how much real
  routing deviates from proportionality; the implied detour factor distribution shows
  how well the fixed ×{DETOUR} matches {district}'s street network.
- Scope: one district ({district}); outer districts with sparser street grids likely
  have higher detour factors — noted as a limitation, not verified here.

*Generated by `scripts/verify_travel_times_c4.py`.*
"""
    with open(DOC_PATH, 'w', encoding='utf-8') as f:
        f.write(md)
    print(md)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--district', default='Quận 3')
    ap.add_argument('--pairs', type=int, default=2000)
    ap.add_argument('--delay', type=float, default=0.15)
    ap.add_argument('--test', action='store_true')
    ap.add_argument('--report-only', action='store_true')
    ap.add_argument('--sample-only', action='store_true',
                    help='Write the pair sample CSV and stop (fetch runs on the '
                         'Windows side via scripts/c4_fetch.js — WSL cannot '
                         'resolve maps.vietmap.vn).')
    a = ap.parse_args()

    if a.test:
        t = vietmap_seconds(10.7770, 106.6959, 10.7797, 106.6990)
        print(f'API OK: sample route = {t}s (~400m walk expected ≈ 300-500s)')
        return
    if a.report_only:
        report(a.district, a.pairs)
        return
    sample = build_sample(a.district, a.pairs)
    if a.sample_only:
        os.makedirs(OUT_DIR, exist_ok=True)
        sample.to_csv(os.path.join(OUT_DIR, 'c4_sample.csv'), index=False)
        print(f"wrote {len(sample)} pairs -> outputs/verification/c4_sample.csv\n"
              f"next (Windows): node scripts/c4_fetch.js")
        return
    fetch(sample, a.delay)
    report(a.district, a.pairs)


if __name__ == '__main__':
    main()
