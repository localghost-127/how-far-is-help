"""Compare my travel times with the Malaria Atlas Project map (motorised, 2019) on its 1 km grid.

    python scripts/run_validation.py     # after run_access.py
"""
import numpy as np
import rasterio
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject

from common import DATA, ROOT, WORK, classes, district, grid, names, pop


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


if __name__ == '__main__':
    main()
