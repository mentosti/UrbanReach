#!/bin/bash
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
export PYTHONPATH="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages:$PROJ/myPy/.venv/lib/python3.10/site-packages"
cd "$PROJ"
$PYEXE -u scripts/check_radius_tradeoff.py
