"""
POI recommendation by cluster (H3 parent cells) using Google review ratings.

The app's hexagons are H3 resolution 8 (~460 m edge). H3 cells nest hierarchically,
so we aggregate POIs into larger **parent cells** to form "clusters", then pick the
best-rated POI per category within each cluster.

Resolution → approximate cluster size (edge length / children of res 8):
    res 7  ≈ 1.2 km edge   (~7 res-8 hexes)      "neighbourhood"
    res 6  ≈ 3.2 km edge   (~49 res-8 hexes)     "district-ish"
    res 5  ≈ 8.5 km edge   (~343 res-8 hexes)    "city-zone"

All functions are pure; the Streamlit page wraps them in @st.cache_data.
"""
import h3
import pandas as pd

# Cluster resolution options surfaced in the UI (label → H3 resolution).
CLUSTER_RESOLUTIONS = {
    'Neighbourhood (~1.2 km)': 7,
    'District (~3.2 km)':      6,
    'City-zone (~8.5 km)':     5,
}


def assign_parent_cells(df_pois: pd.DataFrame, resolution: int) -> pd.Series:
    """Return the H3 cell index (string) at `resolution` for each POI row."""
    return df_pois.apply(
        lambda r: h3.latlng_to_cell(float(r['lat']), float(r['long']), resolution),
        axis=1,
    )


def best_poi_per_category(
    df_pois: pd.DataFrame,
    resolution: int,
    min_reviews: int = 0,
) -> pd.DataFrame:
    """
    For each (cluster cell, POI category) pick the highest-rated POI.

    Only POIs with a non-null rating (and >= min_reviews) are considered.
    Tie-break on review count, then name.

    Returns columns:
        cell, poiCat, id2, Title, rating, n_reviews, lat, long, poiType
    """
    needed = {'rating', 'n_reviews', 'lat', 'long', 'poiCat', 'Title', 'id2'}
    if not needed.issubset(df_pois.columns):
        return pd.DataFrame()

    work = df_pois.copy()
    work['rating'] = pd.to_numeric(work['rating'], errors='coerce')
    work['n_reviews'] = pd.to_numeric(work['n_reviews'], errors='coerce').fillna(0)
    work = work[work['rating'].notna()]
    if min_reviews > 0:
        work = work[work['n_reviews'] >= min_reviews]
    if len(work) == 0:
        return pd.DataFrame()

    work['cell'] = assign_parent_cells(work, resolution)

    # Highest rating, then most reviews, then name for determinism.
    # drop_duplicates keeps the first *whole row* per (cell, category) — unlike
    # groupby().first(), which would mix values across rows column-by-column.
    work = work.sort_values(
        ['rating', 'n_reviews', 'Title'], ascending=[False, False, True]
    )
    best = work.drop_duplicates(['cell', 'poiCat'], keep='first')

    keep = ['cell', 'poiCat', 'id2', 'Title', 'rating', 'n_reviews', 'lat', 'long', 'poiType']
    return best[[c for c in keep if c in best.columns]].reset_index(drop=True)


def cell_boundary_latlng(cell: str) -> list:
    """Return the hexagon boundary as [[lat, lon], ...] for folium."""
    return [[lat, lon] for (lat, lon) in h3.cell_to_boundary(cell)]


def cell_center_latlng(cell: str) -> tuple:
    """Return (lat, lon) of the cluster cell centre."""
    lat, lon = h3.cell_to_latlng(cell)
    return lat, lon


def cluster_summary(best_df: pd.DataFrame) -> pd.DataFrame:
    """
    One row per cluster cell: how many categories covered + mean best-rating.
    Used to colour the cluster polygons.
    """
    if len(best_df) == 0:
        return pd.DataFrame()
    g = best_df.groupby('cell').agg(
        n_categories=('poiCat', 'nunique'),
        avg_best_rating=('rating', 'mean'),
        total_reviews=('n_reviews', 'sum'),
    ).reset_index()
    g['avg_best_rating'] = g['avg_best_rating'].round(2)
    return g
