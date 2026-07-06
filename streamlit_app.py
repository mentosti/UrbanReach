"""UrbanReach — Home page."""

import streamlit as st
from utils.data_loader import is_app_data_ready

st.set_page_config(
    page_title="UrbanReach – Urban Accessibility in Greater HCMC",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("UrbanReach")
st.subheader("Data-Driven Urban Accessibility in Greater Ho Chi Minh City")

st.markdown("""
UrbanReach maps how easily residents can reach everyday services — healthcare, schools,
markets, public transit, and more — across all wards of Ho Chi Minh City.

Use the sidebar to navigate between views:
- **Map Explorer** — Interactive hexagon choropleth map with POI overlays
- **Underserved Zones** — Spatial clusters of low accessibility + service-gap analysis
- **Recommendations** — Best-rated POI per category within each cluster (Google ratings)
- **Ward Analysis** — Compare accessibility and demographics across wards
- **Data Report** — Browse and export all ward-level metrics
""")

# ---------------------------------------------------------------------------
# Data readiness check
# ---------------------------------------------------------------------------
if not is_app_data_ready():
    st.warning(
        "**App data not found.** Run the preprocessing script first:\n\n"
        "```bash\n"
        "source myPy/.venv/bin/activate\n"
        "pip install streamlit streamlit-folium h3 plotly\n"
        "python generate_app_data.py\n"
        "```"
    )
else:
    st.success("Data ready. Use the sidebar to explore.")

# ---------------------------------------------------------------------------
# Project overview
# ---------------------------------------------------------------------------
st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Hexagons analysed", "16,858")
    st.metric("POI categories", "7 categories, 25 types")
with col2:
    st.metric("Total POIs", "15,381")
    st.metric("Administrative wards", "320")
with col3:
    st.metric("Geographic coverage", "Ho Chi Minh City")
    st.metric("Next region", "Bà Rịa–Vũng Tàu")
st.caption(
    "Figures are for the TP.HCM dataset (the proving ground). "
    "Bình Dương (cũ) is now available via the region selector on each page."
)

st.divider()
st.markdown("""
### Methodology

Each **hexagonal cell** (H3 resolution 9, ≈ 0.12 km², ~215 m edge) is the unit of analysis.
For each hex, we compute:

| Metric | Description | Status |
|--------|-------------|--------|
| POI count within 2 km | Number of facilities reachable within 2 km geodesic radius | **Available** |
| Avg. walk time to POIs | Mean walking minutes to POIs within 2 km | **Available** (estimation) |
| Min. walk time to nearest | Minutes to the single nearest POI | **Available** (estimation) |
| POIs within N-min walk | Count of POIs reachable on foot within a selectable threshold (5/10/15/30 min) | **Available** |

Walk times use a straight-line × 1.35 detour model at 5 km/h, validated against
VietMap-routed times (r = 0.97; see `docs/C4_VERIFICATION.md`).

### Data Sources
- **POIs**: VietMap API export (Nov 2024 – Feb 2025)
- **Hexagonal grid**: H3 library (Uber), resolution 9
- **Census demographics**: Vietnam General Statistics Office (2019 age structure;
  ward population scaled to official 2025 figures)
- **Ward boundaries**: OpenStreetMap (2021)
""")
