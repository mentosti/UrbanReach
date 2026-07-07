# UrbanReach: Implementation Plan

> Aligned to the research proposal (`A2.docx`) and the project brief
> (`evaluating accessibility to urban utilities.md`). This plan is organised around the
> **proposal's three Research Contents** so every task traces to a graded deliverable.

## Context & strategic framing

The proposal's **practical objective is Bình Dương Smart City** — "design and deploy a
web-based visualization tool that helps identify under-served areas in **Bình Dương**."
The supplied sample pipeline and data, however, cover **old Ho Chi Minh City** (~16,858 H3
hexagons, ~15,400 POIs across 7 categories / 26 types, ward-level age census).

**Strategy:** use the complete HCMC dataset as the **methodology proving-ground** (build and
validate the full app + metrics + zone analysis on data we already have), then **port the
proven pipeline to Bình Dương** — which is the proposal's actual deliverable. HCMC work is not
the end product; it de-risks the Bình Dương build.

**Deployment target:** Local / Streamlit Community Cloud (academic demo).
**Stack:** Streamlit + Folium + H3 + OpenStreetMap (matches both source documents).

---

## Proposal acceptance criteria — single source of truth

Every measurable threshold from the proposal, with where it is met and current status.

| # | Proposal criterion | Maps to | Status |
|---|---|---|---|
| C1 | **≥ 5,000 verified POIs** across utility categories (Bình Dương) | Content 1 / Phase B | ❌ Not started (HCMC has 15.4k; BD = 0) |
| C2 | POI dataset **> 90 % coverage, < 5 %** missing/bad coords | Content 1 / QA | ❌ No QA step yet |
| C3 | Accessibility metrics for **≥ 95 % of hexagons** | Content 1 | ⚠️ HCMC: ~100 % via estimation; BD pending |
| C4 | Metrics **spot-checked vs. actual travel patterns** | Content 1 / QA | ⚠️ At risk — current times are estimated, not API-routed |
| C5 | Functional dashboard with **overlays + filters** | Content 2 | ✅ Done (Map Explorer + Report) |
| C6 | Dashboard **response time < 2 s** for common interactions | Content 2 | ✅ Met (cached GeoJSON + offline tiles; see benchmark) |
| C7 | Filter by **utility type, time range, region** | Content 2 | ✅ Type ✅, region ✅ (HCMC + Bình Dương selector), time-range ✅ (5/10/15/30-min walk) |
| C8 | Merged dataset linking access to **≥ 1 demographic** | Content 2 | ✅ Done (age-group %, bivariate map) |
| C9 | **Visual identification of underserved population clusters** | Content 2/3 | ✅ Done (Underserved Zones page) |
| C10 | **≥ 3 underserved zones** with supporting evidence | Content 3 | ✅ Done (zone detection + gap table + CSV) |
| C11 | **Summary report** with visual + statistical justification | Content 3 | ⚠️ Partial (Report page exports data; no narrative report) |
| C12 | **1 academic paper** submitted to **EIUSC 2026** | Content 3 | ⚠️ Draft complete (`docs/paper_draft.md`); pending Word formatting + submission |

Legend: ✅ done · ⚠️ partial / at risk · ❌ not started

---

## Content 1 — Data Collection & Processing

*Proposal Content 1: collect POI + spatial data, generate H3 grid, compute the three core
accessibility metrics via routing APIs.*

### Core accessibility metrics (the proposal's three)
1. **Travel time to nearest POI** (`minTimeTo2kmPOIs`)
2. **POIs within a 15-minute walk** (`numPOIsIn15MinWalk`)
3. **POIs within a 2 km radius** (`numPOIsIn2km`)

All three are computed per hexagon, per category. **Currently populated for HCMC by
straight-line estimation** (×1.35 urban detour factor at 5 km/h), saved to
`outputs/postprocessing/hexagons/` and baked into `app_data/hex_metrics.pkl`.

### Phase A — HCMC pipeline (proving-ground) — ✅ largely complete
- ✅ POI + hexagon data loaded; H3 **res-9** grid (16,858 hexes, ≈0.12 km²/cell) verified.
- ✅ 2 km radius POI counts (real).
- ✅ Travel-time + 15-min-walk metrics (estimation).
- ⚠️ **Open: API-routed verification sample (C4).** Run VietMap on a representative
  subset (e.g. 1–2 districts, ~10–20k calls) to validate estimates against real walking
  routes. Full ~365k-call run optional; sample is enough to satisfy the spot-check criterion.
  Runner ready: `run_travel_times.sh` (resumable, 300 m nearby-POI dedup → within quota).

### Phase B — Bình Dương data acquisition (the proposal target) — ❌ not started
1. `data_acquisition/osm_poi_fetcher.py` — Overpass queries for the 26 POI types within the
   Bình Dương bbox (`10.75–11.35 N, 106.55–107.0 E`), normalised to the `dfAllPOIs` schema.
   Target **≥ 5,000 POIs (C1)**. *(Note: project uses raw Overpass via `requests` +
   `shapely`/`geopandas`; `overpy`/`osmnx` are **not** installed — see `fetch_water.py` for the
   working Overpass-via-requests pattern, including 6×6 tiling + mirror fallback to avoid 504s.)*
2. `data_acquisition/osm_boundary_fetcher.py` — admin_level=8 ward boundaries → `data/wardGeoJson/`.
3. Generate Bình Dương H3 res-9 grid → `data/BinhDuong_Hexagon_Centroids.csv`.
4. Extend `constants.wardMappingHex2Census` / `…Hex2Geojson` for BD wards.
5. Run pipeline: preprocessing → travel times (VietMap, estimation fallback for rural gaps) → postprocessing.
6. **QA step (C2):** report % POIs with valid coords, category coverage, % hexes with metrics (C3).

### Phase C — Bà Rịa–Vũng Tàu (stretch) — ❌ not started
Repeat Phase B for BR-VT (`10.3–10.95 N, 107.0–107.65 E`). Unify map bounds, region selector,
and cross-region metric normalisation.

---

## Content 2 — Data Visualization & Dashboard

*Proposal Content 2: interactive dashboard with overlays/filters + demographic overlay.*

### Built — ✅
- **`streamlit_app.py`** — home/landing + data-readiness check.
- **`pages/01_Map_Explorer.py`** — hexagon choropleth; POI MarkerCluster overlay; bivariate
  (access × demographic) mode; access-desert (bottom-20 %) highlight; demographic stats panel.
- **`pages/03_Ward_Analysis.py`** — Plotly scatter (access vs. demographic), IQR/3-sigma
  outlier flags, top/bottom-N ward rankings, desert-vs-well-served demographic profiles.
- **`pages/04_Report.py`** — filterable ward table (district + category-threshold filters),
  CSV export (Excel-safe BOM).
- **`utils/`** — `data_loader.py` (cached loaders), `map_builder.py` (Folium assembly +
  offline-tile auto-switch), `metrics.py` (composite metrics), `constants_app.py` (labels),
  `zones.py` (clustering).
- **Demographics joined:** `pct_elderly`, `pct_children`, `pct_working`, `pop_total` (age census).
- **Composite metrics (4):** `score_15min_city`, `score_poi_diversity`,
  `ratio_healthcare_elderly`, `ratio_school_child`. Plus `transit_desert` flag.

### Performance — ✅ (C6 met)
Implemented (and **superseding the original viewport-bounds idea, which caused rerun storms**):
- `@st.cache_data` keyed GeoJSON serialization (16k polygons: ~828 ms cold → ~0 ms warm).
- `@st.fragment` isolates the map from sidebar/click reruns.
- `returned_objects` trimmed (no `"bounds"`) → pan/zoom never reruns.
- **Offline CartoDB tiles** in `static/tiles/` (~117 MB, z8–15): tile fetch 1109 ms → 10.8 ms.
- Benchmarks in `benchmark_map.py`.

### Remaining for Content 2 — ⚠️
- ✅ **C7 time-range filter (done 2026-07-06):** Map Explorer metric "POIs reachable
  within N-min walk" with a 5/10/15/30-min `select_slider`; reachability precomputed per
  hexagon per category (`{cat}_reach_{N}min`) with the pipeline's ×1.35 @ 5 km/h model.
- ✅ **Region selector (done):** HCMC ↔ Bình Dương switch wired through `data_loader`.
- **Composite metrics not yet built (from the original 8):** Essential Services Score,
  Motorbike 30-min Reach (10 km geodesic — important for BD's spread-out geography),
  Wet-Market walk-time, full Public-Transport-Desert surfacing.
- **Water-body exclusion (in progress):** hexagons over rivers/sea are false-flagged as
  "underserved." `data_acquisition/fetch_water.py` fetches OSM water; pending: compute an
  `on_water` flag per hexagon and exclude it before zone detection.

---

## Content 3 — Evaluation, Reporting & Dissemination

*Proposal Content 3: analyse spatial patterns, identify ≥ 3 underserved zones with evidence,
write a summary report and one academic paper (EIUSC 2026).*

### Built — ✅
- **`pages/02_Underserved_Zones.py`** + **`utils/zones.py`** — DBSCAN spatial clustering of
  bottom-tail hexagons (haversine, ~900 m adjacency), direction-aware classification (handles
  both "low count = bad" and "high walk-time = bad"), per-zone **service-gap analysis** vs.
  city mean across 5 core categories, KPI cards, zone-summary table, **CSV export**.
  Satisfies **C9 + C10** (e.g. 43 zones from walk-time, 18 from 15-min-city score).

### Remaining for Content 3 — ❌ / ⚠️
- **C11 narrative summary report:** generate a report (markdown/PDF) combining the zone
  table, gap statistics, and map snapshots with written planning implications. The Report
  page currently exports raw data only.
- **C12 academic paper:** draft methods + findings for **EIUSC 2026** submission.
- **Spatial-pattern statistics:** the proposal names "descriptive statistics, spatial
  clustering, visual pattern recognition" — clustering ✅; add summary descriptive stats
  (e.g. Moran's I for spatial autocorrelation would strengthen the paper).

---

## Demographics roadmap (proposal & brief both request income / household / education)

| Attribute | Status | Source |
|---|---|---|
| `pct_elderly`, `pct_children`, `pct_working` | ✅ Done | `populationAge_v1.csv` |
| `pop_total` | ✅ Done | census |
| `edu_attainment_index` | ❌ | GSO 2019 Census Table 5 (income proxy) |
| **Income (individual/household)** | ❌ — **document as unavailable**; use education as proxy and state as a limitation in the paper | — |
| `urban_rural_class` | ❌ | GSO ward classification |
| `pop_growth_rate` | ❌ | GSO 2009 vs 2019 |
| `industrial_worker_pct` | ❌ | Bình Dương Statistical Yearbook (BD-specific) |

---

## Critical files

| File | Role |
|---|---|
| `generate_app_data.py` / `run_gen.sh` | Build `app_data/*` from raw data + metrics |
| `run_travel_times.py` / `run_travel_times.sh` | VietMap travel-time runner (resumable) |
| `utils/metrics.py` | Composite metric functions |
| `utils/zones.py` | Underserved-zone clustering + gap analysis |
| `utils/map_builder.py` | Folium assembly, offline tiles |
| `data_acquisition/` | OSM fetchers (`fetch_water.py` done; POI/boundary fetchers TODO) |
| `myPy/constants.py` | POI categories, ward mappings — extend for BD/VT |
| `data/populationAge_v1.csv` | Census — extend with BD/VT |

---

## Verification (tied to acceptance criteria)

- **HCMC proving-ground:** app loads all metric types; zones reproduce known geography
  (Cần Giờ mangrove = worst); composite scores vary across districts (Quận 1 high). ✅
- **C4:** API-routed sample matches estimates within a documented tolerance.
- **C1–C3 (Bình Dương):** ≥ 5,000 POIs, > 90 % coverage, ≥ 95 % hexes with metrics.
- **C6:** common interactions < 2 s (benchmarked).
- **C10/C11:** ≥ 3 evidenced underserved zones in a written report.
- **Bình Dương spot-check:** Dĩ An / Thuận An (industrial, dense) score better on
  transit/commercial than rural Phú Giáo / Bắc Tân Uyên.
