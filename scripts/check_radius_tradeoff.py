"""
Simulate API call counts at different nearby-POI radii WITHOUT re-running preprocessing.
Uses actual POI coordinates to compute what nearbyPOIs would be at each radius.
Sample: first 3,000 hexagons for speed.
"""
import ast, os, pickle, sys
import pandas as pd
from geopy.distance import geodesic

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root (this file lives in scripts/)
sys.path.insert(0, os.path.join(SCRIPT_DIR, 'myPy'))

DATA_DIR = os.path.join(SCRIPT_DIR, 'data')

print("Loading data...")
with open(os.path.join(DATA_DIR, 'hexagonPOIs2km.pkl'), 'rb') as f:
    df_hex = pickle.load(f)
with open(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'), 'rb') as f:
    df_pois = pickle.load(f)

poi_lat  = df_pois.set_index('id2')['lat'].to_dict()
poi_lon  = df_pois.set_index('id2')['long'].to_dict()
poi_ids  = set(poi_lat.keys())

# Pre-compute pairwise POI distances (only for POIs that appear in any hex's 2km list)
# Gather all unique POI IDs referenced in the sample hexagons
SAMPLE = 3000
print(f"Gathering unique POIs from first {SAMPLE} hexagons...")
active_poi_ids = set()
hex_pois = {}
for i, (_, row) in enumerate(df_hex.head(SAMPLE).iterrows()):
    raw = row['poisWithin2km']
    pois = raw if isinstance(raw, list) else (ast.literal_eval(raw) if isinstance(raw, str) else [])
    hex_pois[i] = pois
    active_poi_ids.update(pois)
active_poi_ids &= poi_ids
print(f"  Unique POIs in sample: {len(active_poi_ids):,}")

# Build POI-POI distance matrix for active POIs (only needed pairs)
print("Computing POI-POI distances (this may take ~30s)...")
# Use a spatial index approach: for each POI, find others within 500m max radius
from collections import defaultdict
nearby_at_radius = defaultdict(set)   # poi_id → set of poi_ids within 500m

active_list = list(active_poi_ids)
n = len(active_list)
checked = 0
for i in range(n):
    a = active_list[i]
    a_lat, a_lon = poi_lat[a], poi_lon[a]
    for j in range(i+1, n):
        b = active_list[j]
        b_lat, b_lon = poi_lat[b], poi_lon[b]
        # Quick bounding box filter before geodesic (much faster)
        if abs(a_lat - b_lat) > 0.005 or abs(a_lon - b_lon) > 0.005:  # ~550m
            continue
        dist = geodesic((a_lat, a_lon), (b_lat, b_lon)).m
        if dist <= 500:
            nearby_at_radius[a].add((b, dist))
            nearby_at_radius[b].add((a, dist))
    checked += 1
    if checked % 500 == 0:
        print(f"  {checked}/{n}...", end='\r')

print(f"\n  Done. {sum(len(v) for v in nearby_at_radius.values())//2:,} POI pairs within 500m")

# Simulate API calls at each radius
print("\n── API call count at different nearby-POI radii ───────────────────")
print(f"{'Radius':>10}  {'API calls':>12}  {'Savings':>10}  {'Time @0.5s':>12}  {'Within quota?':>15}")
print("─" * 70)

total_pairs = sum(len(p) for p in hex_pois.values())

for radius in [100, 200, 300, 400, 500]:
    total_api = 0
    for i, pois_2km in hex_pois.items():
        if not pois_2km:
            continue
        pois_set = set(pois_2km)
        computed = set()
        for poi_id in pois_2km:
            if poi_id not in computed:
                total_api += 1
                computed.add(poi_id)
                # Find nearby POIs within this radius
                for (near_id, dist) in nearby_at_radius.get(poi_id, []):
                    if dist <= radius and near_id in pois_set and near_id not in computed:
                        computed.add(near_id)

    # Extrapolate to full dataset
    api_rate = total_api / total_pairs
    full_api  = int(1_558_279 * api_rate)
    savings   = 100 - api_rate * 100
    time_h    = full_api * 0.5 / 3600
    in_quota  = '✓' if full_api <= 650_000 else f'✗ +{full_api-650_000:,}'

    print(f"  {radius:>6}m  {full_api:>12,}  {savings:>9.1f}%  {time_h:>10.1f}h  {in_quota:>15}")

print()
print("Note: time estimate at 0.5s delay per API call.")
print("Increasing radius trades preprocessing time (run once) for much faster API runs.")
