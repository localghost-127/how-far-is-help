"""Pull roads, health facilities and water polygons out of the OSM extract into data/work/*.parquet.

    python scripts/extract_osm.py
"""
from pathlib import Path

import geopandas as gpd
import osmium
import shapely

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'data' / 'work'
BOX = shapely.box(66.0, 23.0, 71.8, 29.2)  # same box as download.py

FACILITY_AMENITIES = {'hospital', 'clinic', 'doctors'}


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    wkb = osmium.geom.WKBFactory()
    roads, facilities, water, broken = [], [], [], 0
    objects = (osmium.FileProcessor(ROOT / 'data/raw/pakistan-latest.osm.pbf').with_locations().with_areas()
               .with_filter(osmium.filter.KeyFilter('highway', 'amenity', 'healthcare', 'natural', 'waterway', 'landuse')))
    for o in objects:
        t = o.tags
        is_road = o.is_way() and 'highway' in t
        is_facility = (o.is_node() or o.is_area()) and (t.get('amenity') in FACILITY_AMENITIES or 'healthcare' in t)
        is_water = o.is_area() and (t.get('natural') == 'water' or t.get('waterway') == 'riverbank'
                                    or t.get('landuse') == 'reservoir')
        if not (is_road or is_facility or is_water):
            continue
        try:
            geom = shapely.from_wkb(wkb.create_linestring(o) if o.is_way() else
                                    wkb.create_point(o) if o.is_node() else wkb.create_multipolygon(o))
        except (RuntimeError, osmium.InvalidLocationError):  # one-node ways, unclosed polygons, nodes outside the extract
            broken += 1
            continue
        if not geom.intersects(BOX):
            continue
        if is_road:
            roads.append((t['highway'], t.get('bridge'), geom))
        if is_facility:
            osm_id = f"{'node' if o.is_node() else 'way' if o.from_way() else 'relation'}/{o.id if o.is_node() else o.orig_id()}"
            facilities.append((osm_id, t.get('amenity'), t.get('healthcare'), t.get('name:en') or t.get('name'),
                               geom.point_on_surface()))
        if is_water:
            water.append((t.get('water'), t.get('intermittent'), t.get('seasonal'), t.get('name'), geom))
    print(f'{len(roads)} roads, {len(facilities)} facilities, {len(water)} water polygons, {broken} broken geometries skipped')
    for name, rows, columns in (
            ('roads', roads, ['highway', 'bridge', 'geometry']),
            ('facilities', facilities, ['osm_id', 'amenity', 'healthcare', 'name', 'geometry']),
            ('water', water, ['water', 'intermittent', 'seasonal', 'name', 'geometry'])):
        gpd.GeoDataFrame(rows, columns=columns, crs=4326).to_parquet(WORK / f'{name}.parquet')


if __name__ == '__main__':
    main()
