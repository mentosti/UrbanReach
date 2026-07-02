"""
Fetch OSM water bodies (rivers, canals, lakes) for the study region and save a
single unified water geometry to data/water_bodies.geojson.

Used to exclude hexagons that sit on water from accessibility analysis — a hexagon
over the Saigon River has no POIs and would otherwise be flagged "underserved",
which is a false positive (nobody lives on the river).

Run once (network required):
    python data_acquisition/fetch_water.py
"""
import json
import os
import sys
import time

import requests
from shapely.geometry import LineString, Polygon, mapping
from shapely.ops import polygonize, unary_union

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR   = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')

# Study-region bounding box (lat/lon), padded slightly beyond the hexagon extent.
SOUTH, WEST, NORTH, EAST = 10.35, 106.34, 11.18, 107.05

# Public Overpass mirrors, tried in order on failure.
OVERPASS_URLS = [
    'https://overpass-api.de/api/interpreter',
    'https://overpass.kumi.systems/api/interpreter',
    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
]
HEADERS = {'User-Agent': 'UrbanReach/1.0'}

# Buffer applied to river/canal centre-lines (degrees ≈ 0.0006° ≈ 65 m) so that
# rivers mapped only as a line — not a riverbank polygon — still mask their hexagons.
RIVER_LINE_BUFFER_DEG = 0.0006


def _post(query):
    """POST a query, trying each mirror until one succeeds."""
    last_exc = None
    for url in OVERPASS_URLS:
        try:
            r = requests.post(url, data={'data': query}, headers=HEADERS, timeout=120)
            r.raise_for_status()
            return r.json().get('elements', [])
        except Exception as exc:
            last_exc = exc
            time.sleep(3)
    raise last_exc


def _query(s, w, n, e):
    return f"""
[out:json][timeout:90];
(
  way["natural"="water"]({s},{w},{n},{e});
  relation["natural"="water"]({s},{w},{n},{e});
  way["water"]({s},{w},{n},{e});
  way["waterway"="riverbank"]({s},{w},{n},{e});
  way["waterway"~"^(river|canal)$"]({s},{w},{n},{e});
);
out geom;
"""


def _coords(geom):
    """OSM 'out geom' gives [{'lat':..,'lon':..}, ...]; return [(lon,lat), ...]."""
    return [(p['lon'], p['lat']) for p in geom]


def _element_to_geoms(el):
    """Convert one Overpass element into a list of shapely geometries."""
    out = []
    etype = el['type']
    tags = el.get('tags', {})

    if etype == 'way':
        geom = el.get('geometry')
        if not geom or len(geom) < 2:
            return out
        pts = _coords(geom)
        is_river_line = tags.get('waterway') in ('river', 'canal')
        if is_river_line:
            # Linear river/canal → buffer the centre-line into a thin polygon
            try:
                out.append(LineString(pts).buffer(RIVER_LINE_BUFFER_DEG))
            except Exception:
                pass
        elif len(pts) >= 4 and pts[0] == pts[-1]:
            try:
                out.append(Polygon(pts))
            except Exception:
                pass

    elif etype == 'relation':
        # Build polygons from member ways (outer/inner) via polygonize
        lines = []
        for m in el.get('members', []):
            mg = m.get('geometry')
            if mg and len(mg) >= 2:
                lines.append(LineString(_coords(mg)))
        if lines:
            out.extend(list(polygonize(lines)))

    return out


def fetch_water():
    print(f"Fetching OSM water for bbox S{SOUTH} W{WEST} N{NORTH} E{EAST} ...")

    # Split into a 6×6 grid to keep each Overpass request light (avoids 504s)
    lat_steps = 6
    lon_steps = 6
    dlat = (NORTH - SOUTH) / lat_steps
    dlon = (EAST - WEST) / lon_steps

    all_geoms = []
    tile = 0
    for i in range(lat_steps):
        for j in range(lon_steps):
            tile += 1
            s = SOUTH + i * dlat
            n = SOUTH + (i + 1) * dlat
            w = WEST + j * dlon
            e = WEST + (j + 1) * dlon
            print(f"  tile {tile:>2}/{lat_steps*lon_steps} "
                  f"(S{s:.2f} W{w:.2f} N{n:.2f} E{e:.2f}) ...", end=' ', flush=True)
            elements = _post(_query(s, w, n, e))
            tile_geoms = []
            for el in elements:
                tile_geoms.extend(_element_to_geoms(el))
            all_geoms.extend(tile_geoms)
            print(f"{len(elements)} elements → {len(tile_geoms)} geoms")
            time.sleep(0.5)   # be polite to the public Overpass instance

    print(f"Assembling {len(all_geoms):,} water geometries into one union ...")
    # Clean invalid polygons with buffer(0) before union
    cleaned = []
    for g in all_geoms:
        if g.is_empty:
            continue
        if not g.is_valid:
            g = g.buffer(0)
        if not g.is_empty:
            cleaned.append(g)

    water = unary_union(cleaned)

    out_path = os.path.join(DATA_DIR, 'water_bodies.geojson')
    feature = {
        "type": "FeatureCollection",
        "features": [{
            "type": "Feature",
            "properties": {"source": "OSM Overpass", "kinds": "natural=water, riverbank, river/canal"},
            "geometry": mapping(water),
        }],
    }
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(feature, f)

    print(f"\nSaved: {out_path}")
    print(f"  total water area (deg²): {water.area:.5f}")
    print(f"  geometry type: {water.geom_type}")
    return out_path


if __name__ == '__main__':
    fetch_water()
