"""
Bring HCMC ward populations to 2025 (same vintage as the BD region).

The 2025 merger-resolution figures are official but keyed by NEW merged wards
(totals only, no age structure). The app's HCMC region uses the OLD wards, so:

  1. former-HCMC polygon (OSM attic, pre-merger "Thành phố Hồ Chí Minh")
  2. current NEW wards (admin_level=6) inside it, ~100+
  3. official 2025 population per new ward (Wikipedia infobox, resolution figures)
  4. new->old mapping from the existing data/wardGeoJson/ polygons
  5. disaggregate each new ward's 2025 total onto its component old wards
     PROPORTIONALLY TO THEIR 2019 CENSUS POPULATIONS (preserves internal
     distribution; sums to the official 2025 totals). Age percentages stay 2019.

    (WSL)  python data_acquisition/update_hcmc_census_2025.py
    ->     data/HCMC_ward_population_2025.csv
           (ward, district, wardDistCensus, pop_2019, pop_2025_est, new_ward_src)
"""
import json
import os
import re
import time
import unicodedata

import pandas as pd
import requests
from shapely.geometry import LineString, shape
from shapely.ops import polygonize, unary_union
from shapely.prepared import prep

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
OLD_WARD_DIR = os.path.join(DATA_DIR, 'wardGeoJson')
ATTIC = '[date:"2025-06-01T00:00:00Z"]'
MIRRORS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]
HEADERS = {'User-Agent': 'UrbanReach-research/1.0 (accessibility study; dangthanhhuy.do@gmail.com)'}
WIKI_API = 'https://vi.wikipedia.org/w/api.php'


def _post(query, rounds=4):
    last = None
    for attempt in range(rounds):
        for url in MIRRORS:
            try:
                r = requests.post(url, data={'data': query}, headers=HEADERS, timeout=300)
                if r.status_code == 200:
                    return r.json()
                last = f'{url} -> HTTP {r.status_code}'
            except Exception as e:  # noqa: BLE001
                last = f'{url} -> {e}'
            time.sleep(4)
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f'Overpass failed: {last}')


def relation_polygon(el):
    lines = []
    for m in el.get('members', []):
        mg = m.get('geometry')
        if mg and len(mg) >= 2:
            lines.append(LineString([(p['lon'], p['lat']) for p in mg]))
    polys = list(polygonize(lines))
    if not polys:
        return None
    g = unary_union(polys)
    return g.buffer(0) if not g.is_valid else g


# --- wiki population parsing (same approach that went 33/33 for BD) ----------
NUM_RE = r'([\d][\d.,\s]{2,15}[\d])'
POP_PATTERNS = [
    re.compile(r'dân số[^\d{}]{0,80}?' + NUM_RE + r'\s*(?:người)?', re.I | re.S),
    re.compile(r'population[^\d{}]{0,60}?' + NUM_RE, re.I | re.S),
]


def get_wikitext(title):
    r = requests.get(WIKI_API, params={
        'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
        'format': 'json', 'formatversion': 2, 'redirects': 1, 'titles': title,
    }, headers=HEADERS, timeout=30)
    pages = r.json().get('query', {}).get('pages', [])
    if not pages or 'missing' in pages[0]:
        return None
    return pages[0]['revisions'][0]['slots']['main']['content']


def search_title(q):
    r = requests.get(WIKI_API, params={'action': 'opensearch', 'search': q,
                                       'limit': 1, 'format': 'json'},
                     headers=HEADERS, timeout=30)
    hits = r.json()[1]
    return hits[0] if hits else None


def parse_population(txt):
    if not txt:
        return None
    for pat in POP_PATTERNS:
        for m in pat.finditer(txt[:6000]):
            raw = re.sub(r'[.,\s]', '', m.group(1))
            if raw.isdigit() and 3000 <= int(raw) <= 1500000:
                return int(raw)
    return None


def bare(name):
    return re.sub(r'^(Phường|Xã|Thị trấn|Đặc khu)\s+', '', name).strip()


def padw(name):
    """Canonical numbered-ward form: census writes 'Phường 01', polygons 'Phường 1'."""
    m = re.match(r'^(Phường )(\d{1,2})$', str(name).strip())
    return f'{m.group(1)}{int(m.group(2)):02d}' if m else str(name).strip()


def new_ward_population(name):
    for t in [f'{name}, Thành phố Hồ Chí Minh', f'{bare(name)} (phường)',
              f'{bare(name)}, Thành phố Hồ Chí Minh', name]:
        pop = parse_population(get_wikitext(t))
        if pop:
            return pop
    hit = search_title(f'{name} Thành phố Hồ Chí Minh')
    return parse_population(get_wikitext(hit)) if hit else None


def main():
    # 1. former HCMC polygon (attic)
    print('1) former HCMC province polygon (attic)...')
    els = _post(f'[out:json][timeout:300]{ATTIC};relation["name"="Thành phố Hồ Chí Minh"]'
                '["boundary"="administrative"]["admin_level"="4"];out geom;').get('elements', [])
    hcmc = max((relation_polygon(el) for el in els), key=lambda g: g.area if g else 0)
    hcmc_prep = prep(hcmc)
    print(f'   area ~{hcmc.area * 111 * 111:.0f} km2')

    # 2. current new wards inside former HCMC
    print('2) current new wards (admin_level=6) inside former HCMC...')
    w, s, e, n = hcmc.bounds
    els = _post(f'[out:json][timeout:300];relation["boundary"="administrative"]'
                f'["admin_level"="6"]({s},{w},{n},{e});out geom;').get('elements', [])
    new_wards = []
    for el in els:
        g = relation_polygon(el)
        if g is not None and hcmc_prep.contains(g.representative_point()):
            new_wards.append(((el.get('tags') or {}).get('name', '?'), g))
    print(f'   {len(new_wards)} new wards')

    # 3. official 2025 population per new ward (cached — the wiki pass is slow)
    print('3) 2025 populations from wiki (resolution figures)...')
    cache_path = os.path.join(DATA_DIR, 'HCMC_new_ward_population_2025.csv')
    if os.path.exists(cache_path):
        cached = pd.read_csv(cache_path)
        pops = dict(zip(cached['new_ward'], cached['pop_2025']))
        print(f'   loaded {len(pops)} from cache')
    else:
        pops = {}
        for i, (name, _) in enumerate(new_wards):
            pops[name] = new_ward_population(name)
            print(f'   {i + 1}/{len(new_wards)} {name}: {pops[name] or "MISS"}')
            time.sleep(0.3)
        pd.DataFrame([{'new_ward': k, 'pop_2025': v} for k, v in pops.items()]) \
            .to_csv(cache_path, index=False, encoding='utf-8-sig')
    ok = sum(1 for v in pops.values() if v and v == v)
    print(f'   have {ok}/{len(new_wards)}; sum={sum(v for v in pops.values() if v and v == v):,.0f}')

    # 4. old wards (the app units) + their 2019 populations
    print('4) old wards + 2019 census...')
    census = pd.read_csv(os.path.join(DATA_DIR, 'populationAge_v1.csv'))
    pop2019 = (census.groupby(['district', 'ward'])['total'].sum()
               .rename('pop_2019').reset_index())
    old = []
    for dist in sorted(os.listdir(OLD_WARD_DIR)):
        ddir = os.path.join(OLD_WARD_DIR, dist)
        if not os.path.isdir(ddir):
            continue
        for fn in sorted(os.listdir(ddir)):
            with open(os.path.join(ddir, fn), encoding='utf-8') as f:
                gj = json.load(f)
            feats = gj['features'] if gj.get('type') == 'FeatureCollection' else [gj]
            geoms = [shape(ft['geometry']).buffer(0) for ft in feats]
            old.append({'district': dist, 'ward': os.path.splitext(fn)[0],
                        'geom': unary_union(geoms)})
    print(f'   {len(old)} old ward polygons')

    # 5. map new->old, disaggregate 2025 totals by 2019 weights
    print('5) disaggregating 2025 totals onto old wards...')
    p19 = {(r['district'], padw(r['ward'])): r['pop_2019'] for _, r in pop2019.iterrows()}
    rows = []
    for nname, ng in new_wards:
        ng_prep = prep(ng)
        comp = [o for o in old if ng_prep.intersects(o['geom'])
                and o['geom'].intersection(ng).area / max(o['geom'].area, 1e-12) > 0.3]
        total25 = pops.get(nname)
        w19 = [p19.get((o['district'], padw(o['ward'])), 0) or 0 for o in comp]
        s19 = sum(w19)
        for o, w in zip(comp, w19):
            est = (total25 * w / s19) if (total25 and s19 > 0) else None
            rows.append({'ward': padw(o['ward']), 'district': o['district'],
                         'pop_2019': w or None,
                         'pop_2025_est': round(est) if est else None,
                         'new_ward_src': nname})
    df = pd.DataFrame(rows)
    # an old ward can appear under 2+ new wards if it was split: sum the parts
    df = (df.groupby(['ward', 'district'], as_index=False)
            .agg(pop_2019=('pop_2019', 'max'), pop_2025_est=('pop_2025_est', 'sum'),
                 new_ward_src=('new_ward_src', lambda s: ';'.join(sorted(set(s))))))
    df['pop_2025_est'] = df['pop_2025_est'].replace(0, pd.NA)
    df['wardDistCensus'] = df['ward'] + ' - ' + df['district']
    df.to_csv(os.path.join(DATA_DIR, 'HCMC_ward_population_2025.csv'),
              index=False, encoding='utf-8-sig')
    got = df['pop_2025_est'].notna().sum()
    print(f'   {got}/{len(df)} old wards got a 2025 estimate | '
          f'2019 sum {df["pop_2019"].sum():,.0f} -> 2025 sum {df["pop_2025_est"].sum():,.0f}')


if __name__ == '__main__':
    main()
