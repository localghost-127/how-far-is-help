# How far is help? Travel time to hospitals in Sindh

How long does it take people in Sindh, Pakistan, to reach a hospital, who is furthest from one, and where would new
hospitals help most? Then: how much worse did access get when the 2022 floods cut the roads?

![Checks](https://github.com/localghost-127/how-far-is-help/actions/workflows/ci.yml/badge.svg)

<p align="center"><img src="docs/figures/travel_time.png" width="900" alt="Two maps of Sindh showing minutes to the nearest hospital, with OpenStreetMap hospitals only and with official hospitals added"></p>

## Headline numbers

| | OSM hospitals only | OSM + official hospitals |
|---|---|---|
| People within 60 minutes of a hospital | **97.3%**<!--osm.within_60--> (95.6%<!--mc.osm.Sindh.within_60_lo--> to 98.0%<!--mc.osm.Sindh.within_60_hi-->) | **98.1%**<!--osm_official.within_60--> (97.5%<!--mc.osm_official.Sindh.within_60_lo--> to 98.5%<!--mc.osm_official.Sindh.within_60_hi-->) |
| People within 30 minutes | 84.0%<!--osm.within_30--> (80.0%<!--mc.osm.Sindh.within_30_lo--> to 88.4%<!--mc.osm.Sindh.within_30_hi-->) | 93.1%<!--osm_official.within_30--> (90.0%<!--mc.osm_official.Sindh.within_30_lo--> to 94.8%<!--mc.osm_official.Sindh.within_30_hi-->) |
| People more than 60 minutes away | 1.27 M<!--osm.beyond_60_people--> | 0.92 M<!--osm_official.beyond_60_people--> |
| Of those, reached by the best 5 new sites | 492,000<!--siting.osm.exact_5--> | 365,000<!--siting.osm_official.exact_5--> |
| Lost 60-minute access in the flood area, roads cut | 743,000<!--flood.osm.both.cut.lost--> | 623,000<!--flood.osm_official.both.cut.lost--> |

Brackets: middle 95% of 200<!--mc.runs--> runs with the speed of every road class, and of walking, varied independently by up
to ±30%. If every speed is wrong in the same direction the range is wider: 92.3%<!--osm.all_speeds_x0.7.within_60--> to
98.5%<!--osm.all_speeds_x1.3.within_60--> within 60 minutes (OSM only).

**These times assume a vehicle is waiting where you reach the road, there is no traffic, and every hospital on the map is
open, staffed and affordable.** Real journeys are longer.

## Why there are two columns

OpenStreetMap has 1,231<!--hospitals.osm--> objects tagged as hospitals in Sindh, and 72%<!--hospitals.karachi_share--> of them are in
Karachi. It has **none** in Dadu or Kashmore, where the province's own statistics list
4<!--Dadu.official_named--> and 2<!--Kashmore.official_named--> named government hospitals. Used as it is, the map would "find" that
these districts need a hospital they already have.

So I report everything twice. The first column takes OSM as it is. The second adds 45<!--hospitals.assumed--> hospitals in large
towns where the official count says there should be one but OSM shows none. **Those locations are my assumption**: the
statistics give a number per district, not addresses. The rule is in [`notes/methods.md`](notes/methods.md).

## What I found

1. **Distance to a hospital is a problem of the desert and the delta.** In Tharparkar 66%<!--Tharparkar.osm_official_within_60-->
   of people are within 60 minutes and in Thatta 87%<!--Thatta.osm_official_within_60-->; every other district is above 95%.
2. **The 60-minute answer survives the gaps in OSM; the 30-minute answer doesn't.** Adding the official hospitals moves the
   60-minute share by under one point but the 30-minute share by nine. In Dadu it goes from
   32%<!--Dadu.osm_within_30--> to 87%<!--Dadu.osm_official_within_30-->.
3. **Five new hospitals would reach 365,000<!--siting.osm_official.exact_5--> of the 915,000<!--osm_official.beyond_60_people--> people who are
   far away**, and each extra one helps fewer. **Only one area holds up in every test: eastern Tharparkar, near 25.0°N 70.5°E**,
   which alone would reach 130,000<!--every_town.site_1574_alone-->. The rest depend on the hospital list and the speeds, so read them as
   areas to check, not places to build.
4. **Greedy is nearly as good as exact here.** On these two lists its worst result for 1 to 10 sites is
   99.3%<!--siting.osm.worst_ratio--> of the optimum; the [proof](notes/derivation.md) only promises 63%.
5. **The flood took 60-minute access from roughly a quarter to a third of people in the area I mapped**, if flooded roads
   were impassable: 623,000<!--flood.osm_official.both.cut.lost--> to 743,000<!--flood.osm.both.cut.lost--> of 2.34 M<!--flood.people-->. This number depends
   heavily on assumptions; the whole range I tested is 250,000<!--flood.osm_official.both.slow.lost--> to 1,708,000<!--flood.osm.unet.cut.lost-->.

<p align="center"><img src="docs/figures/districts.png" width="900" alt="Share of people more than 60 and more than 30 minutes from a hospital, by district"></p>
<p align="center"><img src="docs/figures/sites_k5.png" width="900" alt="The best five sites for new hospitals, for each hospital list"></p>
<p align="center"><img src="docs/figures/flood_access.png" width="900" alt="Travel time in the flood area before the flood and with flooded cells impassable or slow"></p>

More: [case study](docs/case-study.md) · [methods and full tables](notes/methods.md) · [greedy proof](notes/derivation.md)

## Check it against another map

The Malaria Atlas Project published a global map of motorised travel time to healthcare (Weiss et al. 2020). On 1 km cells
the correlation with mine is 0.86<!--map.osm_any_care.pearson--> when I count hospitals and clinics, as they do. They put
97.6%<!--map.map.within_60--> of people within 60 minutes and I get 97.6%<!--map.osm_any_care.within_60-->. The two maps share assumptions
and some data, so this shows they are consistent, not that either is right.

## Run it

```
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev,geo,figures]"

pytest                                 # unit tests, and that the numbers in the text match data/
python -m access.results               # recompute every headline number from data/

python scripts/download.py             # about 190 MB
python scripts/extract_osm.py          # 1 minute
python scripts/build_grid.py
python scripts/run_access.py           # 6 minutes on 8 threads, about 6 GB of memory
python scripts/run_validation.py
python scripts/run_uncertainty.py      # hours; saves as it goes and resumes
python -m access.results --write
python scripts/make_figures.py
```

`download.py` takes the latest OpenStreetMap extract, so a rerun will give slightly different numbers.
[`data/sources.json`](data/sources.json) records the files I used, with checksums. `build_grid.py` also needs my flood map,
which isn't public; its 100 m version is in `data/flood_fraction_100m.tif`.

| Path | What it is |
|---|---|
| `config/speeds.yaml` | travel speed per road class, with sources |
| `src/access/` | travel time, surface grid, siting, number check |
| `scripts/` | download, build, run, draw |
| `data/` | compact outputs behind every number |

## Limits

- **OSM is incomplete, and unevenly so.** 228<!--hospitals.named_otherwise--> of its "hospitals" in Sindh have names that say
  Basic Health Unit, dispensary, dental clinic or similar, and whole districts have almost none.
- **A hospital on the map may not work.** I know nothing about staff, beds, opening hours or cost.
- **Speeds are routing-engine defaults**, not measurements from Sindh.
- **100 m cells.** Any road can be joined anywhere, motorways included, and the sea, creeks and canals are only as good as OSM's
  water polygons.
- **Population is modelled, for 2020.** WorldPop places people in cells with buildings.
- **District borders are approximate** (geoBoundaries, 22 older districts; Sujawal is inside Thatta and Larkana inside Qambar
  Shahdadkot).
- **The flood comparison covers about 4,800 km² around Dadu and one date window** (30 Aug to 11 Sep 2022), not the province.

## Credits

Roads, facilities, water and towns © OpenStreetMap contributors (ODbL), via Geofabrik. Population: WorldPop. Boundaries:
geoBoundaries. Hospital counts: Sindh Bureau of Statistics, *Health Profile of Sindh (District Wise) 2020*. Comparison map:
Weiss et al. (2020), *Nature Medicine*, Malaria Atlas Project. Flood map:
[sindh-flood-mapping-2022](https://github.com/localghost-127/sindh-flood-mapping-2022). Code: MIT.
