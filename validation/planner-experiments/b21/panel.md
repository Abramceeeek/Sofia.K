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
| dev | `dev_candidate,det_search` at 100 solutions/s | theirs | 731a1fa | 160/160 | 6 | 609 |
| none | `dev_candidate,det_search` at 100 solutions/s | none | 731a1fa | 160/160 | 0 | 196 |
| legacy | `det_search` at 100 solutions/s | theirs | c7c2b32 | 160/160 | 6 | 1393 |
| place | `dev_candidate,det_search,loved_value` at 100 solutions/s | theirs | 731a1fa | 160/160 | 6 | 609 |
| level | `dev_candidate,det_search,level_free` at 100 solutions/s | theirs | 731a1fa | 160/160 | 0 | 210 |
| both | `dev_candidate,det_search,loved_value,level_free` at 100 solutions/s | theirs | 731a1fa | 160/160 | 0 | 216 |
| both_choice | `dev_candidate,det_search,loved_value,level_free,loved_choice` at 100 solutions/s | theirs | 731a1fa | 160/160 | 0 | 219 |
| place_choice | `dev_candidate,det_search,loved_value,loved_choice` at 100 solutions/s | theirs | c7c2b32 | 160/160 | 6 | 584 |
| fill | `dev_candidate,det_search,fill_fix` at 100 solutions/s | theirs | c7c2b32 | 160/160 | 0 | 221 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| dev | 2.881 | 1.31 | 1.63 | 3.84 | 4.45 | 64% |
| none | 2.499 | 0.65 | 2.49 | 3.41 | 4.65 | 47% |
| legacy | 2.874 | 1.30 | 1.66 | 3.82 | 4.44 | 63% |
| place | 2.886 | 1.32 | 1.64 | 3.83 | 4.48 | 64% |
| level | 2.915 | 1.36 | 1.75 | 3.91 | 4.63 | 64% |
| both | 2.914 | 1.36 | 1.75 | 3.91 | 4.63 | 64% |
| both_choice | 2.852 | 1.27 | 1.89 | 3.82 | 4.75 | 61% |
| place_choice | 2.822 | 1.21 | 1.81 | 3.74 | 4.58 | 61% |
| fill | 2.876 | 1.30 | 1.63 | 3.84 | 4.45 | 64% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| dev | 0.616 | 3.04 | 0.607 | 2.95 |
| none | 0.501 | 2.68 | 0.509 | 2.67 |
| legacy | 0.616 | 3.04 | 0.607 | 2.95 |
| place | 0.633 | 3.12 | 0.607 | 2.95 |
| level | 0.628 | 3.09 | 0.615 | 2.98 |
| both | 0.645 | 3.16 | 0.615 | 2.98 |
| both_choice | 0.645 | 3.16 | 0.615 | 2.98 |
| place_choice | 0.633 | 3.12 | 0.607 | 2.95 |
| fill | 0.616 | 3.04 | 0.607 | 2.95 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden (lower is lighter)

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit |
|---|---|---|---|
| dev | 88.8 | 79 of 338 | 0 |
| none | 68.6 | 12 of 340 | 0 |
| legacy | 88.5 | 76 of 338 | 0 |
| place | 88.8 | 80 of 338 | 0 |
| level | 91.1 | 84 of 340 | 0 |
| both | 91.3 | 84 of 340 | 0 |
| both_choice | 85.4 | 53 of 340 | 0 |
| place_choice | 81.5 | 41 of 338 | 0 |
| fill | 88.4 | 79 of 340 | 0 |

## Constraint compliance and coverage

| Arm | Places planned / asked (meals apart) | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|
| dev | 1495 / 719 | 283 | 24 | 0 | 8/10 | 213/247 | 3.69 |
| none | 1570 / 725 | 303 | 0 | 0 | 7/10 | 0/0 | nan |
| legacy | 1492 / 719 | 275 | 24 | 0 | 7/10 | 216/247 | 3.69 |
| place | 1505 / 719 | 283 | 23 | 0 | 8/10 | 218/247 | 3.69 |
| level | 1565 / 725 | 216 | 34 | 0 | 8/10 | 215/247 | 3.68 |
| both | 1566 / 725 | 219 | 33 | 0 | 8/10 | 224/247 | 3.68 |
| both_choice | 1604 / 725 | 302 | 17 | 0 | 8/10 | 101/247 | 3.85 |
| place_choice | 1539 / 719 | 374 | 15 | 0 | 8/10 | 85/247 | 3.89 |
| fill | 1504 / 725 | 289 | 24 | 0 | 8/10 | 213/247 | 3.69 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| dev | 76 | 3 | 11 | 23 | 40 | 90 | 38 | 3 | 2 |
| none | 10 | 2 | 0 | 5 | 20 | 108 | 160 | 0 | 0 |
| legacy | 75 | 1 | 3 | 23 | 41 | 90 | 38 | 3 | 2 |
| place | 77 | 3 | 10 | 27 | 39 | 87 | 38 | 3 | 2 |
| level | 82 | 2 | 9 | 10 | 4 | 68 | 38 | 3 | 2 |
| both | 82 | 2 | 9 | 15 | 5 | 67 | 37 | 2 | 2 |
| both_choice | 51 | 2 | 8 | 26 | 7 | 66 | 59 | 83 | 2 |
| place_choice | 38 | 3 | 4 | 32 | 44 | 92 | 69 | 95 | 0 |
| fill | 76 | 3 | 11 | 28 | 39 | 92 | 38 | 3 | 2 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.


## Each arm against `dev`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Better / same / worse count travellers beyond the line for that measure.

### `none` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.382 | -0.463 to -0.303 | 0.080 | 0.1 | 27 | 20 | 113 | -1.29 | -1.75 |
| Great or better (4-5), places a day | -0.660 | -0.818 to -0.511 | 0.153 | 0.25 | 18 | 39 | 103 | -2.00 | -3.50 |
| Fine or worse (1-2), places a day | +0.866 | +0.691 to +1.050 | 0.180 | 0.25 | 107 | 31 | 22 | -1.00 | -1.67 |
| The day's best place | -0.427 | -0.537 to -0.319 | 0.109 | 0.25 | 25 | 40 | 95 | -1.50 | -3.00 |
| Places a day | +0.198 | +0.047 to +0.354 | 0.154 | 0.25 | 66 | 44 | 50 | -1.00 | -2.00 |
| NDCG@10 of the model's order | -0.115 | -0.142 to -0.087 | 0.028 | 0.02 | 33 | 9 | 118 | -0.39 | -0.55 |
| Mean rating of its top four | -0.354 | -0.471 to -0.240 | 0.115 | 0.1 | 38 | 23 | 99 | -1.50 | -2.40 |
| NDCG@10, places never answered about | -0.097 | -0.122 to -0.072 | 0.025 | 0.02 | 39 | 9 | 112 | -0.39 | -0.53 |
| Top four, places never answered about | -0.279 | -0.384 to -0.176 | 0.104 | 0.1 | 38 | 27 | 95 | -1.45 | -2.15 |
| Minutes travelled a day | -20.220 | -25.217 to -14.994 | 5.111 | 5 | 21 | 15 | 124 | -60.00 | -78.00 |

### `legacy` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.007 | -0.029 to +0.015 | 0.022 | 0.1 | 18 | 124 | 18 | -0.31 | -0.46 |
| Great or better (4-5), places a day | -0.013 | -0.058 to +0.035 | 0.047 | 0.25 | 13 | 131 | 16 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.027 | -0.029 to +0.082 | 0.056 | 0.25 | 18 | 128 | 14 | -0.50 | -2.00 |
| The day's best place | -0.022 | -0.050 to +0.003 | 0.027 | 0.25 | 4 | 147 | 9 | -0.50 | -1.00 |
| Places a day | -0.007 | -0.046 to +0.032 | 0.039 | 0.25 | 18 | 125 | 17 | -0.50 | -1.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.333 | -1.540 to +0.905 | 1.222 | 5 | 18 | 120 | 22 | -14.33 | -26.00 |

### `place` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.005 | -0.018 to +0.029 | 0.023 | 0.1 | 14 | 133 | 13 | -0.25 | -0.50 |
| Great or better (4-5), places a day | +0.016 | -0.028 to +0.069 | 0.048 | 0.25 | 14 | 134 | 12 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.009 | -0.042 to +0.065 | 0.053 | 0.25 | 13 | 136 | 11 | -0.50 | -1.00 |
| The day's best place | -0.008 | -0.034 to +0.020 | 0.027 | 0.25 | 5 | 148 | 7 | +0.00 | -1.00 |
| Places a day | +0.030 | -0.003 to +0.069 | 0.036 | 0.25 | 16 | 136 | 8 | -0.33 | -1.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.018 | -0.745 to +0.789 | 0.767 | 5 | 11 | 139 | 10 | -10.00 | -24.33 |

### `level` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.034 | -0.001 to +0.069 | 0.035 | 0.1 | 54 | 65 | 41 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.047 | -0.017 to +0.114 | 0.065 | 0.25 | 37 | 94 | 29 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.119 | -0.014 to +0.255 | 0.134 | 0.25 | 55 | 54 | 51 | -1.00 | -2.00 |
| The day's best place | +0.066 | +0.016 to +0.117 | 0.051 | 0.25 | 27 | 116 | 17 | -0.50 | -2.00 |
| Places a day | +0.182 | +0.001 to +0.375 | 0.187 | 0.25 | 57 | 53 | 50 | -1.50 | -2.00 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.317 | +0.476 to +4.296 | 1.910 | 5 | 58 | 64 | 38 | -19.00 | -32.00 |

### `both` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.034 | -0.006 to +0.074 | 0.040 | 0.1 | 55 | 62 | 43 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.046 | -0.025 to +0.118 | 0.071 | 0.25 | 38 | 90 | 32 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.122 | -0.011 to +0.257 | 0.134 | 0.25 | 55 | 53 | 52 | -1.00 | -2.00 |
| The day's best place | +0.066 | +0.009 to +0.123 | 0.057 | 0.25 | 29 | 109 | 22 | -0.50 | -2.00 |
| Places a day | +0.183 | +0.010 to +0.370 | 0.180 | 0.25 | 59 | 54 | 47 | -1.50 | -2.00 |
| NDCG@10 of the model's order | +0.029 | +0.017 to +0.041 | 0.012 | 0.02 | 74 | 60 | 26 | -0.13 | -0.19 |
| Mean rating of its top four | +0.127 | +0.068 to +0.190 | 0.061 | 0.1 | 66 | 68 | 26 | -0.75 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.524 | +0.631 to +4.627 | 1.998 | 5 | 58 | 63 | 39 | -22.00 | -32.00 |

### `both_choice` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.029 | -0.079 to +0.022 | 0.050 | 0.1 | 49 | 50 | 61 | -0.52 | -1.00 |
| Great or better (4-5), places a day | -0.035 | -0.134 to +0.065 | 0.099 | 0.25 | 35 | 74 | 51 | -1.00 | -2.00 |
| Fine or worse (1-2), places a day | +0.267 | +0.122 to +0.414 | 0.146 | 0.25 | 73 | 42 | 45 | -1.00 | -2.00 |
| The day's best place | -0.020 | -0.092 to +0.051 | 0.071 | 0.25 | 32 | 91 | 37 | -1.00 | -2.00 |
| Places a day | +0.298 | +0.133 to +0.474 | 0.170 | 0.25 | 71 | 47 | 42 | -1.00 | -2.00 |
| NDCG@10 of the model's order | +0.029 | +0.017 to +0.041 | 0.012 | 0.02 | 74 | 60 | 26 | -0.13 | -0.19 |
| Mean rating of its top four | +0.127 | +0.068 to +0.190 | 0.061 | 0.1 | 66 | 68 | 26 | -0.75 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | -3.377 | -5.900 to -0.760 | 2.570 | 5 | 45 | 38 | 77 | -28.50 | -63.00 |

### `place_choice` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.059 | -0.102 to -0.018 | 0.042 | 0.1 | 30 | 79 | 51 | -0.55 | -1.00 |
| Great or better (4-5), places a day | -0.101 | -0.188 to -0.017 | 0.085 | 0.25 | 22 | 90 | 48 | -1.00 | -1.67 |
| Fine or worse (1-2), places a day | +0.186 | +0.094 to +0.289 | 0.097 | 0.25 | 53 | 87 | 20 | -0.67 | -1.50 |
| The day's best place | -0.103 | -0.167 to -0.047 | 0.060 | 0.25 | 16 | 105 | 39 | -1.00 | -2.00 |
| Places a day | +0.132 | +0.047 to +0.227 | 0.090 | 0.25 | 46 | 92 | 22 | -0.50 | -1.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -7.355 | -9.608 to -5.128 | 2.240 | 5 | 13 | 75 | 72 | -30.33 | -63.00 |

### `fill` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Better | Same | Worse | 5th percentile | Worst |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.004 | -0.011 to +0.000 | 0.006 | 0.1 | 0 | 158 | 2 | +0.00 | -0.50 |
| Great or better (4-5), places a day | -0.013 | -0.028 to +0.000 | 0.014 | 0.25 | 0 | 157 | 3 | +0.00 | -1.00 |
| Fine or worse (1-2), places a day | +0.003 | +0.000 to +0.009 | 0.005 | 0.25 | 1 | 159 | 0 | +0.00 | +0.00 |
| The day's best place | +0.000 | +0.000 to +0.000 | 0.000 | 0.25 | 1 | 158 | 1 | +0.00 | -0.50 |
| Places a day | +0.003 | +0.000 to +0.009 | 0.005 | 0.25 | 1 | 159 | 0 | +0.00 | +0.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.419 | -0.941 to +0.000 | 0.470 | 5 | 0 | 157 | 3 | +0.00 | -27.50 |


## By scenario: mean rating of planned places, each arm minus `dev`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | none | legacy | place | level | both | both_choice | place_choice | fill |
|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | -0.25 | -0.08 | -0.01 | +0.11 | +0.11 | +0.06 | -0.08 | +0.00 |
| food_as_occasion |  | -0.23 | +0.02 | +0.02 | +0.01 | +0.04 | -0.03 | +0.02 | +0.00 |
| big_museums |  | -0.54 | +0.02 | -0.08 | -0.12 | -0.14 | -0.41 | -0.21 | +0.00 |
| quiet_history |  | -0.23 | -0.10 | -0.09 | -0.10 | -0.15 | -0.10 | -0.16 | +0.00 |
| modern_art_design |  | -0.43 | +0.03 | +0.00 | +0.06 | +0.06 | +0.00 | -0.02 | +0.00 |
| green_and_quiet |  | -0.93 | +0.00 | +0.00 | -0.07 | -0.07 | -0.33 | -0.13 | +0.00 |
| long_walkers |  | -0.57 | +0.00 | +0.00 | +0.11 | +0.11 | +0.04 | -0.05 | +0.00 |
| views_and_skyline |  | -0.48 | +0.05 | +0.00 | +0.14 | +0.09 | -0.04 | -0.02 | +0.00 |
| on_the_water |  | -0.28 | +0.03 | +0.00 | -0.09 | -0.11 | -0.13 | -0.23 | +0.00 |
| active_doers |  | -0.56 | +0.00 | +0.00 | -0.11 | -0.11 | -0.11 | -0.18 | +0.00 |
| anti_famous |  | -0.48 | +0.00 | +0.00 | -0.07 | -0.07 | -0.08 | -0.04 | +0.00 |
| first_time_icons |  | -0.07 | +0.00 | +0.00 | +0.18 | +0.14 | +0.10 | +0.05 | +0.00 |
| shops_and_streets |  | -0.33 | -0.04 | +0.00 | +0.07 | +0.07 | +0.13 | +0.01 | +0.00 |
| evening_buzz |  | -0.43 | +0.02 | +0.00 | +0.04 | +0.04 | +0.00 | +0.00 | -0.05 |
| young_children |  | -0.10 | -0.05 | +0.00 | +0.19 | +0.21 | -0.09 | -0.26 | +0.00 |
| teenagers |  | -0.35 | -0.01 | +0.04 | +0.22 | +0.17 | -0.16 | -0.20 | +0.00 |
| recharge |  | -0.39 | +0.08 | +0.08 | +0.02 | +0.02 | -0.18 | -0.19 | +0.00 |
| photographers |  | -0.80 | +0.01 | -0.09 | +0.13 | -0.06 | +0.05 | -0.30 | +0.00 |
| how_things_work |  | -0.36 | +0.16 | +0.02 | -0.01 | -0.01 | -0.10 | -0.07 | +0.00 |
| books_and_music |  | -0.05 | -0.07 | -0.08 | -0.14 | -0.16 | -0.12 | +0.06 | +0.00 |
| slow_weekend_for_two |  | -0.04 | +0.07 | +0.00 | +0.04 | +0.04 | +0.14 | +0.05 | +0.00 |
| free_things_only |  | -0.15 | -0.03 | +0.00 | +0.13 | +0.13 | +0.10 | +0.06 | +0.00 |
| special_and_bookable |  | -0.26 | +0.00 | +0.00 | -0.09 | -0.09 | -0.05 | +0.05 | -0.09 |
| little_walking |  | -0.63 | +0.00 | +0.00 | -0.07 | -0.05 | -0.23 | -0.12 | +0.00 |
| loved_but_dear | loved but expensive | -0.27 | -0.06 | +0.14 | +0.06 | +0.11 | +0.01 | -0.10 | +0.00 |
| loved_but_far | loved but distant | -0.64 | +0.05 | +0.21 | +0.03 | +0.08 | -0.04 | -0.01 | +0.00 |
| loved_against_type | loved with low category preference | -0.46 | +0.06 | +0.14 | +0.07 | +0.25 | +0.20 | +0.13 | +0.00 |
| promised_places | must-go vs loved | -0.22 | -0.12 | +0.00 | +0.12 | +0.21 | +0.21 | +0.03 | +0.00 |
| tastes_have_changed | conflicting history | +0.04 | -0.07 | +0.10 | +0.09 | +0.22 | +0.29 | +0.23 | +0.00 |
| hard_to_please | harsh answering style | -0.82 | +0.00 | -0.12 | +0.16 | +0.14 | +0.08 | -0.19 | +0.00 |
| easily_delighted | generous answering style | -0.63 | -0.18 | -0.09 | +0.08 | -0.04 | -0.02 | -0.02 | +0.00 |
| never_been | no history | -0.31 | +0.00 | +0.00 | -0.11 | -0.11 | -0.11 | +0.00 | +0.00 |

## By scenario: Great-or-better places a day, each arm minus `dev`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | none | legacy | place | level | both | both_choice | place_choice | fill |
|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | -0.40 | -0.10 | +0.00 | +0.10 | +0.10 | +0.00 | -0.10 | +0.00 |
| food_as_occasion |  | -0.13 | -0.07 | -0.07 | +0.00 | +0.00 | -0.13 | -0.07 | +0.00 |
| big_museums |  | -1.13 | +0.07 | -0.20 | -0.13 | -0.13 | -0.80 | -0.67 | +0.00 |
| quiet_history |  | -0.40 | -0.20 | -0.20 | -0.10 | -0.20 | -0.10 | -0.30 | +0.00 |
| modern_art_design |  | -1.00 | +0.00 | +0.00 | +0.20 | +0.20 | -0.10 | -0.20 | +0.00 |
| green_and_quiet |  | -0.80 | +0.20 | +0.00 | -0.20 | -0.20 | -0.60 | -0.20 | +0.00 |
| long_walkers |  | -0.90 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| views_and_skyline |  | -0.90 | +0.10 | +0.00 | +0.00 | -0.10 | -0.20 | -0.10 | +0.00 |
| on_the_water |  | -0.30 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | -0.40 | +0.00 |
| active_doers |  | -0.90 | +0.00 | +0.00 | -0.20 | -0.20 | -0.20 | -0.30 | -0.10 |
| anti_famous |  | -0.80 | +0.00 | +0.00 | +0.20 | +0.20 | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | -0.07 | +0.00 | +0.00 | +0.33 | +0.27 | +0.13 | +0.13 | +0.00 |
| shops_and_streets |  | -0.70 | -0.10 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| evening_buzz |  | -1.60 | +0.00 | +0.00 | -0.30 | -0.30 | -0.30 | +0.10 | -0.10 |
| young_children |  | -0.40 | -0.10 | +0.00 | +0.00 | +0.00 | -0.40 | -0.40 | +0.00 |
| teenagers |  | -0.50 | +0.00 | +0.00 | +0.20 | +0.10 | -0.20 | -0.40 | +0.00 |
| recharge |  | -0.40 | +0.10 | +0.10 | +0.40 | +0.40 | +0.10 | -0.30 | +0.00 |
| photographers |  | -1.70 | +0.00 | -0.10 | +0.40 | +0.00 | +0.10 | -0.50 | +0.00 |
| how_things_work |  | -0.70 | +0.10 | +0.00 | -0.10 | -0.10 | -0.20 | -0.20 | +0.00 |
| books_and_music |  | +0.07 | -0.20 | -0.13 | +0.07 | +0.20 | +0.33 | +0.47 | +0.00 |
| slow_weekend_for_two |  | +0.00 | +0.10 | +0.00 | +0.00 | +0.00 | +0.10 | +0.00 | +0.00 |
| free_things_only |  | -0.70 | -0.10 | +0.00 | -0.10 | -0.10 | +0.10 | -0.20 | +0.00 |
| special_and_bookable |  | -0.50 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | -0.20 |
| little_walking |  | -0.87 | +0.00 | +0.00 | -0.07 | -0.07 | -0.27 | -0.20 | +0.00 |
| loved_but_dear | loved but expensive | -0.60 | +0.00 | +0.20 | -0.10 | +0.00 | -0.20 | -0.10 | +0.00 |
| loved_but_far | loved but distant | -1.20 | +0.10 | +0.40 | +0.20 | +0.30 | +0.00 | +0.10 | +0.00 |
| loved_against_type | loved with low category preference | -0.70 | +0.40 | +0.50 | +0.10 | +0.50 | +0.40 | +0.40 | +0.00 |
| promised_places | must-go vs loved | -0.50 | -0.30 | +0.00 | +0.30 | +0.40 | +0.40 | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.10 | -0.10 | +0.20 | +0.20 | +0.40 | +0.60 | +0.30 | +0.00 |
| hard_to_please | harsh answering style | -0.50 | +0.00 | -0.10 | +0.40 | +0.30 | +0.30 | -0.20 | +0.00 |
| easily_delighted | generous answering style | -1.50 | -0.30 | -0.10 | +0.10 | -0.10 | +0.40 | +0.20 | +0.00 |
| never_been | no history | -0.50 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | +0.00 |

## By scenario: the model's top four among places never answered about, each arm minus `dev`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | none | legacy | place | level | both | both_choice | place_choice | fill |
|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | -0.21 | +0.00 | +0.00 | +0.30 | +0.30 | +0.30 | +0.00 | +0.00 |
| food_as_occasion |  | +0.04 | +0.00 | +0.00 | +0.04 | +0.04 | +0.04 | +0.00 | +0.00 |
| big_museums |  | -0.74 | +0.00 | +0.00 | -0.17 | -0.17 | -0.17 | +0.00 | +0.00 |
| quiet_history |  | +0.17 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | +0.00 |
| modern_art_design |  | -0.31 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| green_and_quiet |  | -0.69 | +0.00 | +0.00 | -0.21 | -0.21 | -0.21 | +0.00 | +0.00 |
| long_walkers |  | -0.01 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| views_and_skyline |  | -0.12 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | +0.00 |
| on_the_water |  | +0.08 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| active_doers |  | -0.21 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| anti_famous |  | -0.52 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | +0.05 | +0.00 | +0.00 | +0.07 | +0.07 | +0.07 | +0.00 | +0.00 |
| shops_and_streets |  | -0.65 | +0.00 | +0.00 | +0.25 | +0.25 | +0.25 | +0.00 | +0.00 |
| evening_buzz |  | -0.29 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| young_children |  | -0.15 | +0.00 | +0.00 | +0.20 | +0.20 | +0.20 | +0.00 | +0.00 |
| teenagers |  | -0.48 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| recharge |  | -0.30 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | +0.00 | +0.00 |
| photographers |  | -0.60 | +0.00 | +0.00 | +0.10 | +0.10 | +0.10 | +0.00 | +0.00 |
| how_things_work |  | -0.66 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | +0.00 | +0.00 |
| books_and_music |  | -0.05 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| slow_weekend_for_two |  | +0.36 | +0.00 | +0.00 | +0.28 | +0.28 | +0.28 | +0.00 | +0.00 |
| free_things_only |  | -0.32 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| special_and_bookable |  | +0.04 | +0.00 | +0.00 | +0.25 | +0.25 | +0.25 | +0.00 | +0.00 |
| little_walking |  | -0.90 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | +0.00 |
| loved_but_dear | loved but expensive | -0.33 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | +0.00 | +0.00 |
| loved_but_far | loved but distant | -0.63 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| loved_against_type | loved with low category preference | -0.47 | +0.00 | +0.00 | +0.15 | +0.15 | +0.15 | +0.00 | +0.00 |
| promised_places | must-go vs loved | -0.12 | +0.00 | +0.00 | +0.20 | +0.20 | +0.20 | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.05 | +0.00 | +0.00 | -0.15 | -0.15 | -0.15 | +0.00 | +0.00 |
| hard_to_please | harsh answering style | -0.54 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.00 | +0.00 |
| easily_delighted | generous answering style | -0.14 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| never_been | no history | -0.26 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | dev: planned · mean rating of the other places | none: planned · mean rating of the other places | legacy: planned · mean rating of the other places | place: planned · mean rating of the other places | level: planned · mean rating of the other places | both: planned · mean rating of the other places | both_choice: planned · mean rating of the other places | place_choice: planned · mean rating of the other places | fill: planned · mean rating of the other places |
|---|---|---|---|---|---|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.81 | 0 of 4 · 2.73 | 2 of 4 · 2.74 | 4 of 4 · 2.82 | 2 of 4 · 2.85 | 4 of 4 · 2.78 | 2 of 4 · 2.81 | 2 of 4 · 2.68 | 2 of 4 · 2.81 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.35 | 0 of 4 · 2.88 | 1 of 4 · 3.37 | 1 of 4 · 3.39 | 1 of 4 · 3.24 | 1 of 4 · 3.20 | 0 of 4 · 3.11 | 0 of 4 · 3.17 | 1 of 4 · 3.35 |
| loved_against_type (loved with low category preference) | 5 of 5 | 1 of 5 · 3.20 | 0 of 5 · 2.78 | 1 of 5 · 3.26 | 3 of 5 · 3.30 | 1 of 5 · 3.28 | 3 of 5 · 3.41 | 4 of 5 · 3.33 | 4 of 5 · 3.26 | 1 of 5 · 3.20 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
