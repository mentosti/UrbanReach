"""
Recompute the nearbyPOIs column in dfAllPOIs_1.pkl at the updated radius.

Only recomputes nearbyPOIs — does not re-fetch POI data or recalculate hexagon lists.
Runtime: ~2–5 min for 15,381 POIs.
"""
import os
import pickle
import sys
import time

import pandas as pd
from geopy.distance import geodesic

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # project root (this file lives in scripts/)
MYPY_DIR   = os.path.join(SCRIPT_DIR, 'myPy')
DATA_DIR   = os.path.join(SCRIPT_DIR, 'data')
sys.path.insert(0, MYPY_DIR)

import constants as const

RADIUS = const.poiNeighbourhoodRadius
print(f"Rebuilding nearbyPOIs at radius = {RADIUS}m ...")

with open(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'), 'rb') as f:
    dfPOIs = pickle.load(f)
print(f"  Loaded {len(dfPOIs):,} POIs")

# Build fast lookup arrays
lats  = dfPOIs['lat'].values
lons  = dfPOIs['long'].values
ids   = dfPOIs['id2'].values
n     = len(dfPOIs)

# Pre-compute nearbyPOIs for each POI using a bounding-box filter first
# bbox filter threshold (degrees): RADIUS metres ≈ RADIUS/111_000 degrees
deg_thresh = RADIUS / 111_000 * 1.2   # slight overestimate for safety

t0 = time.time()
nearby_lists = []
for i in range(n):
    if i % 2000 == 0:
        elapsed = time.time() - t0
        eta = (n - i) * elapsed / max(i, 1)
        print(f"  {i:>6}/{n}  ({elapsed:.0f}s elapsed, ~{eta:.0f}s remaining)")
    la, lo = lats[i], lons[i]
    nearby = []
    for j in range(n):
        if i == j:
            continue
        # Fast bbox reject
        if abs(lats[j] - la) > deg_thresh or abs(lons[j] - lo) > deg_thresh:
            continue
        dist = geodesic((la, lo), (lats[j], lons[j])).m
        if dist <= RADIUS:
            nearby.append(int(ids[j]))
    nearby_lists.append(nearby)

dfPOIs['nearbyPOIs'] = nearby_lists

# Save updated pkl
out_path = os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl')
with open(out_path, 'wb') as f:
    pickle.dump(dfPOIs, f)

elapsed = time.time() - t0
avg_nearby = sum(len(x) for x in nearby_lists) / n
print(f"\nDone in {elapsed:.0f}s")
print(f"Avg nearbyPOIs per POI at {RADIUS}m: {avg_nearby:.2f}  (was 3.47 at 100m)")
print(f"Saved: data/dfAllPOIs_1.pkl")
print(f"\nNext step: delete outputs/byWards/ and re-run travel times with API:")
print(f"  rm -rf outputs/byWards/")
print(f"  bash run_travel_times.sh   (use VietMap API, ~431k calls, ~60h total)")
