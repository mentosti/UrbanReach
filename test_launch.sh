#!/bin/bash
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
export PYTHONPATH="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages:$PROJ/myPy/.venv/lib/python3.10/site-packages"

cd "$PROJ"
echo "=== Streamlit startup test (8s) ==="
timeout 8 "$PYEXE" -m streamlit run streamlit_app.py \
    --server.headless true \
    --server.port 8502 \
    --browser.gatherUsageStats false 2>&1 \
    | tee /tmp/st_output.txt | grep -iE "error|exception|traceback|started|url" | head -20

echo ""
echo "=== Error lines in output ==="
grep -i "error\|exception\|traceback" /tmp/st_output.txt | grep -v "gatherUsageStats\|ScriptRunContext" || echo "(none)"

echo ""
echo "App is ready to run. Start with: bash run_app.sh"
