"""Data Report — filterable table and CSV export."""

import streamlit as st
import pandas as pd

from utils.data_loader import load_ward_metrics, is_app_data_ready, region_selector
from utils.constants_app import CAT_NAMES_EN, CATEGORY_ORDER

st.set_page_config(page_title="Data Report — UrbanReach", layout="wide")
st.title("Data Report")
REGION = region_selector()
st.caption("Browse, filter, and export ward-level accessibility and demographic data.")

if not is_app_data_ready(REGION):
    st.error("No app data for this region yet — run `bash run_gen.sh` (TP.HCM) or `python generate_app_data.py --region BD` (Bình Dương).")
    st.stop()

df = load_ward_metrics(REGION)
if df is None:
    st.error("Could not load ward metrics.")
    st.stop()

# ---------------------------------------------------------------------------
# Build a clean display DataFrame
# ---------------------------------------------------------------------------
cat_display_cols = {k: CAT_NAMES_EN.get(k, k) for k in CATEGORY_ORDER if k in df.columns}
demo_display_cols = {
    'pop_total':    'Population',
    'pct_elderly':  'Elderly 65+ (%)',
    'pct_children': 'Children <10 (%)',
    'pct_working':  'Working Age (%)',
}

all_display = {'wardDistHex': 'Ward', **cat_display_cols, **demo_display_cols}
display_cols = [c for c in all_display if c in df.columns]

df_display = df[display_cols].copy()
df_display.rename(columns=all_display, inplace=True)

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Filters")

    # District filter
    if 'wardDistHex' in df.columns:
        districts = sorted(df['wardDistHex'].str.split(' - ').str[-1].dropna().unique())
        sel_districts = st.multiselect("District", districts, default=[])
        if sel_districts:
            mask = df['wardDistHex'].str.split(' - ').str[-1].isin(sel_districts)
            df_display = df_display[mask.values]

    # Metric filter (show only wards above/below threshold)
    st.divider()
    cat_options = {CAT_NAMES_EN.get(k, k): k for k in CATEGORY_ORDER if k in df.columns}
    filter_cat_label = st.selectbox("Filter by category", ['(none)'] + list(cat_options.keys()))
    if filter_cat_label != '(none)':
        filter_cat = cat_options[filter_cat_label]
        cat_vals = df[filter_cat].dropna()
        min_val = float(cat_vals.min())
        max_val = float(cat_vals.max())
        threshold = st.slider(
            f"Min. avg. POIs ({filter_cat_label})",
            min_value=min_val,
            max_value=max_val,
            value=min_val,
            step=0.5,
        )
        if filter_cat in df.columns:
            keep_mask = df[filter_cat] >= threshold
            df_display = df_display[keep_mask.values]

# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
col1, col2, col3 = st.columns(3)
col1.metric("Wards shown", len(df_display))
if 'Population' in df_display.columns:
    col2.metric("Total population", f"{df_display['Population'].sum():,.0f}")
if 'All Categories' in df_display.columns:
    col3.metric("Median POIs within 2 km (all)", f"{df_display['All Categories'].median():.1f}")

# ---------------------------------------------------------------------------
# Data table
# ---------------------------------------------------------------------------
st.dataframe(
    df_display.reset_index(drop=True),
    use_container_width=True,
    height=520,
    column_config={
        col: st.column_config.NumberColumn(format="%.1f")
        for col in df_display.columns if col not in ('Ward',)
    },
)

# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------
csv_bytes = df_display.to_csv(index=False).encode('utf-8-sig')  # BOM for Excel
st.download_button(
    label="Download as CSV",
    data=csv_bytes,
    file_name="urbanreach_ward_metrics.csv",
    mime="text/csv",
)

st.caption(
    "POI counts are the **average per hexagon within each ward** for the 2 km geodesic radius metric. "
    "Travel-time metrics will appear here once the VietMap API pipeline is run."
)
