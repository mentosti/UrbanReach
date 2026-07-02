"""
Travel-time computation runner.

Calculates walking time from every H3 hexagon to every POI within its 2km radius.
Uses the VietMap routing API (primary) with straight-line estimation as fallback.

Key optimisation (from original pipeline): after one API call to POI X, nearby POIs
within 100m of X are estimated by straight-line distance ratio — no extra API call.
This typically reduces API calls by 30–50%.

Progress is saved after every ward, so the run is fully resumable.

Usage (WSL):
  bash run_travel_times.sh                        # run all remaining wards
  bash run_travel_times.sh --dry-run              # count pending work only
  bash run_travel_times.sh --district "Quận 1"   # prioritise one district
  bash run_travel_times.sh --combine-only         # skip computation, just postprocess
  bash run_travel_times.sh --delay 0.5            # 0.5s between API calls (default)

Outputs:
  outputs/byWards/{district}/{ward}/dfTime2POIsByHex.pkl   per-ward travel times
  outputs/postprocessing/hexagons/dfAvgTimeHex2PoiCatInCols.csv
  outputs/postprocessing/hexagons/dfMinTimeHex2PoiCatInCols.csv
  outputs/postprocessing/hexagons/dfNum15MinPOIsByCatInCols.csv
  outputs/postprocessing/hexagons/dfNum2kmPOIsByCatInCols.csv

After this script finishes, re-run:  bash run_gen.sh
"""

import argparse
import ast
import os
import pickle
import sys
import time

import pandas as pd
import requests
from geopy.distance import geodesic

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root (this file lives in scripts/)
MYPY_DIR = os.path.join(SCRIPT_DIR, 'myPy')
sys.path.insert(0, SCRIPT_DIR)
sys.path.insert(0, MYPY_DIR)

import constants as const
import postprocessing as pp

DATA_DIR     = os.path.join(SCRIPT_DIR, 'data')
WARD_DIR     = os.path.join(SCRIPT_DIR, 'outputs', 'byWards')
POST_DIR     = os.path.join(SCRIPT_DIR, 'outputs', 'postprocessing', 'hexagons')

# ── Walking model for fallback estimation ─────────────────────────────────────
WALK_MPS = 5000 / 3600   # 5 km/h in m/s
DETOUR   = 1.35          # empirical urban detour factor (straight-line → road distance)
FIFTEEN_MINS_SECS = const.fifteenMinsInSecs   # 900 s

# ── API ───────────────────────────────────────────────────────────────────────
VIETMAP_BASE = (
    f'https://maps.vietmap.vn/api/route?api-version=1.1'
    f'&apikey={const.vietmapAPIKey}'
)
HEADERS = {'User-Agent': 'UrbanReach/1.0'}


def _vietmap_seconds(lat1, lon1, lat2, lon2, timeout=8) -> int:
    url = f'{VIETMAP_BASE}&point={lat1},{lon1}&point={lat2},{lon2}&vehicle=foot'
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    r.raise_for_status()
    return round(r.json()['paths'][0]['time'] / 1000)   # ms → s


def _estimate_seconds(lat1, lon1, lat2, lon2) -> int:
    dist_m = geodesic((lat1, lon1), (lat2, lon2)).m
    return round(dist_m * DETOUR / WALK_MPS)


def get_walk_seconds(lat1, lon1, lat2, lon2, use_api: bool) -> tuple[int, bool]:
    """Return (seconds, api_used). Falls back to estimation on any API error."""
    if use_api:
        try:
            return _vietmap_seconds(lat1, lon1, lat2, lon2), True
        except Exception as exc:
            print(f'\n      [API error, using estimate] {exc}')
    return _estimate_seconds(lat1, lon1, lat2, lon2), False


# ── Ward-level computation ────────────────────────────────────────────────────

def compute_ward(
    ward_name: str,
    df_hex: pd.DataFrame,
    df_pois: pd.DataFrame,
    delay_sec: float,
    use_api: bool,
) -> tuple[pd.DataFrame, int, int]:
    """
    Compute travel times for all hexagons in ward_name.

    Returns:
        df_times  — DataFrame[hexId, poiId, travTime]
        api_calls — number of real API calls made
        est_calls — number of estimates used (nearby-POI shortcut + fallback)
    """
    df_ward = df_hex.loc[df_hex['wardDistHex'] == ward_name]
    poi_lat  = df_pois.set_index('id2')['lat']
    poi_lon  = df_pois.set_index('id2')['long']
    poi_near = df_pois.set_index('id2')['nearbyPOIs']

    rows      = []
    api_calls = 0
    est_calls = 0

    for _, hex_row in df_ward.iterrows():
        hex_id  = int(hex_row['hexagon_id'])
        hex_lat = float(hex_row['latitude'])
        hex_lon = float(hex_row['longitude'])
        raw     = hex_row['poisWithin2km']
        pois_2km: list
        if isinstance(raw, list):
            pois_2km = raw
        else:
            try:
                pois_2km = ast.literal_eval(raw)
            except Exception:
                pois_2km = []

        computed: dict[int, int] = {}   # poi_id → travel_time_secs

        for poi_id in pois_2km:
            if poi_id in computed or poi_id not in poi_lat.index:
                continue

            p_lat = float(poi_lat[poi_id])
            p_lon = float(poi_lon[poi_id])

            secs, used_api = get_walk_seconds(hex_lat, hex_lon, p_lat, p_lon, use_api=use_api)
            computed[poi_id] = secs

            if used_api:
                api_calls += 1
                if delay_sec > 0:
                    time.sleep(delay_sec)
            else:
                est_calls += 1

            # Estimate nearby POIs using distance ratio (no extra API call)
            dist_main = geodesic((hex_lat, hex_lon), (p_lat, p_lon)).m
            if dist_main > 0:
                nearby_raw = poi_near.get(poi_id, [])
                if not isinstance(nearby_raw, list):
                    try:
                        nearby_raw = ast.literal_eval(nearby_raw)
                    except Exception:
                        nearby_raw = []
                for near_id in nearby_raw:
                    if near_id in pois_2km and near_id not in computed and near_id in poi_lat.index:
                        near_dist = geodesic(
                            (hex_lat, hex_lon),
                            (float(poi_lat[near_id]), float(poi_lon[near_id]))
                        ).m
                        computed[near_id] = round(near_dist / dist_main * secs)
                        est_calls += 1

        for poi_id, t in computed.items():
            rows.append({'hexId': hex_id, 'poiId': poi_id, 'travTime': t})

    df_times = pd.DataFrame(rows, columns=['hexId', 'poiId', 'travTime'])
    return df_times, api_calls, est_calls


# ── Ward output path ──────────────────────────────────────────────────────────

def _ward_pkl(ward_name: str) -> str:
    district = ward_name.split(' - ')[-1]
    return os.path.join(WARD_DIR, district, ward_name, 'dfTime2POIsByHex.pkl')


def _ward_done(ward_name: str) -> bool:
    return os.path.exists(_ward_pkl(ward_name))


def _save_ward(ward_name: str, df_times: pd.DataFrame, used_api: bool) -> None:
    path = _ward_pkl(ward_name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df_times.to_pickle(path)
    # Write a sidecar file recording which method was used
    method_path = path.replace('dfTime2POIsByHex.pkl', 'method.txt')
    with open(method_path, 'w') as f:
        f.write('api' if used_api else 'estimation')


# ── Combine & postprocess ─────────────────────────────────────────────────────

def combine_and_postprocess(df_hex: pd.DataFrame, df_pois: pd.DataFrame) -> None:
    """Concatenate all ward outputs and produce the 4 postprocessing CSVs."""
    ward_names = sorted(df_hex['wardDistHex'].unique())
    done_wards = [w for w in ward_names if _ward_done(w)]

    if not done_wards:
        print("No completed ward outputs found. Run computation first.")
        return

    print(f"\nCombining {len(done_wards)}/{len(ward_names)} ward outputs...")
    chunks = []
    for w in done_wards:
        try:
            chunks.append(pd.read_pickle(_ward_pkl(w)))
        except Exception as e:
            print(f"  Warning: could not read {w}: {e}")
    if not chunks:
        print("No valid ward data found.")
        return

    df_all = pd.concat(chunks, ignore_index=True)
    print(f"  Combined: {len(df_all):,} hex-POI travel time records")

    os.makedirs(POST_DIR, exist_ok=True)

    print("Running postprocessing...")
    _, df_avg, df_min, df_num2km = pp.calcTravAttribsHexTo2kmPoiCat(df_all.copy(), df_hex, df_pois)
    df_num15 = pp.getNumWalkablePOIsByCatFromHex(df_all.copy(), df_hex, df_pois)

    df_avg.to_csv(   os.path.join(POST_DIR, 'dfAvgTimeHex2PoiCatInCols.csv'),  index=False)
    df_min.to_csv(   os.path.join(POST_DIR, 'dfMinTimeHex2PoiCatInCols.csv'),  index=False)
    df_num2km.to_csv(os.path.join(POST_DIR, 'dfNum2kmPOIsByCatInCols.csv'),    index=False)
    df_num15.to_csv( os.path.join(POST_DIR, 'dfNum15MinPOIsByCatInCols.csv'),  index=False)

    print(f"Saved 4 postprocessing CSVs to outputs/postprocessing/hexagons/")
    pct = len(done_wards) / len(ward_names) * 100
    # Report how many wards used real API vs estimation
    api_wards = est_wards = 0
    for w in done_wards:
        method_path = _ward_pkl(w).replace('dfTime2POIsByHex.pkl', 'method.txt')
        if os.path.exists(method_path):
            with open(method_path) as f:
                method = f.read().strip()
            if method == 'api':
                api_wards += 1
            else:
                est_wards += 1
        else:
            est_wards += 1  # pre-tracking wards assumed estimation

    pct = len(done_wards) / len(ward_names) * 100
    print(f"Coverage: {len(done_wards)}/{len(ward_names)} wards ({pct:.1f}%)")
    print(f"Method:   {api_wards} wards via VietMap API  |  {est_wards} wards via straight-line estimation")
    if est_wards > 0:
        print(f"  To improve accuracy: bash run_travel_times.sh --force")
        print(f"  To run a specific district only: bash run_travel_times.sh --force --district \"Quận 1\"")
    print("\nNext step: bash run_gen.sh   (updates the Streamlit app data)")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description='Compute walking travel times for all HCMC wards.')
    parser.add_argument('--dry-run',       action='store_true', help='Show pending work without computing')
    parser.add_argument('--combine-only',  action='store_true', help='Skip computation, only postprocess')
    parser.add_argument('--district',      type=str, default='',   help='Run only this district (e.g. "Quận 1")')
    parser.add_argument('--delay',         type=float, default=0.4, help='Seconds between API calls (default 0.4)')
    parser.add_argument('--no-api',        action='store_true', help='Use straight-line estimation only (no API calls)')
    parser.add_argument('--force',         action='store_true', help='Re-run wards even if output already exists (use to replace estimation with API results)')
    args = parser.parse_args()

    # ── Load data ─────────────────────────────────────────────────────────────
    print("Loading data...")
    with open(os.path.join(DATA_DIR, 'hexagonPOIs2km.pkl'), 'rb') as f:
        df_hex = pickle.load(f)
    with open(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'), 'rb') as f:
        df_pois = pickle.load(f)

    df_hex['wardDistHex'] = df_hex['ward'] + ' - ' + df_hex['district']
    all_wards = sorted(df_hex['wardDistHex'].unique())

    # Filter by district if requested
    if args.district:
        all_wards = [w for w in all_wards if args.district in w]
        if not all_wards:
            print(f"No wards found for district '{args.district}'.")
            return

    done_wards    = [w for w in all_wards if _ward_done(w)]
    pending_wards = [w for w in all_wards if not _ward_done(w) or args.force]

    # ── Summary ───────────────────────────────────────────────────────────────
    # Detect whether existing ward outputs used estimation or API
    est_count = 0
    for w in done_wards:
        try:
            df_check = pd.read_pickle(_ward_pkl(w))
            # If 'apiUsed' column exists and has any 1s → at least some API calls were made
            # We don't store apiUsed in our simplified output, so check by proxy:
            # estimation produces round numbers divisible by common factors; API does not
            pass
        except Exception:
            pass

    mode_label = 'estimation only (--no-api)' if args.no_api else 'VietMap API + estimation fallback'
    print(f"\nWards:  {len(all_wards)} total  |  {len(done_wards)} done  |  {len(pending_wards)} pending")
    print(f"Method: {mode_label}")
    if args.force:
        print("        --force: will overwrite existing outputs")

    # Estimate API calls needed using actual nearby-POI simulation on a sample
    poi_counts = df_hex.loc[df_hex['wardDistHex'].isin(pending_wards), 'poisWithin2km'].apply(
        lambda x: len(x) if isinstance(x, list) else 0
    )
    total_poi_pairs = int(poi_counts.sum())

    # Simulate the algorithm on a small sample to get the real reduction ratio
    poi_nearby_sample = df_pois.set_index('id2')['nearbyPOIs']
    poi_nearby_dict = {}
    for pid, raw in poi_nearby_sample.items():
        poi_nearby_dict[pid] = set(raw) if isinstance(raw, list) else set()

    sample_pairs = sample_api = 0
    for _, row in df_hex.head(500).iterrows():
        raw = row['poisWithin2km']
        pois = raw if isinstance(raw, list) else []
        if not pois:
            continue
        pois_set = set(pois)
        computed = set()
        for pid in pois:
            if pid not in computed:
                sample_api += 1
                computed.add(pid)
                for n in poi_nearby_dict.get(pid, set()):
                    if n in pois_set and n not in computed:
                        computed.add(n)
        sample_pairs += len(pois)

    api_rate      = sample_api / sample_pairs if sample_pairs > 0 else 0.55
    est_api_calls = int(total_poi_pairs * api_rate)
    savings_pct   = (1 - api_rate) * 100
    eta_hours     = est_api_calls * args.delay / 3600

    print(f"Pending: ~{total_poi_pairs:,} hex-POI pairs  →  ~{est_api_calls:,} API calls  ({savings_pct:.0f}% saved by nearby-POI dedup)")
    print(f"Est. time at {args.delay}s delay: {eta_hours:.1f}h  ({eta_hours*60:.0f} min)")
    quota = 650_000
    if est_api_calls > quota:
        print(f"Warning: exceeds VietMap quota by {est_api_calls - quota:,} calls")
    else:
        print(f"Within VietMap quota ({quota:,})  — margin: {quota - est_api_calls:,} calls")

    if args.dry_run:
        print("\nFirst 10 pending wards:")
        for w in pending_wards[:10]:
            n_hex = (df_hex['wardDistHex'] == w).sum()
            n_poi = df_hex.loc[df_hex['wardDistHex'] == w, 'poisWithin2km'].apply(
                lambda x: len(x) if isinstance(x, list) else 0
            ).sum()
            print(f"  {w:<55}  {n_hex:>3} hex  {n_poi:>5} POI pairs")
        return

    if args.combine_only:
        combine_and_postprocess(df_hex, df_pois)
        return

    if not pending_wards:
        print("\nAll wards already computed.")
        combine_and_postprocess(df_hex, df_pois)
        return

    # ── Process wards ─────────────────────────────────────────────────────────
    use_api = not args.no_api
    if use_api:
        print(f"\nUsing VietMap API  (delay {args.delay}s)  |  Ctrl+C to stop (progress saved)")
    else:
        print("\nUsing straight-line estimation only (--no-api)")
    print()

    session_api   = 0
    session_est   = 0
    session_start = time.time()

    for i, ward_name in enumerate(pending_wards):
        n_hex = (df_hex['wardDistHex'] == ward_name).sum()
        print(f"[{i+1}/{len(pending_wards)}] {ward_name}  ({n_hex} hexagons)", end='  ', flush=True)
        t0 = time.time()
        try:
            df_times, api_c, est_c = compute_ward(ward_name, df_hex, df_pois, args.delay, use_api)
            _save_ward(ward_name, df_times, used_api=(api_c > 0))
            session_api += api_c
            session_est += est_c
            elapsed = time.time() - t0
            print(f"✓  {len(df_times):,} records  |  {api_c} API + {est_c} est  |  {elapsed:.1f}s")

            # Rolling ETA
            wards_done = i + 1
            elapsed_total = time.time() - session_start
            rate = wards_done / elapsed_total
            remaining = len(pending_wards) - wards_done
            eta_min = (remaining / rate / 60) if rate > 0 else 0
            print(f"       ETA: {eta_min:.0f} min remaining  |  session: {session_api:,} API + {session_est:,} est calls")

        except KeyboardInterrupt:
            print("\n\nInterrupted. Progress saved. Resume with: bash run_travel_times.sh")
            break

    # ── Postprocess after all done ─────────────────────────────────────────────
    done_after = sum(1 for w in all_wards if _ward_done(w))
    print(f"\nSession complete. {done_after}/{len(all_wards)} wards have data.")

    if done_after == len(all_wards):
        print("All wards done — running postprocessing...")
        combine_and_postprocess(df_hex, df_pois)
    else:
        remaining = len(all_wards) - done_after
        print(f"{remaining} wards remain. Run again to continue.")
        print("To postprocess partial data:  bash run_travel_times.sh --combine-only")


if __name__ == '__main__':
    main()
