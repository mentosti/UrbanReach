#!/bin/bash
PYEXE="/home/thanh/.pyenv/versions/3.10.12/bin/python3.10"
LINUX_VENV="/home/thanh/MyProject/myPy/.venv/lib/python3.10/site-packages"
WIN_VENV="/mnt/d/Dev/UrbanReach_ Data-Driven Urban Accessibility in Binh Duong/myPy/.venv/lib/python3.10/site-packages"
export PYTHONPATH="$LINUX_VENV:$WIN_VENV"
$PYEXE -c "import streamlit; print('streamlit', streamlit.__version__)"
$PYEXE -c "import streamlit_folium; print('streamlit-folium', streamlit_folium.__version__)"
