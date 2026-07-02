#!/bin/bash
# Run the travel-time computation pipeline.
# All arguments are forwarded to run_travel_times.py.
#
# Examples:
#   bash run_travel_times.sh --dry-run
#   bash run_travel_times.sh --district "Quận 1"
#   bash run_travel_times.sh                         # resume / run all
#   bash run_travel_times.sh --combine-only          # postprocess only
#   bash run_travel_times.sh --no-api                # estimation only (fast, less accurate)

PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
LINUX_VENV="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages"
WIN_VENV="$PROJ/myPy/.venv/lib/python3.10/site-packages"
export PYTHONPATH="$LINUX_VENV:$WIN_VENV"

cd "$PROJ"
"$PYEXE" -u scripts/run_travel_times.py "$@"
