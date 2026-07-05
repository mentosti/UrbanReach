"""Recommendations — best-rated POI per category within each cluster (H3 parent cells)."""

import branca.colormap as cm
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from utils.data_loader import load_pois, is_app_data_ready, region_selector, REGION_CENTER
from utils.map_builder import build_base_map
from utils.constants_app import CAT_NAMES_EN, CATEGORY_ORDER
from utils.recommend import (
    CLUSTER_RESOLUTIONS,
    best_poi_per_category,
    cell_boundary_latlng,
    cell_center_latlng,
    cluster_summary,
)

st.set_page_config(page_title="Recommendations — UrbanReach", layout="wide")
st.title("POI Recommendations by Cluster")
REGION = region_selector()
_center, _zoom = REGION_CENTER.get(REGION, (None, None))
st.caption(
    "Hexagons are grouped into larger **clusters** (H3 parent cells); within each cluster "
    "we surface the **highest-rated POI per category** from Google review ratings."
)

if not is_app_data_ready(REGION):
    st.error("No app data for this region yet — run `bash run_gen.sh` (TP.HCM) or `python generate_app_data.py --region BD` (Bình Dương).")
    st.stop()

df_pois = load_pois(REGION)
if df_pois is None:
    st.error("Could not load POI data.")
    st.stop()

# ---------------------------------------------------------------------------
# Ratings availability gate
# ---------------------------------------------------------------------------
has_ratings = 'rating' in df_pois.columns and pd.to_numeric(
    df_pois['rating'], errors='coerce'
).notna().any()

if not has_ratings:
    st.info(
        "**No Google ratings yet.** This page lights up once POI ratings are scraped.\n\n"
        "1. `python data_acquisition/export_pois_for_rating.py --districts \"Quận 1,Quận 3\"`\n"
        "2. In `data_acquisition/scrape_ratings/`: `npm install` then `node scrape_ratings.js`\n"
        "3. `bash run_gen.sh` to merge the ratings in.\n\n"
        "See `data_acquisition/scrape_ratings/README.md`."
    )
    st.stop()

n_rated = int(pd.to_numeric(df_pois['rating'], errors='coerce').notna().sum())

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Cluster Settings")

    res_label = st.selectbox("Cluster size", list(CLUSTER_RESOLUTIONS.keys()), index=1)
    resolution = CLUSTER_RESOLUTIONS[res_label]

    min_reviews = st.slider(
        "Min. reviews to qualify", 0, 200, 10, step=5,
        help="Ignore POIs with fewer than this many reviews (filters noisy 5★/1-review places).",
    )

    st.divider()
    st.caption(f"{n_rated:,} POIs have a Google rating.")


# ---------------------------------------------------------------------------
# Compute (cached)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Building clusters…")
def _best(REGION: str, resolution: int, min_reviews: int) -> pd.DataFrame:
    return best_poi_per_category(load_pois(REGION), resolution, min_reviews)


best_df = _best(REGION, resolution, min_reviews)

if len(best_df) == 0:
    st.warning("No POIs meet the current filter. Lower the **min. reviews** threshold.")
    st.stop()

# Category selector limited to what actually has recommendations
cats_present = [c for c in CATEGORY_ORDER if c in set(best_df['poiCat'])]
with st.sidebar:
    cat_label = st.selectbox(
        "Category to map",
        [CAT_NAMES_EN.get(c, c) for c in cats_present],
        index=0,
    )
cat_key = next(c for c in cats_present if CAT_NAMES_EN.get(c, c) == cat_label)

cat_best = best_df[best_df['poiCat'] == cat_key].copy()
summ = cluster_summary(best_df)

# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
k1.metric("Clusters", f"{best_df['cell'].nunique():,}")
k2.metric("Rated POIs in view", f"{n_rated:,}")
k3.metric(f"Clusters with {cat_label}", f"{cat_best['cell'].nunique():,}")
k4.metric(f"Best {cat_label} rating", f"{cat_best['rating'].max():.1f} ★" if len(cat_best) else "—")

st.divider()

map_col, detail_col = st.columns([3, 2], gap="medium")

# ---------------------------------------------------------------------------
# Map: cluster polygons coloured by best rating for the selected category
# ---------------------------------------------------------------------------
rating_scale = cm.LinearColormap(
    ['#d73027', '#fee08b', '#1a9850'], vmin=2.5, vmax=5.0, caption=f"Best {cat_label} rating"
)


@st.fragment
def _map_section(cat_best: pd.DataFrame, cat_label: str):
    m = build_base_map(center=_center, zoom=_zoom, online=bool(REGION))

    for _, r in cat_best.iterrows():
        rating = float(r['rating'])
        boundary = cell_boundary_latlng(r['cell'])
        folium.Polygon(
            locations=boundary,
            color='#555', weight=1,
            fill=True, fill_color=rating_scale(rating), fill_opacity=0.55,
            tooltip=folium.Tooltip(
                f"<b>{cat_label}</b><br>{r['Title']}<br>"
                f"★ {rating:.1f} ({int(r['n_reviews'])} reviews)"
            ),
        ).add_to(m)
        # marker at the actual best POI
        folium.CircleMarker(
            location=[float(r['lat']), float(r['long'])],
            radius=4, color='#222', weight=1,
            fill=True, fill_color='#fff', fill_opacity=0.9,
            popup=folium.Popup(
                f"<b>{r['Title']}</b><br>{cat_label}<br>★ {rating:.1f} "
                f"({int(r['n_reviews'])} reviews)", max_width=260,
            ),
        ).add_to(m)

    rating_scale.add_to(m)
    st_folium(m, width="100%", height=560, key="rec_map", returned_objects=[])


with map_col:
    _map_section(cat_best, cat_label)

# ---------------------------------------------------------------------------
# Detail: pick a cluster → best POI across ALL categories
# ---------------------------------------------------------------------------
with detail_col:
    st.subheader("Cluster detail")

    # Build readable cluster labels (centre coords + #categories)
    cluster_cells = summ.sort_values('n_categories', ascending=False)['cell'].tolist()

    def _clabel(cell):
        lat, lon = cell_center_latlng(cell)
        nc = int(summ.loc[summ['cell'] == cell, 'n_categories'].iloc[0])
        return f"{lat:.3f}, {lon:.3f}  ({nc} categories)"

    sel_cell = st.selectbox(
        "Cluster (by centre)", cluster_cells, format_func=_clabel,
    )

    detail = (best_df[best_df['cell'] == sel_cell]
              .assign(Category=lambda d: d['poiCat'].map(lambda c: CAT_NAMES_EN.get(c, c)))
              .sort_values('rating', ascending=False))
    show = detail[['Category', 'Title', 'rating', 'n_reviews']].rename(
        columns={'Title': 'Best POI', 'rating': '★', 'n_reviews': 'Reviews'}
    )
    st.dataframe(show, use_container_width=True, hide_index=True, height=360)

    st.download_button(
        "Download all recommendations (CSV)",
        best_df.assign(
            Category=best_df['poiCat'].map(lambda c: CAT_NAMES_EN.get(c, c))
        ).to_csv(index=False).encode('utf-8-sig'),
        file_name=f"recommendations_res{resolution}.csv",
        mime="text/csv",
    )

st.caption(
    "Ratings sourced from Google review knowledge panels (demo scope: scraped districts only). "
    "Clusters with no qualifying POI for a category are omitted from that category's map."
)
