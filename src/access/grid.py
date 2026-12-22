"""Turn roads, water and borders into a grid of surface classes, and speeds into friction.

Class 0 is impassable, class 1 is walking (off-road land and footpaths), classes 2+ are roads, slowest to fastest, in
the order of config/speeds.yaml.
"""
from pathlib import Path

import numpy as np
import yaml

SPEEDS = Path(__file__).resolve().parents[2] / 'config' / 'speeds.yaml'
IMPASSABLE, WALK = 0, 1


def load_speeds(path=SPEEDS):
    return yaml.safe_load(Path(path).read_text(encoding='utf-8'))


def friction(speeds_kmh):
    """Minutes per metre for each class, from speeds for classes 1, 2, ...; class 0 is impassable."""
    return np.concatenate([[np.inf], 60 / (1000 * np.asarray(speeds_kmh, float))]).astype(np.float32)


def surface_classes(roads, water, land, transform, populated, table):
    """roads: GeoDataFrame with `highway`; water: GeoDataFrame; land, populated: boolean grids; table: load_speeds().

    Water is impassable except where a road crosses it or people live there (WorldPop only fills cells with buildings).
    Nothing outside `land` is passable, roads included, so routes can't cross the border.
    """
    from rasterio.features import rasterize  # only needed to build the grid, not to check the results

    def burn(geometries, all_touched):
        geometries = list(geometries)
        if not geometries:
            return np.zeros(land.shape, bool)
        return rasterize(geometries, out_shape=land.shape, transform=transform, all_touched=all_touched,
                         dtype=np.uint8).astype(bool)

    classes = np.full(land.shape, WALK, np.uint8)
    classes[burn(water.geometry, all_touched=False) & ~populated] = IMPASSABLE
    for code, spec in enumerate(table.values(), start=WALK):
        # all_touched keeps a road connected from cell to cell
        classes[burn(roads.geometry[roads.highway.isin(spec['highway'])], all_touched=True)] = code
    classes[~land] = IMPASSABLE
    return classes
