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
- [x] **Rebuilt 2026-07-02/03 as a two-stage pipeline** (`data_acquisition/scrape_ratings/`):
  Stage 1 `fetch_evidence.js` stores RAW result candidates (+ stable place ids) to
  `data/ratings/evidence.jsonl` with crash recovery / recycling / CAPTCHA backoff;
  Stage 2 `match_ratings.js` + `match_core.js` decide offline (deterministic, re-runnable
  in seconds, global one-listing-one-POI dedupe, A/B confidence). Old single-stage
  scraper removed; its 2026-06-08 output archived (`poi_ratings_archive_prehardening.csv`
  — 52% of its ratings had collapsed onto shared chain listings).
- [x] **Verified live three times**: 14-POI sample → 30-POI stratified ground truth
  (`poi_ratings_sample30.csv`) → **42-POI QA incl. 12 chain-heavy** (2026-07-03, matcher
  v4, `poi_ratings_sample42_qa.csv`): 29/30 ground truth OK (1 = correct NaN on a
  wrong-province panel), all prior WRONG cases still NaN, chains = 5 pinned accepts +
  7 honest NaN, zero wrong branches / shared listings.
- [ ] **YOU: run the full scrape locally** (Windows PowerShell, not WSL — needs a logged-in Chrome)
  - `python data_acquisition/export_pois_for_rating.py` (already regenerated → 9,954 POIs, all HCMC, transit excluded)
  - `cd data_acquisition/scrape_ratings && npm install` (already installed)
  - `node fetch_evidence.js --login` (sign into Google once — saved to `./.gmaps-profile`)
  - `node fetch_evidence.js --test`, then `node fetch_evidence.js --limit 200` (trial chunk)
  - `node fetch_evidence.js` (all; resumable; ~15–20 h — run in evening chunks; create a
    `STOP` file to exit cleanly), `node fetch_evidence.js --retry` for timeouts/empties
  - `node match_ratings.js` (offline, instant) → check `data/ratings/match_report.txt`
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
