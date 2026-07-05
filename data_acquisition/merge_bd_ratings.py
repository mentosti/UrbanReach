"""
Final BD ratings file: matched OSM-sourced POIs + harvest-seeded gmaps POIs.

    (WSL)  python data_acquisition/merge_bd_ratings.py
    ->     data/poi_ratings_BD.csv   (read by generate_app_data --region BD)
"""
import os

import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')

matched = pd.read_csv(os.path.join(DATA_DIR, 'poi_ratings_BD_matched.csv'))
seed = pd.read_csv(os.path.join(DATA_DIR, 'poi_ratings_BD_seed.csv'))
both = pd.concat([matched, seed], ignore_index=True)
assert both['id2'].duplicated().sum() == 0, 'osm/gmaps id sets must be disjoint'
both.to_csv(os.path.join(DATA_DIR, 'poi_ratings_BD.csv'), index=False, encoding='utf-8-sig')

r_m = pd.to_numeric(matched['rating'], errors='coerce').notna().sum()
r_s = pd.to_numeric(seed['rating'], errors='coerce').notna().sum()
print(f'matched (osm-sourced): {r_m}/{len(matched)} rated | '
      f'seeded (gmaps-sourced): {r_s}/{len(seed)} rated | '
      f'total: {r_m + r_s}/{len(both)} -> poi_ratings_BD.csv')
