"""Build the 100 m grid (data/work/grid.npz), the facility table and the flood layer.

    python scripts/build_grid.py        # after download.py and extract_osm.py
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterio.transform import rowcol
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

from access.cost import cell_sizes
from access.grid import load_speeds, surface_classes

ROOT = Path(__file__).resolve().parents[1]
RAW, WORK, DATA = ROOT / 'data/raw', ROOT / 'data/work', ROOT / 'data'
MARGIN = 0.4   # degrees (about 40 km) around Sindh, so hospitals just outside the province count
TOWN_KM = 5    # a town "has" a mapped hospital if one lies within this distance of its OSM place node
CARE = ['centre', 'clinic', 'doctor', 'hospital', 'yes']  # healthcare=* values that can mean seeing a doctor
NOT_HOSPITAL = r'\bbhu\b|basic health|dispensary|^gd |^ed |^dcd |pphi|phhi|vet|animal|dental|homeo|laborator|medical store|pharmacy'


def districts():
    adm1 = gpd.read_file(RAW / 'PAK_ADM1.geojson').set_index('shapeName')
    adm2 = gpd.read_file(RAW / 'PAK_ADM2.geojson').rename(columns={'shapeName': 'district'})
    inside = adm2.representative_point().within(adm1.geometry['Sindh'])
    return adm2.loc[inside, ['district', 'geometry']].sort_values('district').reset_index(drop=True)


def towns():
    """OSM cities and towns (nodes), read straight from the extract."""
    import osmium
    from shapely import Point
    rows = []
    for o in osmium.FileProcessor(RAW / 'pakistan-latest.osm.pbf', osmium.osm.NODE).with_filter(osmium.filter.KeyFilter('place')):
        if o.tags.get('place') in ('city', 'town'):
            rows.append((o.tags.get('name:en') or o.tags.get('name'), o.tags['place'], Point(o.lon, o.lat)))
    return gpd.GeoDataFrame(rows, columns=['name', 'place', 'geometry'], crs=4326)


def assumed_hospitals(sindh, mapped, population):
    """Towns that official counts say should have a hospital but where OSM maps none.

    A district with n official hospitals is taken to have at least one in each of its n largest towns (cities first, then
    by population within TOWN_KM). Any of those without a mapped hospital within TOWN_KM gets one, at the town's node.
    Kind 'assumed' marks those; kind 'town' marks the remaining towns without one, for the stress test in which every town has one.
    """
    official = pd.read_csv(DATA / 'official_hospitals_2020.csv').set_index('district')
    n = official.drop(columns=['official_units', 'other', 'total']).sum(axis=1)
    t = towns().sjoin(sindh).drop(columns='index_right').reset_index(drop=True)
    t['people'] = [population(p) for p in t.geometry]
    t = t.sort_values(['place', 'people'], ascending=[True, False])  # 'city' sorts before 'town'
    t['kind'] = np.where(t.groupby('district').cumcount() < t.district.map(n), 'assumed', 'town')
    t = t.to_crs(32642)
    near = mapped.to_crs(32642).union_all()
    return t[t.distance(near) > TOWN_KM * 1000].to_crs(4326)


def main():
    sindh = districts()
    w, s, e, n = sindh.total_bounds
    with rasterio.open(RAW / 'pak_ppp_2020_UNadj_constrained.tif') as src:
        window = from_bounds(w - MARGIN, max(s - MARGIN, src.bounds.bottom), e + MARGIN, n + MARGIN, src.transform)
        window = window.round_offsets().round_lengths()
        pop, transform = src.read(1, window=window), src.window_transform(window)
    pop = np.where(pop > 0, pop, 0).astype(np.float32)
    shape = pop.shape
    lat = transform.f + (np.arange(shape[0]) + 0.5) * transform.e
    width, height = cell_sizes(lat, transform.a)

    pakistan = gpd.read_file(RAW / 'PAK_ADM0.geojson')
    land = rasterize(pakistan.geometry, out_shape=shape, transform=transform, dtype=np.uint8).astype(bool)
    district = rasterize(zip(sindh.geometry, range(1, len(sindh) + 1)), out_shape=shape, transform=transform, dtype=np.uint8)
    land |= district > 0  # the province outline and the national outline differ slightly along the coast
    roads = gpd.read_parquet(WORK / 'roads.parquet')
    water = gpd.read_parquet(WORK / 'water.parquet')
    dry_season = (water.intermittent == 'yes') | (water.seasonal == 'yes')
    classes = surface_classes(roads, water[~dry_season], land, transform, pop > 0, load_speeds())

    def people_near(p, km=TOWN_KM):
        r, c = rowcol(transform, p.x, p.y)
        dr, dc = int(km * 1000 / height), int(km * 1000 / width[r])
        return float(pop[max(r - dr, 0):r + dr + 1, max(c - dc, 0):c + dc + 1].sum())

    f = gpd.read_parquet(WORK / 'facilities.parquet')
    f['kind'] = np.select([f.amenity == 'hospital', f.amenity.isin(['clinic', 'doctors']) | f.healthcare.isin(CARE)],
                          ['hospital', 'clinic'], 'other')
    f = f[f.kind != 'other']
    f['looks_like_hospital'] = (f.kind == 'hospital') & ~f.name.fillna('').str.lower().str.contains(NOT_HOSPITAL)
    extra = assumed_hospitals(sindh, f[f.kind == 'hospital'], people_near)
    extra = extra.assign(osm_id='', looks_like_hospital=True)
    f = pd.concat([f, extra[['osm_id', 'name', 'kind', 'looks_like_hospital', 'geometry']]], ignore_index=True)
    f['lon'], f['lat'] = f.geometry.x.round(5), f.geometry.y.round(5)
    f['row'], f['col'] = rowcol(transform, f.lon, f.lat)
    f = f[f.row.between(0, shape[0] - 1) & f.col.between(0, shape[1] - 1)]
    f = f[land[f.row, f.col]]
    f['district'] = np.array(['', *sindh.district])[district[f.row, f.col]]
    # a facility drawn inside a water polygon must still be reachable
    classes[f.row, f.col] = np.maximum(classes[f.row, f.col], 1)
    f.drop(columns=['geometry', 'amenity', 'healthcare']).to_csv(DATA / 'facilities.csv', index=False)

    # flood map: share of each 100 m cell flooded in both maps (band 1) and in the U-Net map (band 2), 255 = not covered
    with rasterio.open(RAW / 'sindh_unet_vs_threshold_2022.tif') as src:
        code = src.read(1)
        bands = []
        for flooded in (code == 2, np.isin(code, (2, 3))):
            share = np.where(code == 0, -1, flooded * 100).astype(np.float32)
            out = np.full(shape, -1, np.float32)
            reproject(share, out, src_transform=src.transform, src_crs=src.crs, src_nodata=-1, dst_transform=transform,
                      dst_crs=4326, dst_nodata=-1, resampling=Resampling.average)
            bands.append(np.where(out < 0, 255, out.round()).astype(np.uint8))
    rows, cols = np.where(bands[0] < 255)
    r0, r1, c0, c1 = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    with rasterio.open(DATA / 'flood_fraction_100m.tif', 'w', driver='GTiff', height=r1 - r0, width=c1 - c0, count=2,
                       dtype='uint8', crs=4326, nodata=255, compress='deflate',
                       transform=transform * transform.translation(c0, r0)) as dst:
        dst.write(np.stack(bands)[:, r0:r1, c0:c1])

    np.savez_compressed(WORK / 'grid.npz', classes=classes, pop=pop, district=district, width=width, height=height,
                        transform=np.array(transform)[:6], names=np.array(sindh.district, dtype=str),
                        flood_origin=[r0, c0])

    print('grid', shape, 'people in Sindh', round(pop[district > 0].sum()))
    print('cells per class', np.bincount(classes.ravel()))
    wet = np.zeros(shape, bool)
    wet[:] = rasterize(water[~dry_season].geometry, out_shape=shape, transform=transform, dtype=np.uint8)
    print('people in water cells', round(pop[wet & (district > 0)].sum()))
    print(f[f.district != ''].groupby('kind').size().to_dict(), 'outside Sindh', (f.district == '').sum())
    print('named like something else', ((f.kind == 'hospital') & ~f.looks_like_hospital & (f.district != '')).sum())
    print(f[f.kind == 'assumed'][['name', 'district']].to_string())
    box = bands[0] < 255
    for i, label in enumerate(('both maps', 'U-Net')):
        print(label, 'flooded cells', ((bands[i] >= 50) & box).sum(), 'people in them', round(pop[(bands[i] >= 50) & box].sum()))
    print('people in the flood box', round(pop[box].sum()))


if __name__ == '__main__':
    main()
