"""
Composite metric computations (Phase 2).

Phase 1: only numPOIsIn2km is available (no VietMap API data yet).
Phase 2: these functions will be called once VietMap travel time data exists.
"""

import numpy as np
import pandas as pd

# Category weights for the 15-Minute City composite score
CATEGORY_WEIGHTS = {
    '03_Y_TE':       0.25,
    '04_GIAO_DUC':   0.20,
    '06_GIAO_THONG': 0.20,
    '01_MUA_SAM':    0.15,
    '02_TAI_CHINH':  0.10,
    '05_HANH_CHINH': 0.05,
    '07_GIAI_TRI':   0.05,
}


def _minmax_normalize(series: pd.Series) -> pd.Series:
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series([0.5] * len(series), index=series.index)
    return (series - mn) / (mx - mn)


def compute_15min_city_score(df: pd.DataFrame) -> pd.Series:
    """
    Weighted average of normalized POI counts across 7 categories.
    Returns a 0–100 score per hexagon/ward row.
    """
    weighted_sum = pd.Series(0.0, index=df.index)
    for cat, weight in CATEGORY_WEIGHTS.items():
        if cat in df.columns:
            weighted_sum += weight * _minmax_normalize(df[cat])
    return (weighted_sum * 100).round(1)


def compute_poi_diversity(df: pd.DataFrame) -> pd.Series:
    """
    Shannon entropy across 7 POI categories within the access zone.
    Higher = more balanced access across life needs.
    """
    cats = list(CATEGORY_WEIGHTS.keys())
    available = [c for c in cats if c in df.columns]
    counts = df[available].clip(lower=0)
    totals = counts.sum(axis=1).clip(lower=1)
    proportions = counts.div(totals, axis=0)
    # H = -sum(p * log(p)), using 0 * log(0) = 0 convention
    entropy = -(proportions * proportions.apply(np.log).where(proportions > 0, 0)).sum(axis=1)
    return entropy.round(3)


def compute_healthcare_elderly_ratio(df: pd.DataFrame) -> pd.Series:
    """
    Healthcare POI count / elderly share. Lower = elderly vulnerability hotspot.
    Requires columns '03_Y_TE' and 'pct_elderly'.
    """
    if '03_Y_TE' not in df.columns or 'pct_elderly' not in df.columns:
        return pd.Series([np.nan] * len(df), index=df.index)
    safe_elderly = df['pct_elderly'].clip(lower=0.1)
    return (df['03_Y_TE'] / safe_elderly).round(3)


def compute_school_child_ratio(df: pd.DataFrame) -> pd.Series:
    """
    (Kindergartens + K-12 schools) / children share. Lower = education desert.
    Requires 'MAM_NON', 'TRUONG_HOC', and 'pct_children'.
    """
    if 'MAM_NON' not in df.columns or 'TRUONG_HOC' not in df.columns or 'pct_children' not in df.columns:
        return pd.Series([np.nan] * len(df), index=df.index)
    school_count = df['MAM_NON'] + df['TRUONG_HOC']
    safe_children = df['pct_children'].clip(lower=0.1)
    return (school_count / safe_children).round(3)


def add_all_composite_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Add all Phase 2 composite metrics to a copy of df."""
    out = df.copy()
    out['score_15min_city'] = compute_15min_city_score(df)
    out['score_poi_diversity'] = compute_poi_diversity(df)
    out['ratio_healthcare_elderly'] = compute_healthcare_elderly_ratio(df)
    out['ratio_school_child'] = compute_school_child_ratio(df)
    return out
