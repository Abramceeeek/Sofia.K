# Each traveller's outcome (scripts/traveller_report.py)

Baseline: **fast_search**. Own value: each day's predicted enjoyment of its places less each journey's cost, by the person's own weights, summed over the trip (model units, never pounds). A traveller's change is **unchanged** when it is within the larger of 0.10 a planned day (D113's near tie) and 2 standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the planner's floor (-0.75), so each place counts its enjoyment above the floor; where the sign differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual trip has and the baseline's doesn't, with a chance of Good below 0.65 (the strong-match bar) or a match class below good discovery.

- **fast_search**: 3 runs; files bench-F-fast_search-r1.json, bench-F-fast_search-r2.json, bench-F-fast_search-r3.json; commit 9d60250; experiments fast_search
- **v2+fast**: 3 runs; files bench-F-travel_budget_v2+fast_search-r1.json, bench-F-travel_budget_v2+fast_search-r2.json, bench-F-travel_budget_v2+fast_search-r3.json; commit 9d60250; experiments fast_search, travel_budget_v2
- **v2+steep+fast**: 3 runs; files bench-F-travel_budget_v2+travel_steep+fast_search-r1.json, bench-F-travel_budget_v2+travel_steep+fast_search-r2.json, bench-F-travel_budget_v2+travel_steep+fast_search-r3.json; commit 9d60250; experiments fast_search, travel_budget_v2, travel_steep
- **discovery+fast**: 3 runs; files bench-F-discovery_offer+fast_search-r1.json, bench-F-discovery_offer+fast_search-r2.json, bench-F-discovery_offer+fast_search-r3.json; commit 9d60250; experiments discovery_offer, fast_search

## Overall

| Measure | fast_search | v2+fast | v2+steep+fast | discovery+fast |
|---|---|---|---|---|
| Gate failures per run | 10, 10, 10 | 12, 12, 12 | 7, 7, 7 | 14, 14, 14 |
| G11 (travel) per run | 4, 4, 4 | 5, 5, 5 | 2, 2, 2 | 5, 5, 5 |
| Days over the travel target per run | 9, 9, 9 | 10, 10, 10 | 9, 9, 9 | 8, 9, 9 |
| Minutes over the travel target per run | 189, 189, 189 | 208, 208, 208 | 112, 112, 112 | 175, 198, 198 |
| Days over the hard travel limit per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| G12 (route defects) per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of the travellers (sd over runs) | -3.63 (sd 0.00) | -1.06 (sd 0.00) | -3.12 (sd 0.00) | -1.90 (sd 0.66) |
| Mean change per traveller | — | +0.32 | +0.06 | +0.22 |
| Median change per traveller | — | +0.07 | +0.04 | +0.00 |
| Improved / unchanged / worse | — | 3 / 4 / 1 (1 zero-dependent) | 3 / 4 / 1 | 2 / 6 / 0 (2 zero-dependent) |
| Worst individual change | — | priya -0.52 (runs agree) | family -2.23 (runs agree) | priya +0.00 |
| Sum of changes | — | +2.57; +0.78 without the largest gain | +0.51; -0.82 without the largest gain | +1.73; +1.00 without the largest gain |
| Extra money per adult, all trips (£) | — | +38 | +38 | -2 |
| Extra journey minutes, all trips | — | +18 | -78 | -19 |
| Extra places, all trips | — | +1.0 | +0.0 | -4.3 |
| Places added to the trips | — | 4 weak of 12 added | 5 weak of 15 added | 2 weak of 7 added |

## v2+fast against fast_search, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.88 | -0.09 | +1.80 | 0.20 | improved | yes | +1.80 | +1.68 | +0.0 | +2 | +14 | -38 | 2.0 (14) | 0.0 | 0.0 | 0.0 | 5 (1) |
| priya | 3 | 4.66 | 4.15 | -0.52 | 0.30 | **worse** (zero-dependent) | yes | +0.23 | -0.48 | +1.0 | +18 | +0 | -28 | 2.0 (33) | 0.0 | 1.0 | 0.0 | 1 (1) |
| family | 3 | -1.01 | -0.19 | +0.81 | 0.20 | improved | yes | +0.81 | +1.39 | +0.0 | +13 | +3 | -15 | 2.0 (89) | 0.0 | 2.0 | 0.0 | 2 (0) |
| jonas | 3 | -1.55 | -1.49 | +0.06 | 0.10 | unchanged | yes | +0.06 | -1.11 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.55 | -0.55 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | -0.43 | -0.09 | +0.34 | 0.30 | improved | yes | +0.34 | -0.20 | +0.0 | -2 | +12 | +2 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.82 | -2.75 | +0.07 | 0.10 | unchanged | yes | +0.07 | +0.20 | +0.0 | -9 | +3 | -21 | 1.0 (36) | 0.0 | 1.0 | 0.0 | 1 (1) |
| friends+relaxed | 3 | -0.05 | -0.05 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0 (0) |

**Places v2+fast's usual trips add** (against fast_search's usual trips):

- sam, 2026-12-05: a_old_spitalfields_market · chance of Good 0.68
- sam, 2026-12-05: m_flat_iron_covent_garden · chance of Good 0.78
- sam, 2026-12-05: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_london_fields_lido · chance of Good 0.70
- sam, 2026-12-05: m_rfh_foyers_rest · chance of Good 0.67
- priya, 2026-12-05: m_to_river_villiers · chance of Good 0.57 · **weak**
- family, 2026-12-05: m_greenwich_peninsula_walk · chance of Good 0.82
- family, 2026-12-05: m_queens_house · chance of Good 0.70
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75
- jonas+full, 2026-12-04: m_wallace_collection · chance of Good 0.57 · **weak**

## v2+steep+fast against fast_search, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.88 | -0.89 | +0.99 | 0.20 | improved | yes | +1.74 | +0.89 | +1.0 | -1 | +14 | -86 | 1.0 (11) | 0.0 | 0.0 | 0.0 | 6 (2) |
| priya | 3 | 4.66 | 4.68 | +0.01 | 0.30 | unchanged | yes | +0.01 | +0.00 | +0.0 | +0 | +0 | +34 | 2.0 (15) | 0.0 | 0.0 | 0.0 | 0 (0) |
| family | 3 | -1.01 | -3.24 | -2.23 | 0.20 | **worse** | yes | -2.23 | -3.19 | +0.0 | -49 | +0 | -32 | 2.0 (27) | 0.0 | 0.0 | 0.0 | 6 (2) |
| jonas | 3 | -1.55 | -1.49 | +0.06 | 0.10 | unchanged | yes | +0.06 | -1.11 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.55 | -0.55 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | -0.43 | -0.09 | +0.34 | 0.30 | improved | yes | +0.34 | -0.20 | +0.0 | -2 | +12 | +2 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.82 | -1.49 | +1.34 | 0.10 | improved | yes | +0.59 | +0.68 | -1.0 | -22 | +6 | +60 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | -0.05 | -0.05 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0 (0) |

**Places v2+steep+fast's usual trips add** (against fast_search's usual trips):

- sam, 2026-12-05: a_old_spitalfields_market · chance of Good 0.68
- sam, 2026-12-05: m_flat_iron_covent_garden · chance of Good 0.78
- sam, 2026-12-04: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_london_fields_lido · chance of Good 0.70
- sam, 2026-12-05: m_national_portrait_gallery · chance of Good 0.52 · **weak**
- sam, 2026-12-04: m_rfh_foyers_rest · chance of Good 0.67
- family, 2026-12-04: m_national_gallery · chance of Good 0.56 · **weak**
- family, 2026-12-05: m_national_maritime_museum · chance of Good 0.53 · **weak**
- family, 2026-12-05: m_queens_house · chance of Good 0.70
- family, 2026-12-04: m_rfh_foyers_rest · chance of Good 0.69
- family, 2026-12-04: m_to_river_somerset · chance of Good 0.80
- family, 2026-12-04: m_waterloo_bridge_sunset · chance of Good 0.72
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75

## discovery+fast against fast_search, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.88 | -1.15 (sd 0.01) | +0.73 | 0.20 | improved (zero-dependent) | yes | -0.02 | +0.97 | -1.0 | +11 | +4 | +13 | 1.7 (sd 0.6) (28 (sd 2)) | 0.0 | 1.0 | 0.0 | 5 (2) |
| priya | 3 | 4.66 | 4.66 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (15) | 0.0 | 0.0 | 0.0 | 0 (0) |
| family | 3 | -1.01 | -1.01 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (76) | 0.0 | 2.0 | 0.0 | 0 (0) |
| jonas | 3 | -1.55 | -1.55 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (27) | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.55 | -0.05 | +0.50 | 0.20 | improved (zero-dependent) | yes | -1.75 | +0.51 | -3.0 | -26 | -8 | +214 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | -0.43 | -0.43 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0 (0) |
| jonas+full | 3 | -2.82 | -2.33 (sd 0.67) | +0.50 | 0.78 | unchanged | yes | +0.25 | +1.79 | -0.3 | -5 | +2 | +60 | 1.0 (40 (sd 12)) | 0.0 | 1.0 | 0.0 | 2 (0) |
| friends+relaxed | 3 | -0.05 | -0.05 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0 (0) |

**Places discovery+fast's usual trips add** (against fast_search's usual trips):

- sam, 2026-12-04: a_old_spitalfields_market · chance of Good 0.68 · labelled a discovery
- sam, 2026-12-05: m_dr_johnsons_house · chance of Good 0.67
- sam, 2026-12-04: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-04: m_rfh_foyers_rest · chance of Good 0.67
- sam, 2026-12-04: m_st_dunstan_garden · chance of Good 0.60 · **weak**
- jonas+full, 2026-12-04: m_garden_at_120 · chance of Good 0.78
- jonas+full, 2026-12-04: m_st_dunstan_garden · chance of Good 0.76 · labelled a discovery
