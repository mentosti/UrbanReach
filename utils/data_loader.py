"""Cached data loaders for the Streamlit app — region-aware (HCMC / Bình Dương).

Regions map to app_data subdirectories: HCMC lives at app_data/ (legacy layout),
Bình Dương at app_data/BD/ (written by `generate_app_data.py --region BD`).
Every loader takes the region *subdir* string ('' or 'BD'); st.cache_data keys
include it automatically.
"""

import os
import pickle

import pandas as pd
import streamlit as st

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DATA_DIR = os.path.join(_BASE, 'app_data')

_REQUIRED_FILES = ['hex_metrics.pkl', 'pois.pkl', 'ward_metrics.csv']

# label -> app_data subdir ('' = legacy root). Former administrative units:
# the 2025 merger folded Bình Dương into HCMC, but the study regions stay distinct.
REGIONS = {
    'TP.HCM (cũ)': '',
    'Bình Dương (cũ)': 'BD',
}
# map centre/zoom per region subdir
REGION_CENTER = {'': ([10.78, 106.70], 11), 'BD': ([11.05, 106.67], 10)}


def _dir(region: str = '') -> str:
    return os.path.join(APP_DATA_DIR, region) if region else APP_DATA_DIR


def is_app_data_ready(region: str = '') -> bool:
    """Return True if all required app_data files exist for the region."""
    return all(os.path.exists(os.path.join(_dir(region), f)) for f in _REQUIRED_FILES)


def region_selector() -> str:
    """Sidebar region switch; returns the app_data subdir ('' = HCMC).

    Regions whose data has not been generated yet are shown disabled-style
    (suffixed) but still selectable so the page can explain what to run.
    """
    labels = list(REGIONS)
    choice = st.sidebar.selectbox('Khu vực / Region', labels, key='region')
    return REGIONS[choice]


@st.cache_data(show_spinner="Loading hexagon data...")
def load_hex_metrics(region: str = ''):
    """Load the hexagon GeoDataFrame (polygons + POI counts per category)."""
    path = os.path.join(_dir(region), 'hex_metrics.pkl')
    if not os.path.exists(path):
        return None
    with open(path, 'rb') as f:
        return pickle.load(f)


@st.cache_data(show_spinner="Loading POI data...")
def load_pois(region: str = ''):
    """Load the POI DataFrame (locations + category/type)."""
    path = os.path.join(_dir(region), 'pois.pkl')
    if not os.path.exists(path):
        return None
    return pd.read_pickle(path)


@st.cache_data(show_spinner="Loading ward data...")
def load_ward_metrics(region: str = ''):
    """Load ward-level accessibility + census metrics."""
    path = os.path.join(_dir(region), 'ward_metrics.csv')
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)
