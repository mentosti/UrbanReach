"""Underserved zone detection via spatial clustering (government planning use case).

Workflow:
  1. classify_underserved() — flag hexagons in the "bad" tail of a metric
  2. cluster_underserved()  — DBSCAN on lat/lon to find contiguous clusters
  3. summarize_zones()      — aggregate zone stats + service gap analysis
"""

import numpy as np
import pandas as pd

from utils.constants_app import HEX_AREA_KM2

# 12 categorical colours that cycle for zone IDs
ZONE_PALETTE = [
    '#d73027', '#4575b4', '#1a9850', '#762a83', '#e08214',
    '#543005', '#c51b7d', '#8c510a', '#01665e', '#bf812d',
    '#35978f', '#4e79a7',
]

# Metric sub-keys where a HIGHER value means WORSE access (travel times)
_HIGH_IS_BAD = frozenset({'avgTimeTo2kmPOIs', 'minTimeTo2kmPOIs'})

# Core categories used for gap analysis
CORE_CATS = {
    '03_Y_TE':       'Healthcare',
    '04_GIAO_DUC':   'Education',
    '06_GIAO_THONG': 'Transit',
    '01_MUA_SAM':    'Shopping',
    '02_TAI_CHINH':  'Finance',
}


def is_high_bad(metric_col: str) -> bool:
    """Return True if larger values of this metric mean worse access."""
    return any(k in metric_col for k in _HIGH_IS_BAD)


def _nonblank(series: pd.Series) -> pd.Series:
    """District value-counts over non-empty entries, descending by frequency."""
    return series[series.astype(str).str.strip() != ''].value_counts()


def _district_primary(series: pd.Series) -> str:
    """The single most common (plurality) non-blank district in the zone."""
    vc = _nonblank(series)
    return vc.index[0] if len(vc) else ''


def _district_label(series: pd.Series, top_n: int = 3) -> str:
    """Composite label for a zone: the top districts by hex share, then '+N' for
    the remainder. A large zone can straddle several districts, so labelling it by
    the single mode (as the old code did) hid that it spanned many."""
    vc = _nonblank(series)
    names = list(vc.index)
    if not names:
        return '—'
    label = ', '.join(names[:top_n])
    extra = len(names) - top_n
    return f'{label} +{extra}' if extra > 0 else label


def classify_underserved(
    gdf: pd.DataFrame,
    metric_col: str,
    threshold_pct: int = 20,
) -> pd.Series:
    """
    Return a boolean Series marking hexagons in the 'bad' tail.

    For travel-time metrics (is_high_bad): flags the top threshold_pct%.
    For count/score metrics: flags the bottom threshold_pct%.
    """
    if metric_col not in gdf.columns:
        return pd.Series(False, index=gdf.index)
    vals = gdf[metric_col].fillna(gdf[metric_col].median())
    if is_high_bad(metric_col):
        thr = float(vals.quantile(1.0 - threshold_pct / 100))
        return vals >= thr
    else:
        thr = float(vals.quantile(threshold_pct / 100))
        return vals <= thr


def cluster_underserved(
    gdf: pd.DataFrame,
    flag_col: str = 'is_underserved',
    eps_m: float = 450.0,
    min_hex: int = 2,
) -> pd.Series:
    """
    DBSCAN spatial clustering of flagged hexagons using haversine distance.

    eps_m:   max centre-to-centre distance to be treated as adjacent.
             The grid is H3 resolution 9 — adjacent hex centres are ~374 m apart
             (measured), so 450 m links touching hexes with a projection-variance
             buffer while staying below the ~748 m two-cell gap. (Was 900 m, a
             leftover from the mistaken res-8 assumption where centres are ~800 m;
             on this grid the practical difference is tiny — ~1 zone.)
    min_hex: clusters smaller than this are discarded (zone_id stays 0).

    Returns an int Series: 0 = not in any zone, 1..N = zone IDs.
    Zones numbered 1..N in descending hex-count order (zone 1 = largest).
    """
    from sklearn.cluster import DBSCAN  # lazy import — sklearn not needed at app load

    zone_ids = pd.Series(0, index=gdf.index, dtype=int)
    flagged = gdf[gdf[flag_col]]

    if len(flagged) == 0:
        return zone_ids
    if len(flagged) == 1:
        if min_hex <= 1:
            zone_ids.loc[flagged.index[0]] = 1
        return zone_ids

    coords = np.radians(flagged[['latitude', 'longitude']].values)
    raw_labels = DBSCAN(
        eps=eps_m / 6_371_000,
        min_samples=1,
        metric='haversine',
        algorithm='ball_tree',
    ).fit_predict(coords)

    counts = pd.Series(raw_labels).value_counts()
    valid = [lab for lab in counts.index if lab >= 0 and counts[lab] >= min_hex]
    valid_sorted = sorted(valid, key=lambda l: -counts[l])  # largest → zone 1
    remap = {lab: i + 1 for i, lab in enumerate(valid_sorted)}

    for i, idx in enumerate(flagged.index):
        raw = raw_labels[i]
        if raw in remap:
            zone_ids.loc[idx] = remap[raw]

    return zone_ids


def summarize_zones(gdf: pd.DataFrame, metric_col: str) -> pd.DataFrame:
    """
    Return a per-zone summary DataFrame.

    Columns always present:
      Zone, zone_id, hex_count, area_km2, center_lat, center_lon
    District columns (when 'district' is in gdf):
      District (composite "A, B, C +N" of all districts the zone touches, by share),
      district_primary (the single plurality district), n_districts (distinct count)
    Optional (when metric_col is in gdf):
      avg_metric, worst_metric
    Gap columns (when core categories present):
      'Healthcare gap (%)', 'Education gap (%)', etc.
      Positive = zone average is X% below city median (higher = worse gap).
    """
    zones = gdf[gdf['zone_id'] > 0].copy()
    if len(zones) == 0:
        return pd.DataFrame()

    agg = zones.groupby('zone_id').agg(
        hex_count=('zone_id', 'count'),
        center_lat=('latitude', 'mean'),
        center_lon=('longitude', 'mean'),
    )

    if metric_col in zones.columns:
        agg['avg_metric'] = zones.groupby('zone_id')[metric_col].mean()
        if is_high_bad(metric_col):
            agg['worst_metric'] = zones.groupby('zone_id')[metric_col].max()
        else:
            agg['worst_metric'] = zones.groupby('zone_id')[metric_col].min()

    for col, name in CORE_CATS.items():
        if col in gdf.columns:
            city_mean = float(gdf[col].mean())  # mean avoids 0-baseline when median=0
            zone_avg = zones.groupby('zone_id')[col].mean()
            gap = ((city_mean - zone_avg) / max(city_mean, 0.01) * 100).clip(lower=0)
            agg[f'{name} gap (%)'] = gap.round(0).astype(int)

    if 'district' in zones.columns:
        grp_d = zones.groupby('zone_id')['district']
        agg['District'] = grp_d.agg(_district_label)          # "A, B, C +N" (all districts)
        agg['district_primary'] = grp_d.agg(_district_primary)  # plurality district (single name)
        agg['n_districts'] = grp_d.agg(lambda s: int(len(_nonblank(s))))

    agg = agg.reset_index()
    agg['area_km2'] = (agg['hex_count'] * HEX_AREA_KM2).round(1)
    agg.insert(0, 'Zone', 'Zone ' + agg['zone_id'].astype(str))

    return agg.sort_values('zone_id').reset_index(drop=True)
