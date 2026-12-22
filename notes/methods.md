# Methods and full results

Every number followed by a hidden tag is recomputed from `data/` by `python -m access.results`.

## 1. Surface grid

- Grid: WorldPop's own, 1/1200 degree (about 83 × 93 m here), covering Sindh plus 0.4 degrees on each side, so hospitals
  just over the provincial border count. Cells outside Pakistan are impassable: the Indian border is closed.
- Roads: every OSM `highway` class in `config/speeds.yaml`, burned with "all touched" so that a road never breaks between
  cells. Where classes share a cell the fastest wins. Roads under construction are left out.
- Speeds: defaults of the OSRM routing engine (cars, and 5 km/h on foot), and GraphHopper's for tracks. Off-road cells
  are flat 5 km/h; I did not adjust for land cover.
- Water: OSM water polygons are impassable unless a road or footpath crosses them. Water tagged intermittent or seasonal is
  treated as land. Cells with people in them are always passable. Canals drawn as lines, and the sea where OSM has no polygon,
  don't block walking.

## 2. Travel time

Dijkstra's algorithm from all hospitals at once, eight neighbours, step cost = distance × average minutes per metre of the
two cells. That is the rule `skimage.graph.MCP_Geometric` uses, and a test checks that the two agree. I wrote my own because
cell width changes with latitude, and because siting needs about 1,900 searches that stop at 60 minutes.

The route is simply the quickest: it can leave and rejoin roads any number of times, with a vehicle waiting each time. There is no
waiting time, no traffic and no fare. A diagonal step can slip between two impassable cells that touch at a corner.

## 3. Hospital lists

| List | What it holds | Within 30 min | Within 60 min |
|---|---|---|---|
| OSM | `amenity=hospital` | 84.0%<!--osm.within_30--> | 97.3%<!--osm.within_60--> |
| OSM + official | the same plus 45<!--hospitals.assumed--> assumed sites | 93.1%<!--osm_official.within_30--> | 98.1%<!--osm_official.within_60--> |
| Every town | OSM plus a hospital in every OSM city and town without one within 5 km (118<!--hospitals.towns_added--> added) | 95.7%<!--every_town.within_30--> | 98.6%<!--every_town.within_60--> |
| OSM, strict | OSM without 228<!--hospitals.named_otherwise--> objects whose names say BHU, dispensary, dental, animal and so on | 79.3%<!--osm_strict.within_30--> | 96.2%<!--osm_strict.within_60--> |
| OSM, any care | hospitals plus clinics, doctors and health centres | 88.5%<!--osm_any_care.within_30--> | 97.6%<!--osm_any_care.within_60--> |

"Any care" leaves out `healthcare=*` values that aren't a place to see a doctor (pharmacies, laboratories, dentists,
physiotherapists and similar).

**Why add official hospitals.** The *Health Profile of Sindh* for 2020 counts 107<!--hospitals.official_named--> named hospitals
(by "named" I mean the types it counts separately: teaching, civil, major, specialised, taluka, district headquarters and autonomous) plus 2,622<!--hospitals.official_other--> "other"
units. OSM has 1,231<!--hospitals.osm--> objects tagged hospital, 72%<!--hospitals.karachi_share--> of them in Karachi, and none in Dadu or
Kashmore.

**The rule.** If a district has n named hospitals, I assume there is at least one in each of its n largest towns (OSM cities
first, then towns, by population within 5 km). Any of those towns with no OSM hospital within 5 km gets one at its centre. This
can add too many, because two official hospitals can share a town, and it can choose the wrong town.

| District | People | OSM | Official named | Official other | Assumed added | Median min (OSM) | Median min (+ official) | ≤30 (OSM) | ≤30 (+ official) | ≤60 (OSM) | ≤60 (+ official) | ≤120 (+ official) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Tharparkar | 1.28 M<!--Tharparkar.people--> | 6<!--Tharparkar.osm_hospitals--> | 5<!--Tharparkar.official_named--> | 428<!--Tharparkar.official_other--> | 2<!--Tharparkar.assumed_added--> | 44.3<!--Tharparkar.osm_median--> | 35.5<!--Tharparkar.osm_official_median--> | 34%<!--Tharparkar.osm_within_30--> | 44%<!--Tharparkar.osm_official_within_30--> | 64.9%<!--Tharparkar.osm_within_60--> | 66.4%<!--Tharparkar.osm_official_within_60--> | 92.0%<!--Tharparkar.osm_official_within_120--> |
| Thatta | 1.69 M<!--Thatta.people--> | 19<!--Thatta.osm_hospitals--> | 5<!--Thatta.official_named--> | 111<!--Thatta.official_other--> | 2<!--Thatta.assumed_added--> | 26.5<!--Thatta.osm_median--> | 17.5<!--Thatta.osm_official_median--> | 59%<!--Thatta.osm_within_30--> | 71%<!--Thatta.osm_official_within_30--> | 84.1%<!--Thatta.osm_within_60--> | 87.5%<!--Thatta.osm_official_within_60--> | 97.0%<!--Thatta.osm_official_within_120--> |
| Khairpur | 2.29 M<!--Khairpur.people--> | 8<!--Khairpur.osm_hospitals--> | 4<!--Khairpur.official_named--> | 243<!--Khairpur.official_other--> | 2<!--Khairpur.assumed_added--> | 19.3<!--Khairpur.osm_median--> | 12.6<!--Khairpur.osm_official_median--> | 74%<!--Khairpur.osm_within_30--> | 81%<!--Khairpur.osm_official_within_30--> | 95.1%<!--Khairpur.osm_within_60--> | 95.9%<!--Khairpur.osm_official_within_60--> | 99.2%<!--Khairpur.osm_official_within_120--> |
| Jamshoro | 1.20 M<!--Jamshoro.people--> | 15<!--Jamshoro.osm_hospitals--> | 6<!--Jamshoro.official_named--> | 59<!--Jamshoro.official_other--> | 3<!--Jamshoro.assumed_added--> | 7.9<!--Jamshoro.osm_median--> | 5.4<!--Jamshoro.osm_official_median--> | 86%<!--Jamshoro.osm_within_30--> | 92%<!--Jamshoro.osm_official_within_30--> | 96.0%<!--Jamshoro.osm_within_60--> | 97.1%<!--Jamshoro.osm_official_within_60--> | 99.0%<!--Jamshoro.osm_official_within_120--> |
| Qambar Shahdadkot | 3.12 M<!--Qambar_Shahdadkot.people--> | 33<!--Qambar_Shahdadkot.osm_hospitals--> | 9<!--Qambar_Shahdadkot.official_named--> | 175<!--Qambar_Shahdadkot.official_other--> | 5<!--Qambar_Shahdadkot.assumed_added--> | 11.9<!--Qambar_Shahdadkot.osm_median--> | 7.1<!--Qambar_Shahdadkot.osm_official_median--> | 91%<!--Qambar_Shahdadkot.osm_within_30--> | 95%<!--Qambar_Shahdadkot.osm_official_within_30--> | 97.8%<!--Qambar_Shahdadkot.osm_within_60--> | 98.0%<!--Qambar_Shahdadkot.osm_official_within_60--> | 99.5%<!--Qambar_Shahdadkot.osm_official_within_120--> |
| Dadu | 1.75 M<!--Dadu.people--> | 0<!--Dadu.osm_hospitals--> | 4<!--Dadu.official_named--> | 92<!--Dadu.official_other--> | 4<!--Dadu.assumed_added--> | 32.5<!--Dadu.osm_median--> | 12.6<!--Dadu.osm_official_median--> | 32%<!--Dadu.osm_within_30--> | 87%<!--Dadu.osm_official_within_30--> | 94.9%<!--Dadu.osm_within_60--> | 99.0%<!--Dadu.osm_official_within_60--> | 99.7%<!--Dadu.osm_official_within_120--> |
| Kashmore | 1.03 M<!--Kashmore.people--> | 0<!--Kashmore.osm_hospitals--> | 2<!--Kashmore.official_named--> | 54<!--Kashmore.official_other--> | 2<!--Kashmore.assumed_added--> | 40.4<!--Kashmore.osm_median--> | 14.7<!--Kashmore.osm_official_median--> | 24%<!--Kashmore.osm_within_30--> | 90%<!--Kashmore.osm_official_within_30--> | 95.9%<!--Kashmore.osm_within_60--> | 99.1%<!--Kashmore.osm_official_within_60--> | 100.0%<!--Kashmore.osm_official_within_120--> |
| Naushehro Feroze | 1.95 M<!--Naushehro_Feroze.people--> | 3<!--Naushehro_Feroze.osm_hospitals--> | 3<!--Naushehro_Feroze.official_named--> | 128<!--Naushehro_Feroze.official_other--> | 2<!--Naushehro_Feroze.assumed_added--> | 26.0<!--Naushehro_Feroze.osm_median--> | 13.5<!--Naushehro_Feroze.osm_official_median--> | 58%<!--Naushehro_Feroze.osm_within_30--> | 89%<!--Naushehro_Feroze.osm_official_within_30--> | 97.5%<!--Naushehro_Feroze.osm_within_60--> | 99.4%<!--Naushehro_Feroze.osm_official_within_60--> | 100.0%<!--Naushehro_Feroze.osm_official_within_120--> |
| Nawabshah | 1.74 M<!--Nawabshah.people--> | 9<!--Nawabshah.osm_hospitals--> | 3<!--Nawabshah.official_named--> | 132<!--Nawabshah.official_other--> | 1<!--Nawabshah.assumed_added--> | 12.9<!--Nawabshah.osm_median--> | 11.2<!--Nawabshah.osm_official_median--> | 88%<!--Nawabshah.osm_within_30--> | 88%<!--Nawabshah.osm_official_within_30--> | 99.4%<!--Nawabshah.osm_within_60--> | 99.4%<!--Nawabshah.osm_official_within_60--> | 99.9%<!--Nawabshah.osm_official_within_120--> |
| Sanghar | 2.31 M<!--Sanghar.people--> | 57<!--Sanghar.osm_hospitals--> | 5<!--Sanghar.official_named--> | 112<!--Sanghar.official_other--> | 1<!--Sanghar.assumed_added--> | 7.6<!--Sanghar.osm_median--> | 7.2<!--Sanghar.osm_official_median--> | 96%<!--Sanghar.osm_within_30--> | 96%<!--Sanghar.osm_official_within_30--> | 99.5%<!--Sanghar.osm_within_60--> | 99.5%<!--Sanghar.osm_official_within_60--> | 99.9%<!--Sanghar.osm_official_within_120--> |
| Matiari | 0.40 M<!--Matiari.people--> | 2<!--Matiari.osm_hospitals--> | 3<!--Matiari.official_named--> | 47<!--Matiari.official_other--> | 3<!--Matiari.assumed_added--> | 15.9<!--Matiari.osm_median--> | 7.6<!--Matiari.osm_official_median--> | 97%<!--Matiari.osm_within_30--> | 100%<!--Matiari.osm_official_within_30--> | 99.6%<!--Matiari.osm_within_60--> | 99.6%<!--Matiari.osm_official_within_60--> | 99.7%<!--Matiari.osm_official_within_120--> |
| Ghotki | 1.42 M<!--Ghotki.people--> | 1<!--Ghotki.osm_hospitals--> | 4<!--Ghotki.official_named--> | 65<!--Ghotki.official_other--> | 4<!--Ghotki.assumed_added--> | 31.2<!--Ghotki.osm_median--> | 7.6<!--Ghotki.osm_official_median--> | 45%<!--Ghotki.osm_within_30--> | 97%<!--Ghotki.osm_official_within_30--> | 97.6%<!--Ghotki.osm_within_60--> | 99.7%<!--Ghotki.osm_official_within_60--> | 100.0%<!--Ghotki.osm_official_within_120--> |
| Sukkur | 1.44 M<!--Sukkur.people--> | 16<!--Sukkur.osm_hospitals--> | 5<!--Sukkur.official_named--> | 85<!--Sukkur.official_other--> | 2<!--Sukkur.assumed_added--> | 7.9<!--Sukkur.osm_median--> | 5.5<!--Sukkur.osm_official_median--> | 76%<!--Sukkur.osm_within_30--> | 92%<!--Sukkur.osm_official_within_30--> | 94.9%<!--Sukkur.osm_within_60--> | 99.8%<!--Sukkur.osm_official_within_60--> | 100.0%<!--Sukkur.osm_official_within_120--> |
| Hyderabad | 2.88 M<!--Hyderabad.people--> | 64<!--Hyderabad.osm_hospitals--> | 11<!--Hyderabad.official_named--> | 65<!--Hyderabad.official_other--> | 3<!--Hyderabad.assumed_added--> | 2.5<!--Hyderabad.osm_median--> | 2.3<!--Hyderabad.osm_official_median--> | 99%<!--Hyderabad.osm_within_30--> | 99%<!--Hyderabad.osm_official_within_30--> | 99.8%<!--Hyderabad.osm_within_60--> | 99.8%<!--Hyderabad.osm_official_within_60--> | 99.9%<!--Hyderabad.osm_official_within_120--> |
| Jacobabad | 0.90 M<!--Jacobabad.people--> | 3<!--Jacobabad.osm_hospitals--> | 4<!--Jacobabad.official_named--> | 50<!--Jacobabad.official_other--> | 1<!--Jacobabad.assumed_added--> | 25.0<!--Jacobabad.osm_median--> | 13.1<!--Jacobabad.osm_official_median--> | 73%<!--Jacobabad.osm_within_30--> | 86%<!--Jacobabad.osm_official_within_30--> | 99.8%<!--Jacobabad.osm_within_60--> | 99.8%<!--Jacobabad.osm_official_within_60--> | 100.0%<!--Jacobabad.osm_official_within_120--> |
| Shikarpur | 1.38 M<!--Shikarpur.people--> | 2<!--Shikarpur.osm_hospitals--> | 2<!--Shikarpur.official_named--> | 80<!--Shikarpur.official_other--> | 1<!--Shikarpur.assumed_added--> | 11.4<!--Shikarpur.osm_median--> | 8.8<!--Shikarpur.osm_official_median--> | 96%<!--Shikarpur.osm_within_30--> | 97%<!--Shikarpur.osm_official_within_30--> | 99.8%<!--Shikarpur.osm_within_60--> | 99.9%<!--Shikarpur.osm_official_within_60--> | 100.0%<!--Shikarpur.osm_official_within_120--> |
| Tando Muhammad Khan | 0.30 M<!--Tando_Muhammad_Khan.people--> | 4<!--Tando_Muhammad_Khan.osm_hospitals--> | 1<!--Tando_Muhammad_Khan.official_named--> | 47<!--Tando_Muhammad_Khan.official_other--> | 0<!--Tando_Muhammad_Khan.assumed_added--> | 24.8<!--Tando_Muhammad_Khan.osm_median--> | 18.5<!--Tando_Muhammad_Khan.osm_official_median--> | 67%<!--Tando_Muhammad_Khan.osm_within_30--> | 86%<!--Tando_Muhammad_Khan.osm_official_within_30--> | 99.9%<!--Tando_Muhammad_Khan.osm_within_60--> | 99.9%<!--Tando_Muhammad_Khan.osm_official_within_60--> | 100.0%<!--Tando_Muhammad_Khan.osm_official_within_120--> |
| Badin | 1.57 M<!--Badin.people--> | 58<!--Badin.osm_hospitals--> | 5<!--Badin.official_named--> | 152<!--Badin.official_other--> | 3<!--Badin.assumed_added--> | 11.1<!--Badin.osm_median--> | 7.0<!--Badin.osm_official_median--> | 95%<!--Badin.osm_within_30--> | 96%<!--Badin.osm_official_within_30--> | 100.0%<!--Badin.osm_within_60--> | 100.0%<!--Badin.osm_official_within_60--> | 100.0%<!--Badin.osm_official_within_120--> |
| Karachi | 15.39 M<!--Karachi.people--> | 881<!--Karachi.osm_hospitals--> | 17<!--Karachi.official_named--> | 168<!--Karachi.official_other--> | 0<!--Karachi.assumed_added--> | 0.9<!--Karachi.osm_median--> | 0.9<!--Karachi.osm_official_median--> | 100%<!--Karachi.osm_within_30--> | 100%<!--Karachi.osm_official_within_30--> | 100.0%<!--Karachi.osm_within_60--> | 100.0%<!--Karachi.osm_official_within_60--> | 100.0%<!--Karachi.osm_official_within_120--> |
| Mirpurkhas | 1.58 M<!--Mirpurkhas.people--> | 14<!--Mirpurkhas.osm_hospitals--> | 3<!--Mirpurkhas.official_named--> | 114<!--Mirpurkhas.official_other--> | 1<!--Mirpurkhas.assumed_added--> | 10.5<!--Mirpurkhas.osm_median--> | 5.9<!--Mirpurkhas.osm_official_median--> | 90%<!--Mirpurkhas.osm_within_30--> | 97%<!--Mirpurkhas.osm_official_within_30--> | 100.0%<!--Mirpurkhas.osm_within_60--> | 100.0%<!--Mirpurkhas.osm_official_within_60--> | 100.0%<!--Mirpurkhas.osm_official_within_120--> |
| Tando Allahyar | 0.82 M<!--Tando_Allahyar.people--> | 17<!--Tando_Allahyar.osm_hospitals--> | 1<!--Tando_Allahyar.official_named--> | 55<!--Tando_Allahyar.official_other--> | 0<!--Tando_Allahyar.assumed_added--> | 6.6<!--Tando_Allahyar.osm_median--> | 6.6<!--Tando_Allahyar.osm_official_median--> | 98%<!--Tando_Allahyar.osm_within_30--> | 98%<!--Tando_Allahyar.osm_official_within_30--> | 100.0%<!--Tando_Allahyar.osm_within_60--> | 100.0%<!--Tando_Allahyar.osm_official_within_60--> | 100.0%<!--Tando_Allahyar.osm_official_within_120--> |
| Umerkot | 1.05 M<!--Umerkot.people--> | 19<!--Umerkot.osm_hospitals--> | 5<!--Umerkot.official_named--> | 160<!--Umerkot.official_other--> | 3<!--Umerkot.assumed_added--> | 10.9<!--Umerkot.osm_median--> | 8.9<!--Umerkot.osm_official_median--> | 96%<!--Umerkot.osm_within_30--> | 97%<!--Umerkot.osm_official_within_30--> | 100.0%<!--Umerkot.osm_within_60--> | 100.0%<!--Umerkot.osm_official_within_60--> | 100.0%<!--Umerkot.osm_official_within_120--> |

Ranked by the share within 60 minutes in the second list, furthest first.

<p align="center"><img src="../docs/figures/districts.png" width="900" alt="Share beyond 60 and 30 minutes by district"></p>

## 4. Where to build

- Candidates: 726 existing clinics, doctors and health centres in Sindh, plus the road cell nearest the centre of each 0.1 degree
  tile (1,164 of them).
- A person counts as covered if they are within 60 minutes of any hospital, old or new.
- Exact: integer program solved with CBC, accepted only if the gap to the proven bound is under one person.
  Greedy: add the site with the largest gain. The proof that greedy reaches at least 1 − 1/e of the optimum is in
  [`derivation.md`](derivation.md).

People newly within 60 minutes:

| New hospitals | Exact, OSM | Greedy / exact | Exact, OSM + official | Greedy / exact |
|---|---|---|---|---|
| 1 | 140,000<!--siting.osm.exact_1--> | 100.0%<!--siting.osm.ratio_1--> | 130,000<!--siting.osm_official.exact_1--> | 100.0%<!--siting.osm_official.ratio_1--> |
| 3 | 360,000<!--siting.osm.exact_3--> | 100.0%<!--siting.osm.ratio_3--> | 284,000<!--siting.osm_official.exact_3--> | 100.0%<!--siting.osm_official.ratio_3--> |
| 5 | 492,000<!--siting.osm.exact_5--> | 100.0%<!--siting.osm.ratio_5--> | 365,000<!--siting.osm_official.exact_5--> | 100.0%<!--siting.osm_official.ratio_5--> |
| 10 | 640,000<!--siting.osm.exact_10--> | 99.3%<!--siting.osm.ratio_10--> | 455,000<!--siting.osm_official.exact_10--> | 100.0%<!--siting.osm_official.ratio_10--> |

<p align="center"><img src="../docs/figures/greedy_vs_exact.png" width="720" alt="People covered against number of sites, greedy and exact"></p>

The two lists mostly agree on the areas. Both have the same two sites in Tharparkar and one in Thatta, and the Sukkur site on one list
is about 14 km from the Khairpur site on the other. They differ on the fifth: Dadu with OSM alone, Qambar Shahdadkot with the
official hospitals. The best single site moves from Sukkur to Tharparkar, but on a small margin.

**Stress test: what if every town already has a hospital?** My rule adds a fixed number of hospitals per district and can miss a
town that has one. In Tharparkar it leaves out Nagarparkar, Diplo, Dabhri and Dahli, which OSM also shows without a hospital. So I
solved the problem again with a hospital in every town:

- The best single site doesn't change: site 1574, eastern Tharparkar (25.02°N 70.53°E), still reaches
  130,000<!--every_town.site_1574_alone--> people. It is also in the best five, though not in the best nine or ten, where two or more nearby
  sites share its people.
- The second Tharparkar site (1774), about 20 km from Nagarparkar, falls to 20,000<!--every_town.site_1774_alone--> on its own and drops out.
  The Malaria Atlas Project map also shows shorter times there than mine, which would fit a hospital that neither of my lists has.
- Together the five sites chosen with the official list would reach 195,000<!--every_town.official_five--> people,
  87%<!--every_town.official_five_share--> of the best possible five (225,000<!--siting.every_town.exact_5-->).
- The Khairpur site (1007) gains nobody at all.
- Greedy's worst ratio on this list is 97.4%<!--siting.every_town.worst_ratio-->.

With speeds varied as in section 6, site 1574 alone would reach 92,000<!--main_site.people_lo--> to 137,000<!--main_site.people_hi--> people (OSM + official).

With OSM alone it ranks 6<!--siting.osm.rank_1574-->th as a single site, behind five neighbouring sites around Sukkur and Khairpur. Those five gain nobody once the
towns there have hospitals.

So eastern Tharparkar is the strongest candidate, and the first place to check on the ground. No test here covers the
428<!--Tharparkar.official_other--> "other" health units the province counts in Tharparkar, because their locations aren't published.

## 5. Floods

- Extent: my 10 m comparison map for 30 Aug to 11 Sep 2022, averaged to the grid. A cell is flooded if at least half of it is.
- Coverage: 67.49 to 68.01°E, 26.35 to 27.20°N, about 4,800 km² and 2.34 M<!--flood.people--> people. Only people inside this box are
  counted. Roads outside it are treated as dry even if they weren't, so losses may be understated.
- Main case: flood where **both** of my methods (change detection and U-Net) agree, flooded cells **impassable**. Radar can't tell
  whether a road on an embankment stayed above the water, so this is a pessimistic reading of the smaller flood extent.
  Agreement between methods avoids cutting roads on the false alarms the U-Net makes in the Kirthar foothills.
- Alternatives: flooded cells at 2.5 km/h (half of walking, for wading or a boat), and the larger U-Net extent.

People who lost 60-minute access:

| Flood extent | Flooded cells | OSM | OSM + official |
|---|---|---|---|
| Both methods agree | impassable | **743,000**<!--flood.osm.both.cut.lost--> | **623,000**<!--flood.osm_official.both.cut.lost--> |
| Both methods agree | 2.5 km/h | 583,000<!--flood.osm.both.slow.lost--> | 250,000<!--flood.osm_official.both.slow.lost--> |
| U-Net | impassable | 1,708,000<!--flood.osm.unet.cut.lost--> | 1,016,000<!--flood.osm_official.unet.cut.lost--> |
| U-Net | 2.5 km/h | 1,410,000<!--flood.osm.unet.slow.lost--> | 616,000<!--flood.osm_official.unet.slow.lost--> |

In the main case 296,000<!--flood.osm.both.cut.home_flooded--> people live in flooded cells, so they lose any access they had by definition. (281,000<!--flood.osm.both.home_flooded_had_access--> of them, OSM, or
293,000<!--flood.osm_official.both.home_flooded_had_access-->, OSM + official, were within 60 minutes before, so that is what they add to the table.) Another
330,000<!--flood.osm_official.both.cut.dry_home_lost--> (OSM + official) to 462,000<!--flood.osm.both.cut.dry_home_lost--> (OSM) were on dry ground
but cut off or pushed past 60 minutes. A hospital in a flooded cell can't be reached in the main case.

Main case by district (only the part of each district inside the box):

| District | Lost, OSM | Lost, OSM + official |
|---|---|---|
| Dadu | 664,000<!--flood.osm.both.cut.lost.Dadu--> | 551,000<!--flood.osm_official.both.cut.lost.Dadu--> |
| Jamshoro | 38,000<!--flood.osm.both.cut.lost.Jamshoro--> | 38,000<!--flood.osm_official.both.cut.lost.Jamshoro--> |
| Naushehro Feroze | 26,000<!--flood.osm.both.cut.lost.Naushehro_Feroze--> | 19,000<!--flood.osm_official.both.cut.lost.Naushehro_Feroze--> |
| Nawabshah | 12,000<!--flood.osm.both.cut.lost.Nawabshah--> | 12,000<!--flood.osm_official.both.cut.lost.Nawabshah--> |
| Qambar Shahdadkot | 2,000<!--flood.osm.both.cut.lost.Qambar_Shahdadkot--> | 1,000<!--flood.osm_official.both.cut.lost.Qambar_Shahdadkot--> |

OSM has no hospital in Dadu, so the OSM column measures the way to hospitals in other districts.

## 6. Uncertainty

**Speeds.** 200<!--mc.runs--> runs; each class's speed, and walking, multiplied by its own random factor between 0.7 and 1.3. The same factors
are used for both lists.

| | OSM | OSM + official |
|---|---|---|
| Within 30 min, 95% range | 80.0%<!--mc.osm.Sindh.within_30_lo--> to 88.4%<!--mc.osm.Sindh.within_30_hi--> | 90.0%<!--mc.osm_official.Sindh.within_30_lo--> to 94.8%<!--mc.osm_official.Sindh.within_30_hi--> |
| Within 60 min, 95% range | 95.6%<!--mc.osm.Sindh.within_60_lo--> to 98.0%<!--mc.osm.Sindh.within_60_hi--> | 97.5%<!--mc.osm_official.Sindh.within_60_lo--> to 98.5%<!--mc.osm_official.Sindh.within_60_hi--> |
| Within 60 min, all speeds 30% lower | 92.3%<!--osm.all_speeds_x0.7.within_60--> | 96.5%<!--osm_official.all_speeds_x0.7.within_60--> |
| Within 60 min, all speeds 30% higher | 98.5%<!--osm.all_speeds_x1.3.within_60--> | 98.7%<!--osm_official.all_speeds_x1.3.within_60--> |
| Tharparkar within 60 min, 95% range | 53%<!--mc.osm.Tharparkar.within_60_lo--> to 70%<!--mc.osm.Tharparkar.within_60_hi--> | 61%<!--mc.osm_official.Tharparkar.within_60_lo--> to 71%<!--mc.osm_official.Tharparkar.within_60_hi--> |
| Thatta within 60 min, 95% range | 77%<!--mc.osm.Thatta.within_60_lo--> to 86%<!--mc.osm.Thatta.within_60_hi--> | 84%<!--mc.osm_official.Thatta.within_60_lo--> to 90%<!--mc.osm_official.Thatta.within_60_hi--> |

These ranges cover the speeds I guessed, nothing else. Independent factors partly cancel, which is why the two "all speeds"
rows are wider.

**Missing hospitals.** Dropping a random 10% of hospital locations, 50<!--drop.runs--> times, leaves
96.1%<!--drop.osm.within_60_lo--> to 97.3%<!--drop.osm.within_60_hi--> of people within 60 minutes (OSM) and
81.9%<!--drop.osm.within_30_lo--> to 83.9%<!--drop.osm.within_30_hi--> within 30. That looks reassuring and shouldn't: real gaps in OSM
aren't random. They fall on whole districts, and the difference between the two lists is the better guide.

**Does the siting answer hold?** I solved the five-site problem exactly again for 200<!--mc_siting.osm.runs--> sets of speeds. To make that
possible each run chose from a pool: the 150 best single sites at base speeds and the 150 best with all speeds 30% lower.

| List | Site | Where | Same site chosen | A site within 20 km chosen |
|---|---|---|---|---|
| OSM | 989 | Sukkur, 27.22°N 69.02°E | 58%<!--mc_siting.osm.site_989--> of runs | 94%<!--mc_siting.osm.near_989--> |
| OSM | 1018 | Dadu, 27.02°N 67.72°E | 8%<!--mc_siting.osm.site_1018--> of runs | 44%<!--mc_siting.osm.near_1018--> |
| OSM | 1574 | Tharparkar, 25.02°N 70.53°E | 72%<!--mc_siting.osm.site_1574--> of runs | 96%<!--mc_siting.osm.near_1574--> |
| OSM | 1774 | Tharparkar, 24.55°N 70.74°E | 43%<!--mc_siting.osm.site_1774--> of runs | 69%<!--mc_siting.osm.near_1774--> |
| OSM | 1783 | Thatta, 24.42°N 68.02°E | 55%<!--mc_siting.osm.site_1783--> of runs | 92%<!--mc_siting.osm.near_1783--> |
| OSM + official | 884 | Qambar Shahdadkot, 27.64°N 67.54°E | 33%<!--mc_siting.osm_official.site_884--> of runs | 56%<!--mc_siting.osm_official.near_884--> |
| OSM + official | 1007 | Khairpur, 27.12°N 68.94°E | 58%<!--mc_siting.osm_official.site_1007--> of runs | 97%<!--mc_siting.osm_official.near_1007--> |
| OSM + official | 1574 | Tharparkar, 25.02°N 70.53°E | 70%<!--mc_siting.osm_official.site_1574--> of runs | 98%<!--mc_siting.osm_official.near_1574--> |
| OSM + official | 1774 | Tharparkar, 24.55°N 70.74°E | 56%<!--mc_siting.osm_official.site_1774--> of runs | 90%<!--mc_siting.osm_official.near_1774--> |
| OSM + official | 1855 | Thatta, 24.23°N 68.02°E | 93%<!--mc_siting.osm_official.site_1855--> of runs | 100%<!--mc_siting.osm_official.near_1855--> |

- Exact sites are unstable: neighbouring candidates on the 10 km grid swap places easily. Areas are steadier. "Within 20 km" is the
  share of runs with any chosen site that close to the original one.
- The same five sites came out in 0%<!--mc_siting.osm.same_five--> of runs (OSM) and 7%<!--mc_siting.osm_official.same_five--> (OSM + official).
- The original five sites still reach at least 66%<!--mc_siting.osm.base_sites_share_min--> (OSM) and
  90%<!--mc_siting.osm_official.base_sites_share_min--> (OSM + official) of what the best five for that run would; the medians are
  96%<!--mc_siting.osm.base_sites_share_median--> and 98%<!--mc_siting.osm_official.base_sites_share_median-->. A site that drops out is
  usually replaced by one that does almost as much.
- Greedy's worst result across these runs is 96%<!--mc_siting.osm.greedy_ratio_min--> (OSM) and
  98%<!--mc_siting.osm_official.greedy_ratio_min--> (OSM + official) of the exact answer.
- People reached by the best five: 381,000<!--mc_siting.osm.exact_people_lo--> to 863,000<!--mc_siting.osm.exact_people_hi--> (OSM) and
  273,000<!--mc_siting.osm_official.exact_people_lo--> to 397,000<!--mc_siting.osm_official.exact_people_hi--> (OSM + official).

## 7. Validation

Against the Malaria Atlas Project's motorised travel time to healthcare (2019), on 177,766<!--map.pixels--> cells of 1 km:

| | Hospitals only | Hospitals and clinics |
|---|---|---|
| Correlation (Pearson), cells with people | 0.73<!--map.osm.pearson_people--> | 0.73<!--map.osm_any_care.pearson_people--> |
| People more than 60 min away on my map | 1.31 M<!--map.osm.far_people--> | 1.13 M<!--map.osm_any_care.far_people--> |
| … of whom also on theirs | 52%<!--map.osm.far_overlap--> | 59%<!--map.osm_any_care.far_overlap--> |
| Correlation (Pearson), all cells | 0.87<!--map.osm.pearson--> | 0.86<!--map.osm_any_care.pearson--> |
| Rank correlation (Spearman), all cells | 0.82<!--map.osm.spearman--> | 0.83<!--map.osm_any_care.spearman--> |
| Median difference, all cells (mine − theirs) | 7.6<!--map.osm.median_difference--> min | 5.4<!--map.osm_any_care.median_difference--> min |
| Median difference, weighted by people | 1.0<!--map.osm.median_difference_people--> min | 0.7<!--map.osm_any_care.median_difference_people--> min |

People live in only 25,324<!--map.pixels_people--> of the cells, so the "all cells" rows mostly describe empty desert. Theirs puts
1.11 M<!--map.map.far_people--> people more than 60 minutes away, close to my total, but a large part of them are different people. That group is what the
siting step works on, so this is the weakest point of agreement.

How the chosen sites look on their map (people each would newly reach, and how many of them are also more than 60 minutes away there):

| List | Site | Newly reached | Also far on their map |
|---|---|---|---|
| OSM | 989, Sukkur | 140,000<!--site_map.osm.989.reached--> | 70,000<!--site_map.osm.989.also_far--> |
| OSM | 1018, Dadu | 51,000<!--site_map.osm.1018.reached--> | 0<!--site_map.osm.1018.also_far--> |
| OSM | 1574, Tharparkar | 130,000<!--site_map.osm.1574.reached--> | 130,000<!--site_map.osm.1574.also_far--> |
| OSM | 1774, Tharparkar | 89,000<!--site_map.osm.1774.reached--> | 11,000<!--site_map.osm.1774.also_far--> |
| OSM | 1783, Thatta | 81,000<!--site_map.osm.1783.reached--> | 45,000<!--site_map.osm.1783.also_far--> |
| OSM + official | 884, Qambar Shahdadkot | 29,000<!--site_map.osm_official.884.reached--> | 12,000<!--site_map.osm_official.884.also_far--> |
| OSM + official | 1007, Khairpur | 64,000<!--site_map.osm_official.1007.reached--> | 28,000<!--site_map.osm_official.1007.also_far--> |
| OSM + official | 1574, Tharparkar | 130,000<!--site_map.osm_official.1574.reached--> | 130,000<!--site_map.osm_official.1574.also_far--> |
| OSM + official | 1774, Tharparkar | 89,000<!--site_map.osm_official.1774.reached--> | 11,000<!--site_map.osm_official.1774.also_far--> |
| OSM + official | 1855, Thatta | 53,000<!--site_map.osm_official.1855.reached--> | 49,000<!--site_map.osm_official.1855.also_far--> |

Neighbouring cells are alike, so the number of cells says nothing about how certain the correlation is, and I give no interval.

<p align="center"><img src="../docs/figures/map_comparison.png" width="620" alt="Map of the difference between my travel times and the Malaria Atlas Project's"></p>

- **I am slower** in the desert of eastern Khairpur and Sanghar and in the Indus delta. My guess: few roads are mapped there and I
  walk at 5 km/h, while their road data may include tracks that OSM lacks; in the delta my water polygons block routes at 100 m
  that a 1 km grid smooths over.
- **I am faster** in Badin and Tando Muhammad Khan, where OSM now has many Basic Health Units, some of which may have been added
  since 2019.
- These are guesses from the pattern. I haven't compared the two sets of roads or facilities.

The two maps use the same kind of method, and theirs also draws on OSM facilities. Agreement shows consistency, not accuracy.
