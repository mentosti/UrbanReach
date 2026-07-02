"""
Download CartoDB Positron raster tiles for offline use.

Tiles are saved to static/tiles/{z}/{x}/{y}.png and served by Streamlit's
built-in static file server at http://localhost:8501/app/static/tiles/{z}/{x}/{y}.png

Usage (WSL):
    bash run_tiles.sh                  # download default region (HCMC + Binh Duong)
    bash run_tiles.sh --dry-run        # count tiles without downloading
    bash run_tiles.sh --min-zoom 8 --max-zoom 13   # coarser tiles only (faster)

Tile counts by zoom level for the default bbox:
    8:   4      9:  12     10:  42     11: 150
    12: 540    13: 2000   14: 7800   15: 30000
    Recommended max-zoom: 15 for walking-level detail (~120 MB)
    Recommended max-zoom: 13 for district-level detail (~10 MB, very fast)
"""

import argparse
import math
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

# ── Configuration ──────────────────────────────────────────────────────────────

# Greater HCMC + Binh Duong bounding box
DEFAULT_BBOX = {
    'south': 10.30,
    'north': 11.40,
    'west':  106.40,
    'east':  107.70,
}

DEFAULT_MIN_ZOOM = 8
DEFAULT_MAX_ZOOM = 15

# CartoDB Positron — same style used in the app
TILE_URL_TEMPLATE = 'https://cartodb-basemaps-{s}.global.ssl.fastly.net/light_all/{z}/{x}/{y}.png'
SUBDOMAINS = ['a', 'b', 'c', 'd']

# Output directory (served by Streamlit static file server)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
TILES_DIR = os.path.join(PROJECT_DIR, 'static', 'tiles')

HEADERS = {
    'User-Agent': 'UrbanReach-OfflineCache/1.0 (academic use)',
    'Referer': 'http://localhost:8501/',
}

WORKERS = 6        # parallel downloads
DELAY_MS = 50      # ms between requests per worker (be polite)


# ── Tile maths ─────────────────────────────────────────────────────────────────

def _lat_to_y(lat_deg: float, zoom: int) -> int:
    lat_r = math.radians(lat_deg)
    return int((1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0 * (2 ** zoom))


def _lng_to_x(lng_deg: float, zoom: int) -> int:
    return int((lng_deg + 180.0) / 360.0 * (2 ** zoom))


def tiles_for_bbox(bbox: dict, zoom: int):
    """Yield (z, x, y) tuples covering bbox at the given zoom level."""
    x_min = _lng_to_x(bbox['west'],  zoom)
    x_max = _lng_to_x(bbox['east'],  zoom)
    y_min = _lat_to_y(bbox['north'], zoom)   # note: y increases southward
    y_max = _lat_to_y(bbox['south'], zoom)
    for x in range(x_min, x_max + 1):
        for y in range(y_min, y_max + 1):
            yield zoom, x, y


def all_tiles(bbox: dict, min_zoom: int, max_zoom: int):
    for z in range(min_zoom, max_zoom + 1):
        yield from tiles_for_bbox(bbox, z)


# ── Download ───────────────────────────────────────────────────────────────────

def tile_path(z: int, x: int, y: int) -> str:
    return os.path.join(TILES_DIR, str(z), str(x), f'{y}.png')


def download_tile(z: int, x: int, y: int, subdomain_idx: int) -> tuple[bool, str]:
    """Download one tile. Returns (success, error_message)."""
    path = tile_path(z, x, y)
    if os.path.exists(path):
        return True, ''   # already cached

    url = TILE_URL_TEMPLATE.format(s=SUBDOMAINS[subdomain_idx % len(SUBDOMAINS)], z=z, x=x, y=y)
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(data)
        time.sleep(DELAY_MS / 1000.0)
        return True, ''
    except Exception as exc:
        return False, f'{z}/{x}/{y}: {exc}'


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='Download offline map tiles.')
    parser.add_argument('--min-zoom', type=int, default=DEFAULT_MIN_ZOOM)
    parser.add_argument('--max-zoom', type=int, default=DEFAULT_MAX_ZOOM)
    parser.add_argument('--dry-run', action='store_true', help='Count tiles without downloading')
    args = parser.parse_args()

    bbox = DEFAULT_BBOX
    tile_list = list(all_tiles(bbox, args.min_zoom, args.max_zoom))
    already = sum(1 for z, x, y in tile_list if os.path.exists(tile_path(z, x, y)))
    to_fetch = len(tile_list) - already

    print(f"Bbox: {bbox['south']}N–{bbox['north']}N, {bbox['west']}E–{bbox['east']}E")
    print(f"Zoom: {args.min_zoom}–{args.max_zoom}")
    print(f"Total tiles: {len(tile_list):,}  |  Already cached: {already:,}  |  To download: {to_fetch:,}")

    if to_fetch > 0:
        est_mb = to_fetch * 15 / 1024
        est_min = to_fetch / (WORKERS * (1000 / DELAY_MS)) / 60
        print(f"Estimated: ~{est_mb:.0f} MB  |  ~{est_min:.1f} min at {WORKERS} workers")

    if args.dry_run or to_fetch == 0:
        print("Done (dry run)." if args.dry_run else "All tiles already cached.")
        return

    print(f"\nDownloading to: {TILES_DIR}")
    print("Press Ctrl+C to stop — resumable (skips existing files).\n")

    done = already
    errors = []
    futures = {}

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for i, (z, x, y) in enumerate(tile_list):
            if not os.path.exists(tile_path(z, x, y)):
                futures[pool.submit(download_tile, z, x, y, i)] = (z, x, y)

        total = len(futures) + already
        for future in as_completed(futures):
            success, err = future.result()
            done += 1
            if not success:
                errors.append(err)
            if done % 100 == 0 or done == total:
                pct = done / total * 100
                print(f"  {done:>5}/{total}  ({pct:.1f}%)  errors: {len(errors)}", end='\r')

    print(f"\nDone. {done:,} tiles cached, {len(errors)} errors.")
    if errors:
        print("First 5 errors:")
        for e in errors[:5]:
            print(f"  {e}")


if __name__ == '__main__':
    main()
