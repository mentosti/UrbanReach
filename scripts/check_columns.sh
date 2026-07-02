#!/bin/bash
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
export PYTHONPATH="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages:$PROJ/myPy/.venv/lib/python3.10/site-packages"
cd "$PROJ"
$PYEXE -c "
import pickle, pandas as pd
with open('app_data/hex_metrics.pkl','rb') as f: gdf=pickle.load(f)
print(f'Shape: {gdf.shape}')
print()
travel_cols = [c for c in gdf.columns if any(m in c for m in ['avgTimeTo2km','minTimeTo2km','numPOIsIn15Min'])]
print(f'Travel time columns ({len(travel_cols)}):')
for c in sorted(travel_cols)[:12]:
    notna = gdf[c].notna().sum()
    print(f'  {c:<45}  {notna:>6}/{len(gdf)} hexagons  mean={gdf[c].mean():.1f}')
print()
# Show sample row for Quận 1
q1 = gdf[gdf[\"district\"]==\"Quận 1\"].iloc[0]
print(\"Sample hex (Quận 1):\")
for c in [\"03_Y_TE\",\"03_Y_TE_avgTimeTo2kmPOIs\",\"03_Y_TE_minTimeTo2kmPOIs\",\"03_Y_TE_numPOIsIn15MinWalk\"]:
    if c in q1.index: print(f'  {c}: {q1[c]:.1f}')
"
