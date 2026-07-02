#!/bin/bash
# Download offline map tiles for the HCMC + Binh Duong region.
# Usage:
#   bash run_tiles.sh                          # zoom 8-15, ~120 MB, ~30 min
#   bash run_tiles.sh --max-zoom 13            # zoom 8-13, ~10 MB,  ~2 min  (recommended first run)
#   bash run_tiles.sh --dry-run                # count tiles without downloading

PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
LINUX_VENV="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages"
WIN_VENV="$PROJ/myPy/.venv/lib/python3.10/site-packages"
export PYTHONPATH="$LINUX_VENV:$WIN_VENV"

cd "$PROJ"
"$PYEXE" -u data_acquisition/download_tiles.py "$@"
