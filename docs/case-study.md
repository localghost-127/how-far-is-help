# How far is help?

*Travel time to hospitals in Sindh, where new ones would reach the most people, and what the 2022 floods did to access.*

**Headline numbers**

| | |
|---|---|
| **97%<!--osm.within_60--> to 98%<!--osm_official.within_60-->** | people in Sindh within 60 minutes of a hospital, if they have a vehicle (OSM hospitals only, then with official hospitals added; the gap is between two hospital lists, not an uncertainty range) |
| **66%**<!--Tharparkar.osm_official_within_60--> | the same share in Tharparkar, the district furthest from help (61%<!--mc.osm_official.Tharparkar.within_60_lo--> to 71%<!--mc.osm_official.Tharparkar.within_60_hi--> when speeds vary by up to ±30%) |
| **0 vs 4<!--Dadu.official_named-->** | hospitals in Dadu district: on OpenStreetMap, and taluka or district hospitals in the official count |
| **365,000**<!--siting.osm_official.exact_5--> | people the best five new hospitals would bring within an hour (273,000<!--mc_siting.osm_official.exact_people_lo--> to 397,000<!--mc_siting.osm_official.exact_people_hi--> as speeds vary), of 915,000<!--osm_official.beyond_60_people--> who are further away |
| **99.3%**<!--siting.osm.worst_ratio--> | the worst the simple greedy method did against the exact optimum, for 1 to 10 sites on the two main hospital lists (96%<!--mc_siting.osm.greedy_ratio_min--> across all speed runs) |
| **623,000<!--flood.osm_official.both.cut.lost--> to 743,000<!--flood.osm.both.cut.lost-->** | people around Dadu who would have lost 60-minute access in the 2022 flood if flooded roads were impassable (other assumptions: 250,000<!--flood.osm_official.both.slow.lost--> to 1,708,000<!--flood.osm.unet.cut.lost-->) |

## In short

I mapped how long it takes to reach a hospital from every inhabited 100 m cell in Sindh. With a vehicle, nearly everyone is
within an hour. The people who aren't are mostly in the Thar desert and the Indus delta. The free hospital map
turned out to be missing whole districts, and that changes the answer to "where should the next hospital go?". Both ways I
filled the gaps, one area came out on top: eastern Tharparkar. In the 2022 flood, between a quarter and a third of people in the area I could check would have
lost access within an hour if every flooded road was cut.

## The question

How long does it take people in Sindh to reach a hospital, who is furthest from one, and if the province could build a few
more, where should they go? And how much worse did it get when the 2022 floods cut the roads?

## What I did

- Put every road in OpenStreetMap on a 100 m grid with a travel speed for its class. Off the road, people walk at 5 km/h. Water is
  a barrier unless a road crosses it.
- Computed the quickest route from every cell to its nearest hospital, and combined it with a population map.
- Compared OpenStreetMap's hospitals with the province's own count for each district, and found large gaps. So I ran everything
  twice: with OpenStreetMap as it is, and with 45<!--hospitals.assumed--> hospitals added in towns where the official count says there
  should be one. Their exact locations are my assumption.
- Chose sites for new hospitals as an integer program, which gives the provably best answer, and with a greedy method, and
  [wrote out the proof](../notes/derivation.md) of how far apart the two can be.
- Tested the sites again with a hospital assumed in every town.
- Overlaid my own radar flood map of the area around Dadu and ran the routes again.
- Varied every speed by up to ±30% in 200<!--mc.runs--> runs, removed random hospitals, and compared the result with a published global map.

## What I found

![Minutes to the nearest hospital](figures/travel_time.png)

1. **With a vehicle, most people are within an hour.** 97.3%<!--osm.within_60--> with OpenStreetMap's hospitals and
   98.1%<!--osm_official.within_60--> with the official ones added. That still leaves 0.9 M<!--osm_official.beyond_60_people--> to
   1.3 M<!--osm.beyond_60_people--> people further away.
2. **The desert and the delta are the exceptions.** In Tharparkar about a third of people are more than an hour from a hospital, in
   Thatta 87%<!--Thatta.osm_official_within_60--> are within one. With the official hospitals added, no other district falls below 95%.

![Share of people far from a hospital, by district](figures/districts.png)

3. **The hospital list is the weak point.** OpenStreetMap shows 1,231<!--hospitals.osm--> hospitals in Sindh, but
   72%<!--hospitals.karachi_share--> are in Karachi and Dadu and Kashmore have none. This barely moves the 60-minute share, but the share
   within 30 minutes in Dadu goes from 32%<!--Dadu.osm_within_30--> to 87%<!--Dadu.osm_official_within_30--> once the official hospitals are
   added.

![Best five sites for new hospitals](figures/sites_k5.png)

4. **Trusting the map would send a hospital to the wrong place.** With OpenStreetMap alone, one of the best five sites is in Dadu, which
   already has hospitals the map doesn't show. With them added, that site drops out. To push further I assumed that every town in
   Sindh already has a hospital. The best single site stayed the same: eastern Tharparkar, near 25.0°N 70.5°E, which would bring
   130,000<!--every_town.site_1574_alone--> people within an hour. When I varied the speeds, a site within 20 km of it was chosen in
   98%<!--mc_siting.osm_official.near_1574--> of runs. The Malaria Atlas Project's map also puts everyone it would reach more than
   an hour away today. It is still a place to check first, not a decision. The other four are areas to check, not places to build: the same exact five came
   back in only 7%<!--mc_siting.osm_official.same_five--> of runs.
5. **Greedy was enough.** Adding the best site one at a time matched the exact answer up to eight sites, and for ten or fewer never fell
   below 99.3%<!--siting.osm.worst_ratio--> of it on these two lists. The proof only promises 63%.

![Access before and after the flood](figures/flood_access.png)

6. **The flood would have cut people off as well as flooding them.** In the mapped area, 296,000<!--flood.osm_official.both.cut.home_flooded--> people lived
   in flooded cells. At least as many again, 330,000<!--flood.osm_official.both.cut.dry_home_lost--> to
   462,000<!--flood.osm.both.cut.dry_home_lost-->, were on dry ground but would have lost their route to a hospital within an hour if
   flooded roads were closed. If people could
   still wade or take a boat, the total loss falls to 250,000<!--flood.osm_official.both.slow.lost--> (official hospitals added); with my
   more generous flood map and OpenStreetMap's hospitals it rises to 1,708,000<!--flood.osm.unet.cut.lost-->. I can't narrow that range
   without knowing which roads stayed open.

## Limits

- The times assume a vehicle is waiting at the nearest road, with no traffic. Many people in rural Sindh don't have one.
- A hospital on the map may have no doctor, no beds free, or a price people can't pay.
- OpenStreetMap is incomplete, and some of what it calls hospitals are small health units. My added hospitals are placed by a rule,
  not from addresses.
- Speeds are defaults from routing software, not measurements from Sindh. The ranges I give cover errors in speed only.
- The grid is 100 m, the population is modelled for 2020, and district borders are approximate.
- The flood comparison is one area of about 4,800 km² and one date window. Roads outside it are treated as dry.
- My map and the Malaria Atlas Project's agree on how many people are far from care, less well on which ones: only
  59%<!--map.osm_any_care.far_overlap--> of the people I place beyond an hour are beyond it on theirs (correlation 0.73<!--map.osm_any_care.pearson_people-->
  where people live).

## What's next

The most useful step isn't a better model but a better list: coordinates for the province's own hospitals, with whether they are
staffed. After that, walking and public transport times, since the vehicle is the assumption that flatters these numbers most.

*Code, data and notes: [github.com/localghost-127/how-far-is-help](https://github.com/localghost-127/how-far-is-help)
(`notes/methods.md`).*
