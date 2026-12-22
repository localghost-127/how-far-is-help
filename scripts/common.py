"""What the run scripts share: the grid, the hospital sets, candidate sites and the travel-time histograms."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from access.cost import search, travel_time
from access.grid import friction, load_speeds

ROOT = Path(__file__).resolve().parents[1]
DATA, WORK = ROOT / 'data', ROOT / 'data/work'
THREADS = 8
LIMIT = 60  # minutes
SPEEDS = np.array([s['speed'] for s in load_speeds().values()], float)

grid = np.load(WORK / 'grid.npz')
classes, pop, district, width = (grid[k] for k in ('classes', 'pop', 'district', 'width'))
height, names = float(grid['height']), grid['names'].tolist()
facilities = pd.read_csv(DATA / 'facilities.csv')
facilities['cell'] = facilities.row * classes.shape[1] + facilities.col
people = np.flatnonzero((pop > 0) & (district > 0))  # populated cells in Sindh
people_n, people_d = pop.ravel()[people], district.ravel()[people].astype(int)

HOSPITAL_SETS = {
    'osm': facilities.kind == 'hospital',
    'osm_official': facilities.kind.isin(['hospital', 'assumed']),
    'every_town': facilities.kind.isin(['hospital', 'assumed', 'town']),
    'osm_strict': (facilities.kind == 'hospital') & facilities.looks_like_hospital,
    'osm_any_care': facilities.kind.isin(['hospital', 'clinic']),
}


def sources(name):
    return np.unique(facilities.cell[HOSPITAL_SETS[name]])


def minutes_from(cells, speeds=SPEEDS, surface=classes):
    return travel_time(surface, friction(speeds), width, height, cells)


def histogram(minutes, weights=None):
    """People by district (rows) and whole minute (columns 0-1440; the last column is longer or unreachable)."""
    t = minutes.ravel()[people]
    # ceil, so that column m holds times in (m-1, m] and "within 60 minutes" is columns 0..60
    m = np.where(t <= 1440, np.ceil(np.minimum(t, 1440)), 1441).astype(int)
    w = people_n if weights is None else weights
    return np.bincount((people_d - 1) * 1442 + m, w, minlength=len(names) * 1442).reshape(len(names), 1442)


def candidates():
    """Existing clinics in Sindh, plus one road cell per 0.1 degree tile: the road cell nearest the tile centre."""
    clinics = facilities[(facilities.kind == 'clinic') & facilities.district.notna()]
    sites = [(c, 'clinic', n) for c, n in zip(clinics.cell, clinics.name)]
    size = 120  # cells
    for r0 in range(0, classes.shape[0], size):
        for c0 in range(0, classes.shape[1], size):
            road = (classes[r0:r0 + size, c0:c0 + size] >= 2) & (district[r0:r0 + size, c0:c0 + size] > 0)
            if road.any():
                r, c = np.nonzero(road)
                i = np.argmin((r - size / 2) ** 2 + (c - size / 2) ** 2)
                sites.append(((r0 + r[i]) * classes.shape[1] + c0 + c[i], 'grid', ''))
    t = pd.DataFrame(sites, columns=['cell', 'type', 'name']).drop_duplicates('cell').reset_index(drop=True)
    a, _, west, _, e, north = grid['transform']
    r, c = t.cell // classes.shape[1], t.cell % classes.shape[1]
    t['lon'], t['lat'] = (west + (c + .5) * a).round(4), (north + (r + .5) * e).round(4)
    t['district'] = [names[d - 1] for d in district.ravel()[t.cell]]
    return t


def site_covers(cells, wanted, speeds, scratch):
    """For each site, the positions (in the flat list of wanted cells) within LIMIT minutes. wanted: flat grid of position or -1."""
    f, out = friction(speeds), []
    for cell in cells:
        reached = search(classes, f, width, height, np.array([cell]), np.float32(LIMIT), scratch)
        scratch.ravel()[reached] = np.inf
        hit = wanted[reached]
        out.append(np.sort(hit[hit >= 0]))
    return out


def scratch_grid():
    return np.full(classes.shape, np.inf, np.float32)


def parallel(function, jobs, threads=THREADS):
    with ThreadPoolExecutor(threads) as pool:
        return list(pool.map(function, jobs))
