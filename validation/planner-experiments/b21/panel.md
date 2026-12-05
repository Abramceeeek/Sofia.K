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

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| dev | 88.8 | 79 of 338 | 0 | 68.8 |
| none | 68.6 | 12 of 340 | 0 | 77.8 |
| legacy | 88.5 | 76 of 338 | 0 | 68.9 |
| place | 88.8 | 80 of 338 | 0 | 68.4 |
| level | 91.1 | 84 of 340 | 0 | 58.4 |
| both | 91.3 | 84 of 340 | 0 | 57.8 |
| both_choice | 85.4 | 53 of 340 | 0 | 55.5 |
| place_choice | 81.5 | 41 of 338 | 0 | 68.4 |
| fill | 88.4 | 79 of 340 | 0 | 69.0 |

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


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| dev | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| dev | balanced | 85 | 4.44 | 2.855 | 1.32 | 1.59 | 3.79 | 66 | 87 |
| dev | full | 45 | 5.71 | 2.797 | 1.63 | 2.33 | 4.00 | 46 | 113 |
| none | relaxed | 30 | 2.33 | 2.572 | 0.35 | 1.22 | 3.06 | 148 | 37 |
| none | balanced | 85 | 4.78 | 2.519 | 0.67 | 2.50 | 3.44 | 69 | 67 |
| none | full | 45 | 5.93 | 2.411 | 0.81 | 3.32 | 3.60 | 48 | 92 |
| legacy | relaxed | 30 | 2.58 | 3.107 | 0.86 | 0.68 | 3.73 | 112 | 58 |
| legacy | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.60 | 3.76 | 66 | 86 |
| legacy | full | 45 | 5.67 | 2.767 | 1.57 | 2.41 | 3.98 | 46 | 114 |
| place | relaxed | 30 | 2.58 | 3.075 | 0.79 | 0.71 | 3.73 | 112 | 58 |
| place | balanced | 85 | 4.47 | 2.870 | 1.36 | 1.58 | 3.78 | 65 | 87 |
| place | full | 45 | 5.76 | 2.790 | 1.62 | 2.37 | 3.99 | 45 | 114 |
| level | relaxed | 30 | 2.55 | 3.095 | 0.89 | 0.70 | 3.78 | 110 | 58 |
| level | balanced | 85 | 4.68 | 2.872 | 1.36 | 1.82 | 3.83 | 51 | 90 |
| level | full | 45 | 5.92 | 2.875 | 1.66 | 2.31 | 4.13 | 38 | 116 |
| both | relaxed | 30 | 2.53 | 3.100 | 0.87 | 0.68 | 3.78 | 111 | 58 |
| both | balanced | 85 | 4.70 | 2.882 | 1.39 | 1.80 | 3.84 | 50 | 90 |
| both | full | 45 | 5.90 | 2.851 | 1.61 | 2.37 | 4.12 | 36 | 116 |
| both_choice | relaxed | 30 | 2.56 | 2.988 | 0.72 | 0.79 | 3.62 | 106 | 53 |
| both_choice | balanced | 85 | 4.83 | 2.837 | 1.29 | 1.94 | 3.78 | 51 | 84 |
| both_choice | full | 45 | 6.04 | 2.789 | 1.61 | 2.54 | 4.03 | 31 | 110 |
| place_choice | relaxed | 30 | 2.63 | 2.985 | 0.64 | 0.78 | 3.57 | 112 | 50 |
| place_choice | balanced | 85 | 4.59 | 2.804 | 1.23 | 1.79 | 3.68 | 65 | 80 |
| place_choice | full | 45 | 5.86 | 2.746 | 1.56 | 2.55 | 3.95 | 46 | 104 |
| fill | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| fill | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.59 | 3.79 | 66 | 86 |
| fill | full | 45 | 5.71 | 2.792 | 1.61 | 2.33 | 4.00 | 47 | 112 |

## Each arm against `dev`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

### `none` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.382 | -0.463 to -0.303 | 0.080 | 0.1 | 27 | 20 | 113 | -1.29 | -1.75 |
| Great or better (4-5), places a day | -0.660 | -0.818 to -0.511 | 0.153 | 0.25 | 18 | 39 | 103 | -2.00 | -3.50 |
| Fine or worse (1-2), places a day | +0.866 | +0.691 to +1.050 | 0.180 | 0.25 | 107 | 31 | 22 | -1.00 | -1.67 |
| The day's best place | -0.427 | -0.537 to -0.319 | 0.109 | 0.25 | 25 | 40 | 95 | -1.50 | -3.00 |
| Places a day | +0.198 | +0.047 to +0.354 | 0.154 | 0.25 | 66 | 44 | 50 | -1.00 | -2.00 |
| Minutes left at the end of the day | +9.053 | -0.691 to +18.897 | 9.794 | 15 | 74 | 47 | 39 | -80.00 | -148.50 |
| NDCG@10 of the model's order | -0.115 | -0.142 to -0.087 | 0.028 | 0.02 | 33 | 9 | 118 | -0.39 | -0.55 |
| Mean rating of its top four | -0.354 | -0.471 to -0.240 | 0.115 | 0.1 | 38 | 23 | 99 | -1.50 | -2.40 |
| NDCG@10, places never answered about | -0.097 | -0.122 to -0.072 | 0.025 | 0.02 | 39 | 9 | 112 | -0.39 | -0.53 |
| Top four, places never answered about | -0.279 | -0.384 to -0.176 | 0.104 | 0.1 | 38 | 27 | 95 | -1.45 | -2.15 |
| Minutes travelled a day | -20.220 | -25.217 to -14.994 | 5.111 | 5 | 21 | 15 | 124 | -60.00 | -78.00 |

### `legacy` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.007 | -0.029 to +0.015 | 0.022 | 0.1 | 18 | 124 | 18 | -0.31 | -0.46 |
| Great or better (4-5), places a day | -0.013 | -0.058 to +0.035 | 0.047 | 0.25 | 13 | 131 | 16 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.027 | -0.029 to +0.082 | 0.056 | 0.25 | 18 | 128 | 14 | -0.50 | -2.00 |
| The day's best place | -0.022 | -0.050 to +0.003 | 0.027 | 0.25 | 4 | 147 | 9 | -0.50 | -1.00 |
| Places a day | -0.007 | -0.046 to +0.032 | 0.039 | 0.25 | 18 | 125 | 17 | -0.50 | -1.00 |
| Minutes left at the end of the day | +0.104 | -2.363 to +2.490 | 2.426 | 15 | 16 | 129 | 15 | -24.00 | -94.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.333 | -1.540 to +0.905 | 1.222 | 5 | 18 | 120 | 22 | -14.33 | -26.00 |

### `place` minus `dev`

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

### `level` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.034 | -0.001 to +0.069 | 0.035 | 0.1 | 54 | 65 | 41 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.047 | -0.017 to +0.114 | 0.065 | 0.25 | 37 | 94 | 29 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.119 | -0.014 to +0.255 | 0.134 | 0.25 | 55 | 54 | 51 | -1.00 | -2.00 |
| The day's best place | +0.066 | +0.016 to +0.117 | 0.051 | 0.25 | 27 | 116 | 17 | -0.50 | -2.00 |
| Places a day | +0.182 | +0.001 to +0.375 | 0.187 | 0.25 | 57 | 53 | 50 | -1.50 | -2.00 |
| Minutes left at the end of the day | -10.394 | -17.624 to -3.598 | 7.013 | 15 | 29 | 77 | 54 | -98.33 | -225.00 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.317 | +0.476 to +4.296 | 1.910 | 5 | 58 | 64 | 38 | -19.00 | -32.00 |

### `both` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.034 | -0.006 to +0.074 | 0.040 | 0.1 | 55 | 62 | 43 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.046 | -0.025 to +0.118 | 0.071 | 0.25 | 38 | 90 | 32 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.122 | -0.011 to +0.257 | 0.134 | 0.25 | 55 | 53 | 52 | -1.00 | -2.00 |
| The day's best place | +0.066 | +0.009 to +0.123 | 0.057 | 0.25 | 29 | 109 | 22 | -0.50 | -2.00 |
| Places a day | +0.183 | +0.010 to +0.370 | 0.180 | 0.25 | 59 | 54 | 47 | -1.50 | -2.00 |
| Minutes left at the end of the day | -10.971 | -18.130 to -4.320 | 6.905 | 15 | 32 | 71 | 57 | -102.50 | -225.00 |
| NDCG@10 of the model's order | +0.029 | +0.017 to +0.041 | 0.012 | 0.02 | 74 | 60 | 26 | -0.13 | -0.19 |
| Mean rating of its top four | +0.127 | +0.068 to +0.190 | 0.061 | 0.1 | 66 | 68 | 26 | -0.75 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.524 | +0.631 to +4.627 | 1.998 | 5 | 58 | 63 | 39 | -22.00 | -32.00 |

### `both_choice` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.029 | -0.079 to +0.022 | 0.050 | 0.1 | 49 | 50 | 61 | -0.52 | -1.00 |
| Great or better (4-5), places a day | -0.035 | -0.134 to +0.065 | 0.099 | 0.25 | 35 | 74 | 51 | -1.00 | -2.00 |
| Fine or worse (1-2), places a day | +0.267 | +0.122 to +0.414 | 0.146 | 0.25 | 73 | 42 | 45 | -1.00 | -2.00 |
| The day's best place | -0.020 | -0.092 to +0.051 | 0.071 | 0.25 | 32 | 91 | 37 | -1.00 | -2.00 |
| Places a day | +0.298 | +0.133 to +0.474 | 0.170 | 0.25 | 71 | 47 | 42 | -1.00 | -2.00 |
| Minutes left at the end of the day | -13.222 | -20.046 to -6.572 | 6.737 | 15 | 33 | 64 | 63 | -102.50 | -243.50 |
| NDCG@10 of the model's order | +0.029 | +0.017 to +0.041 | 0.012 | 0.02 | 74 | 60 | 26 | -0.13 | -0.19 |
| Mean rating of its top four | +0.127 | +0.068 to +0.190 | 0.061 | 0.1 | 66 | 68 | 26 | -0.75 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | -3.377 | -5.900 to -0.760 | 2.570 | 5 | 45 | 38 | 77 | -28.50 | -63.00 |

### `place_choice` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.059 | -0.102 to -0.018 | 0.042 | 0.1 | 30 | 79 | 51 | -0.55 | -1.00 |
| Great or better (4-5), places a day | -0.101 | -0.188 to -0.017 | 0.085 | 0.25 | 22 | 90 | 48 | -1.00 | -1.67 |
| Fine or worse (1-2), places a day | +0.186 | +0.094 to +0.289 | 0.097 | 0.25 | 53 | 87 | 20 | -0.67 | -1.50 |
| The day's best place | -0.103 | -0.167 to -0.047 | 0.060 | 0.25 | 16 | 105 | 39 | -1.00 | -2.00 |
| Places a day | +0.132 | +0.047 to +0.227 | 0.090 | 0.25 | 46 | 92 | 22 | -0.50 | -1.00 |
| Minutes left at the end of the day | -0.365 | -4.410 to +3.277 | 3.844 | 15 | 26 | 102 | 32 | -43.50 | -62.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -7.355 | -9.608 to -5.128 | 2.240 | 5 | 13 | 75 | 72 | -30.33 | -63.00 |

### `fill` minus `dev`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.004 | -0.011 to +0.000 | 0.006 | 0.1 | 0 | 158 | 2 | +0.00 | -0.50 |
| Great or better (4-5), places a day | -0.013 | -0.028 to +0.000 | 0.014 | 0.25 | 0 | 157 | 3 | +0.00 | -1.00 |
| Fine or worse (1-2), places a day | +0.003 | +0.000 to +0.009 | 0.005 | 0.25 | 1 | 159 | 0 | +0.00 | +0.00 |
| The day's best place | +0.000 | +0.000 to +0.000 | 0.000 | 0.25 | 1 | 158 | 1 | +0.00 | -0.50 |
| Places a day | +0.003 | +0.000 to +0.009 | 0.005 | 0.25 | 1 | 159 | 0 | +0.00 | +0.00 |
| Minutes left at the end of the day | +0.234 | +0.000 to +0.647 | 0.323 | 15 | 1 | 159 | 0 | +0.00 | +0.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.419 | -0.941 to +0.000 | 0.470 | 5 | 0 | 157 | 3 | +0.00 | -27.50 |

## What each arm adds and drops, against `dev`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| none | all | 160 | 1052 | 2.44 | 12% | 55% | 977 | 3.03 | 518 | 2.62 |
| none | relaxed | 30 | 107 | 2.47 | 12% | 55% | 124 | 3.09 | 38 | 2.87 |
| none | balanced | 85 | 601 | 2.49 | 12% | 53% | 538 | 3.04 | 259 | 2.67 |
| none | full | 45 | 344 | 2.35 | 11% | 59% | 315 | 2.99 | 221 | 2.51 |
| legacy | all | 160 | 153 | 2.73 | 23% | 44% | 156 | 2.83 | 1339 | 2.90 |
| legacy | relaxed | 30 | 11 | 3.09 | 27% | 18% | 11 | 2.64 | 151 | 3.07 |
| legacy | balanced | 85 | 96 | 2.79 | 25% | 42% | 96 | 2.86 | 701 | 2.93 |
| legacy | full | 45 | 46 | 2.50 | 17% | 54% | 49 | 2.80 | 487 | 2.79 |
| place | all | 160 | 97 | 2.89 | 28% | 39% | 87 | 2.83 | 1408 | 2.89 |
| place | relaxed | 30 | 8 | 2.50 | 12% | 62% | 8 | 2.62 | 154 | 3.06 |
| place | balanced | 85 | 72 | 3.01 | 32% | 33% | 67 | 2.87 | 730 | 2.93 |
| place | full | 45 | 17 | 2.53 | 18% | 53% | 12 | 2.75 | 524 | 2.80 |
| level | all | 160 | 469 | 2.64 | 19% | 49% | 399 | 2.59 | 1096 | 3.00 |
| level | relaxed | 30 | 40 | 3.05 | 35% | 32% | 42 | 2.90 | 120 | 3.08 |
| level | balanced | 85 | 258 | 2.55 | 17% | 54% | 212 | 2.61 | 585 | 3.04 |
| level | full | 45 | 171 | 2.67 | 19% | 46% | 145 | 2.48 | 391 | 2.91 |
| both | all | 160 | 490 | 2.66 | 20% | 48% | 419 | 2.63 | 1076 | 2.99 |
| both | relaxed | 30 | 40 | 3.10 | 35% | 28% | 43 | 2.93 | 119 | 3.08 |
| both | balanced | 85 | 279 | 2.60 | 18% | 51% | 229 | 2.62 | 568 | 3.05 |
| both | full | 45 | 171 | 2.66 | 20% | 47% | 147 | 2.56 | 389 | 2.88 |
| both_choice | all | 160 | 684 | 2.68 | 20% | 46% | 575 | 2.79 | 920 | 2.95 |
| both_choice | relaxed | 30 | 77 | 2.90 | 26% | 38% | 78 | 3.01 | 84 | 3.06 |
| both_choice | balanced | 85 | 382 | 2.67 | 19% | 48% | 309 | 2.82 | 488 | 2.99 |
| both_choice | full | 45 | 225 | 2.63 | 20% | 47% | 188 | 2.67 | 348 | 2.86 |
| place_choice | all | 160 | 436 | 2.71 | 21% | 44% | 392 | 2.92 | 1103 | 2.88 |
| place_choice | relaxed | 30 | 52 | 2.77 | 17% | 42% | 48 | 3.00 | 114 | 3.05 |
| place_choice | balanced | 85 | 236 | 2.77 | 23% | 43% | 210 | 3.00 | 587 | 2.90 |
| place_choice | full | 45 | 148 | 2.60 | 20% | 47% | 134 | 2.78 | 402 | 2.80 |
| fill | all | 160 | 12 | 2.33 | 17% | 50% | 3 | 3.33 | 1492 | 2.89 |
| fill | relaxed | 30 | 0 | – | – | – | 0 | – | 162 | 3.04 |
| fill | balanced | 85 | 4 | 2.25 | 0% | 50% | 3 | 3.33 | 794 | 2.92 |
| fill | full | 45 | 8 | 2.38 | 25% | 50% | 0 | – | 536 | 2.79 |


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
