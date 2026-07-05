"""Ward Analysis — scatter plots and ward ranking."""

import streamlit as st
import pandas as pd
import plotly.express as px

from utils.data_loader import load_ward_metrics, is_app_data_ready, region_selector
from utils.constants_app import CAT_NAMES_EN, CATEGORY_ORDER, DEMO_OPTIONS, COMPOSITE_METRIC_NAMES

st.set_page_config(page_title="Ward Analysis — UrbanReach", layout="wide")
st.title("Ward Analysis")
REGION = region_selector()

if not is_app_data_ready(REGION):
    st.error("No app data for this region yet — run `bash run_gen.sh` (TP.HCM) or `python generate_app_data.py --region BD` (Bình Dương).")
    st.stop()

df = load_ward_metrics(REGION)
if df is None:
    st.error("Could not load ward metrics.")
    st.stop()

if 'pop_total' in df.columns:
    df['pop_thousands'] = (df['pop_total'] / 1000).round(2)

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("Analysis Controls")

    # Y-axis: POI category counts + composite metrics
    y_axis_options = {}
    for k in CATEGORY_ORDER:
        if k in CAT_NAMES_EN and k in df.columns:
            y_axis_options[CAT_NAMES_EN[k]] = k
    for key, label in COMPOSITE_METRIC_NAMES.items():
        if key in df.columns:
            y_axis_options[f"[Score] {label}"] = key

    y_label = st.selectbox("Y-axis (accessibility metric)", list(y_axis_options.keys()), index=2)
    y_col = y_axis_options[y_label]
    is_composite_y = y_col in COMPOSITE_METRIC_NAMES

    # X-axis: demographic attributes
    demo_options_avail = {k: v for k, v in DEMO_OPTIONS.items()
                          if v is None or v in df.columns}
    x_axis_label = st.selectbox(
        "X-axis (demographic)",
        [k for k in demo_options_avail if k != 'None'],
        index=0,
    )
    x_col = demo_options_avail[x_axis_label]

    n_top = st.slider("Show top/bottom N wards", 5, 30, 15)
    outlier_method = st.selectbox("Outlier detection", ["boxplot (IQR)", "3-sigma", "none"])

# ---------------------------------------------------------------------------
# Scatter: accessibility vs. demographic
# ---------------------------------------------------------------------------
y_axis_display = COMPOSITE_METRIC_NAMES.get(y_col, y_label) if is_composite_y else y_label
st.subheader(f"{y_axis_display} vs. {x_axis_label}")

extra_cols = [c for c in ['pop_total', 'pct_elderly', 'pct_children', 'pct_working', 'pop_thousands']
              if c in df.columns]
plot_df = df[list({y_col, x_col if x_col else '_'} | {'wardDistHex'} | set(extra_cols)) -
             {'_'}].dropna(subset=[y_col]) if x_col else df[['wardDistHex', y_col] + extra_cols].dropna(subset=[y_col])

# Rebuild cleanly to avoid set-ordering surprises
plot_cols = ['wardDistHex', y_col] + [c for c in extra_cols if c != y_col]
if x_col and x_col not in plot_cols:
    plot_cols.append(x_col)
plot_df = df[plot_cols].dropna(subset=[y_col])
if x_col:
    plot_df = plot_df.dropna(subset=[x_col])

# Outlier detection on Y
y_vals = plot_df[y_col]
if outlier_method == "boxplot (IQR)":
    q1, q3 = y_vals.quantile([0.25, 0.75])
    iqr = q3 - q1
    upper, lower = q3 + 1.5 * iqr, q1 - 1.5 * iqr
elif outlier_method == "3-sigma":
    upper = y_vals.mean() + 3 * y_vals.std()
    lower = y_vals.mean() - 3 * y_vals.std()
else:
    upper, lower = y_vals.max() + 1, y_vals.min() - 1


def classify(v):
    if v >= upper:
        return "High (outlier)"
    if v <= lower:
        return "Low (outlier)"
    return "Normal"


plot_df = plot_df.copy()
plot_df['_class'] = plot_df[y_col].apply(classify)
color_map = {"High (outlier)": "crimson", "Low (outlier)": "limegreen", "Normal": "steelblue"}

y_axis_label_short = COMPOSITE_METRIC_NAMES.get(y_col, f"Avg. POIs 2 km ({y_label})")

if x_col and x_col in plot_df.columns:
    hover_data = {y_col: ':.2f', x_col: ':.1f', '_class': False}
    if 'pop_total' in plot_df.columns:
        hover_data['pop_total'] = ':,.0f'

    fig = px.scatter(
        plot_df,
        x=x_col,
        y=y_col,
        color='_class',
        color_discrete_map=color_map,
        hover_name='wardDistHex',
        hover_data=hover_data,
        labels={y_col: y_axis_label_short, x_col: x_axis_label},
        title=f"{y_axis_display} vs. {x_axis_label}",
        height=480,
    )
    for q, name, color in [
        (y_vals.quantile(0.25), 'Q1', 'rgba(30,144,255,0.3)'),
        (y_vals.median(),       'Median', 'rgba(30,144,255,0.5)'),
        (y_vals.quantile(0.75), 'Q3', 'rgba(30,144,255,0.3)'),
    ]:
        fig.add_hline(y=q, line_dash="dot", line_color=color,
                      annotation_text=name, annotation_position="right")
    st.plotly_chart(fig, use_container_width=True)

else:
    fig = px.histogram(
        plot_df, x=y_col, nbins=30,
        title=f"Distribution of {y_axis_display} across wards",
        labels={y_col: y_axis_label_short},
    )
    st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------------------
# Top / Bottom ward rankings
# ---------------------------------------------------------------------------
col_left, col_right = st.columns(2)
rank_cols = ['wardDistHex', y_col] + ([' pop_total'] if 'pop_total' in df.columns else [])
rank_cols = ['wardDistHex', y_col] + (['pop_total'] if 'pop_total' in df.columns else [])
rename_map = {y_col: y_axis_label_short, 'wardDistHex': 'Ward', 'pop_total': 'Population'}

with col_left:
    st.subheader(f"Top {n_top} wards — {y_axis_display}")
    top_df = (df[rank_cols].dropna(subset=[y_col])
              .sort_values(y_col, ascending=False)
              .head(n_top)
              .reset_index(drop=True))
    top_df.index += 1
    st.dataframe(top_df.rename(columns=rename_map), use_container_width=True)

with col_right:
    st.subheader(f"Bottom {n_top} wards — {y_axis_display}")
    bot_df = (df[rank_cols].dropna(subset=[y_col])
              .sort_values(y_col, ascending=True)
              .head(n_top)
              .reset_index(drop=True))
    bot_df.index += 1
    st.dataframe(bot_df.rename(columns=rename_map), use_container_width=True)

# ---------------------------------------------------------------------------
# Composite metrics overview (shown when a POI category is selected on Y-axis)
# ---------------------------------------------------------------------------
composite_cols_in_df = [k for k in COMPOSITE_METRIC_NAMES if k in df.columns]
if composite_cols_in_df and not is_composite_y:
    st.divider()
    st.subheader("Composite Metric Summaries")
    cm_cols = st.columns(len(composite_cols_in_df))
    for i, key in enumerate(composite_cols_in_df):
        vals = df[key].dropna()
        label = COMPOSITE_METRIC_NAMES[key]
        cm_cols[i].metric(f"Median — {label}", f"{vals.median():.2f}")

# ---------------------------------------------------------------------------
# Demographics profile: access deserts vs. well-served
# ---------------------------------------------------------------------------
st.divider()
st.subheader("Demographics: access deserts vs. well-served wards")

demo_cols = [c for c in ['pct_elderly', 'pct_children', 'pct_working'] if c in df.columns]
demo_labels_map = {
    'pct_elderly': 'Elderly 65+ (%)',
    'pct_children': 'Children <10 (%)',
    'pct_working': 'Working Age 20-59 (%)',
}

if y_col in df.columns and demo_cols:
    threshold_20 = df[y_col].quantile(0.2)
    threshold_80 = df[y_col].quantile(0.8)
    df_work = df.copy()
    df_work['_group'] = 'Middle 60%'
    df_work.loc[df_work[y_col] <= threshold_20, '_group'] = 'Bottom 20% (deserts)'
    df_work.loc[df_work[y_col] >= threshold_80, '_group'] = 'Top 20% (well-served)'

    summary = (df_work.groupby('_group')[demo_cols]
               .mean()
               .round(1)
               .rename(columns=demo_labels_map)
               .reset_index()
               .rename(columns={'_group': 'Ward Group'}))
    st.dataframe(summary, use_container_width=True, hide_index=True)

    # Also show composite metric averages by group when available
    if composite_cols_in_df:
        comp_summary = (df_work.groupby('_group')[composite_cols_in_df]
                        .mean()
                        .round(2)
                        .rename(columns=COMPOSITE_METRIC_NAMES)
                        .reset_index()
                        .rename(columns={'_group': 'Ward Group'}))
        st.caption("Composite metric averages by group:")
        st.dataframe(comp_summary, use_container_width=True, hide_index=True)
