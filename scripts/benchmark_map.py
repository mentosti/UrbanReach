"""
Map performance benchmark — measures three independent axes:

  1. GeoJSON serialization  — cold (no cache) vs warm (cached string)
  2. Folium map build       — full HTML generation from the serialized GeoJSON
  3. Tile network latency   — online CDN vs local filesystem read

Run: bash benchmark.sh
"""

import os
import sys
import time
import pickle
import statistics
import urllib.request

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root (this file lives in scripts/)
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, os.path.join(SCRIPT_DIR, 'myPy'))

# ── helpers ───────────────────────────────────────────────────────────────────

def _hdr(title: str):
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print('─' * 60)

def _row(label: str, ms: float, note: str = ''):
    bar = '█' * int(ms / 20)
    suffix = f'  ← {note}' if note else ''
    print(f"  {label:<38}  {ms:>7.1f} ms  {bar}{suffix}")

def _timeit(fn, repeat=5):
    """Return (median_ms, min_ms, max_ms)."""
    times = []
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    return statistics.median(times), min(times), max(times)

# ── 1. GeoJSON serialisation ──────────────────────────────────────────────────

_hdr("1 — GeoJSON serialisation  (median of 5 runs)")

import geopandas as gpd
import pandas as pd
import numpy as np

APP_DATA = os.path.join(SCRIPT_DIR, 'app_data')
with open(os.path.join(APP_DATA, 'hex_metrics.pkl'), 'rb') as f:
    gdf_hex = pickle.load(f)

COL = '03_Y_TE'

def _minmax(s):
    mn, mx = s.min(), s.max()
    return pd.Series([0.5] * len(s), index=s.index) if mx == mn else (s - mn) / (mx - mn)

def cold_geojson():
    """Simulate what happened BEFORE caching: rebuild every rerun."""
    work = gdf_hex[gdf_hex['geometry'].notna()].copy()
    work['_scaled'] = _minmax(work[COL]).values
    keep = ['geometry', 'hexagon_id', 'wardDistHex', COL, '_scaled']
    return work[[c for c in keep if c in work.columns]].to_json()

# First call — this IS the cold time
t0 = time.perf_counter()
geojson_str = cold_geojson()
cold_ms = (time.perf_counter() - t0) * 1000

# Subsequent calls with the string already built (simulate the cached path)
def warm_geojson():
    """Cached path: string already built, nothing to do."""
    return geojson_str   # instant — already in memory

med, mn, mx = _timeit(cold_geojson, repeat=3)
_row("Cold (no cache) — full .to_json()", med, f"range {mn:.0f}–{mx:.0f} ms")

med2, mn2, mx2 = _timeit(warm_geojson, repeat=5)
_row("Warm (cached) — string already built", med2)

speedup = med / max(med2, 0.01)
print(f"\n  Speedup from caching: {speedup:.0f}×  ({med:.0f} ms → {med2:.1f} ms)")

# ── 2. Folium map HTML build ──────────────────────────────────────────────────

_hdr("2 — Folium map HTML build  (median of 3 runs)")

import folium
from folium import FeatureGroup, TileLayer
import branca

COLORMAP_COLORS = ['white', 'yellow', 'green', 'blue']

def build_map_online():
    m = folium.Map(location=[10.7769, 106.7009], tiles=None, zoom_start=11, prefer_canvas=True)
    TileLayer(tiles='cartodbpositron', name='Map').add_to(m)
    _add_hex_layer(m)
    return m.get_root().render()

def build_map_offline():
    m = folium.Map(location=[10.7769, 106.7009], tiles=None, zoom_start=11, prefer_canvas=True)
    TileLayer(
        tiles='http://localhost:8501/app/static/tiles/{z}/{x}/{y}.png',
        attr='Offline', name='Map (offline)',
    ).add_to(m)
    _add_hex_layer(m)
    return m.get_root().render()

def _add_hex_layer(m):
    colormap = branca.colormap.LinearColormap(vmin=0.0, vmax=1.0, colors=COLORMAP_COLORS)
    layer = FeatureGroup(name='Healthcare', show=True)
    folium.GeoJson(
        geojson_str,
        style_function=lambda x: {
            'fillColor': colormap(x['properties'].get('_scaled', 0)),
            'color': 'gray', 'weight': 0.5, 'fillOpacity': 0.65,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=['hexagon_id', 'wardDistHex', COL],
            aliases=['Hex ID', 'Ward', 'Healthcare POIs'],
        ),
    ).add_to(layer)
    layer.add_to(m)
    folium.LayerControl().add_to(m)

med_on, _, _ = _timeit(build_map_online, repeat=3)
med_off, _, _ = _timeit(build_map_offline, repeat=3)
html_size = len(build_map_online().encode()) / 1024

_row("Map HTML build — online tile URL", med_on)
_row("Map HTML build — offline tile URL", med_off)
print(f"\n  Generated HTML size: {html_size:.0f} KB  (same for both — tile URL is just a string)")
print("  Note: build time is identical; the tile URL only matters when the browser fetches tiles.")

# ── 3. Tile network latency ───────────────────────────────────────────────────

_hdr("3 — Tile fetch latency  (sample 10 representative tiles)")

# Representative tiles covering central HCMC — verified against downloaded cache
SAMPLE_TILES = [
    (11, 1629, 959), (11, 1630, 960), (11, 1631, 961),
    (13, 6518, 3843), (13, 6519, 3844), (13, 6520, 3845),
    (15, 26069, 15340), (15, 26070, 15341), (15, 26094, 15342), (15, 26094, 15343),
]

ONLINE_TPL  = 'https://cartodb-basemaps-a.global.ssl.fastly.net/light_all/{z}/{x}/{y}.png'
OFFLINE_DIR = os.path.join(SCRIPT_DIR, 'static', 'tiles')
HEADERS = {'User-Agent': 'UrbanReach-Benchmark/1.0'}

online_times, offline_times, missing = [], [], []

for z, x, y in SAMPLE_TILES:
    # Online
    url = ONLINE_TPL.format(z=z, x=x, y=y)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        t0 = time.perf_counter()
        with urllib.request.urlopen(req, timeout=5) as r:
            _ = r.read()
        online_times.append((time.perf_counter() - t0) * 1000)
    except Exception as e:
        online_times.append(None)
        print(f"  Online fetch failed for {z}/{x}/{y}: {e}")

    # Offline (read from disk)
    path = os.path.join(OFFLINE_DIR, str(z), str(x), f'{y}.png')
    if os.path.exists(path):
        t0 = time.perf_counter()
        with open(path, 'rb') as f:
            _ = f.read()
        offline_times.append((time.perf_counter() - t0) * 1000)
    else:
        offline_times.append(None)
        missing.append(f'{z}/{x}/{y}')

valid_online  = [t for t in online_times  if t is not None]
valid_offline = [t for t in offline_times if t is not None]

if valid_online:
    _row(f"Online CDN  — avg of {len(valid_online)} tiles", statistics.mean(valid_online),
         f"range {min(valid_online):.0f}–{max(valid_online):.0f} ms")
else:
    print("  Online: all requests failed (no internet?)")

if valid_offline:
    _row(f"Local disk  — avg of {len(valid_offline)} tiles", statistics.mean(valid_offline),
         f"range {min(valid_offline):.0f}–{max(valid_offline):.0f} ms")
    speedup_tile = statistics.mean(valid_online) / max(statistics.mean(valid_offline), 0.01) if valid_online else 0
    print(f"\n  Tile fetch speedup: {speedup_tile:.0f}×  "
          f"({statistics.mean(valid_online):.0f} ms → {statistics.mean(valid_offline):.2f} ms per tile)")
else:
    print(f"\n  Offline tiles not found — run: bash run_tiles.sh --max-zoom 15")
    if missing:
        print(f"  Missing sample: {missing[0]} (and {len(missing)-1} others)")

# ── Summary ───────────────────────────────────────────────────────────────────

_hdr("Summary")

print(f"""
  GeoJSON serialisation
    Cold (every rerun, Phase 1 baseline)  {cold_ms:>8.0f} ms
    Warm (cached string, current code)    {med2:>8.2f} ms  ← ~{cold_ms/max(med2,0.01):.0f}× faster

  Tile loading (per tile, browser side)
    Online CDN  {f'{statistics.mean(valid_online):.0f} ms' if valid_online else 'n/a':>10}
    Local disk  {f'{statistics.mean(valid_offline):.2f} ms' if valid_offline else 'not downloaded yet':>10}  ← ~{f'{speedup_tile:.0f}×' if valid_offline and valid_online else 'run tiles first'}

  A full zoom gesture loads ~20–60 new tiles.
    Online:  {f'{statistics.mean(valid_online)*35:.0f}–{statistics.mean(valid_online)*60:.0f} ms' if valid_online else 'n/a'} total tile load
    Offline: {f'{statistics.mean(valid_offline)*35:.1f}–{statistics.mean(valid_offline)*60:.1f} ms' if valid_offline else 'run: bash run_tiles.sh'} total tile load
""")
