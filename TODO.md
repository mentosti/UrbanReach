# UrbanReach — To-Do List

> Audited against the codebase + the research proposal (`A2.docx`) and brief
> (`evaluating accessibility to urban utilities.md`) on **2026-06-03**.
> Criteria IDs (C1–C12) refer to the acceptance-criteria table in `Implementation Plan.md`.

---

## ✅ Done (verified in code + data)

- [x] Streamlit app: home + 4 pages (`01_Map_Explorer`, `02_Underserved_Zones`, `03_Ward_Analysis`, `04_Report`)
- [x] **Map Explorer** — choropleth, POI MarkerCluster overlay, bivariate (access × demographic) mode, access-desert highlight, demographic stats panel
- [x] **Underserved Zones** (C9/C10) — DBSCAN clustering + per-zone service-gap analysis + CSV export
- [x] **Ward Analysis** — Plotly scatter, IQR/3-sigma outliers, top/bottom-N rankings, desert-vs-served demographic profiles
- [x] **Report** — filterable ward table (320 wards) + CSV export
- [x] Core metrics (2 km count, walk time, 15-min walk) for HCMC via **estimation**; 4 composite scores; `transit_desert` flag
- [x] Demographics joined: `pop_total`, `pct_elderly`, `pct_children`, `pct_working`
- [x] Performance (C6) — cached GeoJSON + `@st.fragment` + 117 MB offline tiles; sub-2s verified (`benchmark_map.py`)

## 🔴 High priority — closes proposal gaps

- [ ] **1. API-routed verification sample** (C4) — **the proposal's core scientific method**
  - All HCMC travel times are currently straight-line **estimation** (×1.35 @ 5 km/h); **0 % API-routed**
  - Run VietMap on 1–2 representative districts (~10–20k calls) via `run_travel_times.sh`
  - Compare against estimates; document tolerance → proves "real travel times via routing API"
  - Without this, the proposal's central innovation (API routing vs. straight-line) is unproven
- [ ] **2. Bình Dương POI acquisition** (C1: ≥ 5,000 POIs) — `data_acquisition/osm_poi_fetcher.py`
  - Overpass bbox `10.75–11.35 N, 106.55–107.0 E`; map 26 POI types; normalise to `dfAllPOIs` schema
  - Use raw Overpass via `requests` + `shapely` (pattern in `fetch_water.py`); `overpy`/`osmnx` NOT installed
  - **This is the proposal's actual target and is currently at 0 %.**
- [ ] **3. Bình Dương boundaries + H3 grid + pipeline run** (C2, C3)
  - `osm_boundary_fetcher.py` (admin_level=8 → `data/wardGeoJson/`)
  - H3 res-8 grid → `data/BinhDuong_Hexagon_Centroids.csv`
  - Extend `constants.wardMappingHex2Census` / `…Hex2Geojson`
  - Run preprocessing → travel times (estimation fallback) → postprocessing
  - QA: % valid coords (C2), % hexes with metrics ≥ 95 % (C3)

## 🟢 In progress — POI recommendations by cluster (Google ratings)

- [x] H3 parent-cell aggregation + best-POI-per-category logic (`utils/recommend.py`, tested)
- [x] Recommendations page (`pages/05_Recommendations.py`) — cluster polygons, rating colour scale, per-cluster detail, CSV export
- [x] Rating merge into pipeline (`generate_app_data.py` joins `data/poi_ratings.csv`)
- [x] POI export for scraper (`data_acquisition/export_pois_for_rating.py`) → `poi_ratings_input.csv`. **Scope = ALL HCMC = 9,954 POIs** (full set is 15,381; transit-point types — 5,427 bus/bike/water-bus stops — excluded by default since they have no meaningful Google rating). The 1,277 figure was only the Quận 1+3 demo.
- [x] Puppeteer scraper (`data_acquisition/scrape_ratings/`) — logged-in approach (2026-06-08), **hardened 2026-06-27** after a 30-POI live audit found false positives. `extract_core.js` accepts only when the candidate is the SAME entity: address OR (proximity paired with type/distinctive-name) OR type+distinctive-name. Generic category words ("Trường Mầm Non", "Chợ", "Công Viên") no longer count as a name; transit points must match a transit category; permanently-closed places excluded; STOP-word fix so real street names ("Nguyễn Chí Thanh") address-match.
- [x] **Verified live twice**: 14-POI sample (`data/poi_ratings_sample.csv`) + **30-POI stratified sample** (`data/poi_ratings_sample30.csv`, all districts/generic names/chains/landmarks). After hardening: 4 prior false positives → correctly NaN, 0 regressions, several matches improved.
- [ ] **YOU: run the full scrape locally** (Windows PowerShell, not WSL — needs a logged-in Chrome)
  - `python data_acquisition/export_pois_for_rating.py` (already regenerated → 9,954 POIs, all HCMC, transit excluded)
  - `cd data_acquisition/scrape_ratings && npm install` (already installed)
  - `node scrape_ratings.js --login` (sign into Google once, press Enter — saved to `./.gmaps-profile`)
  - `node scrape_ratings.js --test` (expect a Supermarket ~4.2 with thousands of reviews)
  - `node scrape_ratings.js`, then `node scrape_ratings.js --retry-missing` to mop up NaNs
    (~9,954 POIs at 2.5–5.5 s each ≈ 15–20 h wall-clock; resumable, run in chunks)
  - `bash run_gen.sh` to merge → Recommendations page lights up

## 🟡 Medium priority — explicitly requested, smaller effort

- [ ] **5. Time-range filter** (C7) — travel-time threshold control (5/10/15/30-min) in Map Explorer
- [ ] **6. Narrative summary report** (C11) — zone table + gap stats + map snapshots + written implications
- [ ] **7. Region selector** — HCMC / Bình Dương switch (wire once BD data exists)
- [ ] **8. Fix Home-page hardcoding** — `streamlit_app.py` static "16,858 / HCMC / 322 wards" → reflect loaded data (ward_metrics = 320)

## 🟢 Lower priority — enrichment & research output

- [ ] **9. Missing composite metrics** (4 of original 8): Motorbike 30-min reach (10 km geodesic — key for BD), Essential Services Score, Wet-Market walk-time, full Public-Transport-Desert surfacing
- [ ] **10. Richer demographics**: education attainment (income proxy), urban/rural class, pop-growth, BD industrial-worker %; document income as unavailable
- [ ] **11. Spatial statistics for the paper**: Moran's I / descriptive stats (Content 3)
- [ ] **12. EIUSC 2026 paper draft** (C12)

## ⚪ Optional / nice-to-have

- [ ] **Water-hexagon exclusion** *(low importance; fetch was started then deprioritised)*
  - Hexes over rivers/sea get false-flagged "underserved"; cosmetic for the demo
  - `data_acquisition/fetch_water.py` exists (6×6 tiling + mirror fallback); resume → compute
    `on_water` flag → exclude in `_zone_data`. Skip unless zone false-positives become a problem.
- [x] ~~Move one-off scripts into `scripts/`~~ — done 2026-07-02 (repo restructure: git init,
      `scripts/`, `docs/`, `CLAUDE.md`; docs extracted to `docs/proposal.md`)
- [ ] Remove duplicated/dead `rank_cols` assignment in `pages/03_Ward_Analysis.py:141-142` (first line has typo `' pop_total'`)

---

### Notes
- Travel times are currently **estimation only** (×1.35 detour @ 5 km/h), not API-routed.
- Env: pyenv Python `3.10.12` + combined `PYTHONPATH` (NTFS venv symlinks broken). See `run_*.sh`.
- The two things that matter most: **#1 (API-routed sample — proves the core method)** and
  **#2–3 (Bình Dương data — the proposal's headline deliverable, currently nonexistent)**.
