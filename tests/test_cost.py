import numpy as np
import pytest

from access.cost import cell_sizes, search, travel_time
from access.grid import friction

F = friction([6, 60])  # class 1: 6 km/h = 0.01 min/m; class 2: 60 km/h = 0.001 min/m


def run(classes, sources, **kw):
    classes = np.asarray(classes, np.uint8)
    return travel_time(classes, F, np.full(len(classes), 100.0), 100.0, sources, **kw)


def test_straight_line_and_diagonal():
    t = run(np.ones((3, 3)), [0])
    assert t[0] == pytest.approx([0, 1, 2])
    assert t[1, 1] == pytest.approx(2 ** 0.5)
    assert t[2, 1] == pytest.approx(1 + 2 ** 0.5)


def test_step_cost_averages_the_two_cells():
    assert run([[1, 2, 2]], [0])[0] == pytest.approx([0, 0.55, 0.65])


def test_goes_round_a_wall_and_never_through_it():
    t = run([[1, 0, 1], [1, 0, 1], [1, 1, 1]], [0])
    assert np.isinf(t[0, 1])
    assert t[0, 2] == pytest.approx(2 + 2 * 2 ** 0.5)


def test_unreachable_is_infinite_and_nearest_source_wins():
    assert np.isinf(run([[1, 0, 1]], [0])[0, 2])
    assert run([[1, 1, 1, 1, 1]], [0, 4])[0] == pytest.approx([0, 1, 2, 1, 0])


def test_cells_narrow_away_from_the_equator():
    width, height = cell_sizes(np.array([0.0, 60.0]), 0.001)
    assert width == pytest.approx([height, height / 2])
    t = travel_time(np.ones((2, 2), np.uint8), F, width, height, [2])
    assert t[1, 1] == pytest.approx(height / 2 * 0.01)


def test_limit_and_reached_cells():
    classes = np.ones((1, 6), np.uint8)
    minutes = np.full(classes.shape, np.inf, np.float32)
    reached = search(classes, F, np.array([100.0]), 100.0, np.array([0]), np.float32(2.5), minutes)
    assert sorted(reached) == [0, 1, 2]
    assert np.isinf(minutes[0, 3:]).all()


def test_matches_skimage_on_a_random_grid():
    from skimage.graph import MCP_Geometric
    rng = np.random.default_rng(1)
    classes = rng.choice([0, 1, 2], (80, 70), p=[0.2, 0.5, 0.3]).astype(np.uint8)
    classes[0, 0] = 1
    costs = np.where(classes == 0, -1, F[classes])  # MCP treats negative costs as walls
    theirs, _ = MCP_Geometric(costs, sampling=(100, 100)).find_costs([(0, 0)])
    np.testing.assert_allclose(run(classes, [0]), theirs, rtol=1e-4)
