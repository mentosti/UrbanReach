#!/bin/bash
PROJ="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong"
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
VENV="$PROJ/myPy/.venv/lib/python3.10/site-packages"
cd "$PROJ"

FILES="utils/constants_app.py utils/metrics.py utils/data_loader.py utils/map_builder.py utils/recommend.py utils/zones.py generate_app_data.py streamlit_app.py pages/01_Map_Explorer.py pages/02_Underserved_Zones.py pages/03_Ward_Analysis.py pages/04_Report.py pages/05_Recommendations.py pages/06_Summary_Report.py"

ERRORS=0
for f in $FILES; do
  PYTHONPATH="$VENV" "$PYEXE" -m py_compile "$f" 2>/tmp/syn_err.txt
  if [ $? -eq 0 ]; then
    echo "OK: $f"
  else
    echo "ERROR: $f"
    cat /tmp/syn_err.txt
    ERRORS=$((ERRORS+1))
  fi
done

if [ $ERRORS -eq 0 ]; then
  echo ""
  echo "All syntax checks passed."
else
  echo ""
  echo "$ERRORS file(s) have errors."
fi
