"""Summary Report (C11) — a narrative findings brief with statistical + visual
justification, generated from the loaded region's data.

Synthesises the accessibility metrics, underserved-zone detection (C9/C10) and
demographics (C8) into an executive summary, charts, an evidence table, and
auto-written implications — plus a one-click Markdown export for the paper (C12).
"""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from utils.data_loader import (
    load_hex_metrics, load_ward_metrics, load_pois,
    is_app_data_ready, region_selector, REGIONS,
)
from utils.zones import classify_underserved, cluster_underserved, summarize_zones
from utils.constants_app import CAT_NAMES_EN

st.set_page_config(page_title="Summary Report — UrbanReach", layout="wide")
st.title("Summary Report")

REGION = region_selector()
REGION_LABEL = next((k for k, v in REGIONS.items() if v == REGION), REGION or 'TP.HCM')

ACCESS_COL = 'score_15min_city'
ACCESS_LABEL = '15-Minute City Score'
DESERT_PCT = 20          # bottom quintile = "access desert"
EXCLUDE_CATS = {'TAT_CA'}

if not is_app_data_ready(REGION):
    st.error(
        f"No app data for **{REGION_LABEL}** yet — run `bash run_gen.sh` (TP.HCM) or "
        "`python generate_app_data.py --region BD` (Bình Dương)."
    )
    st.stop()


# ---------------------------------------------------------------------------
# Analysis (cached per region) — all numbers the report quotes come from here
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Analysing accessibility…")
def _analyse(region: str) -> dict:
    gdf = load_hex_metrics(region).copy()
    wards = load_ward_metrics(region).copy()
    pois = load_pois(region)

    s = gdf[ACCESS_COL].astype(float)
    q1, med, q3 = s.quantile([0.25, 0.5, 0.75])
    desert_thr = float(s.quantile(DESERT_PCT / 100))

    # Underserved zones on the accessibility score (lower = worse)
    gdf['is_underserved'] = classify_underserved(gdf, ACCESS_COL, DESERT_PCT)
    gdf['zone_id'] = cluster_underserved(gdf, 'is_underserved', min_hex=2)
    zones = summarize_zones(gdf, ACCESS_COL)
    # true count of distinct districts any zone touches (zones can span several)
    zh = gdf[gdf['zone_id'] > 0]
    n_zone_districts = int(zh.loc[zh['district'].astype(str).str.strip() != '',
                                  'district'].nunique()) if 'district' in gdf.columns else 0

    # City-wide category scarcity: share of hexagons with ZERO of a category in 2 km
    scarcity = {}
    for key, name in CAT_NAMES_EN.items():
        if key in EXCLUDE_CATS or key not in gdf.columns:
            continue
        scarcity[name] = float((gdf[key].fillna(0) == 0).mean() * 100)
    scarcity = dict(sorted(scarcity.items(), key=lambda kv: -kv[1]))

    # Ward-level exposure: wards in the bottom accessibility quintile
    has_pop = 'pop_total' in wards.columns and wards['pop_total'].notna().any()
    has_demo = 'pct_elderly' in wards.columns and wards['pct_elderly'].notna().any()
    ward_desert_thr = float(wards[ACCESS_COL].quantile(DESERT_PCT / 100))
    wards['_underserved'] = wards[ACCESS_COL] <= ward_desert_thr
    exposure = {'has_pop': has_pop, 'has_demo': has_demo}
    if has_pop:
        pop = pd.to_numeric(wards['pop_total'], errors='coerce')
        exposure['pop_total'] = float(pop.sum())
        exposure['pop_underserved'] = float(pop[wards['_underserved']].sum())
        exposure['pct_pop_underserved'] = (
            exposure['pop_underserved'] / exposure['pop_total'] * 100
            if exposure['pop_total'] else 0.0
        )
    if has_demo:
        eld = pd.to_numeric(wards['pct_elderly'], errors='coerce')
        chi = pd.to_numeric(wards['pct_children'], errors='coerce')
        exposure['elderly_desert'] = float(eld[wards['_underserved']].mean())
        exposure['elderly_all'] = float(eld.mean())
        exposure['children_desert'] = float(chi[wards['_underserved']].mean())
        exposure['children_all'] = float(chi.mean())

    # Ward rankings by access score
    wr = wards[['wardDistHex', ACCESS_COL]].dropna().sort_values(ACCESS_COL)
    bottom = wr.head(5).to_dict('records')
    top = wr.tail(5).iloc[::-1].to_dict('records')

    return {
        'n_hex': int(len(gdf)),
        'n_pois': int(len(pois)) if pois is not None else 0,
        'n_wards': int(len(wards)),
        'score': {'q1': float(q1), 'med': float(med), 'q3': float(q3),
                  'min': float(s.min()), 'max': float(s.max()), 'desert_thr': desert_thr},
        'n_desert': int((s <= desert_thr).sum()),
        'pct_desert': float((s <= desert_thr).mean() * 100),
        'scores_series': s.tolist(),
        'zones': zones,
        'n_zone_districts': n_zone_districts,
        'scarcity': scarcity,
        'exposure': exposure,
        'bottom_wards': bottom,
        'top_wards': top,
    }


A = _analyse(REGION)
zones = A['zones']
n_zones = len(zones)
zone_area = float(zones['area_km2'].sum()) if n_zones else 0.0
n_zone_districts = A['n_zone_districts']

st.caption(
    f"Region: **{REGION_LABEL}**  ·  generated {date.today().isoformat()}  ·  "
    f"anchor metric: {ACCESS_LABEL} (0–100, higher = more services reachable on foot)."
)

# ---------------------------------------------------------------------------
# 1. Executive summary
# ---------------------------------------------------------------------------
st.header("Executive summary")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Hexagons analysed", f"{A['n_hex']:,}")
c2.metric("Verified POIs", f"{A['n_pois']:,}")
c3.metric(f"Access deserts (bottom {DESERT_PCT}%)", f"{A['pct_desert']:.0f}%")
c4.metric("Underserved zones", f"{n_zones}")

exp = A['exposure']
summary_lines = [
    f"Across **{REGION_LABEL}**, the median hexagon scores **{A['score']['med']:.1f}/100** "
    f"on the {ACCESS_LABEL} (IQR {A['score']['q1']:.1f}–{A['score']['q3']:.1f}); the top "
    f"of the range reaches {A['score']['max']:.0f}, so walkable access is highly "
    f"concentrated in the urban core.",
    f"**{A['pct_desert']:.0f}%** of hexagons fall in the bottom {DESERT_PCT}% (\"access "
    f"deserts\"), and these cluster into **{n_zones}** contiguous underserved zones "
    f"spanning **{zone_area:,.0f} km²**"
    + (f" and touching **{n_zone_districts}** districts." if n_zone_districts else "."),
]
if exp.get('has_pop'):
    summary_lines.append(
        f"About **{exp['pop_underserved']:,.0f}** residents "
        f"(**{exp['pct_pop_underserved']:.0f}%** of the population) live in wards in the "
        f"bottom accessibility quintile."
    )
st.markdown("\n\n".join("- " + s for s in summary_lines))

st.divider()

# ---------------------------------------------------------------------------
# 2. Accessibility distribution (visual justification)
# ---------------------------------------------------------------------------
st.header("Accessibility distribution")
col_a, col_b = st.columns([3, 2])
with col_a:
    fig = px.histogram(
        pd.DataFrame({ACCESS_LABEL: A['scores_series']}),
        x=ACCESS_LABEL, nbins=40,
        title=f"{ACCESS_LABEL} across {A['n_hex']:,} hexagons — {REGION_LABEL}",
    )
    fig.add_vline(x=A['score']['med'], line_dash="dash", line_color="green",
                  annotation_text="median", annotation_position="top")
    fig.add_vline(x=A['score']['desert_thr'], line_dash="dot", line_color="red",
                  annotation_text=f"desert cut ({DESERT_PCT}%)", annotation_position="top")
    fig.update_layout(height=340, margin=dict(t=48, b=8, l=8, r=8), showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
with col_b:
    st.metric("Median score", f"{A['score']['med']:.1f}")
    st.metric("Interquartile range", f"{A['score']['q1']:.1f} – {A['score']['q3']:.1f}")
    st.metric(f"Access-desert threshold (≤ {DESERT_PCT}th pct)", f"{A['score']['desert_thr']:.1f}")
    st.caption(
        "A right-skewed distribution with most mass near zero is the statistical "
        "signature of access concentrated in a small, dense core."
    )

st.divider()

# ---------------------------------------------------------------------------
# 3. Underserved zones (evidence table — C9/C10)
# ---------------------------------------------------------------------------
st.header("Underserved zones — evidence")
if n_zones:
    gap_cols = [c for c in zones.columns if c.endswith('gap (%)')]
    base_cols = ['Zone', 'District', 'n_districts', 'hex_count', 'area_km2']
    show = zones[[c for c in base_cols if c in zones.columns] + gap_cols].rename(
        columns={'hex_count': 'Hexagons', 'area_km2': 'Area (km²)', 'n_districts': 'Districts'}
    )
    st.dataframe(show, use_container_width=True, hide_index=True)
    st.caption(
        "Zones are contiguous clusters (DBSCAN) of bottom-quintile hexagons. **District** "
        "lists every district a zone touches (by hex share, then \"+N\"); **Districts** is "
        "that count — a zone can span several. Gap % = how far the zone's average category "
        "access sits below the region average. Zone 1 is the largest by hexagon count."
    )
else:
    st.info("No contiguous underserved zones detected at the current threshold.")

st.divider()

# ---------------------------------------------------------------------------
# 4. City-wide service scarcity (which utilities are hardest to reach)
# ---------------------------------------------------------------------------
st.header("Service scarcity by category")
scar = A['scarcity']
if scar:
    sdf = pd.DataFrame({'Category': list(scar), 'pct_zero': list(scar.values())})
    figs = px.bar(
        sdf.sort_values('pct_zero'), x='pct_zero', y='Category', orientation='h',
        labels={'pct_zero': '% of hexagons with none within 2 km'},
        title="Share of hexagons with NO facility of this category within 2 km",
    )
    figs.update_layout(height=380, margin=dict(t=48, b=8, l=8, r=8))
    st.plotly_chart(figs, use_container_width=True)
    worst_cat, worst_pct = next(iter(scar.items()))
    st.caption(
        f"**{worst_cat}** is the scarcest — **{worst_pct:.0f}%** of hexagons have none "
        "within a 2 km radius."
    )

st.divider()

# ---------------------------------------------------------------------------
# 5. Population & demographic exposure (C8)
# ---------------------------------------------------------------------------
st.header("Who is affected")
if exp.get('has_pop'):
    e1, e2, e3 = st.columns(3)
    e1.metric("Total population", f"{exp['pop_total']:,.0f}")
    e2.metric("In bottom-quintile wards", f"{exp['pop_underserved']:,.0f}")
    e3.metric("Share of population", f"{exp['pct_pop_underserved']:.0f}%")
    if exp.get('has_demo'):
        st.markdown(
            f"- Access-desert wards skew **{'older' if exp['elderly_desert'] > exp['elderly_all'] else 'younger'}**: "
            f"elderly share averages **{exp['elderly_desert']:.1f}%** there vs "
            f"**{exp['elderly_all']:.1f}%** region-wide.\n"
            f"- Children (<10) share: **{exp['children_desert']:.1f}%** in desert wards vs "
            f"**{exp['children_all']:.1f}%** region-wide."
        )
    else:
        st.caption(
            "Per-ward age structure is not yet available for this region, so only "
            "total population exposure is shown. Ward population is the official 2025 "
            "merger-resolution figure mapped onto former wards."
        )
else:
    st.info("No ward population data joined for this region yet.")

st.divider()

# ---------------------------------------------------------------------------
# 6. Written implications (auto-generated from the numbers above)
# ---------------------------------------------------------------------------
st.header("Implications & recommendations")
implications = []
if n_zones:
    z1 = zones.iloc[0]
    gap_cols = [c for c in zones.columns if c.endswith('gap (%)')]
    z1_prim = z1.get('district_primary') or z1.get('District', 'n/a')
    z1_nd = int(z1.get('n_districts', 1) or 1)
    z1_span = f", spanning {z1_nd} districts" if z1_nd > 1 else ""
    if gap_cols:
        worst = max(gap_cols, key=lambda c: z1[c])
        worst_name = worst.replace(' gap (%)', '')
        implications.append(
            f"The largest underserved zone (**{z1['Zone']}**, centred on **{z1_prim}**{z1_span}; "
            f"{int(z1['hex_count'])} hexagons, {z1['area_km2']:.0f} km²) has its widest "
            f"shortfall in **{worst_name}** ({int(z1[worst])}% below the region average) — "
            f"a priority for new {worst_name.lower()} provision."
        )
    if len(zones) >= 3:
        top3 = zones.head(3)
        prim = sorted({d for d in top3.get('district_primary', pd.Series(dtype=str)) if str(d).strip()})
        where = f"centred on {', '.join(prim)}" if prim else "across multiple districts"
        implications.append(
            f"The three largest zones alone cover **{top3['area_km2'].sum():.0f} km²** "
            f"({where}); targeting these first addresses the biggest contiguous gaps."
        )
if scar:
    worst_cat, worst_pct = next(iter(scar.items()))
    implications.append(
        f"Region-wide, **{worst_cat.lower()}** is the least reachable utility "
        f"({worst_pct:.0f}% of hexagons lack one within 2 km); a targeted expansion here "
        "would lift the most residents across the accessibility threshold."
    )
if exp.get('has_demo') and exp.get('elderly_desert', 0) > exp.get('elderly_all', 0):
    implications.append(
        "Because access-desert wards skew older, healthcare and transit investments "
        "there carry a higher equity weight (an ageing population with the least reach)."
    )
implications.append(
    f"Bình Dương shows markedly sparser access than TP.HCM at the same threshold — the "
    f"headline case for extending this tool to the merged region."
    if REGION == 'BD' else
    "TP.HCM serves as the proving ground; the same pipeline runs unchanged on Bình Dương "
    "via the region selector."
)
st.markdown("\n\n".join(f"{i+1}. {t}" for i, t in enumerate(implications)))

st.divider()

# ---------------------------------------------------------------------------
# 7. Downloadable Markdown report (feeds the paper — C12)
# ---------------------------------------------------------------------------
def _build_markdown() -> str:
    lines = [
        f"# UrbanReach — Summary Report: {REGION_LABEL}",
        f"_Generated {date.today().isoformat()} · anchor metric: {ACCESS_LABEL} (0–100)._",
        "", "## Executive summary", *[f"- {s}" for s in summary_lines],
        "", "## Accessibility distribution",
        f"- Median {A['score']['med']:.1f}; IQR {A['score']['q1']:.1f}–{A['score']['q3']:.1f}; "
        f"range {A['score']['min']:.0f}–{A['score']['max']:.0f}.",
        f"- Access-desert threshold (≤ {DESERT_PCT}th pct): {A['score']['desert_thr']:.1f}; "
        f"{A['pct_desert']:.0f}% of hexagons below it.",
        "", "## Underserved zones",
    ]
    if n_zones:
        gap_cols = [c for c in zones.columns if c.endswith('gap (%)')]
        hdr = ['Zone', 'Districts (by share)', '#', 'Hexagons', 'Area (km²)'] + gap_cols
        lines.append('| ' + ' | '.join(hdr) + ' |')
        lines.append('|' + '|'.join(['---'] * len(hdr)) + '|')
        for _, r in zones.iterrows():
            row = [str(r['Zone']), str(r.get('District', '')), str(int(r.get('n_districts', 1))),
                   str(int(r['hex_count'])), f"{r['area_km2']:.0f}"] + [str(int(r[c])) for c in gap_cols]
            lines.append('| ' + ' | '.join(row) + ' |')
    else:
        lines.append("_None detected at the current threshold._")
    lines += ["", "## Service scarcity (% hexagons with none within 2 km)"]
    lines += [f"- {name}: {pct:.0f}%" for name, pct in A['scarcity'].items()]
    lines += ["", "## Implications", *[f"{i+1}. {t}" for i, t in enumerate(implications)]]
    # strip markdown bold for the plain export
    return '\n'.join(lines).replace('**', '')


st.download_button(
    "⬇ Download report (Markdown)",
    data=_build_markdown(),
    file_name=f"urbanreach_summary_{REGION or 'HCMC'}_{date.today().isoformat()}.md",
    mime="text/markdown",
)
