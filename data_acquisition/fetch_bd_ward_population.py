"""
Population for the Bình Dương wards.

Primary path (matches the HCMC census vintage): fetch 2019-ish population per
OLD ward from Vietnamese Wikipedia infoboxes, then aggregate old->new through
the geometric mapping (data/BD_ward_mapping_old2new.csv), splitting the 11
split wards by area fraction.

Cross-check path: the 33 NEW-ward Wikipedia pages carry the official 2025
merger-resolution population figures; fetched into a separate column.

    (WSL)  python data_acquisition/fetch_bd_ward_population.py

Outputs:
    data/BD_old_ward_population.csv   old_ward, old_district, population, src
    data/BD_new_ward_population.csv   new_ward, pop_2019_mapped, pop_resolution, n_src_wards
"""
import os
import re
import time
import unicodedata

import pandas as pd
import requests

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
API = 'https://vi.wikipedia.org/w/api.php'
HEADERS = {'User-Agent': 'UrbanReach-research/1.0 (accessibility study; dangthanhhuy.do@gmail.com)'}


def get_wikitext(title):
    r = requests.get(API, params={
        'action': 'query', 'prop': 'revisions', 'rvprop': 'content', 'rvslots': 'main',
        'format': 'json', 'formatversion': 2, 'redirects': 1, 'titles': title,
    }, headers=HEADERS, timeout=30)
    pages = r.json().get('query', {}).get('pages', [])
    if not pages or 'missing' in pages[0]:
        return None, None
    return pages[0]['title'], pages[0]['revisions'][0]['slots']['main']['content']


def search_title(q):
    r = requests.get(API, params={
        'action': 'opensearch', 'search': q, 'limit': 1, 'format': 'json',
    }, headers=HEADERS, timeout=30)
    hits = r.json()[1]
    return hits[0] if hits else None


NUM_RE = r'([\d][\d.,\s]{2,15}[\d])'
POP_PATTERNS = [
    re.compile(r'dân số[^\d{}]{0,80}?' + NUM_RE + r'\s*(?:người|ngươi)?', re.I | re.S),
    re.compile(r'population[^\d{}]{0,60}?' + NUM_RE, re.I | re.S),
]


def parse_population(wikitext):
    """Best population figure from an infobox/lead: prefer 'dân số' matches."""
    if not wikitext:
        return None
    head = wikitext[:6000]
    for pat in POP_PATTERNS:
        for m in pat.finditer(head):
            raw = re.sub(r'[.,\s]', '', m.group(1))
            if raw.isdigit():
                v = int(raw)
                if 500 <= v <= 1200000:      # sanity range for a ward/commune
                    return v
    return None


def bare(name):
    return re.sub(r'^(Phường|Xã|Thị trấn|Thành phố|Huyện)\s+', '', name).strip()


def fetch_old_ward(name, district):
    candidates = [f'{bare(name)}, {bare(district)}', f'{name}, {bare(district)}']
    for t in candidates:
        title, txt = get_wikitext(t)
        pop = parse_population(txt)
        if pop:
            return pop, title
    hit = search_title(f'{bare(name)} {bare(district)} Bình Dương')
    if hit:
        title, txt = get_wikitext(hit)
        pop = parse_population(txt)
        if pop:
            return pop, title
    return None, None


def main():
    mapping = pd.read_csv(os.path.join(DATA_DIR, 'BD_ward_mapping_old2new.csv'))
    old_units = mapping[['old_ward', 'old_district']].drop_duplicates().reset_index(drop=True)

    rows = []
    for i, r in old_units.iterrows():
        pop, src = fetch_old_ward(r['old_ward'], r['old_district'])
        rows.append({'old_ward': r['old_ward'], 'old_district': r['old_district'],
                     'population': pop, 'src': src or ''})
        print(f'  {i + 1}/{len(old_units)} {r["old_ward"]} ({r["old_district"]}): '
              f'{pop if pop else "MISS"}')
        time.sleep(0.4)
    dfo = pd.DataFrame(rows)
    dfo.to_csv(os.path.join(DATA_DIR, 'BD_old_ward_population.csv'),
               index=False, encoding='utf-8-sig')
    hit = dfo['population'].notna()
    print(f'\nold wards with population: {int(hit.sum())}/{len(dfo)} '
          f'| sum: {dfo["population"].sum():,.0f} (BD 2019 census total ~2,456,000)')

    # aggregate old->new via area fractions
    agg = mapping.merge(dfo, on=['old_ward', 'old_district'], how='left')
    agg['w_pop'] = agg['population'] * agg['frac_of_old_area']
    dfn = (agg.groupby('new_ward')
              .agg(pop_2019_mapped=('w_pop', 'sum'),
                   n_src_wards=('population', lambda s: int(s.notna().sum())),
                   n_missing_src=('population', lambda s: int(s.isna().sum())))
              .reset_index())
    dfn['pop_2019_mapped'] = dfn['pop_2019_mapped'].round(0)

    # cross-check: new-ward pages (official 2025 resolution figures)
    res = []
    for i, nw in enumerate(dfn['new_ward']):
        for t in [f'{nw}, Thành phố Hồ Chí Minh', f'{bare(nw)} (phường)', nw,
                  f'{bare(nw)}, Thành phố Hồ Chí Minh']:
            title, txt = get_wikitext(t)
            pop = parse_population(txt)
            if pop and pop > 5000:
                res.append(pop)
                break
        else:
            res.append(None)
        print(f'  new {i + 1}/{len(dfn)} {nw}: {res[-1] if res[-1] else "MISS"}')
        time.sleep(0.4)
    dfn['pop_resolution'] = res
    dfn.to_csv(os.path.join(DATA_DIR, 'BD_new_ward_population.csv'),
               index=False, encoding='utf-8-sig')
    ok = dfn['pop_resolution'].notna()
    both = dfn[ok & dfn['pop_2019_mapped'].gt(0)]
    if len(both):
        ratio = (both['pop_resolution'] / both['pop_2019_mapped']).median()
        print(f'\nnew wards w/ resolution pop: {int(ok.sum())}/{len(dfn)} '
              f'| median resolution/2019 ratio: {ratio:.2f} (growth since 2019 expected)')
    print(f'mapped 2019 total: {dfn["pop_2019_mapped"].sum():,.0f} | '
          f'resolution total: {dfn["pop_resolution"].sum():,.0f}')


if __name__ == '__main__':
    main()
