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
| People more than 60 minutes away | 1.27 M<!--osm.beyond_60_people--> (0.96 M<!--mc_siting.osm.far_people_lo--> to 2.09 M<!--mc_siting.osm.far_people_hi-->) | 0.92 M<!--osm_official.beyond_60_people--> (0.73 M<!--mc_siting.osm_official.far_people_lo--> to 1.18 M<!--mc_siting.osm_official.far_people_hi-->) |
| Of those, reached by the best 5 new sites | 492,000<!--siting.osm.exact_5--> (381,000<!--mc_siting.osm.exact_people_lo--> to 863,000<!--mc_siting.osm.exact_people_hi-->) | 365,000<!--siting.osm_official.exact_5--> (273,000<!--mc_siting.osm_official.exact_people_lo--> to 397,000<!--mc_siting.osm_official.exact_people_hi-->) |
| Lost 60-minute access in the flood area, if flooded roads were cut | 743,000<!--flood.osm.both.cut.lost--> (other flood assumptions: 583,000<!--flood.osm.both.slow.lost--> to 1,708,000<!--flood.osm.unet.cut.lost-->) | 623,000<!--flood.osm_official.both.cut.lost--> (250,000<!--flood.osm_official.both.slow.lost--> to 1,016,000<!--flood.osm_official.unet.cut.lost-->) |

Brackets, except in the flood row: middle 95% of 200<!--mc.runs--> runs with the speed of every road class, and of walking, varied independently by up
to ±30%. The flood row has no speed uncertainty; its brackets are the range over the flood assumptions I tried. If every speed is wrong in the same direction the range is wider: 92.3%<!--osm.all_speeds_x0.7.within_60--> to
98.5%<!--osm.all_speeds_x1.3.within_60--> within 60 minutes (OSM only).

**These times assume a vehicle is waiting where you reach the road, there is no traffic, and every hospital on the map is
open, staffed and affordable.** Real journeys are longer.

## Why there are two columns

OpenStreetMap has 1,231<!--hospitals.osm--> objects tagged as hospitals in Sindh, and 72%<!--hospitals.karachi_share--> of them are in
Karachi. It has **none** in Dadu or Kashmore, where the province's own statistics list
4<!--Dadu.official_named--> and 2<!--Kashmore.official_named--> taluka or district hospitals. Used as it is, the map would "find" that
these districts need a hospital they already have. (The statistics give counts by type, not names, so I compared numbers, not
individual hospitals.)

So I report everything twice. The first column takes OSM as it is. The second adds 45<!--hospitals.assumed--> hospitals in large
towns where the official count says there should be one but OSM shows none. **Those locations are my assumption**: the
statistics give a number per district, not addresses. The rule is in [`notes/methods.md`](notes/methods.md).

## What I found

1. **Distance to a hospital is a problem of the desert and the delta.** In Tharparkar 66%<!--Tharparkar.osm_official_within_60-->
   of people are within 60 minutes and in Thatta 87%<!--Thatta.osm_official_within_60-->; every other district is above 95%
   (all with the assumed hospitals added).
2. **The gaps in OSM hardly show in the 60-minute share, but they decide who is left out.** Adding the official hospitals moves
   that share by under one point. The number of people beyond 60 minutes, though, runs from 1.78 M<!--osm_strict.beyond_60_people--> with the
   strictest hospital list I tried to 0.67 M<!--every_town.beyond_60_people--> with a hospital in every town. The 30-minute share moves by nine
   points, and in Dadu from 32%<!--Dadu.osm_within_30--> to 87%<!--Dadu.osm_official_within_30-->.
3. **Five new hospitals would reach 365,000<!--siting.osm_official.exact_5--> of the 915,000<!--osm_official.beyond_60_people--> people who are
   far away**, and each extra one helps fewer. **Once the gaps in OSM are filled, the strongest single area is eastern Tharparkar, near 25.0°N 70.5°E**, which
   alone would reach 130,000<!--every_town.site_1574_alone--> (92,000<!--main_site.people_lo--> to 137,000<!--main_site.people_hi--> as speeds vary). As a single site it ranks
   1<!--siting.osm_official.rank_1574-->st with the official hospitals added, 1<!--siting.every_town.rank_1574-->st with a hospital in every town, and 6<!--siting.osm.rank_1574-->th with OSM alone, where a cluster around
   Sukkur and Khairpur comes first. A site within 20 km of it is in the best five in
   96%<!--mc_siting.osm.near_1574--> to 98%<!--mc_siting.osm_official.near_1574--> of speed runs. The others depend more on the hospital list. All of
   them are places to check first, not to build.
4. **Greedy is nearly as good as exact here.** On these two lists its worst result for 1 to 10 sites is
   99.3%<!--siting.osm.worst_ratio--> of the optimum; the [proof](notes/derivation.md) only promises 63%.
5. **The flood would have taken 60-minute access from roughly a quarter to a third of people in the area I mapped**, if flooded
   roads were impassable: 623,000<!--flood.osm_official.both.cut.lost--> to 743,000<!--flood.osm.both.cut.lost--> of 2.34 M<!--flood.people-->. This number depends
   heavily on assumptions; the whole range I tested is 250,000<!--flood.osm_official.both.slow.lost--> to 1,708,000<!--flood.osm.unet.cut.lost-->.

<p align="center"><img src="docs/figures/districts.png" width="900" alt="Share of people more than 60 and more than 30 minutes from a hospital, by district"></p>
<p align="center"><img src="docs/figures/sites_k5.png" width="900" alt="The best five sites for new hospitals, for each hospital list"></p>
<p align="center"><img src="docs/figures/flood_access.png" width="900" alt="Travel time in the flood area before the flood and with flooded cells impassable or slow"></p>

More: [case study](docs/case-study.md) · [methods and full tables](notes/methods.md) · [greedy proof](notes/derivation.md)

## Check it against another map

The Malaria Atlas Project published a global map of motorised travel time to healthcare (Weiss et al. 2020). On 1 km cells
where people live, the correlation with mine is 0.73<!--map.osm_any_care.pearson_people--> when I count hospitals and clinics, as they do. **We agree
on the total, less well on who is far away.** They put 97.6%<!--map.map.within_60--> of people within 60 minutes and I get
97.6%<!--map.osm_any_care.within_60-->, but of the 1.13 M<!--map.osm_any_care.far_people--> people I place further out, only 59%<!--map.osm_any_care.far_overlap--> are
further out on their map too. The two maps also share assumptions and some data, so agreement doesn't make either right.

Their map supports the eastern Tharparkar site, though not independently: all of the 130,000<!--site_map.osm_official.1574.reached--> people it
would reach are more than an hour away on theirs too. For the second Tharparkar site it is only 11,000<!--site_map.osm_official.1774.also_far--> of
89,000<!--site_map.osm_official.1774.reached-->.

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

`download.py` takes the latest OpenStreetMap extract, so a rerun will give slightly different numbers. Delete `data/mc_*` before a
rerun with new data; the script refuses to mix old and new runs.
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
- **100 m cells.** A route can slip diagonally between two blocked cells, any road can be joined anywhere, motorways included, and the sea, creeks and canals are only as good as OSM's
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
