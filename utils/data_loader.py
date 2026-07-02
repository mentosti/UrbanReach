"""Cached data loaders for the Streamlit app."""

import os
import pickle

import pandas as pd
import streamlit as st

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DATA_DIR = os.path.join(_BASE, 'app_data')

_REQUIRED_FILES = ['hex_metrics.pkl', 'pois.pkl', 'ward_metrics.csv']


def is_app_data_ready() -> bool:
    """Return True if all required app_data files exist."""
    return all(os.path.exists(os.path.join(APP_DATA_DIR, f)) for f in _REQUIRED_FILES)


@st.cache_data(show_spinner="Loading hexagon data...")
def load_hex_metrics():
    """Load the hexagon GeoDataFrame (polygons + POI counts per category)."""
    path = os.path.join(APP_DATA_DIR, 'hex_metrics.pkl')
    if not os.path.exists(path):
        return None
    with open(path, 'rb') as f:
        return pickle.load(f)


@st.cache_data(show_spinner="Loading POI data...")
def load_pois():
    """Load the POI DataFrame (locations + category/type)."""
    path = os.path.join(APP_DATA_DIR, 'pois.pkl')
    if not os.path.exists(path):
        return None
    return pd.read_pickle(path)


@st.cache_data(show_spinner="Loading ward data...")
def load_ward_metrics():
    """Load ward-level accessibility + census metrics."""
    path = os.path.join(APP_DATA_DIR, 'ward_metrics.csv')
    if not os.path.exists(path):
        return None
    return pd.read_csv(path)
