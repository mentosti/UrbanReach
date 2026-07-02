"""
Export POIs to a flat CSV that the Puppeteer rating scraper consumes.

Output: data/poi_ratings_input.csv  with columns:
    id2, Title, address, phuongxa, thanhphoquanhuyen, lat, long, poiType, poiCat

Usage (WSL/Python):
    python data_acquisition/export_pois_for_rating.py                  # all POIs
    python data_acquisition/export_pois_for_rating.py --districts "Quận 1,Quận 3"
    python data_acquisition/export_pois_for_rating.py --limit 200      # quick test slice
"""
import argparse
import os
import pickle
import re

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--districts', default='',
                    help='Comma-separated substrings to match against thanhphoquanhuyen '
                         '(e.g. "Quận 1,Quận 3"). Empty = all districts.')
    ap.add_argument('--limit', type=int, default=0, help='Cap number of rows (0 = no cap).')
    ap.add_argument('--include-transit', action='store_true',
                    help='Keep transit-point POIs (bus stop / bike station / water bus). '
                         'By DEFAULT these are excluded: they are roadside points named after '
                         'whatever they sit beside, are essentially never rated on Google, and '
                         'proximity-matching wrongly attaches a nearby venue\'s rating to them '
                         '(verified on the 30-POI sample). ~5,400 POIs / 35%% of the set.')
    ap.add_argument('--out', default=os.path.join(DATA_DIR, 'poi_ratings_input.csv'))
    args = ap.parse_args()

    # transit-point types: not meaningfully rated; excluded from the rating scrape.
    TRANSIT_TYPES = {'TRAM_XE_BUYT', 'TRAM_XE_DAP', 'TRAM_XE_BUYT_THUY'}

    with open(os.path.join(DATA_DIR, 'dfAllPOIs_1.pkl'), 'rb') as f:
        df = pickle.load(f)

    cols = ['id2', 'Title', 'diachi', 'phuongxa', 'thanhphoquanhuyen',
            'lat', 'long', 'poiType', 'poiCat']
    df = df[[c for c in cols if c in df.columns]].copy()
    df = df.rename(columns={'diachi': 'address'})

    if not args.include_transit and 'poiType' in df.columns:
        before = len(df)
        df = df[~df['poiType'].isin(TRANSIT_TYPES)]
        print(f"Excluded transit-point types {sorted(TRANSIT_TYPES)}: "
              f"{before - len(df):,} dropped, {len(df):,} remain "
              f"(pass --include-transit to keep them).")

    if args.districts.strip():
        wanted = [d.strip() for d in args.districts.split(',') if d.strip()]
        # Word-boundary match so "Quận 1" does NOT also match "Quận 10/11/12".
        patterns = [re.compile(r'\b' + re.escape(w) + r'\b', re.IGNORECASE) for w in wanted]
        mask = df['thanhphoquanhuyen'].fillna('').apply(
            lambda v: any(p.search(v) for p in patterns)
        )
        df = df[mask]
        print(f"Filtered to districts {wanted}: {len(df)} POIs")

    if args.limit > 0:
        df = df.head(args.limit)

    df.to_csv(args.out, index=False, encoding='utf-8-sig')
    print(f"Wrote {len(df):,} POIs → {args.out}")
    if len(df):
        print("Districts present:")
        print(df['thanhphoquanhuyen'].value_counts().head(20).to_string())


if __name__ == '__main__':
    main()
