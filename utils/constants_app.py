"""Display constants and labels for the Streamlit app."""

# ---------------------------------------------------------------------------
# Category display names
# ---------------------------------------------------------------------------
CAT_NAMES_EN = {
    '01_MUA_SAM':    'Shopping',
    '02_TAI_CHINH':  'Finance & Banking',
    '03_Y_TE':       'Healthcare',
    '04_GIAO_DUC':   'Education',
    '05_HANH_CHINH': 'Government',
    '06_GIAO_THONG': 'Transport',
    '07_GIAI_TRI':   'Recreation',
    'MAM_NON':       'Kindergartens',
    'TRUONG_HOC':    'Schools (K-12)',
    'GTCC':          'Public Transit',
    'CHO_count':     'Wet Markets (Chợ)',
    'TAT_CA':        'All Categories',
}

CAT_NAMES_VI = {
    '01_MUA_SAM':    'Mua sắm',
    '02_TAI_CHINH':  'Tài chính',
    '03_Y_TE':       'Y tế',
    '04_GIAO_DUC':   'Giáo dục',
    '05_HANH_CHINH': 'Hành chính',
    '06_GIAO_THONG': 'Giao thông',
    '07_GIAI_TRI':   'Giải trí',
    'MAM_NON':       'Trường mầm non',
    'TRUONG_HOC':    'Trường phổ thông',
    'GTCC':          'Giao thông công cộng',
    'CHO_count':     'Chợ',
    'TAT_CA':        'Tất cả',
}

# Ordered list of categories for UI selectors
CATEGORY_ORDER = [
    'TAT_CA',
    '01_MUA_SAM', '02_TAI_CHINH', '03_Y_TE', '04_GIAO_DUC',
    '05_HANH_CHINH', '06_GIAO_THONG', '07_GIAI_TRI',
    'MAM_NON', 'TRUONG_HOC', 'GTCC', 'CHO_count',
]

# ---------------------------------------------------------------------------
# Metric display names
# ---------------------------------------------------------------------------
METRIC_NAMES = {
    'numPOIsIn2km': 'No. of POIs within 2 km',
}

# Travel-time metrics from the walk-time estimation pipeline
FUTURE_METRICS = {
    'avgTimeTo2kmPOIs':   'Avg. walk time to POIs (min)',
    'minTimeTo2kmPOIs':   'Walk time to nearest POI (min)',
}

# Walk-time reachability metric (C7 time-range filter). The choropleth colours
# hexagons by how many category POIs are reachable within the selected walk-time
# threshold; columns are precomputed per hexagon as `{cat}_reach_{N}min`.
REACH_METRIC_KEY = 'reach'
REACH_METRIC_LABEL = 'POIs reachable within N-min walk'
REACH_THRESHOLDS_MIN = [5, 10, 15, 30]
REACH_DEFAULT_MIN = 15

# Composite metrics (Phase 2 — computed from existing POI + census data, no API needed)
# Maps column_key → display_label
COMPOSITE_METRIC_NAMES = {
    'score_15min_city':          '15-Min City Score (0–100)',
    'score_poi_diversity':       'POI Diversity Index',
    'ratio_healthcare_elderly':  'Healthcare / Elderly Ratio',
    'ratio_school_child':        'School / Child Ratio',
}

# Area of one H3 resolution-9 hexagon in km² (the grid's cell size). Measured from
# the actual cell polygons via UTM zone 48N (EPSG:32648): 0.1204 km² for both HCMC
# and Bình Dương. The old code assumed the res-8 value (0.737) and overstated every
# hexagon-count-based area ~6×.
HEX_AREA_KM2 = 0.12

# ---------------------------------------------------------------------------
# Map config
# ---------------------------------------------------------------------------
MAP_CENTER_HCMC = [10.7769, 106.7009]
MAP_ZOOM_DEFAULT = 11
COLORMAP_COLORS = ['white', 'yellow', 'green', 'blue']  # low → high accessibility

# ---------------------------------------------------------------------------
# Demographic overlay options (display label → column in ward_metrics.csv)
# ---------------------------------------------------------------------------
DEMO_OPTIONS = {
    'None': None,
    'Total population (thousands)': 'pop_total',
    'Elderly share, 65+ (%)': 'pct_elderly',
    'Children share, <10 (%)': 'pct_children',
    'Working-age share, 20–59 (%)': 'pct_working',
}

# ---------------------------------------------------------------------------
# POI type short labels for map tooltips
# ---------------------------------------------------------------------------
POI_TYPE_LABELS = {
    'CHO':               'Market',
    'CUA_HANG_TIEN_LOI': 'Convenience',
    'SIEU_THI':          'Supermarket',
    'TRUNG_TAM_THUONG_MAI': 'Mall',
    'NGAN_HANG':         'Bank',
    'BENH_VIEN':         'Hospital',
    'PHONG_KHAM':        'Clinic',
    'TRUNG_TAM_Y_TE':    'Health Center',
    'CAO_DANG':          'College',
    'DAI_HOC':           'University',
    'TRUNG_TAM_GDTX':    'Voc. Center',
    'TRUONG_MAM_NON':    'Kindergarten',
    'TRUONG_TH':         'Primary School',
    'TRUONG_THCS':       'Middle School',
    'TRUONG_THPT':       'High School',
    'CONG_AN':           'Police',
    'CONG_SO':           'Gov. Office',
    'TRAM_METRO':        'Metro Station',
    'TRAM_XANG':         'Gas Station',
    'TRAM_XE_BUYT':      'Bus Stop',
    'TRAM_XE_BUYT_THUY': 'Water Bus',
    'TRAM_XE_DAP':       'Bike Share',
    'BAO_TANG':          'Museum',
    'CONG_VIEN':         'Park',
    'KHU_DU_LICH':       'Tourist Site',
}

# Category → constituent POI types (for filtering)
CAT_TO_TYPES = {
    'MAM_NON':    ['TRUONG_MAM_NON'],
    'TRUONG_HOC': ['TRUONG_TH', 'TRUONG_THCS', 'TRUONG_THPT'],
    'GTCC':       ['TRAM_XE_BUYT', 'TRAM_XE_BUYT_THUY', 'TRAM_METRO'],
    'CHO_count':  ['CHO'],
}
