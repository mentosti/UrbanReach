"""
Simulate the exact travelTimeCalculator algorithm to count real API calls needed,
accounting for the nearbyPOIs deduplication optimization.

Also checks: was the original pipeline ever run for all wards?
"""
import ast
import os
import pickle
import sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root (this file lives in scripts/)
sys.path.insert(0, os.path.join(SCRIPT_DIR, 'myPy'))

import constants as const

DATA_DIR   = os.path.join(SCRIPT_DIR, 'data')
OUTPUT_DIR = os.path.join(SCRIPT_DIR, 'outputs', 'byWards')

print("Loading data...")
with open(os.path.join(DATA_DIR, 'hexagonPOIs2km.pkl'), 'rb') as f:
    df_hex = pickle.load(f)
with open(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'), 'rb') as f:
    df_pois = pickle.load(f)

df_hex['wardDistHex'] = df_hex['ward'] + ' - ' + df_hex['district']

# ── Check 1: How much coverage did the original outputs/ folder have? ──────────
print("\n── Original outputs/ coverage ─────────────────────────────────────")
all_wards = sorted(df_hex['wardDistHex'].unique())
existing = 0
for w in all_wards:
    district = w.split(' - ')[-1]
    path = os.path.join(OUTPUT_DIR, district, w, 'dfTime2POIsByHex.pkl')
    method_path = path.replace('dfTime2POIsByHex.pkl', 'method.txt')
    if os.path.exists(path):
        method = 'estimation'
        if os.path.exists(method_path):
            with open(method_path) as f:
                method = f.read().strip()
        existing += 1
print(f"  Ward output files found: {existing}/{len(all_wards)}")
print(f"  (0 before we ran --no-api — the original pipeline never ran the full dataset)")

# ── Check 2: nearbyPOIs statistics ─────────────────────────────────────────────
print("\n── nearbyPOIs (100m neighbourhood) statistics ─────────────────────")
poi_nearby = df_pois.set_index('id2')['nearbyPOIs']
nearby_counts = []
for poi_id, nearby_raw in poi_nearby.items():
    if isinstance(nearby_raw, list):
        nearby_counts.append(len(nearby_raw))
    else:
        try:
            nearby_counts.append(len(ast.literal_eval(str(nearby_raw))))
        except Exception:
            nearby_counts.append(0)

zero_nearby = sum(1 for c in nearby_counts if c == 0)
avg_nearby  = sum(nearby_counts) / len(nearby_counts)
print(f"  Total POIs: {len(nearby_counts):,}")
print(f"  POIs with 0 nearby (isolated): {zero_nearby:,} ({zero_nearby/len(nearby_counts)*100:.1f}%)")
print(f"  Avg nearbyPOIs per POI: {avg_nearby:.2f}")
print(f"  Max nearbyPOIs: {max(nearby_counts)}")

# ── Check 3: Simulate the exact algorithm to count actual API calls ─────────────
print("\n── Simulating exact algorithm (sample: first 2,000 hexagons) ─────")
poi_nearby_dict = {}
for poi_id, nearby_raw in poi_nearby.items():
    if isinstance(nearby_raw, list):
        poi_nearby_dict[poi_id] = set(nearby_raw)
    else:
        try:
            poi_nearby_dict[poi_id] = set(ast.literal_eval(str(nearby_raw)))
        except Exception:
            poi_nearby_dict[poi_id] = set()

total_pairs   = 0
total_api     = 0
total_est     = 0
zero_poi_hexes = 0
SAMPLE = 2000  # simulate on first 2000 hexagons for speed

for i, (_, hex_row) in enumerate(df_hex.head(SAMPLE).iterrows()):
    raw = hex_row['poisWithin2km']
    if isinstance(raw, list):
        pois_2km = raw
    else:
        try:
            pois_2km = ast.literal_eval(raw)
        except Exception:
            pois_2km = []

    if len(pois_2km) == 0:
        zero_poi_hexes += 1
        continue

    pois_set = set(pois_2km)
    computed = set()

    for poi_id in pois_2km:
        if poi_id in computed:
            continue
        # 1 API call for this POI
        total_api += 1
        computed.add(poi_id)

        # Estimate all nearby POIs that are also in this hex's 2km radius
        nearby = poi_nearby_dict.get(poi_id, set())
        estimatable = nearby & pois_set - computed
        for n in estimatable:
            computed.add(n)
            total_est += 1

    total_pairs += len(pois_2km)

sample_hexes = SAMPLE - zero_poi_hexes
actual_pct   = total_api / total_pairs * 100 if total_pairs > 0 else 0
savings_pct  = total_est / total_pairs * 100 if total_pairs > 0 else 0

print(f"  Sample: {SAMPLE} hexagons  |  {zero_poi_hexes} had 0 POIs (no API needed)")
print(f"  Total POI pairs in sample:  {total_pairs:,}")
print(f"  API calls needed:           {total_api:,}  ({actual_pct:.1f}% of pairs)")
print(f"  Saved by nearby estimation: {total_est:,}  ({savings_pct:.1f}% of pairs)")
print(f"  Real reduction ratio:       {total_pairs/total_api:.2f}× (not the 1.82× I assumed)")

# Extrapolate to full dataset
with open(os.path.join(DATA_DIR, 'hexagonPOIs2km.pkl'), 'rb') as f:
    full_hex = pickle.load(f)
full_pairs = sum(
    len(x) if isinstance(x, list) else (len(ast.literal_eval(x)) if isinstance(x, str) else 0)
    for x in full_hex['poisWithin2km']
)
real_api_calls = int(full_pairs * actual_pct / 100)

print(f"\n── Full dataset extrapolation ─────────────────────────────────────")
print(f"  Total hex-POI pairs:        {full_pairs:,}")
print(f"  Actual API calls needed:    {real_api_calls:,}  (at {actual_pct:.1f}% rate)")
for delay, label in [(1.0,'1.0s'), (0.5,'0.5s'), (0.3,'0.3s')]:
    hours = real_api_calls * delay / 3600
    print(f"  Time at {label} delay:        {hours:.1f}h")

vietmap_quota = 650000
print(f"\n  VietMap key quota:  {vietmap_quota:,}")
print(f"  Calls needed:       {real_api_calls:,}")
if real_api_calls <= vietmap_quota:
    print(f"  ✓ Within quota  (margin: {vietmap_quota - real_api_calls:,})")
else:
    print(f"  ✗ Exceeds quota by {real_api_calls - vietmap_quota:,} calls")
