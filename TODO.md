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

- [x] **1. API-routed verification sample (C4) — DONE 2026-07-06** (`docs/C4_VERIFICATION.md`)
  - 2,000 stratified hex→POI pairs in Quận 3, VietMap `vehicle=foot`, 0 API failures
  - **r = 0.970, median APE 9.4%, 89% within ±25%**; implied detour 1.28 [1.19–1.38] vs
    model 1.35 → estimates are slightly conservative (overstate times) — good property for
    underserved detection. Scope limitation (1 central district) documented.
  - Rerun/extend: `python scripts/verify_travel_times_c4.py --sample-only` (WSL) →
    `node scripts/c4_fetch.js` (Windows — WSL can't resolve maps.vietmap.vn) → `--report-only`
- [x] **2. Bình Dương POI acquisition — DONE 2026-07-05** (`osm_poi_fetcher.py` +
  `make_bd_harvest_input.py`/`harvest_bd_pois.py`): **3,587 verified POIs** in former BD
  (2,148 OSM + 1,439 Google-harvest; 100% valid coords, 93% ward-tagged). C1's "≥5,000"
  is satisfied by the combined post-merger dataset (15,381 HCMC + 3,587 BD) per user
  direction — the figure was an estimate; BD's OSM+Google reality is ~3.6k.
- [x] **3. Bình Dương boundaries + H3 grid + pipeline — DONE 2026-07-05**
  - `osm_boundary_fetcher.py`: 2025-merger-aware — OSM **attic** queries recover former
    province ("Tỉnh Bình Dương"), 9 old districts, 79 old wards (for census mapping);
    current **admin_level=6** = 33 new merged wards (`data/wardGeoJson_BD/`). No more
    districts/level-8 post-merger.
  - `make_bd_hexgrid.py`: **H3 res 9** (inferred from HCMC data — docs wrongly said 8),
    22,367 hexes. `scripts/run_bd_pipeline.py`: vectorised metrics (same ×1.35 @5km/h
    estimation contract), 100% hexes with metric rows (C3), 70.2% with ≥1 POI in 2 km.
  - App: **region selector wired** (`generate_app_data.py --region BD` → `app_data/BD/`);
    BD census + ratings pending (old→new ward mapping / ratings run).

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
- [x] **Full scrape DONE (2026-07-04/05, ~24 h unattended)**: evidence for all **9,954**
  POIs (99.1% ok, zero blocks; 87 stubborn timeouts + 2 not-found left retryable via
  `node fetch_evidence.js --retry`). Matcher v5: **4,916 rated (49.4%)**, 89.8%
  A-confidence, median match distance 26 m; dedupe resolved 1,049 shared-listing
  collisions. Merged into app (`4,916/15,381` POIs) — **Recommendations page is live**.
  Low rated-% types are honest NaN (primary schools 18%, police 31% — rarely reviewed);
  future refresh: re-run Stage 1 only for NaN/stale ids, re-match offline.

## 🟡 Medium priority — explicitly requested, smaller effort

- [x] **5. Time-range filter (C7) — DONE 2026-07-06** — walk-time threshold control
  (5/10/15/30-min) in Map Explorer. New metric "POIs reachable within N-min walk" +
  a `select_slider`; colours each hexagon by category POIs reachable within the chosen
  time. Reachability precomputed in `generate_app_data.py` as `{cat}_reach_{5,10,15,30}min`
  (48 cols, int16, ~1.6 MB) using the SAME model as the pipeline (straight-line ×1.35 @
  5 km/h, 2 km geofence) — verified `reach_15min` matches the pipeline's independent
  `numPOIsIn15MinWalk` to 94–99.9% exact (means within 0.4%). Works for **both regions**
  (BD 15-min reach mean 3.5 vs HCMC 20.0 POIs — the target gap). Rebuild: `bash run_gen.sh`
  + `python generate_app_data.py --region BD`.
- [ ] **6. Narrative summary report** (C11) — zone table + gap stats + map snapshots + written implications
- [x] **7. Region selector — DONE** — HCMC ↔ Bình Dương switch wired through
  `utils/data_loader.py` (`region_selector()`, REGION in every cache key); all 5 pages.
- [x] **8. Fix Home-page hardcoded stats — DONE 2026-07-06** — verified every figure
  against the data (kept hardcoded, no page-load fetch): POIs 15,391+→**15,381**,
  types 26→**25**, wards 322→**320**, and the H3 grid **res 8→res 9** (~460 m→**~215 m**
  edge, ≈ 0.12 km²/cell; res 8 would be 6× HCMC's land area — impossible). Same res-8
  error also inflated zone areas ~6× (`0.737`→`HEX_AREA_KM2=0.12` in `utils/zones.py`,
  `pages/02`, measured via UTM) and was wrong in `utils/recommend.py`'s docstring.

## 🔵 Map performance (from the 2026-07-06 "speed up the map" investigation)

- [x] **Smaller GeoJSON + hex-detail expander fix — DONE** — polygon coords rounded to
  5 dp (~20% smaller payload → faster redraws); click detail now reads
  `last_object_clicked` so the panel actually opens.
- [ ] **Eliminate the per-click map redraw — needs a WebGL layer (pydeck).** st_folium
  fundamentally re-renders the whole map on every interaction: caching the folium object
  to skip the redraw is impossible (it re-injects the map `<script>` each rerun and
  needs unique element IDs — a reused object crashes with "Identifier
  `layer_control_div_X` has already been declared", confirmed live). And receiving a
  click at all requires st_folium, which always re-renders. The only real fix is to
  replace the folium choropleth in **`pages/01_Map_Explorer.py`** with
  **`st.pydeck_chart` + deck.gl `H3HexagonLayer`** (GPU; takes `hexagon_id` H3 cells
  directly; recolours + handles clicks with no full re-render). Scope: Map Explorer only;
  re-wire tooltip, layer control, offline tiles. Est. medium. Keep folium as fallback.

## 🟢 Lower priority — enrichment & research output

- [ ] **9. Missing composite metrics** (4 of original 8): Motorbike 30-min reach (10 km geodesic — key for BD), Essential Services Score, Wet-Market walk-time, full Public-Transport-Desert surfacing
- [ ] **10. Richer demographics**: education attainment (income proxy), urban/rural class, pop-growth, BD industrial-worker %; document income as unavailable
- [ ] **11. Spatial statistics for the paper**: Moran's I / descriptive stats (Content 3)
- [x] **12. EIUSC 2026 paper draft (C12) — DRAFTED 2026-07-07, strengthened 2026-07-17**
  (`docs/paper_draft.md`, ~4,600 words; abstract 192). Structure per EIUSC template;
  all 14 APA-7 refs verified (incl. 2 Vietnam-corroborating: Hoang 2019 parks, Le 2022
  healthcare). Results now include the N-min reachability findings (HCMC 20.0 vs BD 3.5
  POIs @15 min; 41% vs 61% of cells reach none) + ratings match-quality evidence (26 m
  median, ~90% A-confidence, 1,049 chain-collisions resolved). 7 figures in
  `docs/figures/` (fig1–6 from `scripts/make_paper_figures.py`; fig7a/b = live app
  screenshots). **Vietnamese version**: `docs/paper_draft_vi.md` (full translation, for
  internal review/local dissemination — EIUSC submission itself must be English).
  TODO before submission: paste into the Word template + insert figures.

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
