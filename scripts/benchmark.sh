#!/bin/bash
# Benchmark map rendering performance — online vs offline tiles, cold vs warm cache.
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
LINUX_VENV="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages"
WIN_VENV="$PROJ/myPy/.venv/lib/python3.10/site-packages"
export PYTHONPATH="$LINUX_VENV:$WIN_VENV"
cd "$PROJ"
"$PYEXE" -u scripts/benchmark_map.py "$@"
