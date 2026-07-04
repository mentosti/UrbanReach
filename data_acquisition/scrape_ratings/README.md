# POI Google-rating pipeline ($0, two-stage: fetch evidence → match offline)

Attaches a Google Maps **rating + review count** to each POI in
`data/poi_ratings_input.csv`. The hard part is **entity resolution**: the POI data is
old and non-Google (VietMap/ICTHCM), so names, addresses, and coordinates don't line
up with Google's listings — and some POIs no longer exist. The design goal is
**correct-or-NaN**: never emit a wrong rating.

## Why two stages

The old single-stage scraper decided matches *inside the page*, from whatever Google
happened to render, and kept only the verdict. Every rule change forced a full
re-scrape, and two runs never agreed (chains matched to corporate pages / famous
branches — 52% of one run's ratings collapsed onto shared listings).

Now the browser only **collects evidence** (Stage 1); **matching is offline** (Stage 2)
— deterministic, instant, re-runnable, auditable:

```
Stage 1  fetch_evidence.js   (hours, browser)  -> data/ratings/evidence.jsonl
Stage 2  match_ratings.js    (seconds, no browser) -> data/poi_ratings.csv + match_report.txt
```

- `extract_evidence.js` — page-context collector: every result card / place panel with
  name, category, raw info lines, rating, count, coords, closed-flag, **place URL**
  (contains the stable `0x…:0x…` place id). No judgment in the page.
- `match_core.js` — the acceptance rules (shared by Stage 2 and the QA harness):
  address ≥2 street tokens, or proximity ≤150 m paired with type/distinctive name, or
  type+distinctive name ≤800 m, or panel-trust. Guards: generic category words are not
  names; transit types must be transit; closed excluded; >3 km veto; corporate/HQ
  listings veto; off-type candidates dropped when right-type ones exist; **same-brand
  candidates must be pinned by address/proximity, never review count**. v4 (validated
  live on 42 POIs, 2026-07-03): **BRANCH types** (convenience/bank/supermarket/gas)
  accept only when location-pinned — otherwise the nearest *sibling* branch gets
  grabbed when the POI's own outlet is missing; **house numbers** discriminate two
  places on one street; **COMPLEX types** (theme park/hospital/university/mall…) are
  exempt from the same-brand ambiguity drop (their same-name results are sub-listings
  of one entity); panel results without coordinates need an address match (panels
  sometimes resolve a bank query to a wrong-province branch).
- `match_ratings.js` adds the **global dedupe**: one listing may satisfy only one POI
  (unless the claimants are within 300 m) — the closest keeps it, others re-match or NaN.
  `confidence`: A = location-pinned (address, or near+type); B = validated-but-unpinned
  (type+name ≤800 m, panel-trust).

## Run (Windows PowerShell — needs a real, logged-in Chrome window; not WSL)

```powershell
# once: input + login
python data_acquisition/export_pois_for_rating.py     # (WSL) -> data/poi_ratings_input.csv, 9,954 POIs
cd data_acquisition/scrape_ratings
npm install
node fetch_evidence.js --login       # sign in once; saved to ./.gmaps-profile

# sanity, then fetch (resumable; ~2.5–5.5 s per POI => run in evening chunks)
node fetch_evidence.js --test
node fetch_evidence.js --limit 200   # trial chunk — then check the match report
node fetch_evidence.js               # everything pending
node fetch_evidence.js --retry       # re-fetch timeout/blocked/error/no_candidates

# match (offline; re-run any time)
node match_ratings.js                # -> data/poi_ratings.csv + data/ratings/match_report.txt
```

Then `bash run_gen.sh` (project root) to merge into the app.

**Stopping / robustness:** create a file named `STOP` in this folder to exit cleanly
mid-run. Crashes relaunch Chrome and retry the same POI (never logged as a result);
the page is recycled every 150 POIs, the browser every 1,000; CAPTCHA triggers
backoff (1 m→60 m) then a clean resumable exit; 30 empty results in a row restarts
Chrome once, then exits (degraded session).

## Evidence record (`data/ratings/evidence.jsonl`, last record per id2+query_tag wins)

```json
{ "id2": "…", "status": "ok|no_candidates|timeout|blocked|error",
  "mode": "panel|feed|none", "query": "…", "query_tag": "primary|address",
  "attempts": 1, "fetched_at": "…", "schema": 1,
  "cands": [{ "name": "…", "lines": ["Convenience store · 90 Bình Quới"],
              "rating": 2.4, "n": 133, "lat": 10.8, "lng": 106.7,
              "closed": false, "href": "https://…/maps/place/…!1s0x…:0x…" }] }
```

`no_candidates` on the primary query (Title + ward + district) triggers one retry with
`Title + street address` (`query_tag: "address"`) — old admin-unit names post-2025
ward mergers resolve poorly, street addresses don't.

## QA protocol (before trusting a full run)

Ground truth lives in `data/poi_ratings_sample30.csv` (30 stratified POIs, verified
live 2026-06-27) — **don't overwrite it**. Collect evidence for the sample via
claude-in-chrome or `--input data/poi_ratings_sample30_input.csv --evidence <tmp>`,
run `match_ratings.js` against it, and require: 0 wrong entities; every prior WRONG-*
case still NaN; no two non-co-located POIs sharing a `place_key`. Chain-heavy POIs
(Circle K / FamilyMart / bank branches) are the class to watch.

**Last QA (2026-07-03, matcher v4, live via claude-in-chrome):** 42 POIs = the 30
ground-truth + 12 chain-heavy. Result: 29/30 ground truth OK (all four prior WRONG
cases still NaN; the one miss is a *correct* NaN — Google panel-resolved a Quận 4
BIDV query to a Bình Dương branch that day, which the pin rule refused). All 12
chains: 5 accepted (8 m / 5 m / 67 m / 117 m, street+house agreement) and 7 honest
NaN — **zero wrong branches, zero shared listings**. Artifacts: `data/poi_ratings_sample42_input.csv`,
`data/poi_ratings_sample42_evidence.jsonl`, `data/poi_ratings_sample42_qa.csv`.

## Files

- `fetch_evidence.js` — Stage 1 runner (login, navigation, resume, crash recovery)
- `extract_evidence.js` — page-context evidence collector
- `match_core.js` — acceptance rules (edit matching logic HERE)
- `match_ratings.js` — Stage 2: decisions + global dedupe + report
- `_make_sample.js` — build an N-per-category sample input for manual verification
- `data/poi_ratings_archive_prehardening.csv` — quarantined 2026-06-08 run (do not use:
  pre-hardening rules; 52% of its ratings collapsed onto shared chain listings)
