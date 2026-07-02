#!/bin/bash
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
export PYTHONPATH="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages:$PROJ/myPy/.venv/lib/python3.10/site-packages"
cd "$PROJ"
$PYEXE -c "
import sys, pickle
sys.path.insert(0,'myPy')
with open('data/hexagonPOIs2km.pkl','rb') as f: df=__import__('pickle').load(f)
df['wardDistHex'] = df['ward'] + ' - ' + df['district']
districts = sorted(df['district'].unique())
print('Districts in hex data:')
for d in districts:
    n=len(df[df['district']==d]['wardDistHex'].unique())
    h=(df['district']==d).sum()
    print(f'  {d:<40} {n:>3} wards  {h:>5} hexagons')
"
