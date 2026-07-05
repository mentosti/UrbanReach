"""
Bình Dương pipeline: reproduce the HCMC pipeline's output contract for the BD
region in one vectorised pass (numpy haversine; the original per-row geodesic
approach would take hours on 22,367 hexes x ~7k POIs).

Travel times use the SAME estimation model as the HCMC dataset (straight-line
x 1.35 urban detour at 5 km/h -> seconds; API verification is a separate task).

    (WSL)  python scripts/run_bd_pipeline.py

Inputs : data/BinhDuong_Hexagon_Centroids.csv, data/dfAllPOIs_BD.pkl,
         data/wardGeoJson_BD/, data/BD_old_districts.geojson
Outputs: outputs/postprocessing/hexagons_BD/dfAvgTimeHex2PoiCatInCols.csv
                                            dfMinTimeHex2PoiCatInCols.csv
                                            dfNum2kmPOIsByCatInCols.csv
                                            dfNum15MinPOIsByCatInCols.csv
         data/dfHexWithPolygon_BD.pkl   (schema identical to dfHexWithPolygon.pkl)
         data/hexagonPOIs2km_BD.pkl
Metric CSV columns (same as HCMC): hexId, TAT_CA, <7 poiCats>, MAM_NON,
TRUONG_HOC, GTCC, wardDistHex. Missing TIME cells are filled with the global
max (original rule: no POI in 2 km -> assume worst); missing COUNTS are 0.
"""
import ast
import json
import os
import pickle

import numpy as np
import pandas as pd
from shapely import wkt
from shapely.geometry import Point, shape
from shapely.prepared import prep

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(SCRIPT_DIR, 'data')
OUT_DIR = os.path.join(SCRIPT_DIR, 'outputs', 'postprocessing', 'hexagons_BD')

WALK_MPS = 5000 / 3600
DETOUR = 1.35
GEOFENCE_M = 2000
FIFTEEN_MIN_S = 900

CATS = ['01_MUA_SAM', '04_GIAO_DUC', '05_HANH_CHINH', '06_GIAO_THONG',
        '02_TAI_CHINH', '03_Y_TE', '07_GIAI_TRI']
SPECIALS = {
    'MAM_NON': ['TRUONG_MAM_NON'],
    'TRUONG_HOC': ['TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'],
    'GTCC': ['TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'],
}


def haversine_m(lat1, lon1, lat2, lon2):
    """lat1/lon1: (n,1); lat2/lon2: (1,m) — vectorised metres."""
    r = 6371000.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = p2 - p1
    dl = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    hx = pd.read_csv(os.path.join(DATA_DIR, 'BinhDuong_Hexagon_Centroids.csv'))
    cc = hx['centroid_coords'].map(ast.literal_eval)
    hx['latitude'] = [c[0] for c in cc]
    hx['longitude'] = [c[1] for c in cc]
    pois = pd.read_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl')).reset_index(drop=True)
    print(f'{len(hx):,} hexes x {len(pois):,} POIs')

    # ---- ward / former-district per hex ----------------------------------
    wards = []
    wdir = os.path.join(DATA_DIR, 'wardGeoJson_BD')
    for fn in sorted(os.listdir(wdir)):
        with open(os.path.join(wdir, fn), encoding='utf-8') as f:
            ft = json.load(f)['features'][0]
        wards.append((ft['properties']['name'], prep(shape(ft['geometry']))))
    with open(os.path.join(DATA_DIR, 'BD_old_districts.geojson'), encoding='utf-8') as f:
        dists = [(ft['properties']['name'], prep(shape(ft['geometry'])))
                 for ft in json.load(f)['features']]
    pts = [Point(lo, la) for la, lo in zip(hx['latitude'], hx['longitude'])]
    hx['ward'] = ''
    hx['district'] = ''
    for name, pg in wards:
        m = [i for i, p in enumerate(pts) if not hx['ward'].iat[i] and pg.contains(p)]
        hx.loc[hx.index[m], 'ward'] = name
    for name, pg in dists:
        m = [i for i, p in enumerate(pts) if not hx['district'].iat[i] and pg.contains(p)]
        hx.loc[hx.index[m], 'district'] = name
    print(f"ward-assigned hexes: {(hx['ward'] != '').mean() * 100:.1f}%")

    # ---- group membership matrix (n_pois x n_groups) ----------------------
    groups = ['TAT_CA'] + CATS + list(SPECIALS)
    onehot = np.zeros((len(pois), len(groups)), dtype=bool)
    onehot[:, 0] = True
    for j, cat in enumerate(CATS, start=1):
        onehot[:, j] = (pois['poiCat'] == cat).values
    for j, (g, types) in enumerate(SPECIALS.items(), start=1 + len(CATS)):
        onehot[:, j] = pois['poiType'].isin(types).values

    plat = pois['lat'].astype(float).values[None, :]
    plon = pois['long'].astype(float).values[None, :]
    poi_ids = pois['id2'].values

    n_hex = len(hx)
    avg_t = np.full((n_hex, len(groups)), np.nan)
    min_t = np.full((n_hex, len(groups)), np.nan)
    n_2km = np.zeros((n_hex, len(groups)), dtype=int)
    n_15m = np.zeros((n_hex, len(groups)), dtype=int)
    pois_2km = [None] * n_hex

    BLOCK = 800
    for s in range(0, n_hex, BLOCK):
        e = min(s + BLOCK, n_hex)
        d = haversine_m(hx['latitude'].values[s:e, None], hx['longitude'].values[s:e, None],
                        plat, plon)
        tt = np.round(d * DETOUR / WALK_MPS)
        in2 = d <= GEOFENCE_M
        in15 = in2 & (tt <= FIFTEEN_MIN_S)
        for j in range(len(groups)):
            m2 = in2 & onehot[:, j][None, :]
            n_2km[s:e, j] = m2.sum(axis=1)
            n_15m[s:e, j] = (in15 & onehot[:, j][None, :]).sum(axis=1)
            t = np.where(m2, tt, np.nan)
            with np.errstate(all='ignore'):
                avg_t[s:e, j] = np.nanmean(t, axis=1)
                min_t[s:e, j] = np.nanmin(t, axis=1)
        for k in range(s, e):
            pois_2km[k] = poi_ids[in2[k - s]].tolist()
        if (s // BLOCK) % 5 == 0:
            print(f'  {e:,}/{n_hex:,}')

    ward_dist = (hx['ward'] + ' - ' + hx['district']).where(
        (hx['ward'] != '') & (hx['district'] != ''), hx['ward'] + hx['district'])

    def to_csv(mat, name, fill_max):
        df = pd.DataFrame(mat, columns=groups)
        df.insert(0, 'hexId', hx['hexagon_id'].values)
        if fill_max:
            df[groups] = df[groups].fillna(np.nanmax(mat))
        df['wardDistHex'] = ward_dist.values
        df.to_csv(os.path.join(OUT_DIR, name), index=False, encoding='utf-8-sig')
        print(f'  wrote {name}')

    to_csv(avg_t, 'dfAvgTimeHex2PoiCatInCols.csv', True)
    to_csv(min_t, 'dfMinTimeHex2PoiCatInCols.csv', True)
    to_csv(n_2km.astype(float), 'dfNum2kmPOIsByCatInCols.csv', False)
    to_csv(n_15m.astype(float), 'dfNum15MinPOIsByCatInCols.csv', False)

    # ---- app-facing pickles (schema identical to the HCMC files) ----------
    hx['poisWithin2km'] = pois_2km
    hx['geometry'] = hx['geometry'].map(wkt.loads)
    cols = ['centroid_coords', 'ward', 'district', 'hexagon_id', 'longitude', 'latitude',
            'poisWithin2km', 'geometry']
    with open(os.path.join(DATA_DIR, 'dfHexWithPolygon_BD.pkl'), 'wb') as f:
        pickle.dump(hx[cols], f)
    with open(os.path.join(DATA_DIR, 'hexagonPOIs2km_BD.pkl'), 'wb') as f:
        pickle.dump(hx[cols[:-1]], f)
    cov = (n_2km[:, 0] > 0).mean() * 100
    print(f'\nmetrics coverage: {cov:.1f}% of hexes have >=1 POI in 2 km '
          f'(C3 counts metric rows: 100% written)')


if __name__ == '__main__':
    main()
