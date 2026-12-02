commits: {'base': ['9d60250'], 'control': ['9d60250'], 'fast_search': ['9d60250'], 'travel_budget_v2+fast_search': ['9d60250'], 'travel_budget_v2+travel_steep+fast_search': ['9d60250'], 'discovery_offer+fast_search': ['9d60250']}

## Per configuration (the gate's eight travellers; 3 runs each at 1 s)

| Measure | base | control | fast_search | travel_budget_v2+fast_search | travel_budget_v2+travel_steep+fast_search | discovery_offer+fast_search |
|---|---|---|---|---|---|---|
| Gate failures per run | 14, 13, 14 | 15, 14, 13 | 10, 10, 10 | 12, 12, 12 | 7, 7, 7 | 14, 14, 14 |
| G2b per run | 8, 7, 8 | 7, 7, 7 | 6, 6, 6 | 7, 7, 7 | 5, 5, 5 | 9, 9, 9 |
| G11 per run | 6, 6, 6 | 6, 6, 6 | 4, 4, 4 | 5, 5, 5 | 2, 2, 2 | 5, 5, 5 |
| G12 per run | 0, 0, 0 | 2, 1, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Other checks per run | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of 8 trips (model units) | 0.63 (sd 0.51) | 0.74 (sd 0.49) | 1.38 (sd 0.00) | 1.04 (sd 0.00) | -1.06 (sd 0.00) | 3.77 (sd 0.46) |
| Predicted enjoyment of the places, sum | 19.35 (sd 0.62) | 19.54 (sd 0.34) | 18.09 (sd 0.00) | 19.56 (sd 0.00) | 15.16 (sd 0.00) | 21.35 (sd 0.06) |
| Places, all trips | 67.0 (sd 0.0) | 67.0 (sd 0.8) | 69.0 (sd 0.0) | 70.0 (sd 0.0) | 69.0 (sd 0.0) | 64.7 (sd 0.5) |
| Enjoyment per place | 0.289 (sd 0.009) | 0.292 (sd 0.008) | 0.262 (sd 0.000) | 0.279 (sd 0.000) | 0.220 (sd 0.000) | 0.330 (sd 0.001) |
| Places labelled discoveries | 0.0 (sd 0.0) | 0.0 (sd 0.0) | 0.0 (sd 0.0) | 0.0 (sd 0.0) | 0.0 (sd 0.0) | 1.7 (sd 0.5) |
| Journey minutes, all trips | 1513 (sd 5) | 1525 (sd 16) | 1479 (sd 0) | 1497 (sd 0) | 1401 (sd 0) | 1460 (sd 17) |
| Money per adult, all trips (£) | 506 (sd 0) | 503 (sd 4) | 497 (sd 0) | 535 (sd 0) | 535 (sd 0) | 495 (sd 6) |
| Minutes left at the end, per day | 96 (sd 0) | 94 (sd 3) | 86 (sd 0) | 77 (sd 0) | 82 (sd 0) | 104 (sd 3) |
| Days ending 60+ min early | 10.0 (sd 0.0) | 10.3 (sd 0.5) | 10.0 (sd 0.0) | 9.0 (sd 0.0) | 10.0 (sd 0.0) | 13.0 (sd 0.0) |
| Scheduled breaks per day | 1.40 (sd 0.03) | 1.42 (sd 0.03) | 1.31 (sd 0.00) | 1.38 (sd 0.00) | 1.44 (sd 0.00) | 1.38 (sd 0.00) |
| Longest run without a break, mean (min) | 192 (sd 2) | 193 (sd 5) | 204 (sd 0) | 205 (sd 0) | 203 (sd 0) | 192 (sd 3) |
| Relaxed days over 3 h without a break | 2.0 (sd 0.0) | 2.0 (sd 0.0) | 2.0 (sd 0.0) | 2.0 (sd 0.0) | 2.0 (sd 0.0) | 2.0 (sd 0.0) |
| Latency per trip, median / P95 / max | 10.5 / 30.0 / 30.7 s (27 trips; 19.2 solves a trip) | 10.5 / 30.0 / 31.0 s (27 trips; 19.2 solves a trip) | 10.4 / 23.6 / 26.1 s (27 trips; 17.7 solves a trip) | 10.4 / 31.9 / 32.4 s (27 trips; 19.1 solves a trip) | 10.5 / 27.6 / 28.0 s (27 trips; 17.4 solves a trip) | 10.5 / 29.6 / 29.8 s (27 trips; 19.8 solves a trip) |
| Days with the same stops in every run | 13 of 16 | 14 of 16 | 16 of 16 | 16 of 16 | 16 of 16 | 14 of 16 |

## Failing day-checks (runs failing / runs)

| Traveller | Day | Check | base | control | fast_search | travel_budget_v2+fast_search | travel_budget_v2+travel_steep+fast_search | discovery_offer+fast_search |
|---|---|---|---|---|---|---|---|---|
| family | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 3/3 |
| family | 2026-12-05 | G11 | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 3/3 |
| friends | 2026-12-04 | G11 | 3/3 | 2/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| friends | 2026-12-04 | G12 | 0/3 | 1/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| friends | 2026-12-04 | G2b | 2/3 | 1/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| friends | 2026-12-05 | G11 | 0/3 | 1/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| friends | 2026-12-05 | G12 | 0/3 | 1/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| friends | 2026-12-05 | G2b | 3/3 | 2/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| friends+relaxed | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| friends+relaxed | 2026-12-05 | G11 | 3/3 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 |
| friends+relaxed | 2026-12-05 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| jonas | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G11 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| jonas+full | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| priya | 2026-12-04 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| priya | 2026-12-05 | G11 | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 | 0/3 |
| priya | 2026-12-06 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| sam | 2026-12-04 | G11 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 3/3 |
| sam | 2026-12-04 | G2b | 0/3 | 0/3 | 0/3 | 3/3 | 0/3 | 3/3 |
| sam | 2026-12-05 | G2b | 3/3 | 3/3 | 3/3 | 3/3 | 0/3 | 3/3 |

## Per traveller (mean of runs: own value · enjoyment · places · journey min · £ an adult · min left at end)

| Traveller | base | control | fast_search | travel_budget_v2+fast_search | travel_budget_v2+travel_steep+fast_search | discovery_offer+fast_search |
|---|---|---|---|---|---|---|
| sam | -1.17 · 0.33 · 11.0 · 193 · 66 · 160 | -1.17 · 0.33 · 11.0 · 193 · 66 · 160 | -1.66 · -0.37 · 11.0 · 192 · 64 · 144 | -0.02 · 1.31 · 11.0 · 194 · 77 · 106 | -0.83 · 0.52 · 12.0 · 191 · 77 · 58 | -0.93 (sd 0.01) · 0.61 · 10.0 · 203 · 67 · 157 |
| priya | 4.54 · 6.93 · 13.0 · 277 · 63 · 259 | 4.54 · 6.93 · 13.0 · 277 · 63 · 259 | 4.86 · 7.20 · 13.0 · 285 · 63 · 259 | 4.22 · 6.72 · 14.0 · 303 · 63 · 231 | 4.75 · 7.20 · 13.0 · 285 · 63 · 293 | 4.86 · 7.20 · 13.0 · 285 · 63 · 259 |
| family | 0.46 · 4.48 · 8.0 · 198 · 56 · 123 | 0.46 · 4.48 · 8.0 · 198 · 56 · 123 | 1.36 · 4.78 · 9.0 · 196 · 53 · 73 | 0.37 · 6.17 · 9.0 · 209 · 56 · 58 | -2.72 · 1.60 · 9.0 · 147 · 53 · 41 | 1.36 · 4.78 · 9.0 · 196 · 53 · 73 |
| jonas | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 | -0.89 · -0.11 · 3.0 · 83 · 18 · 120 | -0.89 · -0.11 · 3.0 · 83 · 18 · 120 | -0.45 · 1.00 · 3.0 · 87 · 12 · 160 |
| friends | -0.94 (sd 0.53) · 1.01 · 12.0 · 272 · 115 · 93 | -0.86 (sd 0.49) · 1.19 · 12.0 · 280 · 113 · 75 | -0.57 · 1.11 · 13.0 · 248 · 115 · 26 | -0.57 · 1.11 · 13.0 · 248 · 115 · 26 | -0.57 · 1.11 · 13.0 · 248 · 115 · 26 | -0.06 · 1.61 · 10.0 · 222 · 108 · 240 |
| margaret | 0.48 · 3.72 · 6.0 · 114 · 74 · 535 | 0.48 · 3.72 · 6.0 · 114 · 74 · 535 | 0.17 · 3.53 · 6.0 · 144 · 71 · 445 | 0.15 · 3.33 · 6.0 · 142 · 83 · 447 | 0.15 · 3.33 · 6.0 · 142 · 83 · 447 | 0.17 · 3.53 · 6.0 · 144 · 71 · 445 |
| jonas+full | -2.29 (sd 0.04) · -0.78 · 4.0 · 101 · 12 · 85 | -2.26 · -0.78 · 4.0 · 105 · 12 · 81 | -2.26 · -0.78 · 4.0 · 105 · 12 · 81 | -2.15 · -0.59 · 4.0 · 96 · 15 · 60 | -0.89 · -0.11 · 3.0 · 83 · 18 · 141 | -1.12 (sd 0.47) · 1.00 · 3.7 · 100 · 14 · 141 |
| friends+relaxed | 0.01 · 2.67 · 10.0 · 271 · 108 · 115 | 0.01 · 2.67 · 10.0 · 271 · 108 · 115 | -0.06 · 1.61 · 10.0 · 222 · 108 · 182 | -0.06 · 1.61 · 10.0 · 222 · 108 · 182 | -0.06 · 1.61 · 10.0 · 222 · 108 · 182 | -0.06 · 1.61 · 10.0 · 222 · 108 · 182 |

## Discoveries added (Full days)

- discovery_offer+fast_search: jonas+full 2026-12-04 m_st_dunstan_garden 2/3; sam 2026-12-04 a_old_spitalfields_market 3/3
