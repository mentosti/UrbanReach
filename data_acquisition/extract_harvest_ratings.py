"""
Seed Bình Dương ratings from the harvest evidence — for POIs whose source IS
Google Maps (source='gmaps'), the listing is the POI itself: rating + review
count come straight from the stored evidence, zero matching risk.

Also writes the fetch input for the remaining OSM-sourced POIs (transit-point
types excluded, same policy as HCMC).

    (WSL)  python data_acquisition/extract_harvest_ratings.py

Outputs:
    data/poi_ratings_BD_seed.csv      gmaps-sourced POIs w/ rating (confidence A)
    data/poi_ratings_input_BD.csv     OSM-sourced POIs still to fetch
"""
import json
import os
import re

import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), 'data')
TRANSIT_TYPES = {'TRAM_XE_BUYT', 'TRAM_XE_DAP', 'TRAM_XE_BUYT_THUY'}

OUT_COLS = ['id2', 'rating', 'n_reviews', 'matched_name', 'matched_type', 'matched_addr',
            'matched_dist_m', 'accepted_by', 'confidence', 'place_key', 'place_url', 'mode',
            'status', 'query', 'query_tag', 'note', 'fetched_at', 'matcher_version', 'source']


def main():
    df = pd.read_pickle(os.path.join(DATA_DIR, 'dfAllPOIs_BD.pkl'))

    # index harvest candidates by exact (lat, lng, name) — the gmaps POIs were
    # created from these very records, so the join is exact
    cand_by_key = {}
    with open(os.path.join(DATA_DIR, 'bd_harvest_evidence.jsonl'), encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            for c in rec.get('cands', []):
                if c.get('lat') is None:
                    continue
                key = (round(float(c['lat']), 7), round(float(c['lng']), 7),
                       (c.get('name') or '').strip())
                if key not in cand_by_key or (c.get('n') or 0) > (cand_by_key[key].get('n') or 0):
                    cand_by_key[key] = {**c, '_fetched': rec.get('fetched_at', '')}

    rows, missed = [], 0
    gm = df[df['source'] == 'gmaps']
    for _, r in gm.iterrows():
        key = (round(float(r['lat']), 7), round(float(r['long']), 7), str(r['Title']).strip())
        c = cand_by_key.get(key)
        if c is None:
            missed += 1
            continue
        m = re.search(r'!1s(0x[0-9a-f]+:0x[0-9a-f]+)', c.get('href') or '', re.I)
        rows.append({
            'id2': r['id2'],
            'rating': c.get('rating') if c.get('rating') is not None else '',
            'n_reviews': c.get('n') if c.get('n') is not None else '',
            'matched_name': c.get('name') or '', 'matched_type': c.get('category') or '',
            'matched_addr': c.get('address') or '', 'matched_dist_m': 0,
            'accepted_by': 'harvest-direct', 'confidence': 'A',
            'place_key': m.group(1).lower() if m else '', 'place_url': (c.get('href') or '')[:300],
            'mode': 'feed', 'status': 'ok', 'query': '', 'query_tag': 'harvest',
            'note': 'poi sourced from this listing', 'fetched_at': c.get('_fetched', ''),
            'matcher_version': 5, 'source': 'google_maps',
        })
    seed = pd.DataFrame(rows, columns=OUT_COLS)
    seed_rated = seed[pd.to_numeric(seed['rating'], errors='coerce').notna()]
    seed.to_csv(os.path.join(DATA_DIR, 'poi_ratings_BD_seed.csv'), index=False, encoding='utf-8-sig')
    print(f'gmaps-sourced POIs: {len(gm):,} | seeded: {len(seed):,} '
          f'({len(seed_rated):,} with a rating) | unmatched: {missed}')

    # fetch input = OSM-sourced, non-transit
    osm = df[(df['source'] == 'osm') & (~df['poiType'].isin(TRANSIT_TYPES))].copy()
    inp = osm.rename(columns={'diachi': 'address'})[
        ['id2', 'Title', 'address', 'phuongxa', 'thanhphoquanhuyen', 'lat', 'long', 'poiType', 'poiCat']]
    inp.to_csv(os.path.join(DATA_DIR, 'poi_ratings_input_BD.csv'), index=False, encoding='utf-8-sig')
    print(f'to fetch (osm-sourced, non-transit): {len(inp):,} -> poi_ratings_input_BD.csv')


if __name__ == '__main__':
    main()
