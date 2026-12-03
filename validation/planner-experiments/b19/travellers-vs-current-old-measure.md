# Each traveller's outcome (scripts/traveller_report.py)

Baseline: **current**. Own value: each day's predicted enjoyment of its places less each journey's cost, by the person's own weights, summed over the trip (model units, never pounds). A traveller's change is **unchanged** when it is within the larger of 0.10 a planned day (D113's near tie) and 2 standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the planner's floor (-0.75), so each place counts its enjoyment above the floor; where the sign differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual trip has and the baseline's doesn't, with a chance of Good below 0.65 (the strong-match bar) or a match class below good discovery.

- **current**: 3 runs; files bench-F-base-r1.json, bench-F-base-r2.json, bench-F-base-r3.json; commit e44a35f; experiments none
- **control**: 3 runs; files bench-F-control-r1.json, bench-F-control-r2.json, bench-F-control-r3.json; commit e44a35f; experiments none
- **dev_candidate**: 3 runs; files bench-F-dev_candidate-r1.json, bench-F-dev_candidate-r2.json, bench-F-dev_candidate-r3.json; commit e44a35f; experiments fast_search, travel_budget_v2
- **dev+discovery**: 3 runs; files bench-F-dev_candidate+discovery_offer-r1.json, bench-F-dev_candidate+discovery_offer-r2.json, bench-F-dev_candidate+discovery_offer-r3.json; commit e44a35f; experiments discovery_offer, fast_search, travel_budget_v2

## Overall

| Measure | current | control | dev_candidate | dev+discovery |
|---|---|---|---|---|
| Gate failures per run | 15, 15, 14 | 15, 15, 14 | 12, 12, 12 | 14, 15, 14 |
| G11 (travel) per run | 7, 7, 6 | 7, 7, 6 | 5, 5, 5 | 5, 5, 5 |
| Days over the travel target per run | 12, 12, 12 | 12, 12, 12 | 10, 10, 10 | 8, 8, 8 |
| Minutes over the travel target per run | 276, 287, 247 | 295, 284, 247 | 208, 208, 208 | 184, 181, 184 |
| Days over the hard travel limit per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| G12 (route defects) per run | 2, 2, 1 | 0, 0, 1 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of the travellers (sd over runs) | 1.16 (sd 0.37) | 1.32 (sd 0.50) | 1.04 (sd 0.00) | 3.29 (sd 0.03) |
| Mean change per traveller | — | +0.02 | -0.01 | +0.27 |
| Median change per traveller | — | +0.00 | -0.08 | -0.08 |
| Improved / unchanged / worse | — | 0 / 7 / 1 | 3 / 2 / 3 (1 zero-dependent) | 3 / 2 / 3 (3 zero-dependent) |
| Worst individual change | — | sam -0.25 | jonas -0.44 (runs agree) | jonas -0.44 (runs agree) |
| Sum of changes | — | +0.16; -0.25 without the largest gain | -0.12; -1.01 without the largest gain | +2.13; +0.54 without the largest gain |
| Extra money per adult, all trips (£) | — | -17 | +22 | +10 |
| Extra journey minutes, all trips | — | +5 | -48 | -125 |
| Extra places, all trips | — | -2.0 | +1.3 | -4.7 |
| Places added to the trips | — | 2 weak of 5 added | 5 weak of 13 added | 3 weak of 11 added |

## control against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ experience value | Δ journey burden | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | Must-go exception days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -0.92 (sd 0.22) | -1.17 | -0.25 | 0.25 | **worse** | no | -0.75 | -0.35 | -0.18 | -0.7 | -14 | -7 | +92 | 2.0 (13) | 0.0 | 0.0 | 0.0 | 0.0 | 4 (2) |
| priya | 3 | 4.64 (sd 0.17) | 4.64 (sd 0.17) | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (11 (sd 6)) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |
| family | 3 | 0.46 | 0.46 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (78) | 0.0 | 0.0 | 2.0 | 0.0 | 0 (0) |
| jonas | 3 | -0.45 | -0.45 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (27) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.79 (sd 0.03) | -0.38 (sd 0.39) | +0.42 | 0.45 | unchanged | no | -0.58 | +0.99 | +0.58 | -1.3 | +19 | -10 | +35 | 2.0 (62 (sd 21)) | 0.0 | 0.0 | 1.7 (sd 0.6) | 0.3 (sd 0.6) | 1 (0) |
| margaret | 3 | 0.48 | 0.48 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |
| jonas+full | 3 | -2.26 | -2.26 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (45) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | 0.01 | 0.01 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (36) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |

**Places control's usual trips add** (against current's usual trips):

- sam, 2026-12-05: a_old_spitalfields_market · chance of Good 0.68
- sam, 2026-12-05: m_burlington_arcade · chance of Good 0.57 · **weak**
- sam, 2026-12-05: m_national_portrait_gallery · chance of Good 0.52 · **weak**
- sam, 2026-12-04: m_padella_borough · chance of Good 0.74
- friends, 2026-12-05: m_greenwich_peninsula_walk · chance of Good 0.82

## dev_candidate against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ experience value | Δ journey burden | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | Must-go exception days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -0.92 (sd 0.22) | -0.02 | +0.90 | 0.25 | improved | yes | +0.40 | +0.63 | -0.37 | -0.7 | -13 | +4 | +38 | 2.0 (14) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (0) |
| priya | 3 | 4.64 (sd 0.17) | 4.22 | -0.42 | 0.30 | **worse** (zero-dependent) | yes | +0.33 | -0.30 | -0.01 | +1.0 | +22 | +0 | -28 | 2.0 (33) | 0.0 | 0.0 | 1.0 | 0.0 | 2 (1) |
| family | 3 | 0.46 | 0.37 | -0.10 | 0.20 | unchanged | yes | +0.65 | +1.69 | -0.72 | +1.0 | +11 | +0 | -65 | 2.0 (89) | 0.0 | 0.0 | 2.0 | 0.0 | 4 (0) |
| jonas | 3 | -0.45 | -0.89 | -0.44 | 0.10 | **worse** | yes | -0.44 | -1.11 | -1.17 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.79 (sd 0.03) | -0.57 | +0.22 | 0.20 | improved | yes | +0.22 | -0.07 | -0.30 | +0.0 | -34 | +0 | -25 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (1) |
| margaret | 3 | 0.48 | 0.15 | -0.32 | 0.30 | **worse** | yes | -0.32 | -0.38 | -0.18 | +0.0 | +28 | +9 | -88 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.26 | -2.15 | +0.11 | 0.10 | improved | yes | +0.11 | +0.20 | +0.12 | +0.0 | -9 | +3 | -21 | 1.0 (36) | 0.0 | 0.0 | 1.0 | 0.0 | 1 (1) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | -0.98 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places dev_candidate's usual trips add** (against current's usual trips):

- sam, 2026-12-05: a_old_spitalfields_market · chance of Good 0.68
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

## dev+discovery against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ experience value | Δ journey burden | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | Must-go exception days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -0.92 (sd 0.22) | 0.67 | +1.59 | 0.25 | improved (zero-dependent) | yes | -1.16 | +1.06 | -0.64 | -3.7 | -75 | -6 | +262 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (0) |
| priya | 3 | 4.64 (sd 0.17) | 4.22 | -0.42 | 0.30 | **worse** (zero-dependent) | yes | +0.33 | -0.30 | -0.01 | +1.0 | +22 | +0 | -28 | 2.0 (33) | 0.0 | 0.0 | 1.0 | 0.0 | 2 (1) |
| family | 3 | 0.46 | 0.37 | -0.10 | 0.20 | unchanged | yes | +0.65 | +1.69 | -0.72 | +1.0 | +11 | +0 | -65 | 2.0 (89) | 0.0 | 0.0 | 2.0 | 0.0 | 4 (0) |
| jonas | 3 | -0.45 | -0.89 | -0.44 | 0.10 | **worse** | yes | -0.44 | -1.11 | -1.17 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.79 (sd 0.03) | -0.29 (sd 0.03) | +0.51 | 0.20 | improved (zero-dependent) | yes | -0.99 | +0.38 | -0.12 | -2.0 | -36 | -5 | +98 | 1.0 (11 (sd 2)) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | 0.48 | 0.15 | -0.32 | 0.30 | **worse** | yes | -0.32 | -0.38 | -0.18 | +0.0 | +28 | +9 | -88 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.26 | -0.89 | +1.38 | 0.10 | improved | yes | +0.63 | +0.68 | -0.66 | -1.0 | -22 | +6 | +60 | 1.0 (23) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends+relaxed | 3 | 0.01 | -0.06 | -0.07 | 0.20 | unchanged | yes | -0.07 | -1.05 | -0.98 | +0.0 | -49 | +0 | +67 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0.0 | 1 (1) |

**Places dev+discovery's usual trips add** (against current's usual trips):

- sam, 2026-12-05: a_old_spitalfields_market · chance of Good 0.68
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- priya, 2026-12-05: m_to_river_villiers · chance of Good 0.57 · **weak**
- family, 2026-12-04: m_alderman_stairs_sunset · chance of Good 0.78
- family, 2026-12-04: m_city_towers_walk · chance of Good 0.71
- family, 2026-12-05: m_greenwich_peninsula_walk · chance of Good 0.82
- family, 2026-12-05: m_queens_house · chance of Good 0.70
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75
- friends+relaxed, 2026-12-05: m_park_break_embankment · chance of Good 0.62 · **weak**
