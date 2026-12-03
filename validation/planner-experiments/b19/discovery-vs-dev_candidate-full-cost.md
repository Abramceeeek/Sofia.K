# Each traveller's outcome (scripts/traveller_report.py)

Baseline: **dev_candidate**. Own value: each day's predicted enjoyment of its places less each journey's cost, by the person's own weights, summed over the trip (model units, never pounds). A traveller's change is **unchanged** when it is within the larger of 0.10 a planned day (D113's near tie) and 2 standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the planner's floor (-0.75), so each place counts its enjoyment above the floor; where the sign differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual trip has and the baseline's doesn't, with a chance of Good below 0.65 (the strong-match bar) or a match class below good discovery.

- **dev_candidate**: 3 runs; files bench-E-dev_candidate-r1.json, bench-E-dev_candidate-r2.json, bench-E-dev_candidate-r3.json; commit 6232479, e368ced; experiments fast_search, travel_budget_v2
- **dev+discovery**: 3 runs; files bench-E-dev_candidate+discovery_offer-r1.json, bench-E-dev_candidate+discovery_offer-r2.json, bench-E-dev_candidate+discovery_offer-r3.json; commit e368ced; experiments discovery_offer, fast_search, travel_budget_v2

## Overall

| Measure | dev_candidate | dev+discovery |
|---|---|---|
| Gate failures per run | 12, 12, 12 | 14, 14, 14 |
| G11 (travel) per run | 5, 5, 5 | 5, 5, 5 |
| Days over the travel target per run | 10, 10, 10 | 10, 9, 9 |
| Minutes over the travel target per run | 208, 208, 208 | 230, 226, 226 |
| Days over the hard travel limit per run | 0, 0, 0 | 0, 0, 0 |
| G12 (route defects) per run | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of the travellers (sd over runs) | -1.06 (sd 0.00) | -0.46 (sd 0.09) |
| Mean change per traveller | — | +0.07 |
| Median change per traveller | — | +0.00 |
| Improved / unchanged / worse | — | 2 / 5 / 1 (1 zero-dependent) |
| Worst individual change | — | sam -0.21 (runs agree) |
| Sum of changes | — | +0.59; +0.02 without the largest gain |
| Extra money per adult, all trips (£) | — | -6 |
| Extra journey minutes, all trips | — | +5 |
| Extra places, all trips | — | -3.0 |
| Places added to the trips | — | 1 weak of 3 added |

## dev+discovery against dev_candidate, by traveller

| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | Δ at floor zero | Δ experience value | Δ journey burden | Δ places | Δ journey min | Δ £ an adult | Δ min left at end | Over target: days (min) | Hard limit days | Must-go exception days | G11 | G12 | Added places (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| sam | 3 | -0.09 | -0.30 (sd 0.09) | -0.21 | 0.20 | **worse** | yes | -0.96 | -0.07 | +0.14 | -1.0 | -13 | -6 | +71 | 1.3 (sd 0.6) (11 (sd 2)) | 0.0 | 0.0 | 0.0 | 0.0 | 2 (1) |
| priya | 3 | 4.15 | 4.15 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (33) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |
| family | 3 | -0.19 | -0.19 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 2.0 (89) | 0.0 | 0.0 | 2.0 | 0.0 | 0 (0) |
| jonas | 3 | -1.49 | -1.49 | +0.00 | 0.10 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (23) | 0.0 | 0.0 | 1.0 | 0.0 | 0 (0) |
| friends | 3 | -0.55 | -0.32 | +0.24 | 0.20 | improved (zero-dependent) | yes | -1.26 | +0.33 | +0.10 | -2.0 | -4 | +0 | +140 | 1.0 (9) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |
| margaret | 3 | -0.09 | -0.09 | +0.00 | 0.30 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 1.0 (4) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |
| jonas+full | 3 | -2.75 | -2.18 | +0.57 | 0.10 | improved | yes | +0.57 | +0.99 | +0.42 | +0.0 | +22 | +0 | +8 | 1.0 (58) | 0.0 | 0.0 | 1.0 | 0.0 | 1 (0) |
| friends+relaxed | 3 | -0.05 | -0.05 | +0.00 | 0.20 | unchanged | no | +0.00 | +0.00 | +0.00 | +0.0 | +0 | +0 | +0 | 0.0 (0) | 0.0 | 0.0 | 0.0 | 0.0 | 0 (0) |

**Places dev+discovery's usual trips add** (against dev_candidate's usual trips):

- sam, 2026-12-05: m_hunterian_museum · chance of Good 0.64 · labelled a discovery · **weak**
- sam, 2026-12-04: m_padella_borough · chance of Good 0.74
- jonas+full, 2026-12-04: m_garden_at_120 · chance of Good 0.78 · labelled a discovery
