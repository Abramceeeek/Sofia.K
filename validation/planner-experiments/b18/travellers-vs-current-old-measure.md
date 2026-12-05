# Each traveller's outcome (scripts/traveller_report.py)

Baseline: **current**. Own value: each day's predicted enjoyment of its places less each journey's cost, by the person's own weights, summed over the trip (model units, never pounds). A traveller's change is **unchanged** when it is within the larger of 0.10 a planned day (D113's near tie) and 2 standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the planner's floor (-0.75), so each place counts its enjoyment above the floor; where the sign differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual trip has and the baseline's doesn't, with a chance of Good below 0.65 (the strong-match bar) or a match class below good discovery.

- **current**: 3 runs; files bench-F-base-r1.json, bench-F-base-r2.json, bench-F-base-r3.json; commit 9d60250; experiments none
- **control**: 3 runs; files bench-F-control-r1.json, bench-F-control-r2.json, bench-F-control-r3.json; commit 9d60250; experiments none
- **fast_search**: 3 runs; files bench-F-fast_search-r1.json, bench-F-fast_search-r2.json, bench-F-fast_search-r3.json; commit 9d60250; experiments fast_search
- **v2+fast**: 3 runs; files bench-F-travel_budget_v2+fast_search-r1.json, bench-F-travel_budget_v2+fast_search-r2.json, bench-F-travel_budget_v2+fast_search-r3.json; commit 9d60250; experiments fast_search, travel_budget_v2
- **v2+steep+fast**: 3 runs; files bench-F-travel_budget_v2+travel_steep+fast_search-r1.json, bench-F-travel_budget_v2+travel_steep+fast_search-r2.json, bench-F-travel_budget_v2+travel_steep+fast_search-r3.json; commit 9d60250; experiments fast_search, travel_budget_v2, travel_steep
- **discovery+fast**: 3 runs; files bench-F-discovery_offer+fast_search-r1.json, bench-F-discovery_offer+fast_search-r2.json, bench-F-discovery_offer+fast_search-r3.json; commit 9d60250; experiments discovery_offer, fast_search

## Overall

| Measure | current | control | fast_search | v2+fast | v2+steep+fast | discovery+fast |
|---|---|---|---|---|---|---|
| Gate failures per run | 14, 13, 14 | 15, 14, 13 | 10, 10, 10 | 12, 12, 12 | 7, 7, 7 | 14, 14, 14 |
| G11 (travel) per run | 6, 6, 6 | 6, 6, 6 | 4, 4, 4 | 5, 5, 5 | 2, 2, 2 | 5, 5, 5 |
| Days over the travel target per run | 12, 11, 12 | 11, 12, 12 | 9, 9, 9 | 10, 10, 10 | 9, 9, 9 | 8, 9, 9 |
| Minutes over the travel target per run | 242, 242, 231 | 236, 247, 271 | 189, 189, 189 | 208, 208, 208 | 112, 112, 112 | 175, 198, 198 |
| Days over the hard travel limit per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| G12 (route defects) per run | 0, 0, 0 | 2, 1, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of the travellers (sd over runs) | 0.63 (sd 0.62) | 0.74 (sd 0.60) | 1.38 (sd 0.00) | 1.04 (sd 0.00) | -1.06 (sd 0.00) | 3.77 (sd 0.57) |
| Mean change per traveller | — | +0.01 | +0.09 | +0.05 | -0.21 | +0.39 |
| Median change per traveller | — | +0.00 | +0.02 | -0.08 | +0.07 | +0.28 |
| Improved / unchanged / worse | — | 0 / 8 / 0 | 2 / 4 / 2 | 2 / 3 / 3 (1 zero-dependent) | 2 / 3 / 3 | 5 / 2 / 1 (2 zero-dependent) |
| Worst individual change | — | sam +0.00 | sam -0.49 (runs agree) | jonas -0.44 (runs agree) | family -3.18 (runs agree) | margaret -0.31 (runs agree) |
| Sum of changes | — | +0.10; +0.03 without the largest gain | +0.75; -0.15 without the largest gain | +0.41; -0.74 without the largest gain | -1.69; -3.10 without the largest gain | +3.14; +1.96 without the largest gain |
| Extra money per adult, all trips (£) | — | -2 | -9 | +29 | +29 | -11 |
| Extra journey minutes, all trips | — | +12 | -34 | -16 | -112 | -53 |
| Extra places, all trips | — | +0.0 | +2.0 | +3.0 | +2.0 | -2.3 |
| Places added to the trips | — | 1 weak of 1 added | 8 weak of 12 added | 7 weak of 16 added | 7 weak of 16 added | 5 weak of 12 added |

## control against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -1.17 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (13) | 0.0 | 0.0 | 0.0 | 0 (0) |
| priya | 3 | 4.54 | 4.54 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (7) | 0.0 | 0.0 | 0.0 | 0 (0) |
| family | 3 | 0.46 | 0.46 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (78) | 0.0 | 2.0 | 0.0 | 0 (0) |
| jonas | 3 | -0.45 | -0.45 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (27) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.94 (sd 0.65) | -0.86 (sd 0.60) | +0.07 | 1.02 | unchanged | no | +0.07 | +0.19 | +0.0 | +8 | -2 | -18 | 1.7 (sd 0.6) (41 (sd 18)) | 0.0 | 1.0 | 1.0 (sd 1.0) | 1 (1) |
| margaret | 3 | 0.48 | 0.48 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0 (0) |
| jonas+full | 3 | -2.29 (sd 0.05) | -2.26 | +0.03 | 0.10 | unchanged | no | +0.03 | +0.00 | +0.0 | +4 | +0 | -4 | 1.0 (45) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | 0.01 | 0.01 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (36) | 0.0 | 1.0 | 0.0 | 0 (0) |

**Places control's usual trips add** (against current's usual trips):

- friends, 2026-12-05: m_rfh_foyers_rest · chance of Good 0.62 · **weak**

## fast_search against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -1.66 | -0.49 | 0.20 | **worse** | yes | -0.49 | -0.70 | +0.0 | -1 | -3 | -16 | 1.0 (13) | 0.0 | 0.0 | 0.0 | 4 (4) |
| priya | 3 | 4.54 | 4.86 | +0.32 | 0.30 | improved | yes | +0.32 | +0.26 | +0.0 | +8 | +0 | +0 | 2.0 (15) | 0.0 | 0.0 | 0.0 | 1 (0) |
| family | 3 | 0.46 | 1.36 | +0.90 | 0.20 | improved | yes | +1.65 | +0.31 | +1.0 | -2 | -3 | -50 | 2.0 (76) | 0.0 | 2.0 | 0.0 | 4 (2) |
| jonas | 3 | -0.45 | -0.45 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (27) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.94 (sd 0.65) | -0.57 | +0.36 | 0.75 | unchanged | no | +1.11 | +0.10 | +1.0 | -24 | +0 | -67 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 1 (1) |
| margaret | 3 | 0.48 | 0.17 | -0.31 | 0.30 | **worse** | yes | -0.31 | -0.19 | +0.0 | +30 | -3 | -90 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.29 (sd 0.05) | -2.26 | +0.03 | 0.10 | unchanged | no | +0.03 | +0.00 | +0.0 | +4 | +0 | -4 | 1.0 (45) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places fast_search's usual trips add** (against current's usual trips):

- sam, 2026-12-05: a_covent_garden_soho · chance of Good 0.62 · **weak**
- sam, 2026-12-04: m_british_library_treasures · chance of Good 0.61 · **weak**
- sam, 2026-12-04: m_leadenhall_market · chance of Good 0.54 · **weak**
- sam, 2026-12-05: m_to_river_villiers · chance of Good 0.51 · **weak**
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- family, 2026-12-04: m_alderman_stairs_sunset · chance of Good 0.78
- family, 2026-12-04: m_city_towers_walk · chance of Good 0.71
- family, 2026-12-05: m_hunterian_museum · chance of Good 0.64 · **weak**
- family, 2026-12-05: m_soane_museum · chance of Good 0.61 · **weak**
- friends, 2026-12-04: m_city_towers_walk · chance of Good 0.60 · **weak**
- margaret, 2026-12-05: m_hunterian_museum · chance of Good 0.79
- friends+relaxed, 2026-12-05: m_park_break_embankment · chance of Good 0.62 · **weak**

## v2+fast against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -0.02 | +1.15 | 0.20 | improved | yes | +1.15 | +0.98 | +0.0 | +1 | +11 | -54 | 2.0 (14) | 0.0 | 0.0 | 0.0 | 4 (2) |
| priya | 3 | 4.54 | 4.22 | -0.32 | 0.30 | **worse** (zero-dependent) | yes | +0.43 | -0.21 | +1.0 | +26 | +0 | -28 | 2.0 (33) | 0.0 | 1.0 | 0.0 | 2 (1) |
| family | 3 | 0.46 | 0.37 | -0.10 | 0.20 | unchanged | yes | +0.65 | +1.69 | +1.0 | +11 | +0 | -65 | 2.0 (89) | 0.0 | 2.0 | 0.0 | 4 (0) |
| jonas | 3 | -0.45 | -0.89 | -0.44 | 0.10 | **worse** | yes | -0.44 | -1.11 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.94 (sd 0.65) | -0.57 | +0.36 | 0.75 | unchanged | no | +1.11 | +0.10 | +1.0 | -24 | +0 | -67 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 1 (1) |
| margaret | 3 | 0.48 | 0.15 | -0.32 | 0.30 | **worse** | yes | -0.32 | -0.38 | +0.0 | +28 | +9 | -88 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.29 (sd 0.05) | -2.15 | +0.14 | 0.10 | improved | yes | +0.14 | +0.20 | +0.0 | -5 | +3 | -25 | 1.0 (36) | 0.0 | 1.0 | 0.0 | 1 (1) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places v2+fast's usual trips add** (against current's usual trips):

- sam, 2026-12-04: m_british_library_treasures · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_flat_iron_covent_garden · chance of Good 0.78
- sam, 2026-12-05: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_london_fields_lido · chance of Good 0.70
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- priya, 2026-12-05: m_to_river_villiers · chance of Good 0.57 · **weak**
- family, 2026-12-04: m_alderman_stairs_sunset · chance of Good 0.78
- family, 2026-12-04: m_city_towers_walk · chance of Good 0.71
- family, 2026-12-05: m_greenwich_peninsula_walk · chance of Good 0.82
- family, 2026-12-05: m_queens_house · chance of Good 0.70
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- friends, 2026-12-04: m_city_towers_walk · chance of Good 0.60 · **weak**
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75
- jonas+full, 2026-12-04: m_wallace_collection · chance of Good 0.57 · **weak**
- friends+relaxed, 2026-12-05: m_park_break_embankment · chance of Good 0.62 · **weak**

## v2+steep+fast against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -0.83 | +0.34 | 0.20 | improved | yes | +1.09 | +0.19 | +1.0 | -2 | +11 | -102 | 1.0 (11) | 0.0 | 0.0 | 0.0 | 4 (2) |
| priya | 3 | 4.54 | 4.75 | +0.21 | 0.30 | unchanged | yes | +0.21 | +0.26 | +0.0 | +8 | +0 | +34 | 2.0 (15) | 0.0 | 0.0 | 0.0 | 1 (0) |
| family | 3 | 0.46 | -2.72 | -3.18 | 0.20 | **worse** | yes | -2.43 | -2.88 | +1.0 | -51 | -3 | -82 | 2.0 (27) | 0.0 | 0.0 | 0.0 | 6 (2) |
| jonas | 3 | -0.45 | -0.89 | -0.44 | 0.10 | **worse** | yes | -0.44 | -1.11 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.94 (sd 0.65) | -0.57 | +0.36 | 0.75 | unchanged | no | +1.11 | +0.10 | +1.0 | -24 | +0 | -67 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 1 (1) |
| margaret | 3 | 0.48 | 0.15 | -0.32 | 0.30 | **worse** | yes | -0.32 | -0.38 | +0.0 | +28 | +9 | -88 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.29 (sd 0.05) | -0.89 | +1.41 | 0.10 | improved | yes | +0.66 | +0.68 | -1.0 | -18 | +6 | +56 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places v2+steep+fast's usual trips add** (against current's usual trips):

- sam, 2026-12-04: m_british_library_treasures · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_flat_iron_covent_garden · chance of Good 0.78
- sam, 2026-12-04: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_london_fields_lido · chance of Good 0.70
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- family, 2026-12-04: m_national_gallery · chance of Good 0.56 · **weak**
- family, 2026-12-05: m_national_maritime_museum · chance of Good 0.53 · **weak**
- family, 2026-12-05: m_queens_house · chance of Good 0.70
- family, 2026-12-04: m_rfh_foyers_rest · chance of Good 0.69
- family, 2026-12-04: m_to_river_somerset · chance of Good 0.80
- family, 2026-12-04: m_waterloo_bridge_sunset · chance of Good 0.72
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- friends, 2026-12-04: m_city_towers_walk · chance of Good 0.60 · **weak**
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75
- friends+relaxed, 2026-12-05: m_park_break_embankment · chance of Good 0.62 · **weak**

## discovery+fast against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -0.93 (sd 0.01) | +0.25 | 0.20 | improved (zero-dependent) | yes | -0.50 | +0.27 | -1.0 | +10 | +1 | -3 | 1.7 (sd 0.6) (28 (sd 2)) | 0.0 | 1.0 | 0.0 | 3 (2) |
| priya | 3 | 4.54 | 4.86 | +0.32 | 0.30 | improved | yes | +0.32 | +0.26 | +0.0 | +8 | +0 | +0 | 2.0 (15) | 0.0 | 0.0 | 0.0 | 1 (0) |
| family | 3 | 0.46 | 1.36 | +0.90 | 0.20 | improved | yes | +1.65 | +0.31 | +1.0 | -2 | -3 | -50 | 2.0 (76) | 0.0 | 2.0 | 0.0 | 4 (2) |
| jonas | 3 | -0.45 | -0.45 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (27) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.94 (sd 0.65) | -0.06 | +0.88 | 0.75 | improved (zero-dependent) | yes | -0.62 | +0.61 | -2.0 | -50 | -8 | +147 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | 0.48 | 0.17 | -0.31 | 0.30 | **worse** | yes | -0.31 | -0.19 | +0.0 | +30 | -3 | -90 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.29 (sd 0.05) | -1.12 (sd 0.58) | +1.17 | 0.67 | improved | yes | +0.92 | +1.79 | -0.3 | -1 | +2 | +57 | 1.0 (40 (sd 12)) | 0.0 | 1.0 | 0.0 | 2 (0) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places discovery+fast's usual trips add** (against current's usual trips):

- sam, 2026-12-05: m_dr_johnsons_house · chance of Good 0.67
- sam, 2026-12-04: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-04: m_st_dunstan_garden · chance of Good 0.60 · **weak**
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- family, 2026-12-04: m_alderman_stairs_sunset · chance of Good 0.78
- family, 2026-12-04: m_city_towers_walk · chance of Good 0.71
- family, 2026-12-05: m_hunterian_museum · chance of Good 0.64 · **weak**
- family, 2026-12-05: m_soane_museum · chance of Good 0.61 · **weak**
- margaret, 2026-12-05: m_hunterian_museum · chance of Good 0.79
- jonas+full, 2026-12-04: m_garden_at_120 · chance of Good 0.78
- jonas+full, 2026-12-04: m_st_dunstan_garden · chance of Good 0.76 · labelled a discovery
- friends+relaxed, 2026-12-05: m_park_break_embankment · chance of Good 0.62 · **weak**
