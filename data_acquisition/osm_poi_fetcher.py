"""
Fetch Bình Dương POIs from OpenStreetMap (Overpass) and normalise them into the
project's dfAllPOIs schema/taxonomy (25 poiTypes in 7 poiCats — see myPy/constants.py)
so the existing pipeline (preprocessing → travel times → postprocessing → app) runs
unchanged on the new region.

    (WSL)  python data_acquisition/osm_poi_fetcher.py            # fetch + QA + save
           python data_acquisition/osm_poi_fetcher.py --qa-only  # re-run QA on saved CSV

Output:
    data/dfAllPOIs_BD.csv   (utf-8-sig)  +  data/dfAllPOIs_BD.pkl
    columns: id2, Title, diachi, phuongxa, thanhphoquanhuyen, lat, long,
             poiType, poiCat, osm_id, source
    id2 starts at 100000 so it can never collide with the HCMC set (0–15,380).

Coverage target (proposal C1): ≥ 5,000 POIs. QA report (C2): % valid coords,
% named, % with ward/district, per-type counts, duplicates dropped.

Notes:
- Raw Overpass via requests with mirror fallback (pattern from fetch_water.py);
  overpy/osmnx are NOT installed in this environment.
- bbox 10.75–11.35 N, 106.55–107.0 E (Bình Dương as-was; the 2025 merger folded it
  into HCMC administratively, but the study area is unchanged). The bbox clips a
  sliver of neighbouring districts — acceptable for acquisition; the H3 grid and
  ward boundaries define the analysis area later.
- School levels: OSM rarely tags them. Classified from the name (Tiểu học/THCS/THPT/
  mầm non...); unclassifiable schools default to TRUONG_TH — category-level metrics
  (04_GIAO_DUC) are unaffected by a wrong level.
"""
import argparse
import json
import os
import re
import time
import unicodedata

import pandas as pd
import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
OUT_CSV = os.path.join(DATA_DIR, 'dfAllPOIs_BD.csv')
OUT_PKL = os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl')
BOUNDARY = os.path.join(DATA_DIR, 'BD_boundary.geojson')

# bbox: derived from the former-province polygon when available (the plan's
# original hardcoded bbox cut off western/northern BD and pulled in dense
# northern-HCMC/Biên Hòa instead); hardcoded fallback for a cold start.
BD_POLY = None
if os.path.exists(BOUNDARY):
    from shapely.geometry import shape as _shape
    from shapely.prepared import prep as _prep
    with open(BOUNDARY, encoding='utf-8') as _f:
        _geom = _shape(json.load(_f)['features'][0]['geometry'])
    BD_POLY = _prep(_geom)
    _w, _s, _e, _n = _geom.bounds
    SOUTH, WEST, NORTH, EAST = _s - 0.01, _w - 0.01, _n + 0.01, _e + 0.01
else:
    SOUTH, WEST, NORTH, EAST = 10.75, 106.55, 11.35, 107.0
BBOX = f'({SOUTH:.4f},{WEST:.4f},{NORTH:.4f},{EAST:.4f})'

MIRRORS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]
HEADERS = {'User-Agent': 'UrbanReach-research/1.0 (accessibility study; contact: dangthanhhuy.do@gmail.com)'}

# ---------------------------------------------------------------------------
# OSM selector -> poiType. One entry per Overpass "nwr[...]" selector; POIs are
# post-classified where OSM is coarser than our taxonomy (schools, clinics).
# ---------------------------------------------------------------------------
SELECTORS = [
    # 01_MUA_SAM
    ('"amenity"="marketplace"',            'CHO'),
    ('"shop"="convenience"',               'CUA_HANG_TIEN_LOI'),
    ('"shop"="supermarket"',               'SIEU_THI'),
    ('"shop"="mall"',                      'TRUNG_TAM_THUONG_MAI'),
    ('"shop"="department_store"',          'TRUNG_TAM_THUONG_MAI'),
    # 02_TAI_CHINH
    ('"amenity"="bank"',                   'NGAN_HANG'),
    # 03_Y_TE
    ('"amenity"="hospital"',               'BENH_VIEN'),
    ('"amenity"="clinic"',                 'PHONG_KHAM'),      # -> TRUNG_TAM_Y_TE by name
    ('"amenity"="doctors"',                'PHONG_KHAM'),
    ('"healthcare"="centre"',              'TRUNG_TAM_Y_TE'),
    # 04_GIAO_DUC
    ('"amenity"="kindergarten"',           'TRUONG_MAM_NON'),
    ('"amenity"="school"',                 'TRUONG_TH'),       # level re-classified by name
    ('"amenity"="college"',                'CAO_DANG'),
    ('"amenity"="university"',             'DAI_HOC'),
    # 05_HANH_CHINH
    ('"amenity"="police"',                 'CONG_AN'),
    ('"office"="government"',              'CONG_SO'),
    ('"amenity"="townhall"',               'CONG_SO'),
    # 06_GIAO_THONG
    ('"highway"="bus_stop"',               'TRAM_XE_BUYT'),
    ('"railway"="station"',                'TRAM_METRO'),
    ('"railway"="halt"',                   'TRAM_METRO'),
    ('"amenity"="fuel"',                   'TRAM_XANG'),
    ('"amenity"="bicycle_rental"',         'TRAM_XE_DAP'),
    ('"amenity"="ferry_terminal"',         'TRAM_XE_BUYT_THUY'),
    # 07_GIAI_TRI
    ('"tourism"="museum"',                 'BAO_TANG'),
    ('"leisure"="park"',                   'CONG_VIEN'),
    ('"tourism"="attraction"',             'KHU_DU_LICH'),
    ('"tourism"="theme_park"',             'KHU_DU_LICH'),
    ('"tourism"="zoo"',                    'KHU_DU_LICH'),
]

POI_CATEGORIES = {
    '01_MUA_SAM': ['CHO', 'CUA_HANG_TIEN_LOI', 'SIEU_THI', 'TRUNG_TAM_THUONG_MAI'],
    '02_TAI_CHINH': ['NGAN_HANG'],
    '03_Y_TE': ['BENH_VIEN', 'PHONG_KHAM', 'TRUNG_TAM_Y_TE'],
    '04_GIAO_DUC': ['CAO_DANG', 'DAI_HOC', 'TRUNG_TAM_GDTX', 'TRUONG_MAM_NON',
                    'TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'],
    '05_HANH_CHINH': ['CONG_AN', 'CONG_SO'],
    '06_GIAO_THONG': ['TRAM_METRO', 'TRAM_XANG', 'TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_XE_DAP'],
    '07_GIAI_TRI': ['BAO_TANG', 'CONG_VIEN', 'KHU_DU_LICH'],
}
TYPE_TO_CAT = {t: c for c, ts in POI_CATEGORIES.items() for t in ts}

ID_BASE = 100000  # HCMC ids stop far below this


def _post(query, rounds=4):
    """POST a query, cycling mirrors with backoff (mirrors throttle bursts with 504s)."""
    last = None
    for attempt in range(rounds):
        for url in MIRRORS:
            try:
                r = requests.post(url, data={'data': query}, headers=HEADERS, timeout=180)
                if r.status_code == 200:
                    return r.json()
                last = f'{url} -> HTTP {r.status_code}'
            except Exception as e:  # noqa: BLE001 — try next mirror on any failure
                last = f'{url} -> {e}'
            time.sleep(3)
        wait = 30 * (attempt + 1)
        print(f'    mirrors busy ({last}); retrying in {wait}s...')
        time.sleep(wait)
    raise RuntimeError(f'all Overpass mirrors failed: {last}')


def fetch_selector(selector):
    q = f'[out:json][timeout:180];nwr[{selector}]{BBOX};out center tags;'
    data = _post(q)
    return data.get('elements', [])


def _norm(s):
    s = unicodedata.normalize('NFD', str(s or '').lower())
    s = ''.join(ch for ch in s if unicodedata.category(ch) != 'Mn').replace('đ', 'd')
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9\s]', ' ', s)).strip()


# name-based refinements where OSM tagging is coarser than the taxonomy
RE_MAM_NON = re.compile(r'mam non|mau giao|kindergarten|preschool')
RE_TH = re.compile(r'tieu hoc|primary')
RE_THCS = re.compile(r'thcs|trung hoc co so|middle school|secondary')
RE_THPT = re.compile(r'thpt|trung hoc pho thong|high school')
RE_GDTX = re.compile(r'gdtx|giao duc thuong xuyen|giao duc nghe nghiep')
RE_TYT = re.compile(r'tram y te|trung tam y te')


def classify(poi_type, name_norm):
    if poi_type == 'TRUONG_TH':  # generic amenity=school
        if RE_GDTX.search(name_norm):
            return 'TRUNG_TAM_GDTX'
        if RE_MAM_NON.search(name_norm):
            return 'TRUONG_MAM_NON'
        if RE_THPT.search(name_norm):
            return 'TRUONG_THPT'
        if RE_THCS.search(name_norm):
            return 'TRUONG_THCS'
        return 'TRUONG_TH'
    if poi_type == 'PHONG_KHAM' and RE_TYT.search(name_norm):
        return 'TRUNG_TAM_Y_TE'
    return poi_type


def element_to_row(el, poi_type):
    tags = el.get('tags', {}) or {}
    lat = el.get('lat') or (el.get('center') or {}).get('lat')
    lon = el.get('lon') or (el.get('center') or {}).get('lon')
    name = tags.get('name') or tags.get('name:vi') or tags.get('name:en') or ''
    addr = ' '.join(x for x in [tags.get('addr:housenumber', ''), tags.get('addr:street', '')] if x).strip()
    ward = tags.get('addr:ward') or tags.get('addr:suburb') or tags.get('addr:subdistrict') or ''
    district = tags.get('addr:district') or tags.get('addr:city') or ''
    ptype = classify(poi_type, _norm(name))
    return {
        'Title': name, 'diachi': addr, 'phuongxa': ward, 'thanhphoquanhuyen': district,
        'lat': lat, 'long': lon, 'poiType': ptype, 'poiCat': TYPE_TO_CAT[ptype],
        'osm_id': f"{el.get('type', '?')}/{el.get('id')}", 'source': 'osm',
    }


def dedupe(df):
    """Drop near-duplicates: same poiType + same normalised name within ~40 m
    (nodes and ways for one place are frequently both mapped)."""
    df = df.copy()
    df['_n'] = df['Title'].map(_norm)
    # ~40 m grid buckets; same name+type in same or empty-name exact-cell bucket
    df['_gy'] = (df['lat'] / 0.00036).round().astype(int)
    df['_gx'] = (df['long'] / 0.00036).round().astype(int)
    before = len(df)
    df = df.sort_values('osm_id').drop_duplicates(subset=['poiType', '_n', '_gy', '_gx'], keep='first')
    # unnamed POIs: exact-cell dedupe only (done above via _n='')
    dropped = before - len(df)
    return df.drop(columns=['_n', '_gy', '_gx']), dropped


def qa_report(df, dropped):
    n = len(df)
    ok_coord = df[['lat', 'long']].notna().all(axis=1)
    in_box = ok_coord & df['lat'].between(SOUTH, NORTH) & df['long'].between(WEST, EAST)
    named = df['Title'].astype(str).str.len() > 0
    lines = [
        f'BD POIs total          : {n:,}   (proposal C1 target >= 5,000)',
        f'valid coords in bbox   : {int(in_box.sum()):,} ({100 * in_box.mean():.1f}%)  '
        f'(C2 target: <5% missing/bad)',
        f'named                  : {int(named.sum()):,} ({100 * named.mean():.1f}%)',
        f'with ward (phuongxa)   : {int((df["phuongxa"].astype(str).str.len() > 0).sum()):,}',
        f'with district          : {int((df["thanhphoquanhuyen"].astype(str).str.len() > 0).sum()):,}',
        f'near-duplicates dropped: {dropped:,}',
        '',
        'per poiCat:',
    ]
    for cat, cnt in df['poiCat'].value_counts().sort_index().items():
        lines.append(f'  {cat:<22}{cnt:,}')
    lines.append('')
    lines.append('per poiType:')
    for t, cnt in df['poiType'].value_counts().sort_values(ascending=False).items():
        lines.append(f'  {t:<22}{cnt:,}')
    return '\n'.join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--qa-only', action='store_true', help='QA the already-saved CSV, no fetching.')
    args = ap.parse_args()

    if args.qa_only:
        df = pd.read_csv(OUT_CSV)
        print(qa_report(df, 0))
        return

    rows = []
    for selector, poi_type in SELECTORS:
        els = fetch_selector(selector)
        rows_before = len(rows)
        for el in els:
            r = element_to_row(el, poi_type)
            if r['lat'] is None or r['long'] is None:
                continue
            rows.append(r)
        print(f'  {selector:<38} -> {len(rows) - rows_before:>5} POIs')
        time.sleep(2)  # be polite to the mirrors

    df = pd.DataFrame(rows)
    if BD_POLY is not None:
        from shapely.geometry import Point
        keep = df.apply(lambda r: BD_POLY.contains(Point(r['long'], r['lat'])), axis=1)
        print(f'  clip to former-BD polygon: {int(keep.sum()):,} kept, {int((~keep).sum()):,} outside')
        df = df[keep].reset_index(drop=True)
    df, dropped = dedupe(df)
    df = df.sort_values(['poiCat', 'poiType', 'Title']).reset_index(drop=True)
    df.insert(0, 'id2', df.index + ID_BASE)

    os.makedirs(DATA_DIR, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding='utf-8-sig')
    df.to_pickle(OUT_PKL)
    print(f'\nSaved {len(df):,} POIs -> {OUT_CSV} (+ .pkl)\n')
    print(qa_report(df, dropped))


if __name__ == '__main__':
    main()
