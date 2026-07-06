"""Map Explorer — interactive hexagon choropleth with POI overlays."""

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium
from folium import LayerControl

from utils.data_loader import (load_hex_metrics, load_pois, load_ward_metrics,
                               is_app_data_ready, region_selector, REGION_CENTER)
from utils.map_builder import (
    _minmax_scale,
    build_base_map, build_hex_choropleth, build_poi_layer, add_colorbar,
    build_bivariate_choropleth, build_bivariate_legend, BIVARIATE_COLORS,
)
from utils.constants_app import (
    CAT_NAMES_EN, CATEGORY_ORDER, METRIC_NAMES, FUTURE_METRICS,
    COMPOSITE_METRIC_NAMES, DEMO_OPTIONS, CAT_TO_TYPES,
    REACH_METRIC_KEY, REACH_METRIC_LABEL, REACH_THRESHOLDS_MIN, REACH_DEFAULT_MIN,
)

st.set_page_config(page_title="Map Explorer — UrbanReach", layout="wide")
st.title("Map Explorer")
REGION = region_selector()

# ---------------------------------------------------------------------------
# Cached helpers — expensive work lives here, not in the render path
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner=False)
def _hex_geojson_cached(REGION: str, col: str, show_desert: bool) -> str:
    """Cache GDF→GeoJSON serialization (16k hexagon polygons).
    Keyed by (col, show_desert): only a metric/filter change is a cache miss.
    """
    gdf = load_hex_metrics(REGION)
    work = gdf[gdf['geometry'].notna()].copy()
    if show_desert and col in work.columns:
        thr = float(work[col].quantile(0.2))
        work = work[work[col] <= thr]
    if len(work) == 0 or col not in work.columns:
        return '{"type":"FeatureCollection","features":[]}'
    work['_scaled'] = _minmax_scale(work[col]).values
    keep = ['geometry', 'hexagon_id', 'wardDistHex', col, '_scaled']
    return work[[c for c in keep if c in work.columns]].to_json()


@st.cache_data(show_spinner=False)
def _bivariate_geojson_cached(REGION: str, access_col: str, demo_col: str) -> str:
    """Cache bivariate GeoJSON per (access_col, demo_col) pair."""
    gdf = load_hex_metrics(REGION)
    work = gdf[gdf['geometry'].notna()].copy()
    if access_col not in work.columns or demo_col not in work.columns:
        return '{"type":"FeatureCollection","features":[]}'
    access_vals = work[access_col].fillna(work[access_col].median())
    demo_vals = work[demo_col].fillna(work[demo_col].median())
    try:
        work['_abin'] = pd.qcut(access_vals, q=3, labels=[1, 2, 3], duplicates='drop').astype(int)
        work['_dbin'] = pd.qcut(demo_vals, q=3, labels=[1, 2, 3], duplicates='drop').astype(int)
    except ValueError:
        work['_abin'] = 2
        work['_dbin'] = 2
    work['_color'] = work.apply(
        lambda r: BIVARIATE_COLORS.get((int(r['_abin']), int(r['_dbin'])), '#e8e8e8'), axis=1
    )
    keep = ['geometry', 'hexagon_id', 'wardDistHex', access_col, demo_col, '_color']
    return work[[c for c in keep if c in work.columns]].to_json()


@st.cache_data(show_spinner=False)
def _hex_coords(REGION: str) -> pd.DataFrame:
    """Lightweight coords table for click-to-hex lookup (no geometry column)."""
    gdf = load_hex_metrics(REGION)
    return gdf[['hexagon_id', 'latitude', 'longitude', 'wardDistHex']].copy()


def _build_map(
    region: str, view_mode: str, column: str, display_label: str,
    show_desert: bool, show_pois: bool, cat_key: str, cat_label: str,
    access_col: str, demo_biv_col, access_label_sel: str, demo_biv_label_str: str,
):
    """Assemble the complete folium map for the current controls.

    NOTE: built fresh on every fragment run (not cached). st_folium re-injects the
    map's <script> into the iframe on each rerun and requires unique element IDs, so a
    cached/reused map object triggers a JS "identifier already declared" collision and
    breaks the map. The expensive per-interaction redraw is therefore inherent to
    st_folium; the heavy GeoJSON is kept small (5-decimal coords) to blunt its cost,
    and only this fragment reruns on a click (the sidebar stays put).
    """
    center, zoom = REGION_CENTER.get(region, (None, None))
    m = build_base_map(center=center, zoom=zoom, online=bool(region))

    if view_mode == "Accessibility":
        cached_json = _hex_geojson_cached(region, column, show_desert)
        hex_layer, colormap = build_hex_choropleth(
            None, column, display_label, geojson_str=cached_json
        )
        hex_layer.add_to(m)
        if colormap is not None:
            add_colorbar(m, colormap, display_label)
    elif demo_biv_col:
        cached_json = _bivariate_geojson_cached(region, access_col, demo_biv_col)
        biv_layer = build_bivariate_choropleth(
            None, access_col, demo_biv_col, access_label_sel, demo_biv_label_str,
            geojson_str=cached_json,
        )
        biv_layer.add_to(m)
        build_bivariate_legend(m, access_label_sel, demo_biv_label_str)

    if show_pois:
        build_poi_layer(load_pois(region), cat_key, cat_label).add_to(m)

    LayerControl(collapsed=False).add_to(m)
    return m


# ---------------------------------------------------------------------------
# Data check
# ---------------------------------------------------------------------------
if not is_app_data_ready(REGION):
    st.error("No app data for this region yet — run `bash run_gen.sh` (TP.HCM) or `python generate_app_data.py --region BD` (Bình Dương).")
    st.stop()

gdf_hex = load_hex_metrics(REGION)

if gdf_hex is None:
    st.error("Could not load app data. Run `bash run_gen.sh`.")
    st.stop()

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Map Controls")

    view_mode = st.radio(
        "View mode",
        ["Accessibility", "Bivariate"],
        index=0,
        help=(
            "**Accessibility**: single-metric choropleth.\n\n"
            "**Bivariate**: accessibility × demographic to find vulnerable hotspots."
        ),
    )
    st.divider()

    cat_options = {CAT_NAMES_EN[k]: k for k in CATEGORY_ORDER if k in CAT_NAMES_EN}
    cat_label = st.selectbox("POI Category", list(cat_options.keys()), index=2)
    cat_key = cat_options[cat_label]

    # Defaults (overridden below per mode)
    column = cat_key
    display_label = cat_label
    show_desert = False
    demo_col = None
    demo_label_str = "None"
    access_col = cat_key
    access_label_sel = cat_label
    demo_biv_col = None
    demo_biv_label_str = ""

    if view_mode == "Accessibility":
        all_metric_options = {'No. of POIs within 2 km': 'numPOIsIn2km'}
        if any('_reach_' in col for col in gdf_hex.columns):
            all_metric_options[REACH_METRIC_LABEL] = REACH_METRIC_KEY
        for key, label in FUTURE_METRICS.items():
            if any(key in col for col in gdf_hex.columns):
                all_metric_options[label] = key
        for key, label in COMPOSITE_METRIC_NAMES.items():
            if key in gdf_hex.columns:
                all_metric_options[label] = key

        metric_label = st.selectbox("Metric", list(all_metric_options.keys()))
        metric_key = all_metric_options[metric_label]

        # C7 time-range filter: only shown for the reachability metric
        reach_minutes = REACH_DEFAULT_MIN
        if metric_key == REACH_METRIC_KEY:
            reach_minutes = st.select_slider(
                "Reachable within (walk time)",
                options=REACH_THRESHOLDS_MIN,
                value=REACH_DEFAULT_MIN,
                format_func=lambda m: f"{m} min",
                help="Colours each hexagon by how many POIs of the selected "
                     "category are within this walk time (×1.35 detour @ 5 km/h).",
            )

        if metric_key == 'numPOIsIn2km':
            column = cat_key
            display_label = f"{cat_label} — No. of POIs within 2 km"
        elif metric_key == REACH_METRIC_KEY:
            column = f"{cat_key}_reach_{reach_minutes}min"
            display_label = f"{cat_label} — POIs within {reach_minutes}-min walk"
            if column not in gdf_hex.columns:
                st.warning(
                    f"Reachability not computed for **{cat_label}**. "
                    "Showing POI count instead."
                )
                column = cat_key
                display_label = f"{cat_label} — No. of POIs within 2 km"
        elif metric_key in COMPOSITE_METRIC_NAMES:
            column = metric_key
            display_label = metric_label
        else:
            column = f"{cat_key}_{metric_key}"
            if column not in gdf_hex.columns:
                st.warning(
                    f"**{metric_label}** not yet computed. "
                    "Run the VietMap API pipeline first. Showing POI count instead."
                )
                column = cat_key
            display_label = f"{cat_label} — {metric_label}"

        st.divider()
        demo_label_str = st.selectbox(
            "Demographic overlay (stats panel)",
            list(DEMO_OPTIONS.keys()),
        )
        demo_col = DEMO_OPTIONS[demo_label_str]

        st.divider()
        show_desert = st.checkbox("Highlight access deserts (bottom 20%)", value=False)

    else:  # Bivariate
        bivariate_access_options = {
            CAT_NAMES_EN[k]: k for k in CATEGORY_ORDER if k in CAT_NAMES_EN and k in gdf_hex.columns
        }
        for key, label in COMPOSITE_METRIC_NAMES.items():
            if key in gdf_hex.columns:
                bivariate_access_options[label] = key

        access_label_sel = st.selectbox(
            "Accessibility metric (→ axis)",
            list(bivariate_access_options.keys()),
            index=2,
        )
        access_col = bivariate_access_options[access_label_sel]

        demo_bivariate_options = {
            k: v for k, v in DEMO_OPTIONS.items()
            if v is not None and v in gdf_hex.columns
        }
        if demo_bivariate_options:
            demo_biv_label_str = st.selectbox(
                "Demographic attribute (↑ axis)",
                list(demo_bivariate_options.keys()),
                index=0,
            )
            demo_biv_col = demo_bivariate_options[demo_biv_label_str]
        else:
            st.warning("Re-run `bash run_gen.sh` to add demographic columns.")

    st.divider()

    show_pois = st.checkbox("Show POI locations", value=False)
    if show_pois:
        df_pois_sidebar = load_pois(REGION)
        poi_count = (
            df_pois_sidebar[df_pois_sidebar['poiType'].isin(CAT_TO_TYPES[cat_key])].shape[0]
            if cat_key in CAT_TO_TYPES
            else df_pois_sidebar[df_pois_sidebar['poiCat'] == cat_key].shape[0]
        )
        st.caption(f"{poi_count:,} POIs in this category (capped at 2,000 markers)")

    st.caption("Pan and zoom; click a hexagon for details.")

# ---------------------------------------------------------------------------
# Map + stats panel + click info — wrapped in a fragment so that:
#   • Sidebar changes cause a full page rerun (args to the fragment change → map updates)
#   • Click events rerun ONLY this fragment (sidebar stays frozen, no full-page flicker)
#   • "bounds" removed from returned_objects → zoom/pan never triggers any rerun
# ---------------------------------------------------------------------------
@st.fragment
def _map_section(
    view_mode: str,
    column: str,
    display_label: str,
    show_desert: bool,
    show_pois: bool,
    cat_key: str,
    cat_label: str,
    demo_col,
    demo_label_str: str,
    access_col: str,
    access_label_sel: str,
    demo_biv_col,
    demo_biv_label_str: str,
):
    map_obj = _build_map(
        REGION, view_mode, column, display_label, show_desert, show_pois,
        cat_key, cat_label, access_col, demo_biv_col, access_label_sel, demo_biv_label_str,
    )

    map_col, stats_col = st.columns([3, 1])

    with map_col:
        # Stable key preserves zoom/pan; "bounds" excluded so pan/zoom never reruns.
        # last_object_clicked fires when a hexagon POLYGON is clicked (last_clicked
        # only fires on the bare base map, which the choropleth fully covers).
        map_state = st_folium(
            map_obj,
            width="100%",
            height=620,
            returned_objects=["last_clicked", "last_object_clicked"],
            key="main_map",
        )

    with stats_col:
        if view_mode == "Accessibility":
            st.subheader("Summary")
            gdf_hex = load_hex_metrics(REGION)
            if column in gdf_hex.columns:
                vals = gdf_hex[column].dropna()
                st.metric("Median (all hexagons)", f"{vals.median():.1f}")
                st.metric("Top 10% threshold", f"{vals.quantile(0.9):.1f}")
                st.metric("Bottom 10% threshold", f"{vals.quantile(0.1):.1f}")
                desert_pct = (vals <= vals.quantile(0.2)).mean() * 100
                st.metric("Access deserts (bottom 20%)", f"{desert_pct:.0f}%")

            if demo_col:
                st.divider()
                df_ward = load_ward_metrics(REGION)
                if df_ward is not None and demo_col in df_ward.columns:
                    dvals = df_ward[demo_col].dropna()
                    st.caption(f"**{demo_label_str}**")
                    if demo_col == 'pop_total':
                        st.metric("Total population", f"{int(dvals.sum()):,}")
                    else:
                        st.metric("Ward average", f"{dvals.mean():.1f}%")
                        st.metric("Ward maximum", f"{dvals.max():.1f}%")

            st.divider()
            st.caption("White = fewest → blue = most")
            if show_desert:
                st.caption("Showing only the bottom 20% hexagons.")

        else:  # Bivariate
            st.subheader("Bivariate Map")
            st.caption(
                f"**→ Blue axis**: {access_label_sel}\n\n"
                f"**↑ Green axis**: {demo_biv_label_str}\n\n"
                "**Dark teal**: high access + high demographic → well-served\n\n"
                "**Green**: low access + high demographic → critical gap\n\n"
                "**Light gray**: low access + low demographic"
            )
            gdf_hex = load_hex_metrics(REGION)
            if access_col in gdf_hex.columns:
                vals = gdf_hex[access_col].dropna()
                st.metric("Accessibility median", f"{vals.median():.2f}")
            if demo_biv_col and demo_biv_col in gdf_hex.columns:
                dvals = gdf_hex[demo_biv_col].dropna()
                st.metric(f"{demo_biv_label_str} median", f"{dvals.median():.1f}%")

    # Clicked hexagon info — nearest-hex lookup on lightweight coords cache.
    # Prefer last_object_clicked (fires on the choropleth polygon); fall back to
    # last_clicked (bare base map) for the rare click outside any hexagon.
    clicked = (map_state or {}).get("last_object_clicked") or (map_state or {}).get("last_clicked")
    if clicked:
        lat, lng = clicked.get("lat"), clicked.get("lng")
        if lat and lng:
            coords = _hex_coords(REGION)
            dists = (coords["latitude"] - lat) ** 2 + (coords["longitude"] - lng) ** 2
            nearest_id = coords.loc[dists.idxmin(), "hexagon_id"]
            gdf_hex = load_hex_metrics(REGION)
            nearest = gdf_hex.loc[gdf_hex["hexagon_id"] == nearest_id].iloc[0]

            with st.expander(
                f"Hexagon {nearest['hexagon_id']} — {nearest['wardDistHex']}", expanded=True
            ):
                st.markdown("**POI counts (2 km radius)**")
                cols = st.columns(3)
                for i, (col_key, col_name) in enumerate(CAT_NAMES_EN.items()):
                    if col_key in nearest.index and col_key != 'TAT_CA':
                        val = nearest[col_key]
                        if pd.notna(val):
                            cols[i % 3].metric(col_name, f"{val:.0f}")

                composite_present = {
                    k: v for k, v in COMPOSITE_METRIC_NAMES.items()
                    if k in nearest.index and pd.notna(nearest[k])
                }
                if composite_present:
                    st.markdown("**Composite metrics**")
                    ccols = st.columns(min(len(composite_present), 4))
                    for i, (key, label) in enumerate(composite_present.items()):
                        ccols[i % 4].metric(label, f"{nearest[key]:.2f}")

                demo_present = [
                    (lbl, col_k) for lbl, col_k in [
                        ('Elderly 65+', 'pct_elderly'),
                        ('Children <10', 'pct_children'),
                        ('Working age', 'pct_working'),
                    ] if col_k in nearest.index and pd.notna(nearest.get(col_k))
                ]
                if demo_present:
                    st.markdown("**Demographics (ward level)**")
                    dcols = st.columns(len(demo_present))
                    for i, (lbl, col_k) in enumerate(demo_present):
                        dcols[i].metric(lbl, f"{nearest[col_k]:.1f}%")


# Call the fragment with current sidebar values.
# Sidebar changes → full page reruns → fragment called with new args → map updates.
# Click events → only the fragment reruns → sidebar unchanged, no full-page flicker.
_map_section(
    view_mode=view_mode,
    column=column,
    display_label=display_label,
    show_desert=show_desert,
    show_pois=show_pois,
    cat_key=cat_key,
    cat_label=cat_label,
    demo_col=demo_col,
    demo_label_str=demo_label_str,
    access_col=access_col,
    access_label_sel=access_label_sel,
    demo_biv_col=demo_biv_col,
    demo_biv_label_str=demo_biv_label_str,
)
