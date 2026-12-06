# The rest rule (`rest_not_place`, m404): each planner with the rule against the same planner without it

**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_b23_tables.py` from the stored runs (`data/b23-panel-<arm>.json.gz`, all on commit 6d90144, 100 solutions a second). Intervals are the panel report's own cluster bootstrap (scenarios drawn with replacement). Every difference is the planner with the rule minus the same planner without it.

## 1. The places asked for

A day is short when it holds fewer main places than the traveller asked for (not a meal, a coffee, their own time or a seated rest).

| Planner | Travellers given the rest: without the rule | with it | Days short of the places asked, of 340: without | with | Repaired | Newly short | Still short | Main places planned: without | with |
|---|---|---|---|---|---|---|---|---|---|
| Today's planner (`det_search` alone) | 87 | 0 | 43 | 15 | 30 | 2 | 13 | 1276 | 1346 |
| The development planner | 87 | 0 | 39 | 6 | 33 | 0 | 6 | 1286 | 1356 |
| with `loved_value` | 84 | 0 | 38 | 7 | 31 | 0 | 7 | 1299 | 1365 |
| with `loved_value` and `value_choice` | 44 | 0 | 7 | 7 | 0 | 0 | 7 | 1244 | 1256 |

No panel traveller asked for the rest by name, and none has it on file as a place they loved (two rated it Good on an earlier visit, which is not loved), so with the rule nobody is given it. Every day that was short without the rule belongs to a traveller whose plan held the rest, except under `value_choice`, whose own rest-free try had already repaired those days.

## 2. The panel's measures, all travellers and apart by whether the plan held the rest

### Today's planner (`det_search` alone)

Plans identical with and without the rule: 63 of 73 travellers whose plan never held the rest, 0 of 87 whose plan did.

| Measure | All 160 | Held the rest (87) | Never held it (73) |
|---|---|---|---|
| Mean rating of planned places | -0.006 (-0.030 to +0.019) | -0.016 (-0.061 to +0.029) | +0.006 (-0.010 to +0.025) |
| Great or better a day | +0.002 (-0.041 to +0.044) | -0.021 (-0.096 to +0.057) | +0.030 (+0.000 to +0.068) |
| Fine or worse a day | +0.009 (-0.055 to +0.073) | +0.023 (-0.081 to +0.136) | -0.007 (-0.072 to +0.053) |
| The day's best place | +0.002 (-0.028 to +0.032) | -0.011 (-0.069 to +0.044) | +0.018 (+0.000 to +0.041) |
| Places a day | -0.080 (-0.154 to -0.021) | -0.155 (-0.273 to -0.058) | +0.009 (-0.033 to +0.050) |
| Minutes left at the end of the day | +1.818 (-2.985 to +7.075) | +3.663 (-5.508 to +13.559) | -0.381 (-2.079 to +1.058) |
| Minutes travelled a day | -0.361 (-1.656 to +0.798) | -0.492 (-2.973 to +1.582) | -0.205 (-0.993 to +0.411) |

### The development planner

Plans identical with and without the rule: 66 of 73 travellers whose plan never held the rest, 0 of 87 whose plan did.

| Measure | All 160 | Held the rest (87) | Never held it (73) |
|---|---|---|---|
| Mean rating of planned places | +0.000 (-0.019 to +0.020) | -0.004 (-0.038 to +0.028) | +0.006 (-0.000 to +0.014) |
| Great or better a day | -0.000 (-0.031 to +0.031) | -0.011 (-0.071 to +0.051) | +0.014 (+0.000 to +0.037) |
| Fine or worse a day | -0.015 (-0.071 to +0.036) | -0.015 (-0.103 to +0.069) | -0.014 (-0.043 to +0.013) |
| The day's best place | -0.005 (-0.035 to +0.025) | -0.015 (-0.068 to +0.038) | +0.007 (+0.000 to +0.022) |
| Places a day | -0.071 (-0.122 to -0.027) | -0.107 (-0.190 to -0.029) | -0.027 (-0.058 to -0.006) |
| Minutes left at the end of the day | -1.476 (-4.781 to +1.484) | -2.979 (-8.729 to +1.880) | +0.315 (-1.233 to +1.840) |
| Minutes travelled a day | +1.004 (-0.134 to +2.056) | +2.215 (+0.505 to +3.788) | -0.438 (-1.215 to +0.110) |

### with `loved_value`

Plans identical with and without the rule: 67 of 76 travellers whose plan never held the rest, 0 of 84 whose plan did.

| Measure | All 160 | Held the rest (84) | Never held it (76) |
|---|---|---|---|
| Mean rating of planned places | +0.000 (-0.019 to +0.020) | +0.002 (-0.034 to +0.036) | -0.001 (-0.009 to +0.007) |
| Great or better a day | -0.003 (-0.036 to +0.031) | -0.006 (-0.069 to +0.058) | +0.000 (+0.000 to +0.000) |
| Fine or worse a day | -0.027 (-0.080 to +0.023) | -0.058 (-0.140 to +0.021) | +0.007 (-0.033 to +0.047) |
| The day's best place | -0.005 (-0.032 to +0.023) | -0.010 (-0.061 to +0.042) | +0.000 (+0.000 to +0.000) |
| Places a day | -0.067 (-0.119 to -0.019) | -0.121 (-0.203 to -0.044) | -0.007 (-0.051 to +0.036) |
| Minutes left at the end of the day | -1.500 (-4.756 to +1.550) | -2.512 (-9.016 to +3.120) | -0.382 (-1.843 to +0.730) |
| Minutes travelled a day | +1.090 (+0.125 to +2.045) | +1.944 (+0.076 to +3.831) | +0.145 (-0.103 to +0.470) |

### with `loved_value` and `value_choice`

Plans identical with and without the rule: 96 of 116 travellers whose plan never held the rest, 0 of 44 whose plan did.

| Measure | All 160 | Held the rest (44) | Never held it (116) |
|---|---|---|---|
| Mean rating of planned places | -0.005 (-0.024 to +0.013) | +0.005 (-0.051 to +0.054) | -0.008 (-0.022 to +0.005) |
| Great or better a day | +0.002 (-0.021 to +0.023) | -0.004 (-0.076 to +0.066) | +0.004 (-0.013 to +0.026) |
| Fine or worse a day | -0.045 (-0.086 to -0.000) | -0.170 (-0.316 to -0.014) | +0.003 (-0.026 to +0.032) |
| The day's best place | -0.016 (-0.041 to +0.007) | -0.068 (-0.131 to -0.004) | +0.004 (-0.017 to +0.027) |
| Places a day | -0.107 (-0.136 to -0.080) | -0.333 (-0.409 to -0.269) | -0.022 (-0.040 to -0.005) |
| Minutes left at the end of the day | +3.608 (+2.185 to +5.161) | +9.621 (+5.735 to +14.508) | +1.328 (+0.257 to +2.575) |
| Minutes travelled a day | -0.033 (-0.784 to +0.777) | +0.477 (-1.795 to +2.867) | -0.227 (-0.778 to +0.320) |

"Places a day" counts every planned card with a hidden rating, the rest among them, so it falls when a rest that was an extra goes; section 1 counts main places.

## 3. What took the rest's stop

The days that held the rest without the rule, compared with the same day with it: sets of main places.

| Planner | Days that held the rest | Their hidden rating of it | Main places on those days: without | with | Places that came in | their mean rating | Great or better | Fine or worse | Places that went | their mean rating |
|---|---|---|---|---|---|---|---|---|---|---|
| Today's planner (`det_search` alone) | 87 | 2.55 | 282 | 358 | 148 | 2.68 | 27 | 65 | 72 | 2.88 |
| The development planner | 87 | 2.60 | 292 | 365 | 147 | 2.63 | 26 | 67 | 74 | 2.72 |
| with `loved_value` | 84 | 2.56 | 283 | 349 | 137 | 2.56 | 19 | 66 | 71 | 2.61 |
| with `loved_value` and `value_choice` | 44 | 2.45 | 179 | 196 | 52 | 2.52 | 7 | 25 | 35 | 2.60 |

The day is planned again without the rest, so more changes than the one stop: places come in and others go.

## 4. Days that end early, by the gate's own lines

m347's G2b: a Full day ends no more than 45 minutes early and a Balanced day no more than 90, from the last stop's end to the day's end.

| Planner | Full days ending more than 45 min early: without the rule | with | Balanced days ending more than 90 min early: without | with |
|---|---|---|---|---|
| Today's planner (`det_search` alone) | 36 of 93 | 39 of 94 | 43 of 180 | 44 of 180 |
| The development planner | 36 of 95 | 43 of 95 | 48 of 180 | 46 of 180 |
| with `loved_value` | 34 of 95 | 41 of 95 | 47 of 180 | 44 of 180 |
| with `loved_value` and `value_choice` | 65 of 95 | 67 of 95 | 71 of 180 | 77 of 180 |

## 5. The time planning took

The 160 travellers, three workers; the runs shared the machine with gate runs, so these are rough. Today's planner has no fast search, and its run without the rule hit the search's time cap 6 times (the others: none), so that one arm is not exactly repeatable.

| Planner | Without the rule | With it |
|---|---|---|
| Today's planner (`det_search` alone) | 1289 s | 1114 s |
| The development planner | 238 s | 253 s |
| with `loved_value` | 204 s | 249 s |
| with `loved_value` and `value_choice` | 300 s | 286 s |

## 6. The gate's own checks on the panel, by day feel

Failures counted by the London gate's checks, run on every panel trip (the checks were written for the gate's own travellers, so read the change, not the level). G2a: the places asked for. G2b: the day feel (Relaxed: no place added and no more than 3 hours of visits without a scheduled break, where a seated rest, a seated meal or a café is one; Balanced and Full: the day does not end too early). G11: travel over the pace's target. G15: two substantial meals under three hours apart. Each cell is without the rule → with it. The panel's base run has 65 Relaxed, 180 Balanced and 95 Full days.

| Planner | Check | Relaxed | Balanced | Full | All |
|---|---|---|---|---|---|
| Today's planner (`det_search` alone) | G2a | 16 → 1 | 16 → 8 | 9 → 5 | 41 → 14 |
| Today's planner (`det_search` alone) | G2b | 11 → 14 | 43 → 44 | 36 → 39 | 90 → 97 |
| Today's planner (`det_search` alone) | G11 | 4 → 4 | 41 → 38 | 30 → 34 | 75 → 76 |
| Today's planner (`det_search` alone) | G15 | 4 → 6 | 7 → 7 | 12 → 12 | 23 → 25 |
| The development planner | G2a | 14 → 1 | 16 → 4 | 9 → 1 | 39 → 6 |
| The development planner | G2b | 8 → 12 | 48 → 46 | 36 → 43 | 92 → 101 |
| The development planner | G11 | 6 → 6 | 38 → 38 | 32 → 35 | 76 → 79 |
| The development planner | G15 | 3 → 5 | 11 → 11 | 14 → 14 | 28 → 30 |
| with `loved_value` | G2a | 14 → 1 | 16 → 5 | 8 → 1 | 38 → 7 |
| with `loved_value` | G2b | 8 → 11 | 47 → 44 | 34 → 41 | 89 → 96 |
| with `loved_value` | G11 | 6 → 6 | 40 → 41 | 31 → 35 | 77 → 82 |
| with `loved_value` | G15 | 4 → 6 | 11 → 12 | 17 → 14 | 32 → 32 |
| with `loved_value` and `value_choice` | G2a | 1 → 1 | 5 → 5 | 1 → 1 | 7 → 7 |
| with `loved_value` and `value_choice` | G2b | 11 → 11 | 71 → 77 | 65 → 67 | 147 → 155 |
| with `loved_value` and `value_choice` | G11 | 6 → 6 | 37 → 35 | 20 → 22 | 63 → 63 |
| with `loved_value` and `value_choice` | G15 | 6 → 6 | 12 → 9 | 15 → 11 | 33 → 26 |

On the development planner the Relaxed travellers with more G2b failures under the rule: hard_to_please-1, hard_to_please-2, hard_to_please-4, little_walking-3; 4 of 4 had the rest without it. Each of those days keeps its seated lunch and gets back the place it asked for; the rest had been a second scheduled break, and without it the visits after lunch run past three hours.

## 7. The cards that come in where the rest was, and who is given the Hunterian

The development planner. A card "comes in" for a traveller when it is a main place in their trip with the rule and was not without it; only travellers whose plan held the rest.

| Card | Travellers it comes in for | Their mean hidden rating of it |
|---|---|---|
| m_british_library_treasures | 12 | 3.00 |
| m_burlington_arcade | 11 | 1.73 |
| m_liberty_timber_galleries | 9 | 2.11 |
| m_wellcome_reading_room | 9 | 2.67 |
| m_hunterian_museum | 8 | 2.12 |
| a_kings_cross_canal | 7 | 3.14 |
| m_city_towers_walk | 7 | 2.57 |
| m_dr_johnsons_house | 7 | 3.00 |

| Card | Planner | Travellers given it | of them families | with a child under 8 |
|---|---|---|---|---|
| m_hunterian_museum | The development planner, without the rule | 84 | 7 | 3 |
| m_hunterian_museum | The development planner, with it | 88 | 9 | 4 |
| m_hunterian_museum | with `loved_value`, without the rule | 82 | 7 | 3 |
| m_hunterian_museum | with `loved_value`, with it | 85 | 9 | 4 |
| m_hunterian_museum | with `loved_value` and `value_choice`, without the rule | 84 | 8 | 3 |
| m_hunterian_museum | with `loved_value` and `value_choice`, with it | 87 | 10 | 4 |
| m_burlington_arcade | The development planner, without the rule | 35 | 8 | 4 |
| m_burlington_arcade | The development planner, with it | 46 | 9 | 3 |
| m_burlington_arcade | with `loved_value`, without the rule | 37 | 8 | 4 |
| m_burlington_arcade | with `loved_value`, with it | 45 | 9 | 3 |
| m_burlington_arcade | with `loved_value` and `value_choice`, without the rule | 36 | 6 | 3 |
| m_burlington_arcade | with `loved_value` and `value_choice`, with it | 40 | 6 | 3 |

## 8. The rule beside the two experiments that plan a break on purpose

Both exist already and are off. `recovery` (m376): where a day's activity runs past the traveller's own limit (120 minutes on a Relaxed day or with a child under 12, 150 at a gentle pace), a seated rest or café card is planned into the run, in the place of a stop, and kept only if the day loses no more than 0.1 of predicted enjoyment (D113's tolerance, about £4). `coffee_auto` (m382; switched off by Abram, m392): on a Relaxed day that runs past three hours without a break, a sit-down coffee at a verified café near the route, as an extra stop, kept only if it adds no artificial travel or waiting and brings the run within three hours. The development planner, every combination.

| Planner | Travellers given the rest | Sit-down coffees planned | Days short of the places asked | Relaxed G2b | Balanced G2b | Full G2b | G15 | Great-or-better a day | Fine-or-worse a day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|---|
| The development planner | 87 | 0 | 39 | 8 | 48 | 36 | 28 | 1.30 | 1.63 | 88.4 |
| with `recovery` | 88 | 0 | 40 | 8 | 48 | 36 | 28 | 1.30 | 1.63 | 88.5 |
| with `coffee_auto` | 87 | 2 | 39 | 6 | 48 | 36 | 28 | 1.30 | 1.63 | 88.5 |
| with the rest rule | 0 | 0 | 6 | 12 | 46 | 43 | 30 | 1.30 | 1.62 | 89.4 |
| with the rest rule and `recovery` | 9 | 0 | 13 | 10 | 47 | 43 | 29 | 1.29 | 1.61 | 89.5 |
| with the rest rule and `coffee_auto` | 0 | 2 | 6 | 10 | 46 | 43 | 30 | 1.30 | 1.62 | 89.5 |

| Each break experiment against the same planner without it | Mean rating of planned places | Great or better a day | Fine or worse a day | Places a day | Minutes left at the end of the day | Minutes travelled a day | Plans identical |
|---|---|---|---|---|---|---|---|
| with `recovery` | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.113 (-0.050 to +0.375) | +0.083 (-0.050 to +0.319) | 157 of 160 |
| with `coffee_auto` | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | -0.206 (-0.619 to +0.000) | +0.059 (+0.000 to +0.178) | 158 of 160 |
| with the rest rule and `recovery` | +0.000 (-0.006 to +0.008) | -0.003 (-0.012 to +0.004) | -0.002 (-0.006 to +0.000) | -0.002 (-0.006 to +0.000) | +0.411 (+0.029 to +0.901) | +0.119 (-0.140 to +0.531) | 151 of 160 |
| with the rest rule and `coffee_auto` | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | +0.000 (+0.000 to +0.000) | -0.206 (-0.619 to +0.000) | +0.059 (+0.000 to +0.178) | 158 of 160 |

Relaxed travellers with fewer G2b failures than under the rest rule alone: with `recovery` hard_to_please-4, little_walking-3; with `coffee_auto` hard_to_please-1, hard_to_please-2.

Days short of the places asked with `recovery` that are not short under the rest rule alone: books_and_music-1 12-05, books_and_music-3 12-04, green_and_quiet-4 12-04, hard_to_please-4 12-05, little_walking-3 12-05, slow_weekend_for_two-5 12-04, young_children-3 12-05. Where `recovery` gives a break back, it does so by putting the rest in the place of a stop again.
