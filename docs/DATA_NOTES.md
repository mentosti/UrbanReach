# Data provenance & method notes (internal)

> Internal documentation of where every dataset comes from and what was estimated vs.
> official. For the paper/app, "GSO 2019 census + official 2025 administrative figures"
> is the appropriate citation level; the detail below is for us.

## Population

| Region | `pop_total` (what the app shows) | Age structure (`pct_elderly/children/working`) |
|---|---|---|
| TP.HCM (cũ) | **2025 estimate** (see method below); 2019 census kept as `pop_total_2019` | 2019 census (per old ward) |
| Bình Dương (cũ) | **2025 official** merger-resolution figure per new ward (33/33) | none (NaN) — no per-ward age source exists |

**HCMC 2025 method — READ THIS BEFORE TRUSTING A WARD-LEVEL NUMBER:**
official 2025 populations exist only for the ~102 NEW merged wards (Nghị quyết của
UBTVQH, via each new ward's Vietnamese Wikipedia infobox; 101/102 fetched, total
10.40M ≈ official old-HCMC 2025 population). The app's HCMC region uses OLD wards, so
each new ward's 2025 total was **disaggregated onto its component old wards
proportionally to their 2019 census populations** (`update_hcmc_census_2025.py`).
Implications:
- District/city sums are official-2025-accurate; **individual old-ward values are
  estimates** that assume growth was uniform *within* each new ward since 2019.
- Wards that grew much faster than their merge-siblings (new urban developments) are
  underestimated, and vice versa.
- Age percentages are 2019 structure applied to 2025 totals — fine for mapping, note
  the vintage if quoting absolute elderly/children counts.
- **Sensitivity (verified 2026-07-17):** the paper's headline exposure figure — share of
  population in bottom-quintile-accessibility wards — is **20.5% under BOTH** the
  2025-harmonized totals (2.21M/10.79M) and the raw 2019 census (1.84M/8.98M), so it
  does not depend on the interpolation. Method is named in the paper as
  population-weighted areal interpolation (crosswalk), cited to Logan/Xu/Stults 2014
  (Longitudinal Tract Database).

**BD ward naming:** new wards only (post-merger). Old→new composition (with area
fractions) lives in `data/BD_ward_mapping_old2new.csv` — the bridge for any future
old-ward-keyed statistic (e.g. GSO age structure). Built geometrically from OSM
attic polygons (79 of ~91 official old units exist in OSM's history).

## POIs

- **HCMC**: 15,381 from VietMap/ICTHCM GIS export (2023-ish vintage; some closed —
  see ratings NaN analysis). Scrape scope excludes 5,427 transit points.
- **BD**: 3,587 = 2,148 OSM (Overpass, clipped to the former-province polygon)
  + 1,439 Google Maps harvest (660 ward×category searches; only candidates with
  coordinates + stable place id + taxonomy-mappable category kept). `source` column
  distinguishes. OSM alone was badly thin outside HCMC (18 banks in all of BD).

## Boundaries (2025 merger)

- Current wards = OSM `admin_level=6` (districts and level-8 wards no longer exist).
- All pre-merger geometry (former provinces, districts, old wards) comes from OSM
  **attic** queries `[date:"2025-06-01T00:00:00Z"]`.
- Former Bình Dương relation is named **"Tỉnh Bình Dương"**; former HCMC is
  "Thành phố Hồ Chí Minh" (admin_level=4, attic).

## Travel times

Straight-line × 1.35 urban detour at 5 km/h walking speed, in seconds (both regions,
same contract). API-routed verification sample (VietMap) is proposal task C4 — not
done yet; until then all times are estimates.

## Google ratings

Two-stage: evidence fetched once (raw candidates + stable place ids), matched offline
(`match_core.js` v5, correct-or-NaN; 42-POI live-validated). HCMC: 4,916/9,954 rated.
BD: gmaps-sourced POIs seeded directly from harvest evidence (the listing IS the POI);
OSM-sourced fetched separately → `data/poi_ratings_BD.csv`.
