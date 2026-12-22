"""Compare my travel times with the Malaria Atlas Project map (motorised, 2019) on its 1 km grid.

    python scripts/run_validation.py     # after run_access.py
"""
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject

from common import DATA, LIMIT, ROOT, SPEEDS, WORK, classes, district, grid, names, people, pop, scratch_grid, site_covers


def main():
    with rasterio.open(ROOT / 'data/raw/map_travel_time_healthcare_2019.tif') as src:
        theirs, theirs_transform = src.read(1), src.transform
        theirs = np.where(theirs == src.nodata, np.nan, theirs)
    mine_transform = Affine(*grid['transform'])

    def to_1km(values, how):
        out = np.full(theirs.shape, np.nan, np.float32)
        reproject(values.astype(np.float32), out, src_transform=mine_transform, src_crs=4326, src_nodata=np.nan,
                  dst_transform=theirs_transform, dst_crs=4326, dst_nodata=np.nan, resampling=how)
        return out

    columns = {'map': theirs, 'people': to_1km(np.where(district > 0, pop, 0), Resampling.sum),
               'district': to_1km(np.where(district > 0, district, np.nan), Resampling.mode)}
    for name in ('osm', 'osm_any_care'):
        minutes = np.load(WORK / f'minutes_{name}.npy')
        columns[name] = to_1km(np.where(np.isfinite(minutes) & (classes > 0), minutes, np.nan), Resampling.average)
    keep = np.all([np.isfinite(columns[c]) for c in ('map', 'district', 'osm', 'osm_any_care')], axis=0)
    row, col = np.nonzero(keep)
    np.savez_compressed(DATA / 'validation_1km.npz', districts=names, row=row.astype(np.int16), col=col.astype(np.int16),
                        **{k: np.nan_to_num(v[keep]).astype(np.float32).round(2) for k, v in columns.items()})
    print(keep.sum(), 'pixels of 1 km compared')

    # the people each chosen site would newly reach: does the other map also put them more than 60 minutes away?
    at_100m = np.full(pop.shape, np.nan, np.float32)
    reproject(theirs.astype(np.float32), at_100m, src_transform=theirs_transform, src_crs=4326, src_nodata=np.nan,
              dst_transform=mine_transform, dst_crs=4326, dst_nodata=np.nan, resampling=Resampling.nearest)
    sites, rows, scratch = pd.read_csv(DATA / 'candidate_sites.csv', index_col='site'), [], scratch_grid()
    for name in ('osm', 'osm_official'):
        minutes = np.load(WORK / f'minutes_{name}.npy').ravel()
        far = people[minutes[people] > LIMIT]
        wanted = np.full(classes.size, -1, np.int32)
        wanted[far] = np.arange(len(far))
        five = [int(x) for x in pd.read_csv(DATA / f'siting_{name}.csv').set_index('k').exact_sites[5].split()]
        for site, cover in zip(five, site_covers(sites.cell[five], wanted, SPEEDS, scratch)):
            cells = far[cover]
            n = pop.ravel()[cells]
            rows.append((name, site, sites.district[site], n.sum(), n[at_100m.ravel()[cells] > LIMIT].sum()))
    table = pd.DataFrame(rows, columns=['set', 'site', 'district', 'newly_reached', 'also_far_on_map'])
    table.round(1).to_csv(DATA / 'sites_vs_map.csv', index=False)
    print(table.round(0).to_string())


if __name__ == '__main__':
    main()
