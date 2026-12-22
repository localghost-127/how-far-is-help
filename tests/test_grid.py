import geopandas as gpd
import numpy as np
import pytest
from rasterio.transform import from_origin
from shapely import LineString, box

from access.grid import IMPASSABLE, WALK, friction, load_speeds, surface_classes

TABLE = load_speeds()
CODE = {name: i for i, name in enumerate(TABLE, start=1)}


def build(roads=(), water=(), land=None, populated=None):
    shape = (5, 5)
    roads = gpd.GeoDataFrame(list(roads) or None, columns=['highway', 'geometry'], geometry='geometry')
    return surface_classes(roads, gpd.GeoDataFrame(geometry=list(water)),
                           np.ones(shape, bool) if land is None else land, from_origin(0, 5, 1, 1),
                           np.zeros(shape, bool) if populated is None else populated, TABLE)


def test_friction_values():
    f = friction([5, 60])
    assert np.isinf(f[IMPASSABLE])
    assert f[1:] == pytest.approx([0.012, 0.001])  # 5 km/h = 12 min per km


def test_table_runs_slowest_to_fastest_and_starts_with_walking():
    speeds = [s['speed'] for s in TABLE.values()]
    assert speeds == sorted(speeds) and next(iter(TABLE)) == 'walk'


def test_road_crosses_water_and_fastest_class_wins():
    lake = box(2, 0, 3, 5)  # column 2
    g = build([('primary', LineString([(0, 2.5), (5, 2.5)])), ('residential', LineString([(0.5, 0), (0.5, 5)]))], [lake])
    assert (g[2] == CODE['primary']).all()  # bridge over column 2, and it beats the residential street in column 0
    assert (g[[0, 1, 3, 4], 2] == IMPASSABLE).all()
    assert g[0, 0] == CODE['local'] and g[0, 4] == WALK


def test_road_classes_missing_from_the_table_are_ignored():
    assert (build([('construction', LineString([(0, 2.5), (5, 2.5)]))]) == WALK).all()


def test_people_on_water_can_leave_but_the_border_is_closed_even_to_roads():
    populated = np.zeros((5, 5), bool)
    populated[0, 2] = True
    land = np.ones((5, 5), bool)
    land[:, 4] = False
    g = build([('trunk', LineString([(0, 2.5), (5, 2.5)]))], [box(2, 0, 3, 5)], land, populated)
    assert g[0, 2] == WALK
    assert g[2, 4] == IMPASSABLE


def test_diagonal_road_stays_connected():
    g = build([('trunk', LineString([(0, 0), (5, 5)]))])
    assert (np.diag(g[::-1]) == CODE['trunk']).all()
