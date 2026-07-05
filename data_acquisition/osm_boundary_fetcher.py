"""
Boundaries for the Bình Dương study area — handles the 2025 admin merger.

Vietnam's 2025-07-01 reform dissolved districts and merged wards; former Bình Dương
province is now part of "Thành phố Hồ Chí Minh" (admin_level=4) and the only
sub-level is the NEW merged ward (admin_level=6). The old units still matter:
the study area is *former Bình Dương*, and the census is keyed by *old* wards.
OSM "attic" queries ([date:...]) return the database as it was BEFORE the merger,
which gives us all the historical geometry we need.

    (WSL)  python data_acquisition/osm_boundary_fetcher.py

Produces:
    data/BD_boundary.geojson          former Bình Dương province polygon (attic)
    data/BD_old_districts.geojson     9 former districts (attic, admin_level=6)
    data/BD_old_wards.geojson         former wards (attic, admin_level=8) — for census mapping
    data/wardGeoJson_BD/<ward>.geojson   NEW (post-merger) wards inside former BD
    data/BD_wards_summary.csv         new wards w/ former-district cross-reference
    data/dfAllPOIs_BD.csv/.pkl        POIs re-written: phuongxa = new ward,
                                      thanhphoquanhuyen = former district,
                                      POIs outside former BD dropped (bbox slivers)
"""
import json
import os
import time

import pandas as pd
import requests
from shapely.geometry import LineString, Point, mapping, shape
from shapely.ops import polygonize, unary_union
from shapely.prepared import prep

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
WARD_DIR = os.path.join(DATA_DIR, 'wardGeoJson_BD')

SOUTH, WEST, NORTH, EAST = 10.75, 106.55, 11.35, 107.0
BBOX = f'({SOUTH},{WEST},{NORTH},{EAST})'
ATTIC = '[date:"2025-06-01T00:00:00Z"]'   # safely before the 2025-07-01 merger

MIRRORS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]
HEADERS = {'User-Agent': 'UrbanReach-research/1.0 (accessibility study; contact: dangthanhhuy.do@gmail.com)'}


def _post(query, tries_per_mirror=2):
    last = None
    for _ in range(tries_per_mirror):
        for url in MIRRORS:
            try:
                r = requests.post(url, data={'data': query}, headers=HEADERS, timeout=300)
                if r.status_code == 200:
                    return r.json()
                last = f'{url} -> HTTP {r.status_code}'
            except Exception as e:  # noqa: BLE001
                last = f'{url} -> {e}'
            time.sleep(5)
    raise RuntimeError(f'all Overpass mirrors failed: {last}')


def relation_polygon(el):
    """Assemble one boundary relation ('out geom') into a shapely (Multi)Polygon."""
    lines = []
    for m in el.get('members', []):
        mg = m.get('geometry')
        if mg and len(mg) >= 2:
            lines.append(LineString([(p['lon'], p['lat']) for p in mg]))
    polys = list(polygonize(lines))
    if not polys:
        return None
    geom = unary_union(polys)
    return geom.buffer(0) if not geom.is_valid else geom


def fetch_relations(selector, attic=False, geom=True):
    settings = f'[out:json][timeout:300]{ATTIC if attic else ""};'
    q = f'{settings}relation[{selector}]{BBOX};out {"geom" if geom else "tags"};'
    return _post(q).get('elements', [])


def save_geojson(path, features):
    fc = {'type': 'FeatureCollection', 'features': features}
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(fc, f, ensure_ascii=False)


def feature(geomobj, props):
    return {'type': 'Feature', 'geometry': mapping(geomobj), 'properties': props}


def load_saved():
    """Reload boundaries saved by a previous full run (for --tag-only)."""
    with open(os.path.join(DATA_DIR, 'BD_boundary.geojson'), encoding='utf-8') as f:
        bd = shape(json.load(f)['features'][0]['geometry'])
    with open(os.path.join(DATA_DIR, 'BD_old_districts.geojson'), encoding='utf-8') as f:
        districts = [(ft['properties']['name'], shape(ft['geometry']))
                     for ft in json.load(f)['features']]
    wards = []
    for fn in sorted(os.listdir(WARD_DIR)):
        with open(os.path.join(WARD_DIR, fn), encoding='utf-8') as f:
            ft = json.load(f)['features'][0]
        wards.append({'name': ft['properties']['name'], 'geom': shape(ft['geometry']),
                      'former_districts': ft['properties'].get('former_districts', '')})
    return bd, districts, wards


def tag_pois(bd, districts, wards):
    print('tagging POIs (ward + former district), dropping outside-BD slivers...')
    bd_prep = prep(bd)
    df = pd.read_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl'))
    pts = [Point(xy) for xy in zip(df['long'], df['lat'])]
    inside = pd.Series([bd_prep.contains(p) for p in pts], index=df.index)
    ward_names = pd.Series('', index=df.index, dtype=object)
    for w in wards:
        wp = prep(w['geom'])
        hit = [i for i, p in zip(df.index, pts) if not ward_names[i] and wp.contains(p)]
        ward_names[hit] = w['name']
    dist_names = pd.Series('', index=df.index, dtype=object)
    for dn, dg in districts:
        dp = prep(dg)
        hit = [i for i, p in zip(df.index, pts) if not dist_names[i] and dp.contains(p)]
        dist_names[hit] = dn
    df['phuongxa'] = ward_names
    df['thanhphoquanhuyen'] = dist_names
    dropped = int((~inside).sum())
    df = df[inside].reset_index(drop=True)
    df['id2'] = df.index + 100000
    df.to_csv(os.path.join(DATA_DIR, 'dfAllPOIs_BD.csv'), index=False, encoding='utf-8-sig')
    df.to_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl'))
    print(f'   {len(df):,} POIs inside former BD ({dropped:,} outside dropped)')
    print(f'   with ward: {(df["phuongxa"] != "").mean() * 100:.1f}% | '
          f'with former district: {(df["thanhphoquanhuyen"] != "").mean() * 100:.1f}%')


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--tag-only', action='store_true',
                    help='Reuse saved boundary geojsons; only re-tag dfAllPOIs_BD.')
    args = ap.parse_args()
    os.makedirs(WARD_DIR, exist_ok=True)

    if args.tag_only:
        bd, districts, wards = load_saved()
        tag_pois(bd, districts, wards)
        return

    # ---- 1. former Bình Dương province polygon (attic) -------------------
    # NOTE: the pre-merger relation is named "Tỉnh Bình Dương" (id 1906037);
    # indexed equality query, no bbox needed.
    print('1) former Binh Duong province (attic, admin_level=4)...')
    els = _post(f'[out:json][timeout:300]{ATTIC};relation["name"="Tỉnh Bình Dương"]'
                '["boundary"="administrative"];out geom;').get('elements', [])
    if not els:
        raise RuntimeError('former Binh Duong relation not found in attic query')
    bd = max((relation_polygon(el) for el in els), key=lambda g: g.area if g else 0)
    save_geojson(os.path.join(DATA_DIR, 'BD_boundary.geojson'),
                 [feature(bd, {'name': 'Bình Dương (pre-2025 province)'})])
    bd_prep = prep(bd)
    print(f'   area ~{bd.area * 111 * 111:.0f} km2 (rough)')

    # ---- 2. former districts (attic, level 6) ----------------------------
    print('2) former districts (attic, admin_level=6)...')
    feats, districts = [], []
    for el in fetch_relations('"boundary"="administrative"]["admin_level"="6"', attic=True):
        g = relation_polygon(el)
        name = (el.get('tags') or {}).get('name', '?')
        if g is not None and bd_prep.contains(g.representative_point()):
            feats.append(feature(g, {'name': name}))
            districts.append((name, g))
    save_geojson(os.path.join(DATA_DIR, 'BD_old_districts.geojson'), feats)
    print(f'   kept {len(districts)}: {", ".join(sorted(n for n, _ in districts))}')
    time.sleep(5)

    # ---- 3. former wards (attic, level 8) — census mapping later ---------
    print('3) former wards (attic, admin_level=8)...')
    feats = []
    for el in fetch_relations('"boundary"="administrative"]["admin_level"="8"', attic=True):
        g = relation_polygon(el)
        if g is not None and bd_prep.contains(g.representative_point()):
            feats.append(feature(g, {'name': (el.get('tags') or {}).get('name', '?')}))
    save_geojson(os.path.join(DATA_DIR, 'BD_old_wards.geojson'), feats)
    print(f'   kept {len(feats)} former wards')
    time.sleep(5)

    # ---- 4. NEW wards (current, level 6) inside former BD ----------------
    print('4) new merged wards (current, admin_level=6)...')
    wards = []
    for el in fetch_relations('"boundary"="administrative"]["admin_level"="6"'):
        g = relation_polygon(el)
        name = (el.get('tags') or {}).get('name', '?')
        if g is None or not bd_prep.contains(g.representative_point()):
            continue
        former = [dn for dn, dg in districts if dg.intersects(g)]
        wards.append({'name': name, 'geom': g, 'former_districts': ';'.join(sorted(former))})
        safe = name.replace('/', '-')
        save_geojson(os.path.join(WARD_DIR, f'{safe}.geojson'),
                     [feature(g, {'name': name, 'former_districts': ';'.join(sorted(former))})])
    pd.DataFrame([{'ward': w['name'], 'former_districts': w['former_districts']} for w in wards]) \
        .sort_values('ward').to_csv(os.path.join(DATA_DIR, 'BD_wards_summary.csv'),
                                    index=False, encoding='utf-8-sig')
    print(f'   kept {len(wards)} new wards inside former BD -> wardGeoJson_BD/')

    # ---- 5. spatially tag POIs with new ward + former district -----------
    tag_pois(bd, districts, wards)


if __name__ == '__main__':
    main()
