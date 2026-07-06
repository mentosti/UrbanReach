"""Underserved Zone Analysis — identify and characterise low-accessibility clusters."""

import geopandas as gpd
import folium
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from utils.data_loader import load_hex_metrics, is_app_data_ready, region_selector, REGION_CENTER
from utils.map_builder import build_base_map
from utils.zones import (
    ZONE_PALETTE,
    classify_underserved,
    cluster_underserved,
    is_high_bad,
    summarize_zones,
)
from utils.constants_app import CAT_NAMES_EN, COMPOSITE_METRIC_NAMES, HEX_AREA_KM2

st.set_page_config(page_title="Underserved Zones — UrbanReach", layout="wide")
st.title("Underserved Zone Analysis")
REGION = region_selector()
_center, _zoom = REGION_CENTER.get(REGION, (None, None))
st.caption(
    "Identifies contiguous hexagonal clusters where access falls below a threshold. "
    "Use this to prioritise investment areas and quantify service gaps by category."
)

if not is_app_data_ready(REGION):
    st.error("No app data for this region yet — run `bash run_gen.sh` (TP.HCM) or `python generate_app_data.py --region BD` (Bình Dương).")
    st.stop()

gdf_hex = load_hex_metrics(REGION)
if gdf_hex is None:
    st.error("Could not load app data.")
    st.stop()

_TOTAL_HEX = len(gdf_hex)


# ---------------------------------------------------------------------------
# Metric option catalogue (built from what's actually in the loaded data)
# ---------------------------------------------------------------------------

def _build_metric_options(gdf: pd.DataFrame) -> dict[str, str]:
    """Returns {display_label: column_name} for all usable zone metrics."""
    opts: dict[str, str] = {}

    # POI count within 2 km (low = bad)
    for cat in ['TAT_CA', '03_Y_TE', '04_GIAO_DUC', '06_GIAO_THONG', '01_MUA_SAM', '02_TAI_CHINH']:
        if cat in gdf.columns:
            name = CAT_NAMES_EN.get(cat, cat)
            opts[f"{name} — POI count (2 km)"] = cat

    # Average walk time (high = bad)
    for cat in ['TAT_CA', '03_Y_TE', '04_GIAO_DUC', '06_GIAO_THONG']:
        col = f'{cat}_avgTimeTo2kmPOIs'
        if col in gdf.columns:
            name = CAT_NAMES_EN.get(cat, cat)
            opts[f"{name} — Avg. walk time"] = col

    # POIs reachable within 15-min walk (low = bad)
    for cat in ['TAT_CA', '03_Y_TE', '04_GIAO_DUC', '06_GIAO_THONG']:
        col = f'{cat}_numPOIsIn15MinWalk'
        if col in gdf.columns:
            name = CAT_NAMES_EN.get(cat, cat)
            opts[f"{name} — POIs within 15-min walk"] = col

    # Composite scores (low = bad)
    for key, label in COMPOSITE_METRIC_NAMES.items():
        if key in gdf.columns:
            opts[label] = key

    return opts


METRIC_OPTIONS = _build_metric_options(gdf_hex)


def _fmt_metric(val, metric_col: str) -> str:
    """Human-readable value string for tooltip / table."""
    if val is None or pd.isna(val):
        return '—'
    if 'TimeTo' in metric_col:
        return f'{val / 60:.1f} min'
    if 'numPOIsIn15Min' in metric_col:
        return f'{int(round(val))} POIs'
    if 'score_' in metric_col:
        return f'{val:.1f}/100'
    if 'ratio_' in metric_col:
        return f'{val:.2f}'
    return f'{val:.1f}'


# ---------------------------------------------------------------------------
# Cached zone computation
# ---------------------------------------------------------------------------

@st.cache_data(show_spinner="Detecting underserved zones…")
def _zone_data(REGION: str, metric_col: str, threshold_pct: int, min_hex: int):
    """
    Returns (hex_geojson, boundary_geojson, summary_df, n_zones, n_flagged).
    Cached per (metric_col, threshold_pct, min_hex) combination.
    """
    gdf = load_hex_metrics(REGION).copy()
    gdf = gdf[gdf['geometry'].notna()].copy()

    gdf['is_underserved'] = classify_underserved(gdf, metric_col, threshold_pct)
    gdf['zone_id'] = cluster_underserved(gdf, 'is_underserved', min_hex=min_hex)

    n_flagged = int(gdf['is_underserved'].sum())
    n_zones = int(gdf['zone_id'].max()) if (gdf['zone_id'] > 0).any() else 0

    zone_rows = gdf[gdf['zone_id'] > 0].copy()

    if len(zone_rows) == 0:
        empty = '{"type":"FeatureCollection","features":[]}'
        return empty, empty, pd.DataFrame(), 0, n_flagged

    # Zone colours (cycling palette)
    zone_rows['_color'] = zone_rows['zone_id'].map(
        lambda z: ZONE_PALETTE[(int(z) - 1) % len(ZONE_PALETTE)]
    )
    zone_rows['zone_label'] = 'Zone ' + zone_rows['zone_id'].astype(str)

    # Formatted metric value for tooltip
    if metric_col in zone_rows.columns:
        zone_rows['_mval'] = zone_rows[metric_col].apply(
            lambda v: _fmt_metric(v, metric_col)
        )
    else:
        zone_rows['_mval'] = '—'

    keep = ['geometry', 'hexagon_id', 'wardDistHex', 'zone_id', 'zone_label', '_color', '_mval']
    hex_json = zone_rows[[c for c in keep if c in zone_rows.columns]].to_json()

    # Zone boundary outlines (dissolved hex polygons per zone)
    crs = gdf.crs if gdf.crs is not None else 'EPSG:4326'
    zone_gdf = gpd.GeoDataFrame(
        zone_rows[['zone_id', 'zone_label', 'geometry']],
        geometry='geometry',
        crs=crs,
    )
    boundaries = zone_gdf.dissolve(by='zone_id').reset_index()
    boundary_json = boundaries[['geometry', 'zone_id', 'zone_label']].to_json()

    summary = summarize_zones(gdf, metric_col)

    return hex_json, boundary_json, summary, n_zones, n_flagged


# ---------------------------------------------------------------------------
# Sidebar controls
# ---------------------------------------------------------------------------

with st.sidebar:
    st.header("Zone Detection Settings")

    metric_label_sel = st.selectbox(
        "Identify zones by",
        list(METRIC_OPTIONS.keys()),
        index=0,
        help="The metric used to flag hexagons before spatial clustering.",
    )
    metric_col = METRIC_OPTIONS[metric_label_sel]

    direction_note = (
        "Zones = top X% by walk time (longest = worst)"
        if is_high_bad(metric_col)
        else "Zones = bottom X% by access score (lowest = worst)"
    )
    st.caption(direction_note)

    threshold_pct = st.slider(
        "Underserved threshold (%)",
        min_value=5, max_value=40, value=20, step=5,
        help="Fraction of hexagons to classify as underserved before clustering.",
    )

    min_zone_size = st.select_slider(
        "Min. zone size (hexagons)",
        options=[1, 2, 3, 5, 10, 20],
        value=3,
        help=(
            "Discard isolated clusters smaller than this. "
            "Increase to highlight only major problem areas."
        ),
    )

    st.divider()
    st.caption(
        "Travel times are estimates using a ×1.35 urban detour factor at 5 km/h walking speed."
    )

# ---------------------------------------------------------------------------
# Compute zones
# ---------------------------------------------------------------------------

hex_json, boundary_json, summary_df, n_zones, n_flagged = _zone_data(
    REGION,
    metric_col, threshold_pct, min_zone_size
)
metric_short = metric_label_sel.split(' — ')[-1]

# ---------------------------------------------------------------------------
# KPI row
# ---------------------------------------------------------------------------

# Hexagons actually assigned to a zone (excludes flagged-but-too-small clusters
# dropped by min_zone_size) — this is what the map and table show.
n_in_zones = int(summary_df['hex_count'].sum()) if len(summary_df) else 0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Zones identified", f"{n_zones:,}")
k2.metric(
    "Hexagons in zones", f"{n_in_zones:,}",
    help=f"{n_flagged:,} hexagons were flagged before clustering; "
         f"{n_flagged - n_in_zones:,} fell in clusters below the min. zone size.",
)
k3.metric("City coverage", f"{n_in_zones / _TOTAL_HEX * 100:.1f}%")
k4.metric("Total zone area", f"{n_in_zones * HEX_AREA_KM2:.0f} km²")

st.divider()

# ---------------------------------------------------------------------------
# Map + table
# ---------------------------------------------------------------------------

map_col, table_col = st.columns([3, 2], gap="medium")


@st.fragment
def _map_section(hex_json: str, boundary_json: str, metric_short_label: str):
    m = build_base_map(center=_center, zoom=_zoom, online=bool(REGION))

    folium.GeoJson(
        hex_json,
        name="Underserved hexagons",
        style_function=lambda f: {
            'fillColor': f['properties'].get('_color', '#d73027'),
            'color': '#444',
            'weight': 0.3,
            'fillOpacity': 0.75,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=['zone_label', 'wardDistHex', '_mval'],
            aliases=['Zone', 'Ward / District', metric_short_label],
            sticky=True,
        ),
    ).add_to(m)

    if boundary_json and '"features": []' not in boundary_json:
        folium.GeoJson(
            boundary_json,
            name="Zone outlines",
            style_function=lambda _f: {
                'fillOpacity': 0,
                'color': '#1a1a1a',
                'weight': 2.5,
            },
            tooltip=folium.GeoJsonTooltip(
                fields=['zone_label'],
                aliases=[''],
                sticky=False,
            ),
        ).add_to(m)

    st_folium(m, width="100%", height=530, key="zone_map", returned_objects=[])


with map_col:
    _map_section(hex_json, boundary_json, metric_short)

with table_col:
    st.subheader(f"Zone summary  ({n_zones} zones)")

    if summary_df is not None and len(summary_df) > 0:
        # Build display-friendly columns
        show_cols = ['Zone', 'hex_count', 'area_km2']
        if 'District' in summary_df.columns:
            show_cols.append('District')
        if 'n_districts' in summary_df.columns:
            show_cols.append('n_districts')
        if 'avg_metric' in summary_df.columns:
            show_cols.append('avg_metric')
        gap_cols = [c for c in summary_df.columns if c.endswith('gap (%)')]
        show_cols.extend(gap_cols)

        df_display = summary_df[show_cols].copy()
        rename = {
            'hex_count': 'Hexagons',
            'area_km2':  'Area (km²)',
            'n_districts': 'Districts',
            'avg_metric': f'Avg {metric_short}',
        }
        if 'avg_metric' in df_display.columns and 'TimeTo' in metric_col:
            df_display['avg_metric'] = (df_display['avg_metric'] / 60).round(1)
        df_display = df_display.rename(columns=rename)

        st.dataframe(df_display, use_container_width=True, height=440, hide_index=True)

        export_df = summary_df.drop(
            columns=['center_lat', 'center_lon', 'zone_id', 'district_primary'],
            errors='ignore',
        )
        st.download_button(
            "Download zone data (CSV)",
            export_df.to_csv(index=False).encode('utf-8'),
            file_name="underserved_zones.csv",
            mime="text/csv",
        )
    else:
        st.info(
            "No zones found with the current settings. "
            "Try increasing the **threshold %** or reducing **min. zone size**."
        )
