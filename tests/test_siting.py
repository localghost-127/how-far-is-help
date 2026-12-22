from itertools import combinations

import numpy as np
import pytest

from access.siting import covered, exact, greedy, group_demand


def test_greedy_can_miss_the_best_pair():
    # site 0 looks best alone (6), but 1 + 2 together cover everything (10)
    covers, people = [np.array([1, 2]), np.array([0, 1]), np.array([2, 3])], np.array([2, 3, 3, 2])
    assert greedy(covers, people, 2)[0] == 0
    assert covered(covers, people, greedy(covers, people, 2)) == 8
    assert sorted(exact(covers, people, 2)) == [1, 2]


@pytest.mark.parametrize('seed', range(5))
def test_exact_matches_brute_force_and_greedy_keeps_its_bound(seed):
    rng = np.random.default_rng(seed)
    people = rng.integers(1, 100, 40).astype(float)
    covers = [np.flatnonzero(rng.random(40) < 0.2) for _ in range(9)]
    for k in (1, 2, 3):
        best = max(covered(covers, people, s) for s in combinations(range(9), k))
        assert covered(covers, people, exact(covers, people, k)) == pytest.approx(best)
        assert (1 - 1 / np.e) * best <= covered(covers, people, greedy(covers, people, k)) <= best


def test_grouping_demand_changes_nothing():
    rng = np.random.default_rng(3)
    people = rng.random(500)
    covers = [np.flatnonzero(rng.random(500) < 0.3) for _ in range(6)]
    grouped, weights = group_demand(covers, people)
    assert len(weights) <= 2 ** 6
    for s in combinations(range(6), 2):
        assert covered(grouped, weights, s) == pytest.approx(covered(covers, people, s))
