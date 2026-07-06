# UrbanReach — Data-Driven Urban Accessibility (HCMC → Bình Dương)

Streamlit app + Python pipeline measuring walk/transit accessibility per H3 hexagon
(~16.8k hexes, 15,381 POIs, 320 wards). HCMC is the proving ground; **Bình Dương is the
proposal's real target** (see `TODO.md` — the live task list; `docs/proposal.md` — the
research proposal as text).

## Environment — READ FIRST (Windows box, mixed WSL/PowerShell)

- **No usable `python` in Git Bash / PowerShell PATH.** Python runs under **WSL** via
  pyenv: `/home/thanh/.pyenv/versions/3.10.12/bin/python3.10` with
  `PYTHONPATH` combining two site-packages dirs (linux venv + `myPy/.venv`).
  Never build this by hand — **always go through the `run_*.sh` / `scripts/*.sh`
  wrappers**, which set it up (WSL paths like `/mnt/d/...` inside).
- `myPy/.venv` = broken NTFS venv, but its `site-packages` is load-bearing via
  PYTHONPATH. `myPy/venv` (no dot) is orphaned junk. Don't "fix" either.
- **Node v22 works everywhere** — prefer node for quick CSV/data checks.
- The rating scraper (`data_acquisition/scrape_ratings/`) runs on **Windows
  (PowerShell), NOT WSL** — it needs a real Chrome window; Google blocks datacenter/WSL.

## Layout

```
streamlit_app.py          app entry (streamlit multipage root)
pages/                    01_Map_Explorer 02_Underserved_Zones 03_Ward_Analysis 04_Report 05_Recommendations
utils/                    app lib: data_loader, map_builder, metrics, zones, recommend, constants_app
generate_app_data.py      pipeline outputs -> app_data/*.pkl|csv (run via run_gen.sh)
run_app.sh  run_gen.sh    the two everyday entry points (bash, from WSL or Git Bash)
myPy/                     original research pipeline: constants, preprocessing,
                          travelTimeCalculator (VietMap API), postprocessing, plotting*
data_acquisition/         POI/boundary/tiles fetchers + scrape_ratings/ (Google ratings, node)
scripts/                  one-off diagnostics & occasional tasks (check_*, test_*,
                          benchmark*, rebuild_nearby_pois, run_travel_times, run_tiles)
data/                     inputs: dfAllPOIs_1.pkl (15,381 POIs), hexagonPOIs2km.pkl,
                          wardGeoJson/, censuses, poi_ratings*.csv (scraper state/ground truth)
outputs/postprocessing/   pipeline metric CSVs (per-hex times/counts)
app_data/                 generated app payload (gitignored, rebuild: run_gen.sh)
static/tiles/             117MB offline map tiles (gitignored, rebuild: scripts/run_tiles.sh)
docs/                     A2.docx + proposal.md (extracted text) + Implementation Plan.md
```

## Data flow

`data/` → `myPy/` pipeline (preprocess → travel times → postprocess) → `outputs/` →
`generate_app_data.py` (+ joins `data/poi_ratings.csv`) → `app_data/` → Streamlit.

## Commands

```bash
bash run_app.sh                    # launch app  http://localhost:8501
bash run_gen.sh                    # regenerate app_data/ (needed after data/rating changes)
bash scripts/run_travel_times.sh   # VietMap API travel-time runs (TODO #1)
bash scripts/test_syntax.sh        # py_compile the app files
```

Rating scraper (Windows PowerShell, logged-in Chrome; see
`data_acquisition/scrape_ratings/README.md` for the full flow):

```powershell
python data_acquisition/export_pois_for_rating.py   # -> data/poi_ratings_input.csv (9,954: all HCMC minus transit)
cd data_acquisition/scrape_ratings; node scrape_ratings.js --login   # once
```

## Gotchas & conventions

- **Ratings are correct-or-NaN**: never emit a wrong rating; leave blank when unsure.
  Matching rules live in `data_acquisition/scrape_ratings/extract_core.js` and were
  validated live on `data/poi_ratings_sample30.csv` (ground truth — don't overwrite).
- **h3 v4 API** (`latlng_to_cell`, `cell_to_boundary`). The analysis grid is
  **H3 resolution 9** (≈0.12 km²/cell, ~374 m centre spacing — verified from the data;
  older docs/code wrongly said res 8 = 0.737 km²). Use `HEX_AREA_KM2` (constants_app)
  for hex→area, not a literal. Recommendation clusters use coarser parents (res 7/6/5 =
  neighbourhood/district/city-zone) in `utils/recommend.py`. Basemap tiles in
  `static/tiles/` are a *separate* thing: web-mercator zoom z8–z15.
- Use `drop_duplicates`, **not** `groupby().first()` (mixes columns across rows).
- CSVs consumed by pandas on Windows are written `utf-8-sig`.
- Travel times are currently **estimation** (straight-line ×1.35 @ 5 km/h), not
  API-routed — proving the API method is TODO #1.
- POI naming: `poiType` (26 types, e.g. `SIEU_THI`) within `poiCat`
  (7 categories, e.g. `01_MUA_SAM`). Transit-point types
  (`TRAM_XE_BUYT|TRAM_XE_DAP|TRAM_XE_BUYT_THUY`) are excluded from rating scrapes.
- Ward names need the mapping tables in `myPy/constants.py`
  (`wardMappingHex2Census`, `wardMappingHex2Geojson`) — extend them for Bình Dương.
- 2025 VN admin reform merged wards/districts; old POI addresses ("Phường X Quận Y")
  are legacy — don't build new features that assume they're current.
