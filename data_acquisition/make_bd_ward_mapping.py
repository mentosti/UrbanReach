"""
Old->new ward mapping for former Bình Dương (2025 merger), computed geometrically
from the saved boundary polygons:

  - data/BD_old_wards.geojson        79 pre-merger wards  (OSM attic)
  - data/wardGeoJson_BD/*.geojson    33 post-merger wards (current OSM)

For each OLD ward we compute the fraction of its area falling inside each NEW
ward. Most old wards fall ~entirely inside one new ward (whole-unit merges);
fractions let population be split proportionally in the rare split cases.

    (WSL)  python data_acquisition/make_bd_ward_mapping.py
    ->     data/BD_ward_mapping_old2new.csv
           (old_ward, old_district, new_ward, frac_of_old_area)
"""
import json
import os

import pandas as pd
from shapely.geometry import shape
from shapely.prepared import prep

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
WARD_DIR = os.path.join(DATA_DIR, 'wardGeoJson_BD')


def load_new_wards():
    out = []
    for fn in sorted(os.listdir(WARD_DIR)):
        with open(os.path.join(WARD_DIR, fn), encoding='utf-8') as f:
            ft = json.load(f)['features'][0]
        out.append((ft['properties']['name'], shape(ft['geometry'])))
    return out


def main():
    with open(os.path.join(DATA_DIR, 'BD_old_wards.geojson'), encoding='utf-8') as f:
        old = [(ft['properties']['name'], shape(ft['geometry']).buffer(0))
               for ft in json.load(f)['features']]
    with open(os.path.join(DATA_DIR, 'BD_old_districts.geojson'), encoding='utf-8') as f:
        dists = [(ft['properties']['name'], prep(shape(ft['geometry'])))
                 for ft in json.load(f)['features']]
    new = [(n, g.buffer(0)) for n, g in load_new_wards()]

    rows = []
    for oname, og in old:
        odist = next((dn for dn, dp in dists if dp.contains(og.representative_point())), '')
        total = og.area
        fracs = []
        for nname, ng in new:
            inter = og.intersection(ng).area
            if inter / total > 0.02:            # ignore sliver noise
                fracs.append((nname, inter / total))
        fracs.sort(key=lambda x: -x[1])
        covered = sum(f for _, f in fracs)
        for nname, f in fracs:
            rows.append({'old_ward': oname, 'old_district': odist,
                         'new_ward': nname, 'frac_of_old_area': round(f, 4)})
        if not fracs or covered < 0.85:
            print(f'  ⚠ {oname} ({odist}): only {covered * 100:.0f}% covered by new wards')

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(DATA_DIR, 'BD_ward_mapping_old2new.csv'),
              index=False, encoding='utf-8-sig')
    n_split = df.groupby('old_ward').size().gt(1).sum()
    print(f'{df["old_ward"].nunique()} old wards -> {df["new_ward"].nunique()} new wards '
          f'({n_split} old wards split across multiple new wards)')
    print('per new ward, # composing old wards:')
    comp = df.groupby('new_ward')['old_ward'].nunique().sort_values(ascending=False)
    print(comp.to_string())


if __name__ == '__main__':
    main()
