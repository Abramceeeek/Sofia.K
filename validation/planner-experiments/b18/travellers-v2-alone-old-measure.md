# Each traveller's outcome (scripts/traveller_report.py)

Baseline: **current**. Own value: each day's predicted enjoyment of its places less each journey's cost, by the person's own weights, summed over the trip (model units, never pounds). A traveller's change is **unchanged** when it is within the larger of 0.10 a planned day (D113's near tie) and 2 standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the planner's floor (-0.75), so each place counts its enjoyment above the floor; where the sign differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual trip has and the baseline's doesn't, with a chance of Good below 0.65 (the strong-match bar) or a match class below good discovery.

- **current**: 3 runs; files bench-V-base-r1.json, bench-V-base-r2.json, bench-V-base-r3.json; commit 6c97b03, 7a937c2; experiments none
- **v2**: 3 runs; files bench-V-travel_budget_v2-r1.json, bench-V-travel_budget_v2-r2.json, bench-V-travel_budget_v2-r3.json; commit 6c97b03; experiments travel_budget_v2

## Overall

| Measure | current | v2 |
|---|---|---|
| Gate failures per run | 14, 14, 14 | 14, 14, 14 |
| G11 (travel) per run | 6, 6, 6 | 7, 7, 7 |
| Days over the travel target per run | 12, 12, 12 | 11, 11, 11 |
| Minutes over the travel target per run | 247, 247, 247 | 285, 300, 300 |
| Days over the hard travel limit per run | 0, 0, 0 | 0, 0, 0 |
| G12 (route defects) per run | 1, 1, 1 | 2, 1, 1 |
| Own value, sum of the travellers (sd over runs) | 0.77 (sd 0.00) | -0.08 (sd 0.60) |
| Mean change per traveller | — | -0.11 |
| Median change per traveller | — | -0.17 |
| Improved / unchanged / worse | — | 2 / 3 / 3 (1 zero-dependent) |
| Worst individual change | — | jonas -0.44 (runs agree) |
| Sum of changes | — | -0.85; -1.20 without the largest gain |
| Extra money per adult, all trips (£) | — | +37 |
| Extra journey minutes, all trips | — | +76 |
| Extra places, all trips | — | +2.7 |
| Places added to the trips | — | 7 weak of 14 added |

## v2 against current, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ enjoyment | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -1.17 | -0.83 | +0.34 | 0.20 | improved | yes | +1.09 | +0.19 | +1.0 | -2 | +11 | -102 | 1.0 (11) | 0.0 | 0.0 | 0.0 | 4 (2) |
| priya | 3 | 4.54 | 4.22 | -0.32 | 0.30 | **worse** (zero-dependent) | yes | +0.43 | -0.21 | +1.0 | +26 | +0 | -28 | 2.0 (33) | 0.0 | 1.0 | 0.0 | 2 (1) |
| family | 3 | 0.46 | 0.58 | +0.12 | 0.20 | unchanged | yes | +0.87 | +0.31 | +1.0 | +42 | +6 | -91 | 2.0 (120) | 0.0 | 2.0 | 0.0 | 4 (2) |
| jonas | 3 | -0.45 | -0.89 | -0.44 | 0.10 | **worse** | yes | -0.44 | -1.11 | +0.0 | -4 | +6 | -40 | 1.0 (23) | 0.0 | 1.0 | 0.0 | 2 (1) |
| friends | 3 | -0.83 | -1.16 (sd 0.57) | -0.33 | 0.65 | unchanged | no | -0.58 | -0.29 | -0.3 | +6 | +0 | +5 | 2.0 (43 (sd 10)) | 0.0 | 1.3 (sd 0.6) | 1.3 (sd 0.6) | 0 (0) |
| margaret | 3 | 0.48 | 0.15 | -0.32 | 0.30 | **worse** | yes | -0.32 | -0.38 | +0.0 | +28 | +9 | -88 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 1 (0) |
| jonas+full | 3 | -2.26 | -2.15 | +0.11 | 0.10 | improved | yes | +0.11 | +0.20 | +0.0 | -9 | +3 | -21 | 1.0 (36) | 0.0 | 1.0 | 0.0 | 1 (1) |
| friends+relaxed | 3 | 0.01 | -0.01 (sd 0.03) | -0.02 | 0.20 | unchanged | no | -0.02 | -0.31 | +0.0 | -11 | +2 | +7 | 1.0 (25 (sd 19)) | 0.0 | 0.7 (sd 0.6) | 0.0 | 0 (0) |

**Places v2's usual trips add** (against current's usual trips):

- sam, 2026-12-04: m_british_library_treasures · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_flat_iron_covent_garden · chance of Good 0.78
- sam, 2026-12-04: m_garden_at_120 · chance of Good 0.61 · **weak**
- sam, 2026-12-05: m_london_fields_lido · chance of Good 0.70
- priya, 2026-12-06: m_british_library_treasures · chance of Good 0.85
- priya, 2026-12-05: m_to_river_villiers · chance of Good 0.57 · **weak**
- family, 2026-12-04: m_alderman_stairs_sunset · chance of Good 0.78
- family, 2026-12-05: m_british_library_treasures · chance of Good 0.63 · **weak**
- family, 2026-12-04: m_rfh_foyers_rest · chance of Good 0.69
- family, 2026-12-05: m_wellcome_reading_room · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_hunterian_museum · chance of Good 0.63 · **weak**
- jonas, 2026-12-04: m_wellcome_reading_room · chance of Good 0.68
- margaret, 2026-12-05: m_courtauld_gallery · chance of Good 0.75
- jonas+full, 2026-12-04: m_wallace_collection · chance of Good 0.57 · **weak**
