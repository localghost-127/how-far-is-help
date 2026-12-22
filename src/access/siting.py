"""Where to build: the maximal covering location problem, solved exactly and greedily."""
import numpy as np
import pulp


def group_demand(covers, weights):
    """Merge people covered by exactly the same candidates; the optimum is unchanged.

    covers: one integer array of demand indices per candidate; weights: people per demand index.
    Returns (covers over groups, people per group). Demand no candidate covers is dropped.
    """
    signature = np.zeros((len(weights), 2), np.uint64)
    keys = np.random.default_rng(0).integers(1, 2**63, (len(covers), 2), dtype=np.uint64)
    for c, key in zip(covers, keys):
        signature[c] ^= key  # 128-bit hash of the set of candidates covering each cell
    _, group = np.unique(signature, axis=0, return_inverse=True)
    group = group.ravel()
    people = np.bincount(group, weights)
    return [np.unique(group[c]) for c in covers], people


def covered(covers, weights, chosen):
    chosen = list(chosen)
    return float(weights[np.unique(np.concatenate([covers[j] for j in chosen]))].sum()) if chosen else 0.0


def greedy(covers, weights, k):
    """Add the site with the largest gain k times. Returns the sites in the order chosen."""
    left, chosen = np.array(weights, float), []
    for _ in range(min(k, len(covers))):
        gains = [left[c].sum() for c in covers]
        best = int(np.argmax(gains))
        if gains[best] <= 0:
            break
        chosen.append(best)
        left[covers[best]] = 0
    return chosen


def exact(covers, weights, k):
    """Integer program: maximise people covered with at most k sites. Raises unless CBC proves it is within one person of optimal."""
    m = pulp.LpProblem('mclp', pulp.LpMaximize)
    x = [m.add_variable(f'x{j}', cat='Binary') for j in range(len(covers))]
    by_group = [[] for _ in weights]
    for j, c in enumerate(covers):
        for g in c:
            by_group[g].append(j)
    y = {g: m.add_variable(f'y{g}', 0, 1) for g, sites in enumerate(by_group) if sites and weights[g] > 0}
    m += pulp.lpSum(float(weights[g]) * v for g, v in y.items())
    m += pulp.lpSum(x) <= k
    for g, v in y.items():
        m += v <= pulp.lpSum(x[j] for j in by_group[g])
    result = m.solve(pulp.COIN_CMD(msg=False, gapRel=0, threads=1))
    # PuLP 4 calls a proven optimum 'GapLimit' when rounding leaves a gap of 1e-9, so check the gap itself (in people)
    if not result.has_solution or not result.gap_abs < 1:
        raise RuntimeError(f'CBC did not prove the optimum: {result.status_str}, gap {result.gap_abs}')
    return [j for j, v in enumerate(x) if v.value() > 0.5]
