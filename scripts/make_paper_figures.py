"""
Generate the figures for the EIUSC 2026 paper (C12) into docs/figures/.

Two kinds:
  • Diagram figures (system pipeline, accessibility+zone workflow) — drawn with
    matplotlib boxes/arrows (graphviz is not installed).
  • Data figures (walk-time validation, accessibility distribution, choropleth,
    underserved-zone map) — computed from the actual app_data / verification outputs.

    (WSL)  python scripts/make_paper_figures.py
Outputs: docs/figures/fig1_pipeline.png ... fig6_bd_education_zones.png (300 dpi).
File numbers match the paper's figure numbers (Fig. 1 = fig1, ... Fig. 6 = fig6).
"""
import os
import pickle
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FIGDIR = os.path.join(ROOT, 'docs', 'figures')
os.makedirs(FIGDIR, exist_ok=True)

plt.rcParams.update({'font.size': 9, 'font.family': 'DejaVu Sans',
                     'axes.titlesize': 10, 'savefig.dpi': 300})

BLUE, GREEN, RED, GREY = '#2c6fbb', '#1a9850', '#d73027', '#e8e8e8'


# ---------------------------------------------------------------------------
# helpers for the diagram figures
# ---------------------------------------------------------------------------
def _box(ax, xy, w, h, text, fc='#eef3fb', ec=BLUE, fs=8):
    x, y = xy
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08',
                                linewidth=1.1, edgecolor=ec, facecolor=fc, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, zorder=3)


def _arrow(ax, p0, p1, color='#555'):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=12,
                                 linewidth=1.1, color=color, zorder=1,
                                 shrinkA=2, shrinkB=2))


def fig1_pipeline():
    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 10); ax.axis('off')
    ax.text(2.0, 9.6, 'DATA SOURCES', ha='center', fontweight='bold', fontsize=9, color=BLUE)
    ax.text(6.0, 9.6, 'PROCESSING PIPELINE', ha='center', fontweight='bold', fontsize=9, color=GREEN)
    ax.text(10.3, 9.6, 'DASHBOARD', ha='center', fontweight='bold', fontsize=9, color=RED)

    sources = ['VietMap POI export\n(HCMC, 15,381)',
               'OpenStreetMap + Google\nharvest (Binh Duong, 3,587)',
               'GSO 2019 census +\nofficial 2025 figures',
               'OSM attic boundaries\n(pre-2025 merger)',
               'Google review ratings\n(two-stage match)']
    for i, s in enumerate(sources):
        _box(ax, (0.2, 7.7 - i * 1.55), 3.5, 1.2, s, fc='#eef3fb', ec=BLUE, fs=7.2)

    proc = ['H3 resolution-9 grid\n(16,858 + 22,367 cells)',
            'Per-cell, per-category metrics:\n2 km count, nearest walk time,\nN-min reach',
            'Walk-time validation\n(VietMap routing, r = 0.97)',
            'Composite indices\n(weighted index, diversity)',
            'DBSCAN underserved zones\n+ per-category gaps']
    for i, s in enumerate(proc):
        _box(ax, (4.3, 7.7 - i * 1.55), 3.5, 1.2, s, fc='#eafbe7', ec=GREEN, fs=7.2)

    out = ['Map explorer\n(filters: type, time, region)',
           'Underserved zones\n+ service-gap table',
           'Ward analysis\n+ recommendations',
           'Auto summary report\n(exportable)']
    for i, s in enumerate(out):
        _box(ax, (8.4, 7.2 - i * 1.75), 3.4, 1.35, s, fc='#fdeceb', ec=RED, fs=7.2)

    # source -> processing (converging)
    for i in range(5):
        _arrow(ax, (3.7, 8.3 - i * 1.55), (4.3, 8.3 - min(i, 4) * 1.55))
    # processing -> dashboard
    _arrow(ax, (7.8, 4.6), (8.4, 6.0))
    _arrow(ax, (7.8, 3.05), (8.4, 4.25))
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig1_pipeline.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig1_pipeline.png')


def fig2_workflow():
    fig, ax = plt.subplots(figsize=(9.2, 3.1))
    ax.set_xlim(0, 14); ax.set_ylim(0, 4); ax.axis('off')
    steps = ['Hexagon\ncentre',
             'Straight-line\ndistance to\neach facility',
             'Walk-time\nestimate\nt = 1.35 d / v',
             'Per-category\nmetrics +\ncomposite index',
             'Flag worst-\nserved quintile',
             'DBSCAN cluster\n(eps = 0.45 km)',
             'Underserved zones\n+ category gaps']
    fcs = ['#eef3fb', '#eef3fb', '#eafbe7', '#eafbe7', '#fff6e6', '#fdeceb', '#fdeceb']
    ecs = [BLUE, BLUE, GREEN, GREEN, '#e08214', RED, RED]
    w = 1.75
    for i, (s, fc, ec) in enumerate(zip(steps, fcs, ecs)):
        x = 0.15 + i * 1.97
        _box(ax, (x, 1.4), w, 1.5, s, fc=fc, ec=ec, fs=7.2)
        if i < len(steps) - 1:
            _arrow(ax, (x + w, 2.15), (x + w + 0.22, 2.15))
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig2_workflow.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig2_workflow.png')


# ---------------------------------------------------------------------------
# data figures
# ---------------------------------------------------------------------------
def fig3_validation():
    df = pd.read_csv(os.path.join(ROOT, 'outputs', 'verification', 'c4_pairs.csv'))
    df = df[df['t_api_s'] > 0]
    est, api = df['t_est_s'] / 60, df['t_api_s'] / 60
    r = np.corrcoef(est, api)[0, 1]
    fig, ax = plt.subplots(figsize=(4.4, 4.2))
    ax.scatter(api, est, s=6, alpha=0.25, color=BLUE, edgecolors='none')
    lim = max(est.max(), api.max())
    ax.plot([0, lim], [0, lim], color=RED, lw=1.2, ls='--', label='1:1 line')
    ax.set_xlabel('Routed walking time (minutes)')
    ax.set_ylabel('Estimated walking time (minutes)')
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ape = (abs(df['t_est_s'] - df['t_api_s']) / df['t_api_s'] * 100).median()
    ax.text(0.04, 0.94, f'n = {len(df):,}\nr = {r:.3f}\nmedian abs. error = {ape:.1f}%',
            transform=ax.transAxes, va='top', fontsize=8,
            bbox=dict(boxstyle='round', fc='white', ec='#ccc'))
    ax.legend(loc='lower right', fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig3_validation.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig3_validation.png')


def fig5_distribution():
    h = pickle.load(open(os.path.join(ROOT, 'app_data', 'hex_metrics.pkl'), 'rb'))
    b = pickle.load(open(os.path.join(ROOT, 'app_data', 'BD', 'hex_metrics.pkl'), 'rb'))
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.2), sharey=False)
    for ax, d, name, col in [(axes[0], h, 'Former Ho Chi Minh City', BLUE),
                             (axes[1], b, 'Former Binh Duong', GREEN)]:
        s = d['score_15min_city'].astype(float)
        ax.hist(s, bins=40, color=col, alpha=0.85, edgecolor='white', linewidth=0.3)
        ax.axvline(s.median(), color=RED, ls='--', lw=1.2)
        ax.text(s.median() + 2, ax.get_ylim()[1] * 0.9, f'median {s.median():.1f}',
                color=RED, fontsize=8)
        ax.set_title(name, fontsize=9)
        ax.set_xlabel('Weighted accessibility index (0-100)')
        ax.set_ylabel('Number of hexagons')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig5_distribution.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig5_distribution.png')


def _underserved_flag(gdf, col, pct=20):
    from utils.zones import classify_underserved, cluster_underserved
    g = gdf[gdf['geometry'].notna()].copy()
    g['is_underserved'] = classify_underserved(g, col, pct)
    g['zone_id'] = cluster_underserved(g, 'is_underserved', min_hex=3)
    return g


def fig6_bd_education_zones():
    import geopandas as gpd
    b = pickle.load(open(os.path.join(ROOT, 'app_data', 'BD', 'hex_metrics.pkl'), 'rb'))
    g = _underserved_flag(b, '04_GIAO_DUC', 20)
    g = gpd.GeoDataFrame(g, geometry='geometry', crs='EPSG:4326')
    fig, ax = plt.subplots(figsize=(5.6, 4.8))
    g.plot(ax=ax, color=GREY, linewidth=0)
    inzone = g[g['zone_id'] > 0]
    # largest zone highlighted, others a lighter red
    biggest = inzone['zone_id'].value_counts().idxmax()
    inzone[inzone['zone_id'] != biggest].plot(ax=ax, color='#f4a582', linewidth=0)
    inzone[inzone['zone_id'] == biggest].plot(ax=ax, color=RED, linewidth=0)
    ax.set_title('Underserved education zones, former Binh Duong\n'
                 '(red = largest contiguous zone, 6 districts)', fontsize=9)
    ax.set_axis_off()
    ax.set_aspect('equal')
    # legend proxies
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(fc=RED, label='Largest zone (school desert)'),
                       Patch(fc='#f4a582', label='Other underserved zones'),
                       Patch(fc=GREY, label='Adequately served')],
              loc='lower left', fontsize=7, frameon=True)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig6_bd_education_zones.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig6_bd_education_zones.png')


def fig4_hcmc_choropleth():
    import geopandas as gpd
    h = pickle.load(open(os.path.join(ROOT, 'app_data', 'hex_metrics.pkl'), 'rb'))
    g = gpd.GeoDataFrame(h[h['geometry'].notna()].copy(), geometry='geometry', crs='EPSG:4326')
    fig, ax = plt.subplots(figsize=(6.0, 4.8))
    g.plot(ax=ax, column='score_15min_city', cmap='viridis', linewidth=0,
           legend=True, legend_kwds={'label': 'Weighted accessibility index (0-100)',
                                     'shrink': 0.6})
    ax.set_title('Weighted accessibility index, former Ho Chi Minh City', fontsize=9)
    ax.set_axis_off(); ax.set_aspect('equal')
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, 'fig4_hcmc_choropleth.png'), bbox_inches='tight')
    plt.close(fig)
    print('wrote fig4_hcmc_choropleth.png')


if __name__ == '__main__':
    fig1_pipeline()
    fig2_workflow()
    fig3_validation()
    fig4_hcmc_choropleth()
    fig5_distribution()
    fig6_bd_education_zones()
    print('\nAll figures ->', FIGDIR)
