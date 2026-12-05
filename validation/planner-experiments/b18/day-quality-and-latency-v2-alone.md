commits: {'base': ['6c97b03', '7a937c2'], 'travel_budget_v2': ['6c97b03']}

## Per configuration (the gate's eight travellers; 3 runs each at 1 s)

| Measure | base | travel_budget_v2 |
|---|---|---|
| Gate failures per run | 14, 14, 14 | 14, 14, 14 |
| G2b per run | 7, 7, 7 | 5, 6, 6 |
| G11 per run | 6, 6, 6 | 7, 7, 7 |
| G12 per run | 1, 1, 1 | 2, 1, 1 |
| Other checks per run | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of 8 trips (model units) | 0.77 (sd 0.00) | -0.08 (sd 0.49) |
| Predicted enjoyment of the places, sum | 19.52 (sd 0.00) | 17.89 (sd 0.86) |
| Places, all trips | 68.0 (sd 0.0) | 70.7 (sd 0.5) |
| Enjoyment per place | 0.287 (sd 0.000) | 0.253 (sd 0.011) |
| Places labelled discoveries | 0.0 (sd 0.0) | 0.0 (sd 0.0) |
| Journey minutes, all trips | 1522 (sd 0) | 1598 (sd 7) |
| Money per adult, all trips (£) | 506 (sd 0) | 543 (sd 4) |
| Minutes left at the end, per day | 92 (sd 0) | 70 (sd 1) |
| Days ending 60+ min early | 10.0 (sd 0.0) | 8.0 (sd 0.0) |
| Scheduled breaks per day | 1.44 (sd 0.00) | 1.48 (sd 0.03) |
| Longest run without a break, mean (min) | 192 (sd 0) | 202 (sd 2) |
| Relaxed days over 3 h without a break | 2.0 (sd 0.0) | 2.0 (sd 0.0) |
| Latency per trip, median / P95 / max | 10.4 / 30.4 / 30.9 s (27 trips; 19.3 solves a trip) | 10.4 / 21.5 / 21.7 s (27 trips; 16.9 solves a trip) |
| Days with the same stops in every run | 16 of 16 | 13 of 16 |

## Failing day-checks (runs failing / runs)

| Traveller | Day | Check | base | travel_budget_v2 |
|---|---|---|---|---|
| family | 2026-12-04 | G11 | 3/3 | 3/3 |
| family | 2026-12-05 | G11 | 3/3 | 3/3 |
| friends | 2026-12-04 | G11 | 3/3 | 3/3 |
| friends | 2026-12-04 | G12 | 3/3 | 2/3 |
| friends | 2026-12-05 | G11 | 0/3 | 1/3 |
| friends | 2026-12-05 | G12 | 0/3 | 1/3 |
| friends | 2026-12-05 | G2b | 3/3 | 2/3 |
| friends+relaxed | 2026-12-04 | G2b | 3/3 | 3/3 |
| friends+relaxed | 2026-12-05 | G11 | 3/3 | 2/3 |
| friends+relaxed | 2026-12-05 | G2b | 3/3 | 3/3 |
| jonas | 2026-12-04 | G11 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G11 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G2b | 3/3 | 3/3 |
| priya | 2026-12-04 | G2b | 3/3 | 3/3 |
| priya | 2026-12-05 | G11 | 0/3 | 3/3 |
| priya | 2026-12-06 | G2b | 3/3 | 3/3 |
| sam | 2026-12-05 | G2b | 3/3 | 0/3 |

## Per traveller (mean of runs: own value · enjoyment · places · journey min · £ an adult · min left at end)

| Traveller | base | travel_budget_v2 |
|---|---|---|
| sam | -1.17 · 0.33 · 11.0 · 193 · 66 · 160 | -0.83 · 0.52 · 12.0 · 191 · 77 · 58 |
| priya | 4.54 · 6.93 · 13.0 · 277 · 63 · 259 | 4.22 · 6.72 · 14.0 · 303 · 63 · 231 |
| family | 0.46 · 4.48 · 8.0 · 198 · 56 · 123 | 0.58 · 4.78 · 9.0 · 240 · 62 · 32 |
| jonas | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.89 · -0.11 · 3.0 · 83 · 18 · 120 |
| friends | -0.83 · 1.18 · 13.0 · 277 · 115 · 46 | -1.16 (sd 0.46) · 0.88 · 12.7 · 283 · 115 · 51 |
| margaret | 0.48 · 3.72 · 6.0 · 114 · 74 · 535 | 0.15 · 3.33 · 6.0 · 142 · 83 · 447 |
| jonas+full | -2.26 · -0.78 · 4.0 · 105 · 12 · 81 | -2.15 · -0.59 · 4.0 · 96 · 15 · 60 |
| friends+relaxed | 0.01 · 2.67 · 10.0 · 271 · 108 · 115 | -0.01 (sd 0.03) · 2.35 · 10.0 · 260 · 110 · 122 |

## Discoveries added (Full days)

