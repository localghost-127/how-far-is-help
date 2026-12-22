"""How far do the answers move when the speeds and the hospital list are wrong?

    python scripts/run_uncertainty.py    # after run_access.py; takes hours, saves as it goes and picks up where it stopped
"""
import csv
import hashlib
import sys

import numpy as np
import pandas as pd

from access.siting import covered, exact, greedy, group_demand
from common import (DATA, LIMIT, SPEEDS, classes, district, histogram, minutes_from, names, parallel, people, pop, scratch_grid,
                    site_covers, sources)

RUNS, SPREAD, DROPS, SEED = 200, 0.3, 50, 20221222
K = 5
MAIN_SITE = 1574  # the site the write-up recommends; its own gain is tracked in every run
POOL = 150


def summary(minutes):
    """Share of people within 30, 60 and 120 minutes, by district and for Sindh."""
    h = histogram(minutes)
    h = np.vstack([h, h.sum(0)])
    return (np.cumsum(h, 1)[:, [30, 60, 120]] / h.sum(1, keepdims=True)).round(5)


def pool_of(name):
    """Sites worth trying in the Monte Carlo: the POOL best alone at base speeds and the POOL best with every speed 30%
    lower, when most people are far. Searching all of them in every run would take days."""
    sites = pd.read_csv(DATA / 'candidate_sites.csv').cell.to_numpy()
    keep = set()
    for factor in (1.0, 1 - SPREAD):
        covers, weights = far_covers(name, sites, SPEEDS * factor, threads=True)
        gain = np.array([weights[c].sum() for c in covers])
        keep |= set(np.argsort(-gain)[:POOL][np.sort(gain)[::-1][:POOL] > 0])
    return np.array(sorted(keep))


def far_covers(name, cells, speeds, threads=False):
    minutes = minutes_from(sources(name), speeds)
    far = people[minutes.ravel()[people] > LIMIT]
    wanted = np.full(classes.size, -1, np.int32)
    wanted[far] = np.arange(len(far))
    search = lambda part: site_covers(part, wanted, speeds, scratch_grid())
    covers = [c for part in parallel(search, np.array_split(cells, 64)) for c in part] if threads else search(cells)
    return covers, pop.ravel()[far].astype(float)


def check_inputs():
    """Refuse to add runs to files made from other inputs (a new OSM extract, other speeds, other candidate sites)."""
    cells = pd.read_csv(DATA / 'candidate_sites.csv').cell.to_numpy()
    digest = hashlib.sha256()
    for a in (classes, pop, district, sources('osm'), sources('osm_official'), cells, SPEEDS):
        digest.update(np.ascontiguousarray(a).tobytes())
    path = DATA / 'mc_inputs.sha256'
    if path.exists() and path.read_text().strip() != digest.hexdigest():
        sys.exit('The grid, hospitals, sites or speeds changed since data/mc_*.csv were made. Delete data/mc_* and run again.')
    if not path.exists() and list(DATA.glob('mc_*.csv')):
        sys.exit('data/mc_*.csv exist but mc_inputs.sha256 is missing, so I cannot tell what they were made from. Delete data/mc_*.')
    path.write_text(digest.hexdigest() + '\n')


def append(path, header, rows):
    new = not path.exists()
    with open(path, 'a', newline='') as f:
        w = csv.writer(f)
        if new:
            w.writerow(header)
        w.writerows(rows)


def main():
    check_inputs()
    rng = np.random.default_rng(SEED)
    factors = rng.uniform(1 - SPREAD, 1 + SPREAD, (RUNS, len(SPEEDS)))
    pd.DataFrame(factors).to_csv(DATA / 'mc_speed_factors.csv', index_label='run')
    areas = [*names, 'Sindh']
    header = ['set', 'run', 'area', 'within_30', 'within_60', 'within_120']

    def done(path):
        return set(map(tuple, pd.read_csv(path)[['set', 'run']].drop_duplicates().to_numpy())) if path.exists() else set()

    path = DATA / 'mc_access.csv'
    jobs = [(s, r) for s in ('osm', 'osm_official') for r in range(RUNS) if (s, r) not in done(path)]

    def one(job):
        name, run = job
        return [(name, run, a, *v) for a, v in zip(areas, summary(minutes_from(sources(name), SPEEDS * factors[run])))]
    for i in range(0, len(jobs), 16):
        append(path, header, [row for rows in parallel(one, jobs[i:i + 16]) for row in rows])
        print('speeds', i + 16, 'of', len(jobs), flush=True)

    path = DATA / 'mc_drop_hospitals.csv'
    drops = {(s, r): np.random.default_rng([SEED, r]).random(len(sources(s))) for s in ('osm', 'osm_official') for r in range(DROPS)}
    jobs = [j for j in drops if j not in done(path)]

    def drop(job):
        cells, u = sources(job[0]), drops[job]
        kept = cells[np.argsort(u)[round(0.1 * len(cells)):]]
        return [(*job, a, *v) for a, v in zip(areas, summary(minutes_from(kept)))]
    for i in range(0, len(jobs), 16):
        append(path, header, [row for rows in parallel(drop, jobs[i:i + 16]) for row in rows])
        print('drops', i + 16, 'of', len(jobs), flush=True)

    path = DATA / 'mc_siting.csv'
    all_sites = pd.read_csv(DATA / 'candidate_sites.csv')
    for name in sys.argv[1:] or ('osm_official', 'osm'):
        pool = pool_of(name)
        base = pd.read_csv(DATA / f'siting_{name}.csv').set_index('k').exact_sites
        assert set(map(int, base[K].split())) <= set(pool), 'the base answer must be in the pool'
        print(name, 'pool of', len(pool), flush=True)

        def site(job):
            _, run = job
            covers, weights = far_covers(name, all_sites.cell.to_numpy()[pool], SPEEDS * factors[run])
            groups, grouped = group_demand(covers, weights)
            best, quick = exact(groups, grouped, K), greedy(groups, grouped, K)
            fixed = [int(np.flatnonzero(pool == int(s))[0]) for s in base[K].split()]
            return (name, run, weights.sum().round(), covered(groups, grouped, best), covered(groups, grouped, quick),
                    covered(groups, grouped, fixed), ' '.join(str(pool[j]) for j in sorted(best)))
        jobs = [(name, r) for r in range(RUNS) if (name, r) not in done(path)]
        for i in range(0, len(jobs), 8):
            append(path, ['set', 'run', 'far_people', 'exact_people', 'greedy_people', 'base_sites_people', 'exact_sites'],
                   parallel(site, jobs[i:i + 8]))
            print('siting', name, i + 8, 'of', len(jobs), flush=True)


    path = DATA / 'mc_main_site.csv'
    cell = all_sites.cell.to_numpy()[[MAIN_SITE]]

    def main_site(job):
        name, run = job
        covers, weights = far_covers(name, cell, SPEEDS * factors[run])
        return (name, run, weights.sum().round(), weights[covers[0]].sum())
    jobs = [('osm_official', r) for r in range(RUNS) if ('osm_official', r) not in done(path)]
    for i in range(0, len(jobs), 8):
        append(path, ['set', 'run', 'far_people', 'people'], parallel(main_site, jobs[i:i + 8]))


if __name__ == '__main__':
    main()
