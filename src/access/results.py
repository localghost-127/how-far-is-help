"""Recompute every headline number from the files in data/ and check it against the text.

    python -m access.results          # print the numbers, compare them with data/expected.json, check the README etc.
    python -m access.results --write  # save the current numbers as the expected ones (after a rerun, then fix the text)

In README.md, notes/ and docs/ a quoted number is followed by an HTML comment naming its key, e.g. 97.3%<!--osm.within_60-->.
The check formats the recomputed value the way it is written and fails if they differ.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .siting import covered, exact, greedy

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data'
TEXTS = ['README.md', 'notes/methods.md', 'docs/case-study.md']
NEAR_KM = 20  # two candidate grid steps: close enough to call it the same area
QUOTE = re.compile(r'([−-]?[\d,]+(?:\.\d+)?)( M|%| million)?(?:\*\*)?<!--([\w.]+)-->')


def within(hist, minutes):
    return float(hist[..., :minutes + 1].sum() / hist.sum())


def median(hist):
    """Median minutes, interpolated inside the 1-minute column where the halfway person falls."""
    h = hist.reshape(-1, hist.shape[-1]).sum(0)
    c = np.cumsum(h)
    m = int(np.searchsorted(c, c[-1] / 2))
    return float(m - 1 + (c[-1] / 2 - (c[m - 1] if m else 0)) / h[m]) if m else 0.0


def interval(values):
    return np.percentile(values, [2.5, 97.5])


def load_covers(name):
    z = np.load(DATA / f'siting_{name}.npz')
    return [z['group'][a:b] for a, b in zip(z['start'], z['start'][1:])], z['people'], z['site'], float(z['far_people'])


def access_table():
    """One row per district: people, median minutes and shares within 30/60/120 minutes, hospital counts."""
    z = np.load(DATA / 'people_by_minute.npz')
    names = z['districts'].tolist()
    f = pd.read_csv(DATA / 'facilities.csv')
    official = pd.read_csv(DATA / 'official_hospitals_2020.csv').set_index('district')
    rows = []
    for i, n in enumerate(names):
        row = {'district': n, 'people': z['osm'][i].sum(), 'osm_hospitals': int(((f.kind == 'hospital') & (f.district == n)).sum()),
               'official_named': int(official.loc[n].iloc[1:8].sum()), 'official_other': int(official.loc[n, 'other']),
               'assumed_added': int(((f.kind == 'assumed') & (f.district == n)).sum())}
        for s in ('osm', 'osm_official'):
            row |= {f'{s}_median': median(z[s][i]), **{f'{s}_within_{m}': within(z[s][i], m) for m in (30, 60, 120)}}
        rows.append(row)
    return pd.DataFrame(rows).sort_values('osm_official_within_60').reset_index(drop=True)


def flood_table():
    """People in the flood box within 60 minutes before and after, by district, hospital set, extent and mode."""
    z = np.load(DATA / 'flood_people_by_minute.npz')
    names, rows = z['districts'].tolist(), []
    for s in ('osm', 'osm_official'):
        before = z[f'{s}|before'][:, :61].sum(1)
        for extent in ('both', 'unet'):
            for mode in ('cut', 'slow'):
                dry, wet = (z[f'{s}|{extent}|{mode}|{h}_home'] for h in ('dry', 'wet'))
                for i, n in enumerate(names):
                    if z[f'{s}|before'][i].sum() > 0:
                        rows.append({'set': s, 'extent': extent, 'mode': mode, 'district': n, 'people': z[f'{s}|before'][i].sum(),
                                     'before': before[i], 'after': dry[i, :61].sum() + wet[i, :61].sum(),
                                     'home_flooded': wet[i].sum()})
    return pd.DataFrame(rows).assign(lost=lambda t: t.before - t.after)


def distance_km(sites, p):
    return np.hypot((sites.lon - p.lon) * 111.32 * np.cos(np.radians(p.lat)), (sites.lat - p.lat) * 111.32)


def weighted_quantile(values, weights, q):
    order = np.argsort(values)
    c = np.cumsum(weights[order])
    return float(values[order][np.searchsorted(c, q * c[-1])])


def compute(solve=True):
    out = {}
    z = np.load(DATA / 'people_by_minute.npz')
    names = z['districts'].tolist()
    out['people'] = float(z['osm'].sum())
    for s in [k for k in z.files if k != 'districts']:
        key = s.replace('|', '.')
        out[f'{key}.median'] = median(z[s])
        for m in (30, 60, 120):
            out[f'{key}.within_{m}'] = within(z[s], m)
        out[f'{key}.beyond_60_people'] = float(z[s][:, 61:].sum())
    t = access_table().set_index('district')
    for n in names:
        key = n.replace(' ', '_')
        for c in t.columns:
            out[f'{key}.{c}'] = float(t.loc[n, c])
    out['hospitals.osm'] = float(t.osm_hospitals.sum())
    out['hospitals.official_named'] = float(t.official_named.sum())
    out['hospitals.official_other'] = float(t.official_other.sum())
    out['hospitals.assumed'] = float(t.assumed_added.sum())
    out['hospitals.towns_added'] = float(pd.read_csv(DATA / 'facilities.csv').kind.isin(['assumed', 'town']).sum())
    out['hospitals.karachi_share'] = float(t.osm_hospitals['Karachi'] / t.osm_hospitals.sum())
    f = pd.read_csv(DATA / 'facilities.csv')
    osm = f[(f.kind == 'hospital') & f.district.notna()]
    out['hospitals.named_otherwise'] = float((~osm.looks_like_hospital.astype(bool)).sum())
    out['clinics.osm'] = float(((f.kind == 'clinic') & f.district.notna()).sum())

    fl = flood_table()
    total = fl[(fl.set == 'osm') & (fl.extent == 'both') & (fl['mode'] == 'cut')]
    out['flood.people'] = float(total.people.sum())
    for (s, extent, mode), g in fl.groupby(['set', 'extent', 'mode']):
        key = f'flood.{s}.{extent}.{mode}'
        out[f'{key}.before'] = float(g.before.sum() / g.people.sum())
        out[f'{key}.after'] = float(g.after.sum() / g.people.sum())
        out[f'{key}.lost'] = float(g.lost.sum())
        out[f'{key}.home_flooded'] = float(g.home_flooded.sum())
        for d, lost in zip(g.district, g.lost):
            out[f'{key}.lost.{d.replace(" ", "_")}'] = float(lost)
    fz = np.load(DATA / 'flood_people_by_minute.npz')
    for s in ('osm', 'osm_official'):
        for extent in ('both', 'unet'):
            # people whose own home stayed dry but who lost 60-minute access because the way there flooded
            had = fz[f'{s}|before'][:, :61].sum() - fz[f'{s}|{extent}|before|dry_home'][:, :61].sum()
            out[f'flood.{s}.{extent}.home_flooded_had_access'] = float(had)
            for mode in ('cut', 'slow'):
                out[f'flood.{s}.{extent}.{mode}.dry_home_lost'] = float(
                    fz[f'{s}|{extent}|before|dry_home'][:, :61].sum() - fz[f'{s}|{extent}|{mode}|dry_home'][:, :61].sum())

    for s in ('osm', 'osm_official', 'every_town'):
        covers, people, site, far = load_covers(s)
        saved = pd.read_csv(DATA / f'siting_{s}.csv').set_index('k')
        order = greedy(covers, people, 10)
        out[f'siting.{s}.far_people'] = far
        alone = np.array([people[c].sum() for c in covers])
        out[f'siting.{s}.rank_1574'] = float(1 + (alone > alone[site == 1574][0] + 0.5).sum())
        out[f'siting.{s}.reachable_people'] = float(people.sum())
        ratios = []
        for k in range(1, 11):
            best = float(saved.exact_people[k])
            if solve and k in (1, 3, 5, 10):
                again = covered(covers, people, exact(covers, people, k))
                if abs(again - best) > 1:
                    raise SystemExit(f'{s} k={k}: re-solving gives {again:.0f} people, the saved answer says {best:.0f}')
            g = covered(covers, people, order[:k])
            ratios.append(g / best)
            out[f'siting.{s}.exact_{k}'], out[f'siting.{s}.greedy_{k}'] = best, g
            out[f'siting.{s}.ratio_{k}'] = g / best
            assert (1 - (1 - 1 / k) ** k) * best <= g + 1e-6, 'greedy fell below its proven bound'
        out[f'siting.{s}.worst_ratio'] = min(ratios)
    # do the five sites chosen with the official list still help if every town already has a hospital?
    covers, people, site, _ = load_covers('every_town')
    position = {int(x): i for i, x in enumerate(site)}
    five = [int(x) for x in pd.read_csv(DATA / 'siting_osm_official.csv').set_index('k').exact_sites[5].split()]
    for x in five:
        out[f'every_town.site_{x}_alone'] = covered(covers, people, [position[x]] if x in position else [])
    out['every_town.official_five'] = covered(covers, people, [position[x] for x in five if x in position])
    out['every_town.official_five_share'] = out['every_town.official_five'] / out['siting.every_town.exact_5']

    path = DATA / 'mc_access.csv'
    if path.exists():
        mc = pd.read_csv(path)
        for (s, a), g in mc.groupby(['set', 'area']):
            for m in (30, 60, 120):
                lo, hi = interval(g[f'within_{m}'])
                out[f'mc.{s}.{a.replace(" ", "_")}.within_{m}_lo'], out[f'mc.{s}.{a.replace(" ", "_")}.within_{m}_hi'] = lo, hi
        out['mc.runs'] = float(mc.run.nunique())
    path = DATA / 'mc_drop_hospitals.csv'
    if path.exists():
        for (s, a), g in pd.read_csv(path).query("area == 'Sindh'").groupby(['set', 'area']):
            for m in (30, 60):
                out[f'drop.{s}.within_{m}_lo'], out[f'drop.{s}.within_{m}_hi'] = map(float, interval(g[f'within_{m}']))
            out['drop.runs'] = float(g.run.nunique())
    path = DATA / 'mc_siting.csv'
    if path.exists():
        where = pd.read_csv(DATA / 'candidate_sites.csv', index_col='site')
        for s, g in pd.read_csv(path).groupby('set'):
            sites = pd.read_csv(DATA / f'siting_{s}.csv').set_index('k').exact_sites[5].split()
            chosen = [set(str(x).split()) for x in g.exact_sites]
            for x in sites:
                out[f'mc_siting.{s}.site_{x}'] = float(np.mean([x in c for c in chosen]))
                near = set(where.index[distance_km(where, where.loc[int(x)]) <= NEAR_KM].astype(str))
                out[f'mc_siting.{s}.near_{x}'] = float(np.mean([bool(near & c) for c in chosen]))
            for d in ('Tharparkar', 'Thatta'):
                inside = set(where.index[where.district == d].astype(str))
                out[f'mc_siting.{s}.any_in_{d}'] = float(np.mean([bool(inside & c) for c in chosen]))
            out[f'mc_siting.{s}.same_five'] = float(np.mean([c == set(sites) for c in chosen]))
            out[f'mc_siting.{s}.runs'] = float(len(g))
            out[f'mc_siting.{s}.base_sites_share_median'] = float((g.base_sites_people / g.exact_people).median())
            out[f'mc_siting.{s}.base_sites_share_min'] = float((g.base_sites_people / g.exact_people).min())
            out[f'mc_siting.{s}.greedy_ratio_min'] = float((g.greedy_people / g.exact_people).min())
            for c in ('exact_people', 'far_people'):
                out[f'mc_siting.{s}.{c}_lo'], out[f'mc_siting.{s}.{c}_hi'] = map(float, interval(g[c]))

    path = DATA / 'mc_main_site.csv'
    if path.exists():
        g = pd.read_csv(path).people
        out['main_site.people_lo'], out['main_site.people_hi'] = map(float, interval(g))
    path = DATA / 'sites_vs_map.csv'
    if path.exists():
        for r in pd.read_csv(path).itertuples():
            out[f'site_map.{r.set}.{r.site}.reached'] = float(r.newly_reached)
            out[f'site_map.{r.set}.{r.site}.also_far'] = float(r.also_far_on_map)

    path = DATA / 'validation_1km.npz'
    if path.exists():
        v = np.load(path)
        out['map.pixels'] = float(len(v['map']))
        w = v['people']
        for s in ('osm', 'osm_any_care'):
            a, b = v[s], v['map']
            out[f'map.{s}.pearson'] = float(np.corrcoef(a, b)[0, 1])
            out[f'map.{s}.spearman'] = float(np.corrcoef(pd.Series(a).rank(), pd.Series(b).rank())[0, 1])
            out[f'map.{s}.median_difference'] = float(np.median(a - b))
            out[f'map.{s}.median_difference_people'] = weighted_quantile(a - b, w, 0.5)
            lived_in = w > 0
            out[f'map.{s}.pearson_people'] = float(np.corrcoef(a[lived_in], b[lived_in])[0, 1])
            out[f'map.{s}.far_people'] = float(w[a > 60].sum())
            out[f'map.{s}.far_on_both'] = float(w[(a > 60) & (b > 60)].sum())
            out[f'map.{s}.far_overlap'] = out[f'map.{s}.far_on_both'] / out[f'map.{s}.far_people']
            out[f'map.{s}.within_60'] = float(w[a <= 60].sum() / w.sum())
        out['map.pixels_people'] = float((w > 0).sum())
        out['map.map.far_people'] = float(w[v['map'] > 60].sum())
        out['map.map.within_60'] = float(w[v['map'] <= 60].sum() / w.sum())
    return out


def check_texts(numbers):
    """Every tagged number in the texts must equal the recomputed one, rounded the way it is written."""
    problems, count = [], 0
    for name in TEXTS:
        path = ROOT / name
        if not path.exists():
            continue
        for written, unit, key in QUOTE.findall(path.read_text(encoding='utf-8')):
            count += 1
            if key not in numbers:
                problems.append(f'{name}: no number called {key}')
                continue
            value = numbers[key] * {'%': 100, ' M': 1e-6, ' million': 1e-6}.get(unit, 1)
            text = written.replace(',', '').replace('−', '-')
            decimals = len(text.partition('.')[2])
            step = 10.0 ** -decimals
            if decimals == 0 and len(text.lstrip('-')) > 3 and text.endswith('00'):  # written as "about 12,300"
                step = 10.0 ** (len(text) - len(text.rstrip('0')))
            if abs(value - float(text)) > step / 2 * 1.0001:
                problems.append(f'{name}: {key} is written {written}{unit}, the data say {value:.6g}')
    return count, problems


def main():
    numbers = compute()
    path = DATA / 'expected.json'
    if '--write' in sys.argv:
        path.write_text(json.dumps({k: float(f'{v:.6g}') for k, v in numbers.items()}, indent=1) + '\n')
    expected = json.loads(path.read_text())
    problems = [f'{k}: expected {expected.get(k)}, recomputed {numbers.get(k)}' for k in sorted(expected.keys() | numbers.keys())
                if k not in expected or k not in numbers or abs(expected[k] - numbers[k]) > 1e-4 * max(1, abs(expected[k]))]
    count, text_problems = check_texts(numbers)
    problems += text_problems
    for p in problems:
        print('MISMATCH', p)
    if problems:
        raise SystemExit(1)
    print(f'{len(numbers)} numbers recomputed; all {count} numbers tagged in the texts match them.')


if __name__ == '__main__':
    main()
