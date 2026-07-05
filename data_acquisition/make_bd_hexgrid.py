"""
Generate the Bình Dương H3 hexagon grid at the SAME resolution as the HCMC grid,
covering the former-province polygon from osm_boundary_fetcher.py.

    (WSL)  python data_acquisition/make_bd_hexgrid.py

Output: data/BinhDuong_Hexagon_Centroids.csv — identical format to
HCMC_Hexagon_Centroids.csv (hexagon_id, geometry WKT, centroid_coords "(lat, lon)")
plus an extra h3_index column for global uniqueness/debugging.

The resolution is INFERRED from the HCMC file (docs said res 8; the data is what
counts): the stored centroid equals the H3 cell centre only at the true resolution.
"""
import ast
import json
import os

import h3
import pandas as pd
from shapely.geometry import Polygon, shape

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
OUT_CSV = os.path.join(DATA_DIR, 'BinhDuong_Hexagon_Centroids.csv')


def infer_resolution():
    df = pd.read_csv(os.path.join(DATA_DIR, 'HCMC_Hexagon_Centroids.csv'), nrows=5)
    best, best_err = None, 1e9
    for res in range(6, 12):
        err = 0.0
        for c in df['centroid_coords']:
            lat, lng = ast.literal_eval(c)
            clat, clng = h3.cell_to_latlng(h3.latlng_to_cell(lat, lng, res))
            err += abs(clat - lat) + abs(clng - lng)
        if err < best_err:
            best, best_err = res, err
    print(f'  HCMC grid resolution inferred: H3 res {best} (residual {best_err:.2e})')
    return best


def poly_to_cells(geom, res):
    try:
        return set(h3.geo_to_cells(geom, res))          # h3 >= 4.1: __geo_interface__
    except Exception:
        cells = set()
        polys = geom.geoms if geom.geom_type == 'MultiPolygon' else [geom]
        for p in polys:
            outer = [(lat, lng) for lng, lat in p.exterior.coords]
            holes = [[(lat, lng) for lng, lat in r.coords] for r in p.interiors]
            cells |= set(h3.polygon_to_cells(h3.LatLngPoly(outer, *holes), res))
        return cells


def main():
    with open(os.path.join(DATA_DIR, 'BD_boundary.geojson'), encoding='utf-8') as f:
        bd = shape(json.load(f)['features'][0]['geometry'])

    res = infer_resolution()
    cells = sorted(poly_to_cells(bd, res))
    print(f'  {len(cells):,} hexagons cover former Binh Duong at res {res}')

    rows = []
    for i, cell in enumerate(cells, start=1):
        boundary = h3.cell_to_boundary(cell)            # ((lat, lng), ...)
        poly = Polygon([(lng, lat) for lat, lng in boundary])
        lat, lng = h3.cell_to_latlng(cell)
        rows.append({'hexagon_id': i, 'geometry': poly.wkt,
                     'centroid_coords': str((lat, lng)), 'h3_index': cell})
    pd.DataFrame(rows).to_csv(OUT_CSV, index=False, encoding='utf-8-sig')
    print(f'  wrote {OUT_CSV}')


if __name__ == '__main__':
    main()
