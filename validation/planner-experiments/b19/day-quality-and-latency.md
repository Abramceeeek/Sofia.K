commits: {'base': ['e44a35f'], 'control': ['e44a35f'], 'dev_candidate': ['e44a35f']}

## Per configuration (the gate's eight travellers; 3 runs each at 1 s)

| Measure | base | control | dev_candidate |
|---|---|---|---|
| Gate failures per run | 15, 15, 14 | 15, 15, 14 | 12, 12, 12 |
| G2b per run | 6, 6, 7 | 8, 8, 7 | 7, 7, 7 |
| G11 per run | 7, 7, 6 | 7, 7, 6 | 5, 5, 5 |
| G12 per run | 2, 2, 1 | 0, 0, 1 | 0, 0, 0 |
| Other checks per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of 8 trips (model units) | 1.16 (sd 0.30) | 1.32 (sd 0.41) | 1.04 (sd 0.00) |
| Predicted enjoyment of the places, sum | 19.96 (sd 0.33) | 20.60 (sd 0.77) | 19.56 (sd 0.00) |
| Places, all trips | 68.7 (sd 0.5) | 66.7 (sd 0.9) | 70.0 (sd 0.0) |
| Enjoyment per place | 0.291 (sd 0.003) | 0.309 (sd 0.016) | 0.279 (sd 0.000) |
| Places labelled discoveries | 0.0 (sd 0.0) | 0.0 (sd 0.0) | 0.0 (sd 0.0) |
| Journey minutes, all trips | 1545 (sd 17) | 1550 (sd 21) | 1497 (sd 0) |
| Money per adult, all trips (£) | 513 (sd 5) | 496 (sd 7) | 535 (sd 0) |
| Minutes left at the end, per day | 87 (sd 4) | 95 (sd 2) | 77 (sd 0) |
| Days ending 60+ min early | 9.3 (sd 0.5) | 10.0 (sd 0.0) | 9.0 (sd 0.0) |
| Scheduled breaks per day | 1.44 (sd 0.00) | 1.40 (sd 0.03) | 1.38 (sd 0.00) |
| Longest run without a break, mean (min) | 206 (sd 10) | 190 (sd 2) | 205 (sd 0) |
| Relaxed days over 3 h without a break | 2.0 (sd 0.0) | 2.0 (sd 0.0) | 2.0 (sd 0.0) |
| Latency per trip, median / P95 / max | 10.4 / 18.1 / 29.9 s (27 trips; 17.6 solves a trip) | 10.3 / 27.8 / 28.0 s (27 trips; 18.9 solves a trip) | 10.2 / 30.8 / 31.1 s (27 trips; 19.3 solves a trip) |
| Days with the same stops in every run | 12 of 16 | 13 of 16 | 16 of 16 |

## Failing day-checks (runs failing / runs)

| Traveller | Day | Check | base | control | dev_candidate |
|---|---|---|---|---|---|
| family | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 |
| family | 2026-12-05 | G11 | 3/3 | 3/3 | 3/3 |
| friends | 2026-12-04 | G11 | 3/3 | 3/3 | 0/3 |
| friends | 2026-12-04 | G12 | 3/3 | 1/3 | 0/3 |
| friends | 2026-12-04 | G2b | 0/3 | 2/3 | 0/3 |
| friends | 2026-12-05 | G11 | 0/3 | 2/3 | 0/3 |
| friends | 2026-12-05 | G2b | 3/3 | 3/3 | 0/3 |
| friends+relaxed | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 |
| friends+relaxed | 2026-12-05 | G11 | 3/3 | 3/3 | 0/3 |
| friends+relaxed | 2026-12-05 | G2b | 3/3 | 3/3 | 3/3 |
| jonas | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 |
| priya | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 |
| priya | 2026-12-05 | G11 | 0/3 | 0/3 | 3/3 |
| priya | 2026-12-06 | G2b | 3/3 | 3/3 | 3/3 |
| sam | 2026-12-04 | G2b | 0/3 | 0/3 | 3/3 |
| sam | 2026-12-05 | G11 | 2/3 | 0/3 | 0/3 |
| sam | 2026-12-05 | G2b | 1/3 | 3/3 | 3/3 |

## Per traveller (mean of runs: own value · enjoyment · places · journey min · £ an adult · min left at end)

| Traveller | base | control | dev_candidate |
|---|---|---|---|
| sam | -0.92 (sd 0.18) · 0.68 · 11.7 · 207 · 74 · 68 | -1.17 · 0.33 · 11.0 · 193 · 66 · 160 | -0.02 · 1.31 · 11.0 · 194 · 77 · 106 |
| priya | 4.64 (sd 0.14) · 7.02 · 13.0 · 281 · 63 · 259 | 4.64 (sd 0.14) · 7.02 · 13.0 · 281 · 63 · 259 | 4.22 · 6.72 · 14.0 · 303 · 63 · 231 |
| family | 0.46 · 4.48 · 8.0 · 198 · 56 · 123 | 0.46 · 4.48 · 8.0 · 198 · 56 · 123 | 0.37 · 6.17 · 9.0 · 209 · 56 · 58 |
| jonas | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.89 · -0.11 · 3.0 · 83 · 18 · 120 |
| friends | -0.79 (sd 0.03) · 1.18 · 13.0 · 282 · 115 · 51 | -0.38 (sd 0.32) · 2.17 · 11.7 · 302 · 106 · 87 | -0.57 · 1.11 · 13.0 · 248 · 115 · 26 |
| margaret | 0.48 · 3.72 · 6.0 · 114 · 74 · 535 | 0.48 · 3.72 · 6.0 · 114 · 74 · 535 | 0.15 · 3.33 · 6.0 · 142 · 83 · 447 |
| jonas+full | -2.26 · -0.78 · 4.0 · 105 · 12 · 81 | -2.26 · -0.78 · 4.0 · 105 · 12 · 81 | -2.15 · -0.59 · 4.0 · 96 · 15 · 60 |
| friends+relaxed | 0.01 · 2.67 · 10.0 · 271 · 108 · 115 | 0.01 · 2.67 · 10.0 · 271 · 108 · 115 | -0.06 · 1.61 · 10.0 · 222 · 108 · 182 |

## Discoveries added (Full days)

