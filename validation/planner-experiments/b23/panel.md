# The synthetic panel: results

**SYNTHETIC PEOPLE, diagnostic only.** Never evidence that real travellers will enjoy ODYS more (m396). The hidden ratings were cast from scenarios and plain card facts by assessors who were never shown a tag, a weight or a score; they are still one model's judgement of invented people.

Panel: 160 travellers in 32 scenarios (inputs 3c48eb670a7f). Evaluation date 2026-12-04; OR-Tools 9.15.6755; 4 CPUs.

## Read these three things first

1. **The answers are too good.** One assessor wrote each traveller's hidden ratings and their onboarding answers in one pass, so a "loved" place has a hidden rating of 4 or 5 nine times in ten. Real recall is noisier. Any rule that trusts an answer about a place looks better here than it would with people; the arms marked "noise" replace a quarter of the answers with a neighbouring one to show how much rests on that.
2. **Half-independent.** The assessors never saw a tag, but they and the tags' author share an idea of each place. See "How much the tags can reach" below.
3. **Few travellers per scenario.** A scenario's row is a mean of five; only the all-panel lines carry an interval, and it resamples scenarios (the independent units).

## How much the tags can reach

A least-squares fit of each traveller's hidden ratings on the cards' 16 tag and price columns explains a median 30% of their variance when each card is left out of its own fit (61% in sample, which flatters: 16 columns on 74 cards). The rest is beyond any re-weighting of today's tags: it is where a place of its own, or better tags, would have to come from.

## Arms

| Arm | Experiments | Answers | Commit | Planned | Searches that hit their time cap | Wall s |
|---|---|---|---|---|---|---|
| base | `dev_candidate,det_search,fill_fix` at 100 solutions/s | theirs | 6d90144 | 160/160 | 0 | 238 |
| base_rest | `dev_candidate,det_search,fill_fix,rest_not_place` at 100 solutions/s | theirs | 6d90144 | 160/160 | 0 | 253 |
| rec | `dev_candidate,det_search,fill_fix,loved_value` at 100 solutions/s | theirs | 6d90144 | 160/160 | 0 | 204 |
| rec_rest | `dev_candidate,det_search,fill_fix,loved_value,rest_not_place` at 100 solutions/s | theirs | 6d90144 | 160/160 | 0 | 249 |
| rec_vc | `dev_candidate,det_search,fill_fix,loved_value,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs | 6d90144 | 160/160 | 0 | 300 |
| rec_vc_rest | `dev_candidate,det_search,fill_fix,loved_value,value_choice,rest_not_place` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs | 6d90144 | 160/160 | 0 | 286 |
| legacy | `det_search` at 100 solutions/s | theirs | 6d90144 | 160/160 | 6 | 1289 |
| legacy_rest | `det_search,rest_not_place` at 100 solutions/s | theirs | 6d90144 | 160/160 | 0 | 1114 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| base | 2.876 | 1.30 | 1.63 | 3.84 | 4.45 | 64% |
| base_rest | 2.877 | 1.30 | 1.62 | 3.84 | 4.38 | 63% |
| rec | 2.881 | 1.31 | 1.64 | 3.83 | 4.48 | 64% |
| rec_rest | 2.882 | 1.31 | 1.61 | 3.83 | 4.41 | 64% |
| rec_vc | 2.937 | 1.33 | 1.49 | 3.84 | 4.20 | 65% |
| rec_vc_rest | 2.932 | 1.33 | 1.44 | 3.83 | 4.09 | 65% |
| legacy | 2.874 | 1.30 | 1.66 | 3.82 | 4.44 | 63% |
| legacy_rest | 2.868 | 1.30 | 1.66 | 3.82 | 4.36 | 62% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| base | 0.616 | 3.04 | 0.607 | 2.95 |
| base_rest | 0.616 | 3.04 | 0.607 | 2.95 |
| rec | 0.633 | 3.12 | 0.607 | 2.95 |
| rec_rest | 0.633 | 3.12 | 0.607 | 2.95 |
| rec_vc | 0.633 | 3.12 | 0.607 | 2.95 |
| rec_vc_rest | 0.633 | 3.12 | 0.607 | 2.95 |
| legacy | 0.616 | 3.04 | 0.607 | 2.95 |
| legacy_rest | 0.616 | 3.04 | 0.607 | 2.95 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| base | 88.4 | 79 of 340 | 0 | 69.0 |
| base_rest | 89.4 | 82 of 340 | 0 | 67.5 |
| rec | 88.4 | 80 of 340 | 0 | 68.7 |
| rec_rest | 89.5 | 85 of 340 | 0 | 67.2 |
| rec_vc | 84.4 | 65 of 340 | 0 | 86.0 |
| rec_vc_rest | 84.4 | 65 of 340 | 0 | 89.6 |
| legacy | 88.5 | 76 of 338 | 0 | 68.9 |
| legacy_rest | 88.1 | 77 of 339 | 0 | 70.7 |

## Constraint compliance and coverage

| Arm | Main places planned / asked | Days short of the places asked | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|---|
| base | 1286 / 1065 | 39 of 340 | 289 | 24 | 0 | 8/10 | 213/247 | 3.69 |
| base_rest | 1356 / 1065 | 6 of 340 | 267 | 27 | 0 | 8/10 | 213/247 | 3.69 |
| rec | 1299 / 1065 | 38 of 340 | 289 | 23 | 0 | 8/10 | 218/247 | 3.69 |
| rec_rest | 1365 / 1065 | 7 of 340 | 269 | 26 | 0 | 8/10 | 219/247 | 3.68 |
| rec_vc | 1244 / 1065 | 7 of 340 | 294 | 17 | 0 | 7/10 | 222/247 | 3.68 |
| rec_vc_rest | 1256 / 1065 | 7 of 340 | 296 | 17 | 0 | 7/10 | 223/247 | 3.68 |
| legacy | 1276 / 1065 | 43 of 340 | 275 | 24 | 0 | 7/10 | 216/247 | 3.69 |
| legacy_rest | 1346 / 1065 | 15 of 340 | 258 | 30 | 0 | 7/10 | 216/247 | 3.68 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| base | 76 | 3 | 11 | 28 | 39 | 92 | 38 | 3 | 2 |
| base_rest | 79 | 3 | 9 | 30 | 6 | 101 | 38 | 3 | 1 |
| rec | 77 | 3 | 10 | 32 | 38 | 89 | 38 | 3 | 2 |
| rec_rest | 82 | 3 | 10 | 32 | 7 | 96 | 38 | 3 | 1 |
| rec_vc | 63 | 2 | 4 | 33 | 7 | 147 | 37 | 2 | 1 |
| rec_vc_rest | 63 | 2 | 5 | 26 | 7 | 155 | 37 | 2 | 1 |
| legacy | 75 | 1 | 3 | 23 | 41 | 90 | 38 | 3 | 2 |
| legacy_rest | 76 | 1 | 4 | 25 | 14 | 97 | 38 | 3 | 1 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.

A main place is a planned stop that is not a meal (a slot, or a food card planned as the lunch or dinner), a coffee, the person's own time or a seated rest; the number asked is each day's own (their places a day; lunch is extra). A day is short when it holds fewer main places than that, a day with nothing planned included. The experience measures above count every card with a hidden rating, a food card planned as the meal included.


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| base | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| base | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.59 | 3.79 | 66 | 86 |
| base | full | 45 | 5.71 | 2.792 | 1.61 | 2.33 | 4.00 | 47 | 112 |
| base_rest | relaxed | 30 | 2.56 | 3.090 | 0.82 | 0.68 | 3.78 | 102 | 60 |
| base_rest | balanced | 85 | 4.41 | 2.826 | 1.31 | 1.65 | 3.76 | 67 | 87 |
| base_rest | full | 45 | 5.54 | 2.829 | 1.59 | 2.18 | 4.01 | 46 | 114 |
| rec | relaxed | 30 | 2.58 | 3.075 | 0.79 | 0.71 | 3.73 | 112 | 58 |
| rec | balanced | 85 | 4.47 | 2.865 | 1.35 | 1.58 | 3.78 | 65 | 86 |
| rec | full | 45 | 5.76 | 2.785 | 1.60 | 2.37 | 3.99 | 46 | 113 |
| rec_rest | relaxed | 30 | 2.56 | 3.085 | 0.81 | 0.71 | 3.78 | 104 | 59 |
| rec_rest | balanced | 85 | 4.45 | 2.845 | 1.35 | 1.62 | 3.76 | 66 | 87 |
| rec_rest | full | 45 | 5.58 | 2.816 | 1.56 | 2.21 | 3.99 | 45 | 115 |
| rec_vc | relaxed | 30 | 2.58 | 3.084 | 0.81 | 0.72 | 3.78 | 103 | 59 |
| rec_vc | balanced | 85 | 4.21 | 2.919 | 1.38 | 1.50 | 3.80 | 85 | 83 |
| rec_vc | full | 45 | 5.26 | 2.873 | 1.56 | 1.97 | 3.97 | 76 | 105 |
| rec_vc_rest | relaxed | 30 | 2.56 | 3.085 | 0.81 | 0.71 | 3.78 | 104 | 59 |
| rec_vc_rest | balanced | 85 | 4.11 | 2.906 | 1.40 | 1.46 | 3.78 | 89 | 82 |
| rec_vc_rest | full | 45 | 5.07 | 2.878 | 1.53 | 1.90 | 3.95 | 80 | 106 |
| legacy | relaxed | 30 | 2.58 | 3.107 | 0.86 | 0.68 | 3.73 | 112 | 58 |
| legacy | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.60 | 3.76 | 66 | 86 |
| legacy | full | 45 | 5.67 | 2.767 | 1.57 | 2.41 | 3.98 | 46 | 114 |
| legacy_rest | relaxed | 30 | 2.56 | 3.113 | 0.88 | 0.69 | 3.78 | 104 | 60 |
| legacy_rest | balanced | 85 | 4.42 | 2.826 | 1.32 | 1.68 | 3.75 | 69 | 85 |
| legacy_rest | full | 45 | 5.44 | 2.784 | 1.54 | 2.28 | 3.98 | 52 | 112 |

## Each arm against `base`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

### `base_rest` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.000 | -0.019 to +0.020 | 0.019 | 0.1 | 24 | 110 | 26 | -0.22 | -0.40 |
| Great or better (4-5), places a day | -0.000 | -0.031 to +0.031 | 0.031 | 0.25 | 13 | 132 | 15 | -0.50 | -0.50 |
| Fine or worse (1-2), places a day | -0.015 | -0.071 to +0.036 | 0.054 | 0.25 | 24 | 109 | 27 | -0.50 | -1.00 |
| The day's best place | -0.005 | -0.035 to +0.025 | 0.030 | 0.25 | 11 | 136 | 13 | -0.50 | -1.00 |
| Places a day | -0.071 | -0.122 to -0.027 | 0.047 | 0.25 | 7 | 128 | 25 | -0.50 | -1.50 |
| Minutes left at the end of the day | -1.476 | -4.781 to +1.484 | 3.133 | 15 | 17 | 122 | 21 | -27.00 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +1.004 | -0.134 to +2.056 | 1.095 | 5 | 30 | 115 | 15 | -8.00 | -19.50 |

### `rec` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.005 | -0.018 to +0.029 | 0.023 | 0.1 | 14 | 133 | 13 | -0.25 | -0.50 |
| Great or better (4-5), places a day | +0.016 | -0.028 to +0.069 | 0.048 | 0.25 | 14 | 134 | 12 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.009 | -0.042 to +0.065 | 0.053 | 0.25 | 13 | 136 | 11 | -0.50 | -1.00 |
| The day's best place | -0.008 | -0.034 to +0.020 | 0.027 | 0.25 | 5 | 148 | 7 | +0.00 | -1.00 |
| Places a day | +0.030 | -0.003 to +0.069 | 0.036 | 0.25 | 16 | 136 | 8 | -0.33 | -1.00 |
| Minutes left at the end of the day | -0.339 | -2.698 to +1.840 | 2.269 | 15 | 14 | 134 | 12 | -30.00 | -49.50 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.018 | -0.745 to +0.789 | 0.767 | 5 | 11 | 139 | 10 | -10.00 | -24.33 |

### `rec_rest` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.005 | -0.021 to +0.034 | 0.028 | 0.1 | 32 | 93 | 35 | -0.29 | -0.50 |
| Great or better (4-5), places a day | +0.013 | -0.042 to +0.073 | 0.057 | 0.25 | 23 | 113 | 24 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.018 | -0.086 to +0.050 | 0.068 | 0.25 | 31 | 96 | 33 | -1.00 | -1.00 |
| The day's best place | -0.014 | -0.056 to +0.028 | 0.042 | 0.25 | 13 | 130 | 17 | -0.50 | -1.00 |
| Places a day | -0.036 | -0.083 to +0.007 | 0.045 | 0.25 | 18 | 115 | 27 | -0.50 | -1.50 |
| Minutes left at the end of the day | -1.839 | -5.477 to +1.567 | 3.522 | 15 | 26 | 104 | 30 | -31.50 | -142.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +1.072 | -0.155 to +2.258 | 1.207 | 5 | 36 | 102 | 22 | -11.00 | -22.50 |

### `rec_vc` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.060 | +0.020 to +0.099 | 0.040 | 0.1 | 60 | 69 | 31 | -0.33 | -0.64 |
| Great or better (4-5), places a day | +0.029 | -0.041 to +0.102 | 0.071 | 0.25 | 33 | 97 | 30 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.144 | -0.248 to -0.043 | 0.103 | 0.25 | 30 | 76 | 54 | -1.00 | -2.50 |
| The day's best place | +0.004 | -0.047 to +0.050 | 0.048 | 0.25 | 23 | 119 | 18 | -0.50 | -1.50 |
| Places a day | -0.253 | -0.360 to -0.155 | 0.103 | 0.25 | 23 | 72 | 65 | -1.50 | -2.50 |
| Minutes left at the end of the day | +16.974 | +9.274 to +24.897 | 7.811 | 15 | 65 | 73 | 22 | -30.00 | -142.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -3.959 | -6.228 to -1.820 | 2.204 | 5 | 27 | 76 | 57 | -28.00 | -44.50 |

### `rec_vc_rest` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.056 | +0.008 to +0.100 | 0.046 | 0.1 | 59 | 67 | 34 | -0.37 | -0.64 |
| Great or better (4-5), places a day | +0.031 | -0.046 to +0.114 | 0.080 | 0.25 | 34 | 94 | 32 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.189 | -0.301 to -0.077 | 0.112 | 0.25 | 29 | 64 | 67 | -1.00 | -2.50 |
| The day's best place | -0.011 | -0.064 to +0.034 | 0.049 | 0.25 | 21 | 116 | 23 | -0.50 | -1.50 |
| Places a day | -0.360 | -0.482 to -0.250 | 0.116 | 0.25 | 21 | 64 | 75 | -1.67 | -2.50 |
| Minutes left at the end of the day | +20.582 | +12.675 to +28.571 | 7.948 | 15 | 72 | 70 | 18 | -29.00 | -142.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -3.993 | -6.207 to -1.761 | 2.223 | 5 | 32 | 66 | 62 | -27.50 | -44.50 |

### `legacy` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.002 | -0.026 to +0.020 | 0.023 | 0.1 | 20 | 122 | 18 | -0.31 | -0.46 |
| Great or better (4-5), places a day | -0.000 | -0.049 to +0.049 | 0.049 | 0.25 | 16 | 128 | 16 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.024 | -0.032 to +0.080 | 0.056 | 0.25 | 18 | 127 | 15 | -0.50 | -2.00 |
| The day's best place | -0.022 | -0.050 to +0.003 | 0.027 | 0.25 | 5 | 145 | 10 | -0.50 | -1.00 |
| Places a day | -0.010 | -0.050 to +0.029 | 0.040 | 0.25 | 18 | 124 | 18 | -0.50 | -1.00 |
| Minutes left at the end of the day | -0.130 | -2.569 to +2.250 | 2.409 | 15 | 16 | 128 | 16 | -28.50 | -94.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +0.085 | -1.098 to +1.335 | 1.217 | 5 | 21 | 117 | 22 | -14.33 | -26.00 |

### `legacy_rest` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.008 | -0.036 to +0.020 | 0.028 | 0.1 | 32 | 86 | 42 | -0.33 | -0.41 |
| Great or better (4-5), places a day | +0.002 | -0.046 to +0.052 | 0.049 | 0.25 | 21 | 117 | 22 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.033 | -0.021 to +0.085 | 0.053 | 0.25 | 33 | 99 | 28 | -0.50 | -1.50 |
| The day's best place | -0.020 | -0.065 to +0.021 | 0.043 | 0.25 | 11 | 132 | 17 | -0.50 | -1.00 |
| Places a day | -0.091 | -0.173 to -0.021 | 0.076 | 0.25 | 18 | 106 | 36 | -1.00 | -2.50 |
| Minutes left at the end of the day | +1.687 | -3.597 to +7.206 | 5.402 | 15 | 29 | 104 | 27 | -31.00 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.276 | -1.980 to +1.410 | 1.695 | 5 | 38 | 89 | 33 | -19.50 | -46.00 |

## What each arm adds and drops, against `base`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| base_rest | all | 160 | 176 | 2.63 | 18% | 47% | 199 | 2.65 | 1305 | 2.92 |
| base_rest | relaxed | 30 | 19 | 3.21 | 32% | 21% | 20 | 3.05 | 142 | 3.04 |
| base_rest | balanced | 85 | 79 | 2.52 | 18% | 54% | 86 | 2.76 | 712 | 2.94 |
| base_rest | full | 45 | 78 | 2.60 | 15% | 45% | 93 | 2.47 | 451 | 2.85 |
| rec | all | 160 | 97 | 2.89 | 28% | 39% | 87 | 2.83 | 1417 | 2.89 |
| rec | relaxed | 30 | 8 | 2.50 | 12% | 62% | 8 | 2.62 | 154 | 3.06 |
| rec | balanced | 85 | 72 | 3.01 | 32% | 33% | 67 | 2.87 | 731 | 2.92 |
| rec | full | 45 | 17 | 2.53 | 18% | 53% | 12 | 2.75 | 532 | 2.79 |
| rec_rest | all | 160 | 234 | 2.73 | 21% | 42% | 246 | 2.70 | 1258 | 2.92 |
| rec_rest | relaxed | 30 | 26 | 3.00 | 27% | 35% | 27 | 2.93 | 135 | 3.06 |
| rec_rest | balanced | 85 | 124 | 2.77 | 24% | 42% | 123 | 2.77 | 675 | 2.95 |
| rec_rest | full | 45 | 84 | 2.58 | 14% | 45% | 96 | 2.53 | 448 | 2.84 |
| rec_vc | all | 160 | 237 | 2.88 | 26% | 40% | 326 | 2.63 | 1178 | 2.95 |
| rec_vc | relaxed | 30 | 26 | 3.00 | 27% | 35% | 26 | 2.96 | 136 | 3.05 |
| rec_vc | balanced | 85 | 139 | 2.95 | 31% | 40% | 184 | 2.72 | 614 | 2.98 |
| rec_vc | full | 45 | 72 | 2.71 | 17% | 42% | 116 | 2.42 | 428 | 2.89 |
| rec_vc_rest | all | 160 | 251 | 2.83 | 27% | 41% | 376 | 2.61 | 1128 | 2.97 |
| rec_vc_rest | relaxed | 30 | 26 | 3.00 | 27% | 35% | 27 | 2.93 | 135 | 3.06 |
| rec_vc_rest | balanced | 85 | 141 | 2.87 | 32% | 42% | 203 | 2.68 | 595 | 3.00 |
| rec_vc_rest | full | 45 | 84 | 2.71 | 18% | 42% | 146 | 2.47 | 398 | 2.91 |
| legacy | all | 160 | 156 | 2.74 | 24% | 44% | 168 | 2.79 | 1336 | 2.90 |
| legacy | relaxed | 30 | 11 | 3.09 | 27% | 18% | 11 | 2.64 | 151 | 3.07 |
| legacy | balanced | 85 | 99 | 2.81 | 26% | 41% | 100 | 2.84 | 698 | 2.93 |
| legacy | full | 45 | 46 | 2.50 | 17% | 54% | 57 | 2.74 | 487 | 2.79 |
| legacy_rest | all | 160 | 269 | 2.67 | 22% | 48% | 301 | 2.73 | 1203 | 2.92 |
| legacy_rest | relaxed | 30 | 29 | 3.14 | 31% | 24% | 30 | 2.90 | 132 | 3.07 |
| legacy_rest | balanced | 85 | 142 | 2.68 | 23% | 49% | 147 | 2.82 | 651 | 2.94 |
| legacy_rest | full | 45 | 98 | 2.52 | 17% | 54% | 124 | 2.57 | 420 | 2.85 |

## How each day was chosen (arms with `value_choice`)

From the experiment's own log. A stretch is one planned part of a day; its first try has the number of stops asked for, the others up to the day feel's extra places. A place is a main place (not a meal, a coffee, their own time or a seated rest). "Fuller" counts the stretches where a try with more places than they asked for was worth more to the traveller and was kept. "The places asked, from a later try" is a try with more stops that holds exactly the number asked: kept because the first try fell short of it (a stop spent on a rest), or because it was worth more. "As asked, the rest left out": no try held the places asked for, so the day as asked was planned once more without the seated rests, and that day holds them. "Short" is a stretch where the day kept holds fewer places than they asked for: no try held them all. "By minutes, another day" counts the stretches where the rule without the experiment (the fewest minutes wrong) would have kept a different one of these same tries. "Refused, fewer places" counts tries that were worth more than the day kept but held fewer of the places asked for (the number asked for is never reduced). The last four columns are the re-plan that removes a crossing back across London, which still judges by minutes and runs after the choice, so the day delivered can differ from the try kept: how often it was kept, how often it dropped a place or lowered the day's worth, and the mean change in worth (utility units; 0.25 is about £10 at the population's cost weight).

| Arm | Day feel | Stretches | Kept as asked | As asked, the rest left out | Fuller: +1 | Fuller: +2 or more | The places asked, from a later try | Short | By minutes, another day | Tries with extra places | Refused, fewer places | Re-plans kept | dropped a place | worth fell | Mean change in worth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rec_vc | all | 340 | 139 | 47 | 59 | 61 | 27 | 7 | 165 | 695 | 153 | 11 | 2 | 5 | -0.012 |
| rec_vc | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 13 | 2 | 0 | 1 | -0.070 |
| rec_vc | balanced | 180 | 55 | 22 | 47 | 38 | 13 | 5 | 97 | 342 | 79 | 5 | 1 | 1 | +0.190 |
| rec_vc | full | 95 | 35 | 10 | 12 | 23 | 14 | 1 | 53 | 353 | 61 | 4 | 1 | 3 | -0.235 |
| rec_vc_rest | all | 340 | 211 | 0 | 51 | 70 | 1 | 7 | 121 | 690 | 82 | 19 | 1 | 14 | -0.128 |
| rec_vc_rest | relaxed | 65 | 64 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 3 | 0 | 1 | -0.045 |
| rec_vc_rest | balanced | 180 | 91 | 0 | 37 | 47 | 0 | 5 | 77 | 342 | 46 | 8 | 0 | 6 | -0.062 |
| rec_vc_rest | full | 95 | 56 | 0 | 14 | 23 | 1 | 1 | 44 | 348 | 36 | 8 | 1 | 7 | -0.226 |


## By scenario: mean rating of planned places, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | base_rest | rec | rec_rest | rec_vc | rec_vc_rest | legacy | legacy_rest |
|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.10 | -0.01 | +0.06 | +0.08 | +0.10 | -0.08 | -0.07 |
| food_as_occasion |  | -0.03 | +0.02 | -0.02 | -0.02 | -0.02 | +0.02 | -0.02 |
| big_museums |  | +0.00 | -0.08 | -0.04 | +0.03 | +0.06 | +0.02 | +0.00 |
| quiet_history |  | +0.02 | -0.09 | -0.06 | -0.07 | -0.02 | -0.10 | -0.19 |
| modern_art_design |  | -0.08 | +0.00 | -0.08 | +0.02 | -0.16 | +0.03 | -0.09 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| long_walkers |  | -0.02 | +0.00 | -0.02 | -0.03 | -0.00 | +0.00 | -0.02 |
| views_and_skyline |  | -0.00 | +0.00 | -0.00 | -0.06 | -0.05 | +0.05 | +0.02 |
| on_the_water |  | -0.12 | +0.00 | -0.12 | -0.25 | -0.31 | +0.03 | -0.10 |
| active_doers |  | -0.07 | +0.00 | -0.07 | +0.00 | -0.04 | +0.00 | +0.07 |
| anti_famous |  | +0.08 | +0.00 | +0.12 | +0.13 | +0.15 | +0.00 | -0.02 |
| first_time_icons |  | +0.06 | +0.00 | +0.06 | +0.10 | +0.20 | +0.00 | +0.06 |
| shops_and_streets |  | -0.10 | +0.00 | -0.10 | +0.04 | +0.04 | -0.04 | -0.17 |
| evening_buzz |  | +0.05 | +0.00 | +0.05 | +0.13 | +0.04 | +0.07 | -0.03 |
| young_children |  | -0.05 | +0.00 | -0.05 | -0.03 | -0.12 | -0.05 | -0.05 |
| teenagers |  | +0.07 | +0.04 | +0.07 | +0.20 | +0.21 | -0.01 | +0.10 |
| recharge |  | -0.05 | +0.08 | +0.03 | +0.03 | +0.03 | +0.08 | +0.03 |
| photographers |  | +0.01 | -0.09 | -0.13 | +0.03 | +0.04 | +0.01 | -0.03 |
| how_things_work |  | -0.08 | +0.02 | -0.04 | +0.01 | -0.02 | +0.16 | +0.02 |
| books_and_music |  | -0.02 | -0.08 | -0.06 | +0.01 | +0.07 | -0.07 | -0.02 |
| slow_weekend_for_two |  | +0.09 | +0.00 | +0.09 | +0.08 | +0.09 | +0.07 | +0.16 |
| free_things_only |  | +0.04 | +0.00 | +0.04 | +0.21 | +0.18 | -0.03 | -0.03 |
| special_and_bookable |  | +0.07 | +0.00 | +0.07 | +0.32 | +0.25 | +0.09 | +0.19 |
| little_walking |  | -0.01 | +0.00 | -0.01 | -0.01 | -0.01 | +0.00 | -0.01 |
| loved_but_dear | loved but expensive | +0.03 | +0.14 | +0.18 | +0.19 | +0.24 | -0.06 | -0.01 |
| loved_but_far | loved but distant | +0.00 | +0.21 | +0.20 | +0.26 | +0.28 | +0.05 | +0.04 |
| loved_against_type | loved with low category preference | +0.00 | +0.14 | +0.14 | +0.21 | +0.22 | +0.06 | +0.06 |
| promised_places | must-go vs loved | +0.01 | +0.00 | +0.01 | +0.15 | +0.21 | -0.12 | +0.01 |
| tastes_have_changed | conflicting history | -0.05 | +0.10 | +0.03 | +0.23 | +0.20 | -0.07 | -0.05 |
| hard_to_please | harsh answering style | +0.07 | -0.12 | -0.06 | -0.06 | -0.06 | +0.00 | +0.04 |
| easily_delighted | generous answering style | +0.03 | -0.09 | -0.09 | -0.09 | -0.07 | -0.18 | -0.13 |
| never_been | no history | -0.03 | +0.00 | -0.03 | +0.07 | +0.03 | +0.00 | -0.03 |

## By scenario: Great-or-better places a day, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | base_rest | rec | rec_rest | rec_vc | rec_vc_rest | legacy | legacy_rest |
|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.10 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | +0.00 |
| food_as_occasion |  | -0.07 | -0.07 | -0.13 | -0.13 | -0.13 | -0.07 | -0.13 |
| big_museums |  | +0.00 | -0.20 | -0.07 | -0.40 | -0.33 | +0.07 | +0.00 |
| quiet_history |  | +0.20 | -0.20 | +0.00 | -0.10 | -0.10 | -0.20 | -0.20 |
| modern_art_design |  | -0.10 | +0.00 | -0.10 | +0.00 | -0.20 | +0.00 | -0.10 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.20 | +0.20 |
| long_walkers |  | +0.00 | +0.00 | +0.00 | -0.20 | -0.20 | +0.00 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.10 | +0.10 |
| on_the_water |  | -0.10 | +0.00 | -0.10 | -0.20 | -0.20 | +0.00 | -0.10 |
| active_doers |  | -0.20 | +0.00 | -0.20 | -0.10 | -0.20 | +0.10 | -0.20 |
| anti_famous |  | +0.20 | +0.00 | +0.20 | +0.00 | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | +0.13 | +0.00 | +0.13 | +0.07 | +0.13 | +0.00 | +0.13 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 |
| evening_buzz |  | -0.10 | +0.00 | -0.10 | +0.00 | -0.10 | +0.10 | -0.20 |
| young_children |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 |
| teenagers |  | -0.10 | +0.00 | -0.10 | +0.20 | +0.20 | +0.00 | +0.10 |
| recharge |  | +0.00 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 |
| photographers |  | +0.10 | -0.10 | -0.20 | -0.10 | -0.10 | +0.00 | +0.00 |
| how_things_work |  | -0.10 | +0.00 | +0.00 | -0.10 | -0.10 | +0.10 | +0.00 |
| books_and_music |  | -0.07 | -0.13 | -0.13 | -0.00 | +0.13 | -0.20 | -0.13 |
| slow_weekend_for_two |  | +0.10 | +0.00 | +0.10 | +0.10 | +0.10 | +0.10 | +0.20 |
| free_things_only |  | -0.10 | +0.00 | -0.10 | -0.10 | -0.20 | -0.10 | -0.20 |
| special_and_bookable |  | +0.10 | +0.00 | +0.10 | +0.10 | +0.10 | +0.20 | +0.20 |
| little_walking |  | -0.00 | +0.00 | -0.00 | -0.00 | -0.00 | +0.00 | -0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.20 | +0.20 | +0.30 | +0.30 | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.00 | +0.40 | +0.40 | +0.40 | +0.40 | +0.10 | +0.10 |
| loved_against_type | loved with low category preference | +0.00 | +0.50 | +0.50 | +0.70 | +0.80 | +0.40 | +0.40 |
| promised_places | must-go vs loved | +0.00 | +0.00 | +0.00 | +0.20 | +0.30 | -0.30 | +0.10 |
| tastes_have_changed | conflicting history | +0.00 | +0.20 | +0.20 | +0.40 | +0.40 | -0.10 | +0.00 |
| hard_to_please | harsh answering style | +0.10 | -0.10 | +0.00 | +0.00 | +0.00 | +0.00 | +0.10 |
| easily_delighted | generous answering style | -0.10 | -0.10 | -0.30 | -0.30 | -0.30 | -0.30 | -0.20 |
| never_been | no history | +0.00 | +0.00 | +0.00 | +0.10 | +0.20 | +0.00 | +0.00 |

## By scenario: the model's top four among places never answered about, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | base_rest | rec | rec_rest | rec_vc | rec_vc_rest | legacy | legacy_rest |
|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| food_as_occasion |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| big_museums |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| quiet_history |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| modern_art_design |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| long_walkers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| on_the_water |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| active_doers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| anti_famous |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| young_children |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| teenagers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| recharge |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| photographers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| how_things_work |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| books_and_music |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| slow_weekend_for_two |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| free_things_only |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| special_and_bookable |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| little_walking |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| promised_places | must-go vs loved | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| hard_to_please | harsh answering style | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| easily_delighted | generous answering style | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| never_been | no history | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | base: planned · mean rating of the other places | base_rest: planned · mean rating of the other places | rec: planned · mean rating of the other places | rec_rest: planned · mean rating of the other places | rec_vc: planned · mean rating of the other places | rec_vc_rest: planned · mean rating of the other places | legacy: planned · mean rating of the other places | legacy_rest: planned · mean rating of the other places |
|---|---|---|---|---|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.81 | 2 of 4 · 2.81 | 4 of 4 · 2.82 | 4 of 4 · 2.86 | 4 of 4 · 2.85 | 4 of 4 · 2.91 | 2 of 4 · 2.74 | 2 of 4 · 2.77 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.35 | 1 of 4 · 3.35 | 1 of 4 · 3.39 | 1 of 4 · 3.36 | 1 of 4 · 3.46 | 1 of 4 · 3.48 | 1 of 4 · 3.37 | 1 of 4 · 3.35 |
| loved_against_type (loved with low category preference) | 5 of 5 | 1 of 5 · 3.20 | 1 of 5 · 3.20 | 3 of 5 · 3.30 | 3 of 5 · 3.30 | 4 of 5 · 3.36 | 4 of 5 · 3.38 | 1 of 5 · 3.26 | 1 of 5 · 3.26 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
