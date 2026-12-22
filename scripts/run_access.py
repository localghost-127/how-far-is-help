"""Travel times, siting and floods with the base speeds. Writes compact outputs to data/ and rasters to data/work/.

    python scripts/run_access.py
"""
import time

import numpy as np
import pandas as pd
import rasterio

from access.siting import covered, exact, greedy, group_demand
from common import (DATA, LIMIT, SPEEDS, WORK, candidates, classes, facilities, grid, histogram, minutes_from, names,
                    parallel, people, people_n, pop, scratch_grid, site_covers, sources, THREADS)

FLOODED_SHARE = 50     # % of a 100 m cell under water before it counts as flooded
FLOOD_SPEED = 2.5      # km/h, half of walking: OSRM's foot profile halves speed on mud


def siting(name, minutes, sites):
    """Exact and greedy answers for one hospital set. Saves the coverage sets so results.py can solve them again."""
    far = people[minutes.ravel()[people] > LIMIT]
    wanted = np.full(classes.size, -1, np.int32)
    wanted[far] = np.arange(len(far))
    chunks = np.array_split(sites.cell.to_numpy(), THREADS * 8)
    covers = [c for part in parallel(lambda cells: site_covers(cells, wanted, SPEEDS, scratch_grid()), chunks) for c in part]
    gain = np.array([pop.ravel()[far[c]].sum() for c in covers])
    keep = np.flatnonzero(gain > 0)
    groups, weights = group_demand([covers[j] for j in keep], pop.ravel()[far].astype(float))
    print(name, len(far), 'far cells,', len(keep), 'useful sites,', len(weights), 'groups, best single gains', np.sort(gain)[-5:])
    np.savez_compressed(DATA / f'siting_{name}.npz', site=keep, start=np.cumsum([0] + [len(g) for g in groups]),
                        group=np.concatenate(groups).astype(np.int32), people=weights,
                        far_people=pop.ravel()[far].sum(dtype=float))
    rows = []
    order = greedy(groups, weights, 10)
    for k in range(1, 11):
        t0 = time.time()
        best = exact(groups, weights, k)
        rows.append({'k': k, 'exact_people': covered(groups, weights, best), 'greedy_people': covered(groups, weights, order[:k]),
                     'exact_sites': ' '.join(str(keep[j]) for j in sorted(best)), 'greedy_sites': ' '.join(str(keep[j]) for j in order[:k])})
        print(rows[-1], round(time.time() - t0, 1), 's')
    pd.DataFrame(rows).to_csv(DATA / f'siting_{name}.csv', index=False)


def floods():
    with rasterio.open(DATA / 'flood_fraction_100m.tif') as src:
        share = src.read()
    r0, c0 = grid['flood_origin']
    window = np.s_[r0:r0 + share.shape[1], c0:c0 + share.shape[2]]
    box = np.zeros(classes.shape, bool)
    box[window] = share[0] < 255
    in_box = box.ravel()[people]
    out = {}
    for name in ('osm', 'osm_official'):
        dry = minutes_from(sources(name))
        out[f'{name}|before'] = histogram(dry, people_n * in_box)
        for i, extent in enumerate(('both', 'unet')):
            wet = np.zeros(classes.shape, bool)
            wet[window] = (share[i] >= FLOODED_SHARE) & (share[i] < 255)
            home_wet = wet.ravel()[people]
            out[f'{name}|{extent}|before|dry_home'] = histogram(dry, people_n * (in_box & ~home_wet))
            for mode, speed in (('cut', None), ('slow', FLOOD_SPEED)):
                surface = classes.copy()
                surface[wet & (classes > 0)] = 0 if speed is None else len(SPEEDS) + 1
                after = minutes_from(sources(name), np.append(SPEEDS, speed or 1), surface)
                out[f'{name}|{extent}|{mode}|dry_home'] = histogram(after, people_n * (in_box & ~home_wet))
                out[f'{name}|{extent}|{mode}|wet_home'] = histogram(after, people_n * (in_box & home_wet))
                if extent == 'both':
                    np.save(WORK / f'flood_{name}_{mode}.npy', after[window])
        np.save(WORK / f'flood_{name}_before.npy', dry[window])
    return out


def main():
    hist = {}
    minutes = {}
    for name in ('osm', 'osm_official', 'every_town', 'osm_strict', 'osm_any_care'):
        minutes[name] = minutes_from(sources(name))
        hist[name] = histogram(minutes[name])
        np.save(WORK / f'minutes_{name}.npy', minutes[name])
    for factor in (0.7, 1.3):  # every speed wrong in the same direction
        for name in ('osm', 'osm_official'):
            hist[f'{name}|all_speeds_x{factor}'] = histogram(minutes_from(sources(name), SPEEDS * factor))
    np.savez_compressed(DATA / 'people_by_minute.npz', districts=names, **{k: v.astype(np.float32) for k, v in hist.items()})
    np.savez_compressed(DATA / 'flood_people_by_minute.npz', districts=names, **{k: v.astype(np.float32) for k, v in floods().items()})
    sites = candidates()
    sites.to_csv(DATA / 'candidate_sites.csv', index_label='site')
    print(sites.type.value_counts().to_dict())
    for name in ('osm', 'osm_official', 'every_town'):
        siting(name, minutes[name], sites)


if __name__ == '__main__':
    main()
