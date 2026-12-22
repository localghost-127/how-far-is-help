"""Draw every figure in docs/figures/ from data/ (and, for the maps, the rasters run_access.py leaves in data/work/).

    python scripts/make_figures.py
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap, TwoSlopeNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from access.results import DATA, ROOT, access_table, compute

BG, TXT, TXT2, GRID = '#12181b', '#e6edf0', '#9aa7ad', '#263036'
CYAN, AMBER, NEUTRAL = '#38c5ec', '#d9a85b', '#3a454b'
OUT = ROOT / 'docs/figures'
WORK = DATA / 'work'
FOOT = 'github.com/localghost-127/how-far-is-help'
SETS = {'osm_official': 'OSM + official hospitals (assumed sites)', 'osm': 'OSM hospitals only'}
COLOUR = {'osm_official': CYAN, 'osm': AMBER}
STEPS = [0, 15, 30, 60, 120, 240, 10_000]
TIMES = ListedColormap(['#c9f1fc', '#8fdcf3', '#38c5ec', '#1f86a6', '#17566d', '#1b323c'])

plt.rcParams.update({'font.size': 10, 'text.color': TXT, 'axes.labelcolor': TXT2, 'xtick.color': TXT2, 'ytick.color': TXT2,
                     'figure.facecolor': BG, 'axes.facecolor': BG, 'savefig.facecolor': BG, 'axes.edgecolor': GRID,
                     'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'savefig.dpi': 150})


def save(fig, name, note=''):
    fig.text(0.01, 0.01, note, fontsize=8.5, color=TXT2, va='bottom')
    fig.text(0.99, 0.01, FOOT, fontsize=8.5, color=TXT2, ha='right', va='bottom')
    fig.savefig(OUT / name)
    plt.close(fig)


def title(fig, text, sub):
    fig.text(0.01, 0.985, text, fontsize=15, fontweight='bold', va='top')
    fig.text(0.01, 0.985 - 0.42 / fig.get_figheight(), sub, fontsize=10, color=TXT2, va='top')


def bare(ax, extent, lat=26):
    ax.set_xticks([]), ax.set_yticks([]), ax.set_xlabel(''), ax.set_ylabel('')
    ax.spines[:].set_visible(False)
    ax.set_xlim(extent[:2]), ax.set_ylim(extent[2:])
    ax.set_aspect(1 / np.cos(np.radians(lat)))


def shrink(a, n):
    """Median of n x n blocks, ignoring cells with no value."""
    r, c = (s // n * n for s in a.shape)
    b = a[:r, :c].reshape(r // n, n, c // n, n).swapaxes(1, 2).reshape(r // n, c // n, -1)
    with np.errstate(all='ignore'):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            return np.nanmedian(b, -1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n = compute(solve=False)
    grid = np.load(WORK / 'grid.npz')
    a, _, west, _, e, north = grid['transform']
    rows, cols = grid['classes'].shape
    extent = (west, west + cols * a, north + rows * e, north)
    sindh = gpd.read_file(DATA / 'raw/PAK_ADM2.geojson')
    sindh = sindh[sindh.shapeName.isin(grid['names'])]
    x0, y0, x1, y1 = sindh.total_bounds
    view = (x0 - .1, x1 + .1, y0 - .1, y1 + .1)
    inside = grid['district'] > 0
    facilities = pd.read_csv(DATA / 'facilities.csv')

    # 1. travel time
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 8.2))
    fig.subplots_adjust(0.01, 0.1, 0.99, 0.88, wspace=0.02)
    title(fig, 'Most of Sindh is within an hour of a hospital, if you have a vehicle. The desert and the delta are not.',
          'Minutes to the nearest hospital: walking off-road at 5 km/h, driving on roads. Blank = water or no route.')
    for ax, s in zip(axes, ('osm', 'osm_official')):
        t = np.where(inside & np.isfinite(m := np.load(WORK / f'minutes_{s}.npy')) & (grid['classes'] > 0), m, np.nan)
        im = ax.imshow(shrink(t, 6), extent=extent, cmap=TIMES, norm=BoundaryNorm(STEPS, TIMES.N), interpolation='nearest')
        sindh.boundary.plot(ax=ax, color=BG, lw=0.7)
        f = facilities[facilities.kind.isin(['hospital'])]
        ax.scatter(f.lon, f.lat, s=3, color='#ffffff', lw=0)
        if s == 'osm_official':
            g = facilities[facilities.kind == 'assumed']
            ax.scatter(g.lon, g.lat, s=26, color=AMBER, ec=BG, lw=0.8)
        bare(ax, view)
        ax.set_title(f"{SETS[s]}: {n[f'{s}.within_60']:.1%} of people within 60 min", loc='left', fontsize=11, color=TXT)
    axes[1].legend(handles=[Line2D([], [], ls='', marker='o', ms=3, color='#ffffff', label='hospital mapped in OSM'),
                            Line2D([], [], ls='', marker='o', ms=6, color=AMBER, label='town assumed to have one')],
                   loc='lower right', fontsize=9)
    cb = fig.colorbar(im, cax=fig.add_axes([0.3, 0.065, 0.4, 0.016]), orientation='horizontal', ticks=STEPS[:-1])
    cb.ax.set_xticklabels(['0', '15', '30', '60', '120', '240 min'])
    cb.outline.set_visible(False)
    save(fig, 'travel_time.png')

    # 2. districts
    t = access_table().iloc[::-1].reset_index(drop=True)
    mc = pd.read_csv(DATA / 'mc_access.csv')
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 8.6), sharey=True)
    fig.subplots_adjust(0.14, 0.11, 0.98, 0.85, wspace=0.06)
    title(fig, 'Tharparkar and Thatta are the furthest from help. Elsewhere the answer depends on the hospital list.',
          'Share of people beyond 30 and beyond 60 minutes of a hospital, by district. '
          'Lines: 95% of 200 runs with every speed varied by up to ±30%.')
    for ax, m in zip(axes, (60, 30)):
        for i, s in enumerate(SETS):
            y = np.arange(len(t)) + (0.2 if i == 0 else -0.2)
            q = mc[mc.set == s].groupby('area')[f'within_{m}'].quantile([.025, .975]).unstack().loc[t.district]
            ax.barh(y, 100 * (1 - t[f'{s}_within_{m}']), 0.36, color=COLOUR[s], label=SETS[s])
            ax.hlines(y, 100 * (1 - q[.975]), 100 * (1 - q[.025]), color=TXT, lw=1)
        ax.set_yticks(range(len(t)), t.district, color=TXT)
        ax.set_title(f'More than {m} minutes away (% of people)', loc='left', fontsize=11, color=TXT)
        ax.grid(axis='x', color=GRID, lw=0.8), ax.set_axisbelow(True), ax.tick_params(length=0)
        ax.spines[:].set_visible(False), ax.set_xlim(0)
    axes[0].legend(loc='lower right', fontsize=9)
    save(fig, 'districts.png')

    # 3. where to build, k = 5
    sites = pd.read_csv(DATA / 'candidate_sites.csv', index_col='site')
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 8.0))
    fig.subplots_adjust(0.01, 0.06, 0.99, 0.87, wspace=0.02)
    title(fig, 'Where five new hospitals would reach the most people',
          'Dots: people more than 60 minutes from a hospital today. Rings: the exact best five, with the share of runs with varied '
          'speeds that put a site within 20 km.')
    for ax, s in zip(axes, ('osm', 'osm_official')):
        far = inside & (grid['pop'] > 0) & (np.load(WORK / f'minutes_{s}.npy') > 60)
        r, c = np.nonzero(far)
        sindh.plot(ax=ax, color='#1b2429', ec=NEUTRAL, lw=0.7)
        ax.scatter(west + c * a, north + r * e, s=grid['pop'][far] / 60, color=AMBER, alpha=0.55, lw=0)
        best = [int(x) for x in pd.read_csv(DATA / f'siting_{s}.csv').set_index('k').exact_sites[5].split()]
        for j in best:
            p = sites.loc[j]
            ax.scatter(p.lon, p.lat, s=190, fc='none', ec=CYAN, lw=2.2)
            left = p.lon > 70
            ax.annotate(f"{p.district}\n{n[f'mc_siting.{s}.near_{j}']:.0%} of runs", (p.lon, p.lat), (-13 if left else 13, 0),
                        textcoords='offset points', ha='right' if left else 'left', va='center', fontsize=9.5, color=TXT,
                        bbox={'fc': '#1b2429', 'ec': 'none', 'alpha': 0.75, 'pad': 1.5})
        bare(ax, view)
        ax.set_title(f"{SETS[s]}: +{n[f'siting.{s}.exact_5'] / 1e3:,.0f},000 people within 60 min", loc='left', fontsize=11, color=TXT)
    save(fig, 'sites_k5.png', 'Sites are clinics or points on a 10 km grid, so read a ring as an area, not an address.')

    # 4. greedy and exact
    fig, ax = plt.subplots(figsize=(9.6, 5.8))
    fig.subplots_adjust(0.09, 0.15, 0.97, 0.83)
    title(fig, 'Each extra hospital helps fewer people; greedy keeps up with exact',
          'People newly within 60 minutes, by number of new hospitals')
    for s in SETS:
        d = pd.read_csv(DATA / f'siting_{s}.csv')
        k = np.r_[0, d.k]
        ax.plot(k, np.r_[0, d.exact_people] / 1e3, color=COLOUR[s], lw=2)
        ax.plot(d.k, d.greedy_people / 1e3, 'o', ms=8, color=COLOUR[s], mec=BG, mew=1.5)
        ax.annotate(SETS[s], (10, d.exact_people.iloc[-1] / 1e3), (0, 12), textcoords='offset points', ha='right', fontsize=10, color=TXT)
    ax.set_xlabel('new hospitals (k)'), ax.set_ylabel('thousand people')
    ax.set_xticks(range(11)), ax.set_ylim(0, 740), ax.grid(axis='y', color=GRID, lw=0.8), ax.set_axisbelow(True)
    ax.legend(handles=[Line2D([], [], color=TXT2, lw=2, label='exact (integer program)'),
                       Line2D([], [], ls='', marker='o', ms=8, color=TXT2, label='greedy')], loc='upper left')
    save(fig, 'greedy_vs_exact.png')

    # 5. floods
    with rasterio.open(DATA / 'flood_fraction_100m.tif') as src:
        share, b = src.read(1), src.bounds
    fe = (b.left, b.right, b.bottom, b.top)
    r0, c0 = grid['flood_origin']
    window = np.s_[r0:r0 + share.shape[0], c0:c0 + share.shape[1]]
    dry_land = (share < 255) & (grid['classes'][window] > 0)
    fig, axes = plt.subplots(1, 3, figsize=(12.8, 8.0))
    fig.subplots_adjust(0.01, 0.1, 0.99, 0.86, wspace=0.03)
    title(fig, 'When the flood cuts the roads, whole areas lose their way to a hospital',
          'Dadu and its neighbours, 30 Aug to 11 Sep 2022. Minutes to a hospital, OSM + official set; flood = both of my flood maps agree.')
    for ax, (kind, label) in zip(axes, (('before', 'Before'), ('cut', 'Flooded cells impassable'), ('slow', 'Flooded cells at 2.5 km/h'))):
        t = np.load(WORK / f'flood_osm_official_{kind}.npy')
        no_route = dry_land & ~np.isfinite(t)
        ax.imshow(np.where(no_route, 1.0, np.nan), extent=fe, cmap=ListedColormap([AMBER]), interpolation='nearest')
        im = ax.imshow(np.where(dry_land & np.isfinite(t), t, np.nan), extent=fe, cmap=TIMES, norm=BoundaryNorm(STEPS, TIMES.N), interpolation='nearest')
        sindh.boundary.plot(ax=ax, color=BG, lw=0.9)
        bare(ax, fe)
        within = n['flood.osm_official.both.cut.before'] if kind == 'before' else n[f'flood.osm_official.both.{kind}.after']
        ax.set_title(f'{label}: {within:.0%} within 60 min', loc='left', fontsize=11, color=TXT)
    cb = fig.colorbar(im, cax=fig.add_axes([0.2, 0.065, 0.35, 0.016]), orientation='horizontal', ticks=STEPS[:-1])
    cb.ax.set_xticklabels(['0', '15', '30', '60', '120', '240 min']), cb.outline.set_visible(False)
    fig.legend(handles=[Patch(color=AMBER, label='no route (flooded or cut off)')], loc=(0.6, 0.05), fontsize=9.5)
    save(fig, 'flood_access.png')

    # 6. against the Malaria Atlas Project
    v = np.load(DATA / 'validation_1km.npz')
    with rasterio.open(DATA / 'raw/map_travel_time_healthcare_2019.tif') as src:
        diff = np.full(src.shape, np.nan)
        me = (src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top)
    diff[v['row'], v['col']] = v['osm_any_care'] - v['map']
    fig, ax = plt.subplots(figsize=(8.4, 8.2))
    fig.subplots_adjust(0.01, 0.1, 0.99, 0.87)
    title(fig, 'Where my travel times differ from the Malaria Atlas Project map',
          'Mine (OSM hospitals and clinics) minus theirs (motorised, 2019), minutes, 1 km cells')
    im = ax.imshow(diff, extent=me, cmap=LinearSegmentedColormap.from_list('d', [CYAN, NEUTRAL, AMBER]),
                   norm=TwoSlopeNorm(0, -120, 120), interpolation='nearest')
    sindh.boundary.plot(ax=ax, color=BG, lw=0.7)
    bare(ax, view)
    cb = fig.colorbar(im, cax=fig.add_axes([0.3, 0.065, 0.4, 0.016]), orientation='horizontal', ticks=[-120, -60, 0, 60, 120])
    cb.ax.set_xticklabels(['mine faster', '-60', '0', '+60', 'mine slower']), cb.outline.set_visible(False)
    save(fig, 'map_comparison.png')


if __name__ == '__main__':
    main()
