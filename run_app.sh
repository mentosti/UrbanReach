#!/bin/bash
# Launch the UrbanReach Streamlit app.
# Usage: bash run_app.sh

PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
LINUX_VENV="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages"
WIN_VENV="$PROJ/myPy/.venv/lib/python3.10/site-packages"
export PYTHONPATH="$LINUX_VENV:$WIN_VENV"

cd "$PROJ"

if [ ! -f "app_data/hex_metrics.pkl" ]; then
    echo "app_data/ not found — running generate_app_data.py first..."
    "$PYEXE" -u generate_app_data.py
fi

echo "Starting UrbanReach app at http://localhost:8501"
"$PYEXE" -m streamlit run streamlit_app.py \
    --server.headless false \
    --server.port 8501 \
    --browser.gatherUsageStats false
