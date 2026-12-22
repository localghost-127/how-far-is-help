"""Accumulated travel time on a longitude/latitude grid (Dijkstra, 8 neighbours).

The cost of a step is the distance between cell centres in metres times the mean friction (minutes per metre) of the two
cells: the rule skimage.graph.MCP_Geometric uses. MCP needs one cell size for the whole grid and cannot stop at a time
limit; here cell width shrinks with latitude, and siting needs thousands of short 60-minute searches.
"""
import numpy as np
from numba import njit

EARTH_M_PER_DEG = 111_320.0


def cell_sizes(lat, res):
    """Cell width (m) for each row and the common cell height (m); lat holds row-centre latitudes."""
    return EARTH_M_PER_DEG * res * np.cos(np.radians(lat)), EARTH_M_PER_DEG * res


@njit(nogil=True, cache=True)
def _push(keys, cells, n, key, cell):
    i = n
    while i > 0:
        parent = (i - 1) >> 1
        if keys[parent] <= key:
            break
        keys[i], cells[i] = keys[parent], cells[parent]
        i = parent
    keys[i], cells[i] = key, cell
    return n + 1


@njit(nogil=True, cache=True)
def _pop(keys, cells, n):
    top_key, top_cell = keys[0], cells[0]
    n -= 1
    key, cell = keys[n], cells[n]
    i = 0
    while True:
        child = 2 * i + 1
        if child >= n:
            break
        if child + 1 < n and keys[child + 1] < keys[child]:
            child += 1
        if keys[child] >= key:
            break
        keys[i], cells[i] = keys[child], cells[child]
        i = child
    keys[i], cells[i] = key, cell
    return top_key, top_cell, n


@njit(nogil=True, cache=True)
def search(classes, friction, width, height, sources, limit, minutes):
    """Fill `minutes` (float32, inf on entry) with travel time from the nearest source; return the cells reached.

    classes: uint8 surface class per cell; friction: minutes per metre for each class, inf = impassable.
    sources: flat cell indices, always reached at 0 minutes. Stops at `limit` minutes. Reset `minutes` at the returned
    cells before using it again.
    """
    rows, cols = classes.shape
    flat, out = classes.ravel(), minutes.ravel()
    keys = np.empty(1024, np.float32)
    cells = np.empty(1024, np.int64)
    reached = np.empty(1024, np.int64)
    n = count = 0
    for s in sources:
        if out[s] != 0:
            out[s] = 0
            if n == len(keys):
                keys, cells = np.append(keys, np.empty_like(keys)), np.append(cells, np.empty_like(cells))
            n = _push(keys, cells, n, np.float32(0), s)
            if count == len(reached):
                reached = np.append(reached, np.empty_like(reached))
            reached[count] = s
            count += 1
    while n:
        time, cell, n = _pop(keys, cells, n)
        if time > out[cell]:
            continue
        r, c = cell // cols, cell % cols
        here = friction[flat[cell]]
        for dr in (-1, 0, 1):
            rr = r + dr
            if rr < 0 or rr >= rows:
                continue
            for dc in (-1, 0, 1):
                cc = c + dc
                if (dr == 0 and dc == 0) or cc < 0 or cc >= cols:
                    continue
                other = rr * cols + cc
                f = friction[flat[other]]
                if f == np.inf or here == np.inf:
                    continue
                w = 0.5 * (width[r] + width[rr])
                step = np.sqrt((dr * height) ** 2 + (dc * w) ** 2)
                t = np.float32(time + step * 0.5 * (here + f))
                if t <= limit and t < out[other]:
                    if out[other] == np.inf:
                        if count == len(reached):
                            reached = np.append(reached, np.empty_like(reached))
                        reached[count] = other
                        count += 1
                    out[other] = t
                    if n == len(keys):
                        keys, cells = np.append(keys, np.empty_like(keys)), np.append(cells, np.empty_like(cells))
                    n = _push(keys, cells, n, t, other)
    return reached[:count]


def travel_time(classes, friction, width, height, sources, limit=np.inf):
    """Minutes from every cell to its nearest source (inf where it can't be reached)."""
    minutes = np.full(classes.shape, np.inf, np.float32)
    search(classes, friction, width, height, np.asarray(sources, np.int64), np.float32(limit), minutes)
    return minutes
