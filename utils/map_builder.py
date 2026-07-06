"""Folium map assembly functions for the Streamlit app."""

import branca
import branca.element
import folium
from folium import FeatureGroup, LayerControl, Map, TileLayer
from folium.plugins import MarkerCluster
import geopandas as gpd
import pandas as pd

import os as _os

from utils.constants_app import (
    COLORMAP_COLORS, MAP_CENTER_HCMC, MAP_ZOOM_DEFAULT,
    CAT_NAMES_EN, POI_TYPE_LABELS, CAT_TO_TYPES,
)

# Path where run_tiles.sh saves tiles; served by Streamlit static file server.
_TILES_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), 'static', 'tiles')
_OFFLINE_TILE_URL = 'http://localhost:8501/app/static/tiles/{z}/{x}/{y}.png'
_OFFLINE_TILE_ATTR = 'Offline cache — CartoDB Positron'


def _offline_tiles_available() -> bool:
    """Return True if at least one zoom level of tiles has been downloaded."""
    return _os.path.isdir(_TILES_DIR) and any(_os.scandir(_TILES_DIR))


def build_base_map(center=None, zoom=None, online=False) -> Map:
    """`online=True` skips the offline tile layer (the downloaded tiles only
    cover HCMC; other regions would render blank offline)."""
    lat_lon = center or MAP_CENTER_HCMC
    z = zoom or MAP_ZOOM_DEFAULT
    m = Map(
        location=lat_lon,
        tiles=None,
        zoom_start=z,
        prefer_canvas=True,
        control_scale=True,
        zoom_control=True,
    )
    if not online and _offline_tiles_available():
        # Only zoom levels 8–15 are cached in static/tiles/; cap max_zoom so the
        # basemap never requests a missing (404 → blank) tile past z15.
        TileLayer(
            tiles=_OFFLINE_TILE_URL,
            attr=_OFFLINE_TILE_ATTR,
            name='Map (offline)',
            max_zoom=15,
            max_native_zoom=15,
        ).add_to(m)
    else:
        TileLayer(tiles='cartodbpositron', name='Map').add_to(m)
    return m


def _minmax_scale(series: pd.Series, invert: bool = False) -> pd.Series:
    """Min-max normalize to [0, 1]. Set invert=True when lower = better."""
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series([0.5] * len(series), index=series.index)
    scaled = (series - mn) / (mx - mn)
    return (1.0 - scaled) if invert else scaled


def build_hex_choropleth(
    gdf: gpd.GeoDataFrame | None,
    metric_col: str,
    label: str,
    viewport_bounds: dict | None = None,
    geojson_str: str | None = None,
) -> tuple[FeatureGroup, branca.colormap.LinearColormap]:
    """
    Build a Folium FeatureGroup with hexagon choropleth for metric_col.

    Pass `geojson_str` (pre-built, cached) to skip the expensive GeoDataFrame→JSON step.
    When provided, `gdf` and `viewport_bounds` are ignored.
    """
    colormap = branca.colormap.LinearColormap(
        vmin=0.0, vmax=1.0,
        colors=COLORMAP_COLORS,
        caption=f'{label} (scaled 0–1)',
    )

    if geojson_str is None:
        # Slow path: build GeoJSON from GDF (used when no cached string available)
        work = gdf[gdf['geometry'].notna()].copy()
        if viewport_bounds:
            try:
                sw = viewport_bounds['_southWest']
                ne = viewport_bounds['_northEast']
                work = work[
                    (work['latitude'] >= sw['lat']) & (work['latitude'] <= ne['lat']) &
                    (work['longitude'] >= sw['lng']) & (work['longitude'] <= ne['lng'])
                ]
            except (KeyError, TypeError):
                pass
        if len(work) == 0:
            return FeatureGroup(name=label, show=True), None
        work['_scaled'] = _minmax_scale(work[metric_col]).values
        cols_needed = ['geometry', 'hexagon_id', 'wardDistHex', metric_col, '_scaled']
        available = [c for c in cols_needed if c in work.columns]
        geojson_str = work[available].to_json()

    tt_fields = ['hexagon_id', 'wardDistHex', metric_col]
    tt_aliases = ['Hex ID', 'Ward', label]

    layer = FeatureGroup(name=label, show=True)
    folium.GeoJson(
        geojson_str,
        style_function=lambda x: {
            'fillColor': colormap(x['properties'].get('_scaled', 0)),
            'color': 'gray',
            'weight': 0.5,
            'opacity': 0.25,
            'fillOpacity': 0.65,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=tt_fields,
            aliases=tt_aliases,
            localize=True,
            sticky=False,
            style=(
                "background-color: #F0EFEF; border: 1px solid #333; "
                "border-radius: 3px; font-size: 12px;"
            ),
        ),
    ).add_to(layer)

    return layer, colormap


def build_poi_layer(
    df_pois: pd.DataFrame,
    cat_key: str,
    label: str,
    max_markers: int = 2000,
) -> FeatureGroup:
    """
    Build a Folium FeatureGroup with clustered POI markers.

    Args:
        df_pois: DataFrame with lat, long, poiCat, poiType, Title, phuongxa.
        cat_key: Category key (e.g. '03_Y_TE' or 'GTCC').
        label: Layer display name.
        max_markers: Maximum markers to render (sample if exceeded).
    """
    if cat_key in CAT_TO_TYPES:
        subset = df_pois[df_pois['poiType'].isin(CAT_TO_TYPES[cat_key])].copy()
    else:
        subset = df_pois[df_pois['poiCat'] == cat_key].copy()

    if len(subset) > max_markers:
        subset = subset.sample(max_markers, random_state=42)

    layer = FeatureGroup(name=f'POIs: {label}', show=False)
    cluster = MarkerCluster().add_to(layer)

    for _, row in subset.iterrows():
        type_short = POI_TYPE_LABELS.get(row.get('poiType', ''), row.get('poiType', ''))
        title = str(row.get('Title', ''))
        ward = str(row.get('phuongxa', ''))
        tooltip_text = f"{title} ({type_short})<br>{ward}"
        folium.CircleMarker(
            location=[row['lat'], row['long']],
            radius=5,
            weight=0,
            opacity=0.5,
            color='crimson',
            fill_color='crimson',
            fill_opacity=0.55,
            tooltip=tooltip_text,
        ).add_to(cluster)

    return layer


def add_colorbar(m: Map, colormap: branca.colormap.LinearColormap, caption: str) -> None:
    """Add a colorbar legend to the map."""
    if colormap is not None:
        colormap.caption = caption
        colormap.add_to(m)


# ---------------------------------------------------------------------------
# Bivariate choropleth
# ---------------------------------------------------------------------------

# Joshua Stevens 3×3 bivariate palette (accessibility × demographic)
# Keys: (access_bin, demo_bin) where 1=low, 3=high
BIVARIATE_COLORS = {
    (1, 1): '#e8e8e8',  # low access, low demo
    (2, 1): '#b5c0da',
    (3, 1): '#6c83b5',  # high access, low demo
    (1, 2): '#b8d6be',
    (2, 2): '#90b2b3',
    (3, 2): '#567994',
    (1, 3): '#73ae80',  # low access, high demo — critical gap
    (2, 3): '#5a9178',
    (3, 3): '#2a5a5b',  # high access, high demo — well-served
}


def build_bivariate_choropleth(
    gdf: gpd.GeoDataFrame | None,
    access_col: str,
    demo_col: str,
    access_label: str,
    demo_label: str,
    viewport_bounds: dict | None = None,
    geojson_str: str | None = None,
) -> FeatureGroup:
    """
    Build a Folium FeatureGroup with a bivariate choropleth (accessibility × demographic).

    Each hexagon is coloured by a 3×3 quantile bin combination using the Joshua Stevens palette:
    - Blue axis  = accessibility (left→right: low→high)
    - Green axis = demographic intensity (bottom→top: low→high)
    - Dark teal  = high access AND high demographic concentration (well-served)
    - Green      = low access AND high demographic (critical gap)

    Pass `geojson_str` (pre-built, cached) to skip the expensive GDF→JSON step.
    """
    layer = FeatureGroup(name=f'Bivariate: {access_label} × {demo_label}', show=True)

    if geojson_str is None:
        # Slow path: build from GDF
        work = gdf[gdf['geometry'].notna()].copy()
        if viewport_bounds:
            try:
                sw = viewport_bounds['_southWest']
                ne = viewport_bounds['_northEast']
                work = work[
                    (work['latitude'] >= sw['lat']) & (work['latitude'] <= ne['lat']) &
                    (work['longitude'] >= sw['lng']) & (work['longitude'] <= ne['lng'])
                ]
            except (KeyError, TypeError):
                pass
        if len(work) == 0 or access_col not in work.columns or demo_col not in work.columns:
            return layer
        access_vals = work[access_col].fillna(work[access_col].median())
        demo_vals = work[demo_col].fillna(work[demo_col].median())
        try:
            work['_abin'] = pd.qcut(access_vals, q=3, labels=[1, 2, 3], duplicates='drop').astype(int)
            work['_dbin'] = pd.qcut(demo_vals, q=3, labels=[1, 2, 3], duplicates='drop').astype(int)
        except ValueError:
            work['_abin'] = 2
            work['_dbin'] = 2
        work['_color'] = work.apply(
            lambda r: BIVARIATE_COLORS.get((int(r['_abin']), int(r['_dbin'])), '#e8e8e8'), axis=1
        )
        cols_needed = ['geometry', 'hexagon_id', 'wardDistHex', access_col, demo_col, '_color']
        available = [c for c in cols_needed if c in work.columns]
        geojson_str = work[available].to_json()

    tt_fields = ['hexagon_id', 'wardDistHex', access_col, demo_col]
    tt_aliases = ['Hex ID', 'Ward', access_label, demo_label]

    folium.GeoJson(
        geojson_str,
        style_function=lambda x: {
            'fillColor': x['properties'].get('_color', '#e8e8e8'),
            'color': 'gray',
            'weight': 0.5,
            'opacity': 0.25,
            'fillOpacity': 0.65,
        },
        tooltip=folium.GeoJsonTooltip(
            fields=tt_fields,
            aliases=tt_aliases,
            localize=True,
            sticky=False,
            style=(
                "background-color: #F0EFEF; border: 1px solid #333; "
                "border-radius: 3px; font-size: 12px;"
            ),
        ),
    ).add_to(layer)

    return layer


def build_bivariate_legend(m: Map, access_label: str, demo_label: str) -> None:
    """Add a 3×3 bivariate colour legend to the map (fixed position, bottom-left)."""
    # Build table rows from high demo (top) to low demo (bottom)
    rows_html = ''
    for dbin in [3, 2, 1]:
        cells = ''
        for abin in [1, 2, 3]:
            color = BIVARIATE_COLORS.get((abin, dbin), '#e8e8e8')
            cells += f'<td style="background:{color};width:20px;height:20px;"></td>'
        rows_html += f'<tr>{cells}</tr>'

    # Truncate long labels so the legend doesn't overflow
    a_short = access_label[:20] + ('…' if len(access_label) > 20 else '')
    d_short = demo_label[:20] + ('…' if len(demo_label) > 20 else '')

    legend_html = f"""
<div style="position:fixed;bottom:70px;left:10px;z-index:1000;
     background:rgba(255,255,255,0.92);padding:10px 12px;
     border-radius:6px;border:1px solid #888;font-family:Arial,sans-serif;font-size:11px;">
  <b style="font-size:12px;">Bivariate Legend</b>
  <div style="display:flex;align-items:flex-end;gap:6px;margin-top:6px;">
    <div style="writing-mode:vertical-rl;transform:rotate(180deg);font-size:9px;
         color:#555;text-align:center;line-height:1.2;max-height:66px;">
      ↑ {d_short}
    </div>
    <div>
      <table cellspacing="2" cellpadding="0">{rows_html}</table>
      <div style="font-size:9px;color:#555;text-align:right;margin-top:2px;">
        → {a_short}
      </div>
    </div>
  </div>
  <div style="margin-top:6px;font-size:9px;color:#666;max-width:120px;">
    <span style="color:#73ae80;">&#9632;</span> Low access + High demo = gap<br>
    <span style="color:#2a5a5b;">&#9632;</span> High access + High demo = good
  </div>
</div>
"""
    m.get_root().html.add_child(branca.element.Element(legend_html))
