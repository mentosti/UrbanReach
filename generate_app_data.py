"""
Data preprocessing script — run once before launching the Streamlit app.

Usage (WSL/Linux):
    bash run_gen.sh                     # HCMC (legacy layout: app_data/)
    python generate_app_data.py --region BD    # Bình Dương -> app_data/BD/

Outputs (per region):
    app_data[/BD]/hex_metrics.pkl    — GeoDataFrame: hexagon polygons + POI counts + composite metrics
    app_data[/BD]/pois.pkl           — DataFrame: all POI locations + category/type
    app_data[/BD]/ward_metrics.csv   — DataFrame: ward-level aggregations (+ census where available)

Region differences: BD has no census join yet (old-ward census needs an old->new
ward mapping post-merger) and no Google ratings run yet — those columns exist
but are NaN, and the app degrades gracefully.
"""

import argparse
import sys
import os
import ast
import math
import pickle

import numpy as np
import pandas as pd
import geopandas as gpd
import shapely

_ap = argparse.ArgumentParser()
_ap.add_argument('--region', choices=['HCMC', 'BD'], default='HCMC')
REGION = _ap.parse_args().region

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SCRIPT_DIR, 'data')
APP_DATA_DIR = os.path.join(SCRIPT_DIR, 'app_data') if REGION == 'HCMC' \
    else os.path.join(SCRIPT_DIR, 'app_data', 'BD')
MYPY_DIR = os.path.join(SCRIPT_DIR, 'myPy')

# per-region input files (schemas are identical by construction)
_SUF = '' if REGION == 'HCMC' else '_BD'
POIS_PKL = 'dfAllPOIs_1.pkl' if REGION == 'HCMC' else 'dfAllPOIs_BD.pkl'
HEX2KM_PKL = f'hexagonPOIs2km{_SUF}.pkl'
HEXPOLY_PKL = f'dfHexWithPolygon{_SUF}.pkl'
POST_SUBDIR = 'hexagons' if REGION == 'HCMC' else 'hexagons_BD'
RATINGS_CSV = 'poi_ratings.csv' if REGION == 'HCMC' else 'poi_ratings_BD.csv'
HAS_CENSUS = REGION == 'HCMC'

sys.path.insert(0, SCRIPT_DIR)   # enables: from utils.metrics import ...
sys.path.insert(0, MYPY_DIR)     # enables: import constants as const
import constants as const
from utils.metrics import add_all_composite_metrics

os.makedirs(APP_DATA_DIR, exist_ok=True)
print(f"=== Region: {REGION} -> {APP_DATA_DIR} ===")

# ---------------------------------------------------------------------------
# 1. Load raw data
# ---------------------------------------------------------------------------
print("Loading POI data...")
with open(os.path.join(DATA_DIR, POIS_PKL), 'rb') as f:
    dfAllPOIs = pickle.load(f)
poi_cols = [c for c in ['id2', 'poiCat', 'poiType', 'lat', 'long', 'Title', 'phuongxa', 'thanhphoquanhuyen']
            if c in dfAllPOIs.columns]
dfAllPOIs = dfAllPOIs[poi_cols].copy()
print(f"  {len(dfAllPOIs)} POIs")

print("Loading hexagon data...")
with open(os.path.join(DATA_DIR, HEX2KM_PKL), 'rb') as f:
    dfHex = pickle.load(f)
print(f"  {len(dfHex)} hexagons")

print("Loading hexagon geometries...")
with open(os.path.join(DATA_DIR, HEXPOLY_PKL), 'rb') as f:
    dfHexWithPolygon = pickle.load(f)
print(f"  {len(dfHexWithPolygon)} hexagons with polygons")

# ---------------------------------------------------------------------------
# 2. Build POI lookup (coords included for the reachability computation)
# ---------------------------------------------------------------------------
poi_lookup = (
    dfAllPOIs.set_index('id2')[['poiCat', 'poiType', 'lat', 'long']]
    .to_dict('index')
)

# ---------------------------------------------------------------------------
# 3. Compute POI counts per hexagon per category
# ---------------------------------------------------------------------------
CATEGORIES = [
    '01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC',
    '05_HANH_CHINH', '06_GIAO_THONG', '07_GIAI_TRI',
]
TRANSIT_TYPES = {'TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'}
SCHOOL_TYPES = {'TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'}

# Walk-time reachability (C7 time-range filter). Same estimation model the
# pipeline uses for numPOIsIn15MinWalk: straight-line × 1.35 detour @ 5 km/h,
# capped at the 2 km geofence. For each threshold we precompute, per hexagon and
# per category group, how many POIs are reachable on foot within that many
# minutes — so the Map Explorer can switch thresholds with no on-the-fly work.
WALK_MPS = 5000 / 3600
DETOUR = 1.35
GEOFENCE_M = 2000
REACH_THRESHOLDS_MIN = [5, 10, 15, 30]
REACH_MAX_S = [t * 60 for t in REACH_THRESHOLDS_MIN]
REACH_GROUPS = CATEGORIES + ['MAM_NON', 'TRUONG_HOC', 'GTCC', 'CHO_count', 'TAT_CA']


def _haversine_m(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


print("Computing POI counts per hexagon (this may take 1–2 minutes)...")
rows = []
for i, (_, hexRow) in enumerate(dfHex.iterrows()):
    if i % 2000 == 0:
        print(f"  {i}/{len(dfHex)}...")

    poi_ids = hexRow['poisWithin2km']
    if isinstance(poi_ids, str):
        try:
            poi_ids = ast.literal_eval(poi_ids)
        except Exception:
            poi_ids = []
    if not isinstance(poi_ids, list):
        poi_ids = []

    cat_counts = {cat: 0 for cat in CATEGORIES}
    mam_non = truong_hoc = gtcc = cho_count = 0
    reach = {g: [0] * len(REACH_THRESHOLDS_MIN) for g in REACH_GROUPS}
    hlat, hlon = float(hexRow['latitude']), float(hexRow['longitude'])

    for poi_id in poi_ids:
        info = poi_lookup.get(poi_id)
        if info is None:
            continue
        cat = info['poiCat']
        ptype = info['poiType']
        if cat in cat_counts:
            cat_counts[cat] += 1
        if ptype == 'TRUONG_MAM_NON':
            mam_non += 1
        if ptype in SCHOOL_TYPES:
            truong_hoc += 1
        if ptype in TRANSIT_TYPES:
            gtcc += 1
        if ptype == 'CHO':
            cho_count += 1

        # walk-time reachability buckets
        try:
            d = _haversine_m(hlat, hlon, float(info['lat']), float(info['long']))
        except (TypeError, ValueError):
            continue
        if d > GEOFENCE_M:
            continue
        tt = round(d * DETOUR / WALK_MPS)
        groups_hit = ['TAT_CA']
        if cat in cat_counts:
            groups_hit.append(cat)
        if ptype == 'TRUONG_MAM_NON':
            groups_hit.append('MAM_NON')
        if ptype in SCHOOL_TYPES:
            groups_hit.append('TRUONG_HOC')
        if ptype in TRANSIT_TYPES:
            groups_hit.append('GTCC')
        if ptype == 'CHO':
            groups_hit.append('CHO_count')
        for ti, max_s in enumerate(REACH_MAX_S):
            if tt <= max_s:
                for g in groups_hit:
                    reach[g][ti] += 1

    reach_cols = {
        f'{g}_reach_{t}min': reach[g][ti]
        for g in REACH_GROUPS
        for ti, t in enumerate(REACH_THRESHOLDS_MIN)
    }
    rows.append({
        'hexagon_id': hexRow['hexagon_id'],
        'ward': hexRow['ward'],
        'district': hexRow['district'],
        'latitude': hexRow['latitude'],
        'longitude': hexRow['longitude'],
        **cat_counts,
        'MAM_NON': mam_non,
        'TRUONG_HOC': truong_hoc,
        'GTCC': gtcc,
        'CHO_count': cho_count,
        'transit_desert': int(gtcc == 0),
        'TAT_CA': sum(cat_counts.values()),
        **reach_cols,
    })

dfHexMetrics = pd.DataFrame(rows)
dfHexMetrics['wardDistHex'] = dfHexMetrics['ward'] + ' - ' + dfHexMetrics['district']
_reach_col_names = [c for c in dfHexMetrics.columns if '_reach_' in c]
dfHexMetrics[_reach_col_names] = dfHexMetrics[_reach_col_names].astype('int16')
print(f"  Done: {len(dfHexMetrics)} hexagons "
      f"({len(_reach_col_names)} walk-time reachability columns)")

# ---------------------------------------------------------------------------
# 4. Process census demographics (regions with census data only)
# ---------------------------------------------------------------------------
if not HAS_CENSUS:
    print("Census: none for this region yet (old-ward census needs an old->new "
          "ward mapping post-merger) — demographic columns set to NaN.")
    for c in ('pct_elderly', 'pct_children', 'pct_working'):
        dfHexMetrics[c] = pd.NA
    dfWardCensus = None
else:
    print("Processing census data...")
    dfCensus = pd.read_csv(os.path.join(DATA_DIR, 'populationAge_v1.csv'))
    dfCensus['wardDistCensus'] = dfCensus['ward'] + ' - ' + dfCensus['district']

    grp = dfCensus.groupby('wardDistCensus')
    dfTotal = grp['total'].sum().rename('pop_total').reset_index()
    dfU10 = (dfCensus[dfCensus['ageLow'] < 10]
             .groupby('wardDistCensus')['total'].sum()
             .rename('pop_u10').reset_index())
    dfWork = (dfCensus[(dfCensus['ageLow'] >= 20) & (dfCensus['ageHigh'] <= 59)]
              .groupby('wardDistCensus')['total'].sum()
              .rename('pop_working').reset_index())
    dfO65 = (dfCensus[dfCensus['ageLow'] >= 65]
             .groupby('wardDistCensus')['total'].sum()
             .rename('pop_o65').reset_index())

    dfWardCensus = (dfTotal
                    .merge(dfU10, on='wardDistCensus', how='left')
                    .merge(dfWork, on='wardDistCensus', how='left')
                    .merge(dfO65, on='wardDistCensus', how='left'))
    dfWardCensus.fillna(0, inplace=True)
    safe_total = dfWardCensus['pop_total'].clip(lower=1)
    dfWardCensus['pct_elderly'] = (dfWardCensus['pop_o65'] / safe_total * 100).round(1)
    dfWardCensus['pct_children'] = (dfWardCensus['pop_u10'] / safe_total * 100).round(1)
    dfWardCensus['pct_working'] = (dfWardCensus['pop_working'] / safe_total * 100).round(1)
    print(f"  Census processed for {len(dfWardCensus)} wards")

    # 2025 population totals — official merger-resolution figures disaggregated
    # onto the old wards by 2019 weights (update_hcmc_census_2025.py). Aligns the
    # HCMC vintage with BD. Age percentages remain 2019 structure.
    p25_path = os.path.join(DATA_DIR, 'HCMC_ward_population_2025.csv')
    if os.path.exists(p25_path):
        p25 = pd.read_csv(p25_path)[['wardDistCensus', 'pop_2025_est']]
        dfWardCensus = dfWardCensus.merge(p25, on='wardDistCensus', how='left')
        dfWardCensus['pop_total_2019'] = dfWardCensus['pop_total']
        dfWardCensus['pop_total'] = dfWardCensus['pop_2025_est'].fillna(dfWardCensus['pop_total'])
        n = int(dfWardCensus['pop_2025_est'].notna().sum())
        print(f"  pop_total -> 2025 estimates for {n}/{len(dfWardCensus)} wards "
              f"(2019 kept as pop_total_2019)")

    # ---------------------------------------------------------------------------
    # 5. Join ward demographics to hexagon metrics
    # ---------------------------------------------------------------------------
    print("Joining ward demographics to hexagons...")
    dfHexMetrics['_wardDistCensus'] = dfHexMetrics['wardDistHex'].map(const.wardMappingHex2Census)
    ward_demo = dfWardCensus[['wardDistCensus', 'pct_elderly', 'pct_children', 'pct_working']]
    dfHexMetrics = dfHexMetrics.merge(
        ward_demo,
        left_on='_wardDistCensus', right_on='wardDistCensus',
        how='left',
    ).drop(columns=['_wardDistCensus', 'wardDistCensus'], errors='ignore')
    matched = dfHexMetrics['pct_elderly'].notna().sum()
    print(f"  {matched}/{len(dfHexMetrics)} hexagons matched to census demographics")

# ---------------------------------------------------------------------------
# 6. Compute composite metrics at hexagon level
# ---------------------------------------------------------------------------
print("Computing composite metrics for hexagons...")
dfHexMetrics = add_all_composite_metrics(dfHexMetrics)
print("  Added: score_15min_city, score_poi_diversity, ratio_healthcare_elderly, ratio_school_child")

# ---------------------------------------------------------------------------
# 6b. Join travel-time metrics if postprocessing has been run
# ---------------------------------------------------------------------------
POST_DIR = os.path.join(SCRIPT_DIR, 'outputs', 'postprocessing', POST_SUBDIR)
TRAVEL_FILES = {
    'avgTimeTo2kmPOIs':   'dfAvgTimeHex2PoiCatInCols.csv',
    'minTimeTo2kmPOIs':   'dfMinTimeHex2PoiCatInCols.csv',
    'numPOIsIn15MinWalk': 'dfNum15MinPOIsByCatInCols.csv',
}
CAT_COLS = CATEGORIES + ['TAT_CA', 'MAM_NON', 'TRUONG_HOC', 'GTCC']

for metric_key, filename in TRAVEL_FILES.items():
    fpath = os.path.join(POST_DIR, filename)
    if not os.path.exists(fpath):
        print(f"  {metric_key}: not found (run bash run_travel_times.sh to compute)")
        continue
    print(f"  Loading {metric_key}...")
    dfMetric = pd.read_csv(fpath)
    # Rename category columns → {cat}_{metric_key} to avoid collision with 2km counts
    rename_map = {c: f'{c}_{metric_key}' for c in CAT_COLS if c in dfMetric.columns}
    dfMetric.rename(columns=rename_map, inplace=True)
    keep = ['hexId'] + [v for v in rename_map.values() if v in dfMetric.columns]
    dfHexMetrics = dfHexMetrics.merge(
        dfMetric[keep], left_on='hexagon_id', right_on='hexId', how='left'
    ).drop(columns=['hexId'], errors='ignore')
    n_filled = dfHexMetrics[list(rename_map.values())[0]].notna().sum() if rename_map else 0
    print(f"    {metric_key}: {n_filled:,}/{len(dfHexMetrics):,} hexagons")
    # POI counts with no data = 0 (no walkable POIs); time with no data = NaN (no POIs nearby)
    if metric_key == 'numPOIsIn15MinWalk':
        for col in rename_map.values():
            dfHexMetrics[col] = dfHexMetrics[col].fillna(0)

# ---------------------------------------------------------------------------
# 7. Join hexagon metrics with polygon geometries
# ---------------------------------------------------------------------------
print("Joining with hexagon geometries...")
if 'geometry' in dfHexWithPolygon.columns:
    geom_col = dfHexWithPolygon[['hexagon_id', 'geometry']]
    merged = dfHexMetrics.merge(geom_col, on='hexagon_id', how='left')
    gdfHex = gpd.GeoDataFrame(merged, geometry='geometry', crs='EPSG:4326')
else:
    gdfHex = gpd.GeoDataFrame(
        dfHexMetrics,
        geometry=gpd.points_from_xy(dfHexMetrics['longitude'], dfHexMetrics['latitude']),
        crs='EPSG:4326',
    )

before = len(gdfHex)
gdfHex = gdfHex[gdfHex['geometry'].notna()].copy()
print(f"  {len(gdfHex)} hexagons with valid geometry (dropped {before - len(gdfHex)})")

# Round polygon coordinates to 5 decimals (~1 m). Adjacent hexes share the same
# rounding grid so no gaps/overlaps appear, but the GeoJSON the map ships to the
# browser shrinks ~20% → faster parse + redraw (the choropleth is the heavy layer).
gdfHex['geometry'] = shapely.transform(gdfHex['geometry'].values, lambda c: np.round(c, 5))
print("  Rounded hexagon geometry to 5 decimals (smaller GeoJSON payload)")

# ---------------------------------------------------------------------------
# 8. Save hex metrics GeoDataFrame
# ---------------------------------------------------------------------------
hex_path = os.path.join(APP_DATA_DIR, 'hex_metrics.pkl')
with open(hex_path, 'wb') as f:
    pickle.dump(gdfHex, f)
print(f"Saved: app_data/hex_metrics.pkl ({len(gdfHex)} hexagons, "
      f"{os.path.getsize(hex_path) // 1024}KB)")

# ---------------------------------------------------------------------------
# 8b. Join Google review ratings (if the scraper has produced them)
#     data/poi_ratings.csv comes from data_acquisition/scrape_ratings/.
#     Missing/un-scraped POIs keep NaN ratings — that is expected.
# ---------------------------------------------------------------------------
ratings_path = os.path.join(DATA_DIR, RATINGS_CSV)
if os.path.exists(ratings_path):
    dfRatings = pd.read_csv(ratings_path)
    dfRatings = dfRatings[['id2', 'rating', 'n_reviews']].copy()
    dfRatings['rating'] = pd.to_numeric(dfRatings['rating'], errors='coerce')
    dfRatings['n_reviews'] = pd.to_numeric(dfRatings['n_reviews'], errors='coerce')
    # one row per id2 (keep the most-reviewed if duplicates from re-runs)
    dfRatings = (dfRatings.sort_values('n_reviews', na_position='first')
                          .drop_duplicates('id2', keep='last'))
    dfAllPOIs = dfAllPOIs.merge(dfRatings, on='id2', how='left')
    n_rated = int(dfAllPOIs['rating'].notna().sum())
    print(f"  Joined ratings: {n_rated:,}/{len(dfAllPOIs):,} POIs have a Google rating")
else:
    dfAllPOIs['rating'] = pd.NA
    dfAllPOIs['n_reviews'] = pd.NA
    print("  No data/poi_ratings.csv yet — POIs saved without ratings "
          "(run the Puppeteer scraper to populate them).")

# ---------------------------------------------------------------------------
# 9. Save POI data
# ---------------------------------------------------------------------------
poi_path = os.path.join(APP_DATA_DIR, 'pois.pkl')
dfAllPOIs.to_pickle(poi_path)
print(f"Saved: app_data/pois.pkl")

# ---------------------------------------------------------------------------
# 10. Build ward-level accessibility metrics
# ---------------------------------------------------------------------------
print("Building ward-level metrics...")
METRIC_COLS = CATEGORIES + ['MAM_NON', 'TRUONG_HOC', 'GTCC', 'CHO_count', 'transit_desert', 'TAT_CA']

dfWardMetrics = (dfHexMetrics
                 .groupby('wardDistHex')[METRIC_COLS]
                 .mean()
                 .round(2)
                 .reset_index())

if dfWardCensus is not None:
    dfWardMetrics['wardDistCensus'] = dfWardMetrics['wardDistHex'].map(const.wardMappingHex2Census)
    dfWardFull = dfWardMetrics.merge(dfWardCensus, on='wardDistCensus', how='left')
else:
    dfWardFull = dfWardMetrics.copy()
    for c in ('pop_total', 'pct_elderly', 'pct_children', 'pct_working'):
        dfWardFull[c] = pd.NA
    # BD ward population: official 2025 merger-resolution figures per NEW ward
    # (data_acquisition/fetch_bd_ward_population.py). Age structure has no
    # per-ward source yet, so pct_* stay NaN. Vintage differs from HCMC (2019).
    bd_pop_path = os.path.join(DATA_DIR, 'BD_new_ward_population.csv')
    if os.path.exists(bd_pop_path):
        dfBDPop = pd.read_csv(bd_pop_path)
        pop_map = dict(zip(dfBDPop['new_ward'],
                           dfBDPop['pop_resolution'].fillna(dfBDPop['pop_2019_mapped'])))
        dfWardFull['pop_total'] = (dfWardFull['wardDistHex']
                                   .str.split(' - ').str[0].map(pop_map))
        n = dfWardFull['pop_total'].notna().sum()
        print(f"  BD ward population joined: {n}/{len(dfWardFull)} wards "
              f"(official 2025 resolution figures)")

# ---------------------------------------------------------------------------
# 11. Compute composite metrics at ward level
# ---------------------------------------------------------------------------
print("Computing composite metrics for wards...")
dfWardFull = add_all_composite_metrics(dfWardFull)
print("  Added composite metrics to wards")

# ---------------------------------------------------------------------------
# 12. Save ward metrics
# ---------------------------------------------------------------------------
ward_path = os.path.join(APP_DATA_DIR, 'ward_metrics.csv')
dfWardFull.to_csv(ward_path, index=False)
print(f"Saved: app_data/ward_metrics.csv ({len(dfWardFull)} wards)")

print("\nAll done! Run the app with:")
print("  streamlit run streamlit_app.py")
