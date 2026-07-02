# POI Rating Scraper (puppeteer-real-browser, logged-in)

Scrapes the **Google Maps** rating + review count for each POI by searching its name
(+ ward + district). Runs locally with a real, **stealth-patched** Chrome
(`puppeteer-real-browser`) using a **persistent, logged-in profile**.

> **Why logged-in?** An anonymous Maps session is served a degraded "Results" pack and
> frequent decoys — that is what made earlier runs untrustworthy. A logged-in session
> reliably renders either the right-side **place panel** (Google already resolved our query
> to one place) or a clean result **feed** whose cards carry the place **category** and
> **address**. Both are parsed by `extract_core.js`.

## How a rating is chosen (correct-or-NaN)

The extractor reads candidates from the panel header or the feed cards (`div.Nv2PK`), never
the "People also search for" cards, and accepts a rating **only when the candidate is plausibly
the SAME entity** as the POI:

- **Address** — ≥2 street tokens of the POI's `address` appear in the candidate's address
  (the strongest signal; e.g. "502-504 Nguyễn Chí Thanh").
- **Proximity** — coordinates within ~150 m, **but only when paired** with a type match or a
  *distinctive* name match. Proximity ALONE is rejected: a bus stop sits 90 m from a restaurant
  and a generic "Trường Mầm Non" sits 330 m from a different kindergarten.
- **Type** — Google's category matches the POI's `poiType` (e.g. `BAO_TANG`→"Museum"). This
  recovers places listed under **English names** that wouldn't token-match (e.g. "Ho Chi Minh
  Museum" for Bảo Tàng Hồ Chí Minh). Far-but-named places are accepted on type + a distinctive
  name within ~800 m; in a panel (Google resolved the query to one place) type or a distinctive
  name is trusted.

Guards (all validated live on a 30-POI stratified sample, 2026-06-27):
- **Generic category words never count as a name** — "Trường Mầm Non" / "Chợ" / "Công Viên"
  can't "name-match" another same-category place (every one shares those words).
- **Transit-point types** (`TRAM_XE_BUYT`/`TRAM_XE_DAP`/`TRAM_XE_BUYT_THUY`) must match a real
  transit category — a bus stop can't inherit the rating of the shop it's named after. (These
  are also **excluded from the input by default**; see below.)
- **Permanently/temporarily-closed** places are excluded (don't recommend a closed park).
- A **review count is required**; coordinates **>3 km away are vetoed** (other-city branch).

If nothing qualifies, the POI is left **blank (NaN)** rather than risk a wrong value.

Output columns: `id2, rating, n_reviews, matched_name, matched_type, matched_addr,
matched_dist_m, accepted_by, mode, source, query, fetched_at`. The `accepted_by`/`mode`
columns are diagnostics (`type`, `addr`, `near`, `name`; `panel` vs `feed`) — only
`rating`/`n_reviews` are merged into the app.

## Prerequisites
- Node.js 18+; on first `npm install`, `puppeteer-real-browser` downloads a Chromium build.

## Setup
```powershell
# 1. Export the POIs to scrape (project root). Default = ALL HCMC districts with transit-point
#    types (bus stops / bike & water-bus stops) excluded -> ~9,954 POIs.
python data_acquisition/export_pois_for_rating.py
#    -> writes data/poi_ratings_input.csv
#    --districts "Quận 1,Quận 3"  to restrict; --include-transit to keep bus stops (not advised)

# 2. Install (downloads a bundled Chromium) — in THIS folder
cd data_acquisition/scrape_ratings
npm install

# 3. Log in ONCE — opens Maps; sign into your Google account, then press Enter
node scrape_ratings.js --login
#    The session is saved to ./.gmaps-profile and reused by every later run.
```

## Verify, then run
```powershell
node scrape_ratings.js --test          # sanity-check on a known place (Co.opmart, not its bus stop)
node scrape_ratings.js                  # scrape everything in poi_ratings_input.csv (resumable)
node scrape_ratings.js --limit 50       # quick trial on the first 50
node scrape_ratings.js --retry-missing  # re-attempt POIs previously left NaN
node scrape_ratings.js --profile PATH   # use a different profile dir (e.g. your real Chrome one)
```
Output is written incrementally to **`data/poi_ratings.csv`** and the run is **resumable** —
stop with Ctrl+C and re-run to continue (already-fetched POIs are skipped).

## Tips to avoid blocks
- Keep the default visible (non-headless) window — stealth is strongest with a real window.
- Keep the default 2.5–5.5 s delay (`--min-delay` / `--max-delay`, in ms).
- A few hundred at a time is gentler than thousands in one sitting.
- The Maps URL forces `?hl=en` so place categories render in English (the type map is English).

## After scraping
```powershell
bash run_gen.sh    # merges rating + n_reviews onto POIs -> powers the Recommendations page
```

## Files
- `extract_core.js` — the page-context extractor (shared logic; self-contained so it can run
  under `page.evaluate`). Edit matching rules here.
- `scrape_ratings.js` — the runner: persistent login, navigation, resumable CSV cache.
- `_make_sample.js` — helper to build an N-per-category sample input for manual verification.
