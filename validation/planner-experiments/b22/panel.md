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
| base | `dev_candidate,det_search,fill_fix` at 100 solutions/s | theirs | f848d5e | 160/160 | 0 | 214 |
| vc_065 | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs | f848d5e | 160/160 | 0 | 281 |
| vc_050 | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.5 | theirs | f848d5e | 160/160 | 0 | 290 |
| vc_057 | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.57 | theirs | 1f86be9 | 160/160 | 0 | 287 |
| vc_075 | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.75 | theirs | 1f86be9 | 160/160 | 0 | 283 |
| vc_085 | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.85 | theirs | 1f86be9 | 160/160 | 0 | 303 |
| rec | `dev_candidate,det_search,fill_fix,loved_value` at 100 solutions/s | theirs | 1f86be9 | 160/160 | 0 | 206 |
| rec_vc | `dev_candidate,det_search,fill_fix,loved_value,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs | 1f86be9 | 160/160 | 0 | 270 |
| lvl | `dev_candidate,det_search,fill_fix,level_free` at 100 solutions/s | theirs | 1f86be9 | 160/160 | 0 | 199 |
| lvl_vc | `dev_candidate,det_search,fill_fix,level_free,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs | 1f86be9 | 160/160 | 0 | 208 |
| lvl_top13 | `dev_candidate,det_search,fill_fix,level_free,extra_top` at 100 solutions/s; extras among the best 13 | theirs | 1f86be9 | 160/160 | 0 | 209 |
| lvl_vc_top13 | `dev_candidate,det_search,fill_fix,level_free,value_choice,extra_top` at 100 solutions/s; an extra place needs a chance of Good of 0.65; extras among the best 13 | theirs | 1f86be9 | 160/160 | 0 | 218 |
| lvl_top20 | `dev_candidate,det_search,fill_fix,level_free,extra_top` at 100 solutions/s; extras among the best 20 | theirs | 1f86be9 | 160/160 | 0 | 201 |
| top13 | `dev_candidate,det_search,fill_fix,extra_top` at 100 solutions/s; extras among the best 13 | theirs | 1f86be9 | 160/160 | 0 | 213 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| base | 2.876 | 1.30 | 1.63 | 3.84 | 4.45 | 64% |
| vc_065 | 2.919 | 1.27 | 1.50 | 3.83 | 4.17 | 65% |
| vc_050 | 2.891 | 1.30 | 1.63 | 3.86 | 4.49 | 64% |
| vc_057 | 2.899 | 1.29 | 1.60 | 3.85 | 4.41 | 64% |
| vc_075 | 2.936 | 1.21 | 1.32 | 3.81 | 3.77 | 65% |
| vc_085 | 2.944 | 1.18 | 1.22 | 3.79 | 3.54 | 66% |
| rec | 2.881 | 1.31 | 1.64 | 3.83 | 4.48 | 64% |
| rec_vc | 2.937 | 1.33 | 1.49 | 3.84 | 4.20 | 65% |
| lvl | 2.915 | 1.36 | 1.75 | 3.91 | 4.63 | 64% |
| lvl_vc | 2.935 | 1.25 | 1.51 | 3.82 | 4.05 | 64% |
| lvl_top13 | 2.916 | 1.33 | 1.71 | 3.89 | 4.50 | 64% |
| lvl_vc_top13 | 2.939 | 1.25 | 1.49 | 3.82 | 4.04 | 65% |
| lvl_top20 | 2.914 | 1.34 | 1.75 | 3.90 | 4.59 | 64% |
| top13 | 2.885 | 1.30 | 1.61 | 3.84 | 4.40 | 64% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| base | 0.616 | 3.04 | 0.607 | 2.95 |
| vc_065 | 0.616 | 3.04 | 0.607 | 2.95 |
| vc_050 | 0.616 | 3.04 | 0.607 | 2.95 |
| vc_057 | 0.616 | 3.04 | 0.607 | 2.95 |
| vc_075 | 0.616 | 3.04 | 0.607 | 2.95 |
| vc_085 | 0.616 | 3.04 | 0.607 | 2.95 |
| rec | 0.633 | 3.12 | 0.607 | 2.95 |
| rec_vc | 0.633 | 3.12 | 0.607 | 2.95 |
| lvl | 0.628 | 3.09 | 0.615 | 2.98 |
| lvl_vc | 0.628 | 3.09 | 0.615 | 2.98 |
| lvl_top13 | 0.628 | 3.09 | 0.615 | 2.98 |
| lvl_vc_top13 | 0.628 | 3.09 | 0.615 | 2.98 |
| lvl_top20 | 0.628 | 3.09 | 0.615 | 2.98 |
| top13 | 0.616 | 3.04 | 0.607 | 2.95 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| base | 88.4 | 79 of 340 | 0 | 69.0 |
| vc_065 | 84.0 | 63 of 340 | 0 | 87.1 |
| vc_050 | 88.6 | 80 of 340 | 0 | 72.4 |
| vc_057 | 87.5 | 75 of 340 | 0 | 75.2 |
| vc_075 | 79.7 | 46 of 340 | 0 | 104.4 |
| vc_085 | 77.0 | 39 of 340 | 0 | 113.5 |
| rec | 88.4 | 80 of 340 | 0 | 68.7 |
| rec_vc | 84.4 | 65 of 340 | 0 | 86.0 |
| lvl | 91.1 | 84 of 340 | 0 | 58.4 |
| lvl_vc | 81.8 | 53 of 340 | 0 | 93.9 |
| lvl_top13 | 89.5 | 75 of 340 | 0 | 64.7 |
| lvl_vc_top13 | 81.9 | 54 of 340 | 0 | 94.5 |
| lvl_top20 | 90.4 | 80 of 340 | 0 | 60.5 |
| top13 | 88.4 | 83 of 340 | 0 | 71.3 |

## Constraint compliance and coverage

| Arm | Main places planned / asked | Days short of the places asked | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|---|
| base | 1286 / 1065 | 39 of 340 | 289 | 24 | 0 | 8/10 | 213/247 | 3.69 |
| vc_065 | 1237 / 1065 | 6 of 340 | 295 | 19 | 0 | 7/10 | 216/247 | 3.69 |
| vc_050 | 1328 / 1065 | 6 of 340 | 279 | 25 | 0 | 7/10 | 216/247 | 3.69 |
| vc_057 | 1308 / 1065 | 6 of 340 | 281 | 24 | 0 | 7/10 | 216/247 | 3.69 |
| vc_075 | 1130 / 1065 | 6 of 340 | 321 | 16 | 0 | 8/10 | 214/247 | 3.68 |
| vc_085 | 1065 / 1065 | 6 of 340 | 337 | 12 | 0 | 8/10 | 213/247 | 3.69 |
| rec | 1299 / 1065 | 38 of 340 | 289 | 23 | 0 | 8/10 | 218/247 | 3.69 |
| rec_vc | 1244 / 1065 | 7 of 340 | 294 | 17 | 0 | 7/10 | 222/247 | 3.68 |
| lvl | 1410 / 1065 | 4 of 340 | 216 | 34 | 0 | 8/10 | 215/247 | 3.68 |
| lvl_vc | 1230 / 1065 | 0 of 340 | 273 | 22 | 0 | 8/10 | 214/247 | 3.69 |
| lvl_top13 | 1368 / 1065 | 7 of 340 | 232 | 30 | 0 | 8/10 | 216/247 | 3.68 |
| lvl_vc_top13 | 1230 / 1065 | 0 of 340 | 281 | 19 | 0 | 8/10 | 214/247 | 3.69 |
| lvl_top20 | 1395 / 1065 | 5 of 340 | 221 | 33 | 0 | 8/10 | 215/247 | 3.68 |
| top13 | 1266 / 1065 | 39 of 340 | 301 | 19 | 0 | 8/10 | 213/247 | 3.69 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| base | 76 | 3 | 11 | 28 | 39 | 92 | 38 | 3 | 2 |
| vc_065 | 61 | 2 | 4 | 30 | 6 | 154 | 37 | 2 | 1 |
| vc_050 | 77 | 3 | 9 | 32 | 6 | 115 | 37 | 2 | 1 |
| vc_057 | 73 | 2 | 9 | 32 | 6 | 121 | 37 | 2 | 1 |
| vc_075 | 44 | 2 | 7 | 31 | 6 | 192 | 37 | 2 | 2 |
| vc_085 | 38 | 1 | 7 | 28 | 6 | 215 | 38 | 3 | 2 |
| rec | 77 | 3 | 10 | 32 | 38 | 89 | 38 | 3 | 2 |
| rec_vc | 63 | 2 | 4 | 33 | 7 | 147 | 37 | 2 | 1 |
| lvl | 82 | 2 | 9 | 10 | 4 | 68 | 38 | 3 | 2 |
| lvl_vc | 51 | 2 | 9 | 9 | 0 | 162 | 37 | 3 | 2 |
| lvl_top13 | 73 | 2 | 6 | 15 | 7 | 87 | 38 | 3 | 3 |
| lvl_vc_top13 | 53 | 1 | 9 | 11 | 0 | 166 | 37 | 3 | 2 |
| lvl_top20 | 78 | 2 | 10 | 10 | 5 | 75 | 38 | 3 | 2 |
| top13 | 81 | 2 | 11 | 29 | 39 | 99 | 38 | 3 | 1 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.

A main place is a planned stop that is not a meal (a slot, or a food card planned as the lunch or dinner), a coffee, the person's own time or a seated rest; the number asked is each day's own (their places a day; lunch is extra). A day is short when it holds fewer main places than that, a day with nothing planned included. The experience measures above count every card with a hidden rating, a food card planned as the meal included.


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| base | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| base | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.59 | 3.79 | 66 | 86 |
| base | full | 45 | 5.71 | 2.792 | 1.61 | 2.33 | 4.00 | 47 | 112 |
| vc_065 | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_065 | balanced | 85 | 4.15 | 2.886 | 1.28 | 1.52 | 3.78 | 89 | 82 |
| vc_065 | full | 45 | 5.26 | 2.868 | 1.54 | 2.01 | 3.97 | 73 | 105 |
| vc_050 | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_050 | balanced | 85 | 4.54 | 2.843 | 1.30 | 1.68 | 3.79 | 70 | 87 |
| vc_050 | full | 45 | 5.66 | 2.850 | 1.61 | 2.16 | 4.04 | 57 | 111 |
| vc_057 | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_057 | balanced | 85 | 4.45 | 2.851 | 1.30 | 1.65 | 3.79 | 74 | 85 |
| vc_057 | full | 45 | 5.57 | 2.861 | 1.60 | 2.11 | 4.02 | 60 | 110 |
| vc_075 | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_075 | balanced | 85 | 3.70 | 2.901 | 1.19 | 1.33 | 3.76 | 109 | 76 |
| vc_075 | full | 45 | 4.70 | 2.900 | 1.50 | 1.73 | 3.94 | 98 | 99 |
| vc_085 | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_085 | balanced | 85 | 3.42 | 2.909 | 1.16 | 1.20 | 3.74 | 120 | 73 |
| vc_085 | full | 45 | 4.40 | 2.912 | 1.46 | 1.60 | 3.90 | 109 | 97 |
| rec | relaxed | 30 | 2.58 | 3.075 | 0.79 | 0.71 | 3.73 | 112 | 58 |
| rec | balanced | 85 | 4.47 | 2.865 | 1.35 | 1.58 | 3.78 | 65 | 86 |
| rec | full | 45 | 5.76 | 2.785 | 1.60 | 2.37 | 3.99 | 46 | 113 |
| rec_vc | relaxed | 30 | 2.58 | 3.084 | 0.81 | 0.72 | 3.78 | 103 | 59 |
| rec_vc | balanced | 85 | 4.21 | 2.919 | 1.38 | 1.50 | 3.80 | 85 | 83 |
| rec_vc | full | 45 | 5.26 | 2.873 | 1.56 | 1.97 | 3.97 | 76 | 105 |
| lvl | relaxed | 30 | 2.55 | 3.095 | 0.89 | 0.70 | 3.78 | 110 | 58 |
| lvl | balanced | 85 | 4.68 | 2.872 | 1.36 | 1.82 | 3.83 | 51 | 90 |
| lvl | full | 45 | 5.92 | 2.875 | 1.66 | 2.31 | 4.13 | 38 | 116 |
| lvl_vc | relaxed | 30 | 2.55 | 3.074 | 0.85 | 0.71 | 3.75 | 110 | 58 |
| lvl_vc | balanced | 85 | 4.00 | 2.913 | 1.26 | 1.51 | 3.74 | 92 | 79 |
| lvl_vc | full | 45 | 5.13 | 2.883 | 1.50 | 2.03 | 4.00 | 86 | 103 |
| lvl_top13 | relaxed | 30 | 2.55 | 3.095 | 0.89 | 0.70 | 3.78 | 110 | 58 |
| lvl_top13 | balanced | 85 | 4.56 | 2.884 | 1.35 | 1.76 | 3.82 | 56 | 88 |
| lvl_top13 | full | 45 | 5.67 | 2.857 | 1.59 | 2.27 | 4.11 | 50 | 113 |
| lvl_vc_top13 | relaxed | 30 | 2.55 | 3.074 | 0.85 | 0.71 | 3.75 | 110 | 58 |
| lvl_vc_top13 | balanced | 85 | 4.01 | 2.918 | 1.26 | 1.49 | 3.75 | 92 | 79 |
| lvl_vc_top13 | full | 45 | 5.11 | 2.889 | 1.51 | 2.01 | 4.01 | 89 | 103 |
| lvl_top20 | relaxed | 30 | 2.55 | 3.095 | 0.89 | 0.70 | 3.78 | 110 | 58 |
| lvl_top20 | balanced | 85 | 4.65 | 2.871 | 1.35 | 1.83 | 3.84 | 53 | 89 |
| lvl_top20 | full | 45 | 5.83 | 2.876 | 1.62 | 2.30 | 4.11 | 42 | 115 |
| top13 | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| top13 | balanced | 85 | 4.39 | 2.854 | 1.28 | 1.58 | 3.78 | 69 | 86 |
| top13 | full | 45 | 5.61 | 2.813 | 1.65 | 2.29 | 4.04 | 51 | 112 |

## Each arm against `base`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

### `vc_065` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.042 | +0.006 to +0.078 | 0.036 | 0.1 | 54 | 79 | 27 | -0.25 | -0.64 |
| Great or better (4-5), places a day | -0.031 | -0.082 to +0.017 | 0.049 | 0.25 | 20 | 112 | 28 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.128 | -0.227 to -0.031 | 0.098 | 0.25 | 23 | 89 | 48 | -1.00 | -2.50 |
| The day's best place | -0.007 | -0.055 to +0.032 | 0.044 | 0.25 | 20 | 121 | 19 | -0.50 | -1.50 |
| Places a day | -0.282 | -0.386 to -0.188 | 0.099 | 0.25 | 19 | 75 | 66 | -1.50 | -2.50 |
| Minutes left at the end of the day | +18.094 | +10.570 to +25.668 | 7.549 | 15 | 64 | 79 | 17 | -26.00 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -4.375 | -6.665 to -2.190 | 2.237 | 5 | 22 | 82 | 56 | -29.00 | -44.50 |

### `vc_050` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.015 | -0.018 to +0.048 | 0.033 | 0.1 | 38 | 90 | 32 | -0.32 | -0.54 |
| Great or better (4-5), places a day | +0.001 | -0.038 to +0.040 | 0.039 | 0.25 | 23 | 116 | 21 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | +0.000 | -0.089 to +0.095 | 0.092 | 0.25 | 35 | 93 | 32 | -1.00 | -2.50 |
| The day's best place | +0.016 | -0.035 to +0.066 | 0.051 | 0.25 | 19 | 128 | 13 | -0.50 | -1.50 |
| Places a day | +0.034 | -0.027 to +0.102 | 0.065 | 0.25 | 45 | 84 | 31 | -1.00 | -2.00 |
| Minutes left at the end of the day | +3.423 | -0.976 to +7.460 | 4.218 | 15 | 37 | 94 | 29 | -33.67 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +0.182 | -1.462 to +1.703 | 1.583 | 5 | 37 | 94 | 29 | -20.50 | -26.50 |

### `vc_057` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.022 | -0.012 to +0.055 | 0.034 | 0.1 | 42 | 88 | 30 | -0.32 | -0.57 |
| Great or better (4-5), places a day | -0.004 | -0.044 to +0.035 | 0.040 | 0.25 | 22 | 116 | 22 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.032 | -0.128 to +0.062 | 0.095 | 0.25 | 34 | 89 | 37 | -1.00 | -2.50 |
| The day's best place | +0.014 | -0.037 to +0.056 | 0.047 | 0.25 | 20 | 126 | 14 | -0.50 | -1.50 |
| Places a day | -0.037 | -0.103 to +0.031 | 0.067 | 0.25 | 37 | 86 | 37 | -1.00 | -2.00 |
| Minutes left at the end of the day | +6.182 | +1.204 to +10.881 | 4.839 | 15 | 42 | 93 | 25 | -33.67 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.873 | -2.640 to +0.749 | 1.694 | 5 | 35 | 89 | 36 | -24.33 | -29.00 |

### `vc_075` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.060 | +0.021 to +0.099 | 0.039 | 0.1 | 62 | 71 | 27 | -0.31 | -0.64 |
| Great or better (4-5), places a day | -0.086 | -0.141 to -0.035 | 0.053 | 0.25 | 20 | 96 | 44 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.307 | -0.436 to -0.191 | 0.123 | 0.25 | 18 | 70 | 72 | -1.50 | -3.00 |
| The day's best place | -0.026 | -0.078 to +0.020 | 0.049 | 0.25 | 20 | 115 | 25 | -0.67 | -1.50 |
| Places a day | -0.680 | -0.847 to -0.515 | 0.166 | 0.25 | 7 | 57 | 96 | -2.00 | -3.00 |
| Minutes left at the end of the day | +35.362 | +24.326 to +46.538 | 11.106 | 15 | 90 | 59 | 11 | -19.50 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -8.725 | -11.676 to -5.765 | 2.956 | 5 | 17 | 64 | 79 | -35.50 | -50.00 |

### `vc_085` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.067 | +0.020 to +0.113 | 0.046 | 0.1 | 68 | 67 | 25 | -0.33 | -0.64 |
| Great or better (4-5), places a day | -0.117 | -0.186 to -0.052 | 0.067 | 0.25 | 16 | 99 | 45 | -0.67 | -2.00 |
| Fine or worse (1-2), places a day | -0.410 | -0.548 to -0.284 | 0.132 | 0.25 | 13 | 65 | 82 | -1.50 | -3.00 |
| The day's best place | -0.049 | -0.108 to +0.004 | 0.056 | 0.25 | 18 | 112 | 30 | -0.67 | -1.50 |
| Places a day | -0.910 | -1.109 to -0.701 | 0.204 | 0.25 | 1 | 48 | 111 | -2.50 | -3.50 |
| Minutes left at the end of the day | +44.459 | +31.181 to +57.385 | 13.102 | 15 | 102 | 48 | 10 | -18.00 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -11.354 | -14.486 to -8.067 | 3.210 | 5 | 12 | 58 | 90 | -40.50 | -56.50 |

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

### `lvl` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.038 | +0.004 to +0.073 | 0.035 | 0.1 | 54 | 66 | 40 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.059 | -0.000 to +0.123 | 0.061 | 0.25 | 38 | 96 | 26 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.116 | -0.017 to +0.251 | 0.134 | 0.25 | 55 | 54 | 51 | -1.00 | -2.00 |
| The day's best place | +0.066 | +0.016 to +0.117 | 0.051 | 0.25 | 27 | 116 | 17 | -0.50 | -2.00 |
| Places a day | +0.179 | +0.000 to +0.370 | 0.185 | 0.25 | 57 | 53 | 50 | -1.50 | -2.00 |
| Minutes left at the end of the day | -10.628 | -17.806 to -3.826 | 6.990 | 15 | 29 | 77 | 54 | -101.50 | -225.00 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.735 | +0.778 to +4.888 | 2.055 | 5 | 59 | 64 | 37 | -19.00 | -32.00 |

### `lvl_vc` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.058 | +0.025 to +0.092 | 0.034 | 0.1 | 63 | 60 | 37 | -0.38 | -1.00 |
| Great or better (4-5), places a day | -0.048 | -0.116 to +0.020 | 0.068 | 0.25 | 33 | 83 | 44 | -1.00 | -2.00 |
| Fine or worse (1-2), places a day | -0.126 | -0.256 to -0.004 | 0.126 | 0.25 | 44 | 48 | 68 | -1.50 | -3.00 |
| The day's best place | -0.025 | -0.073 to +0.025 | 0.049 | 0.25 | 20 | 110 | 30 | -0.50 | -2.00 |
| Places a day | -0.404 | -0.600 to -0.206 | 0.197 | 0.25 | 35 | 41 | 84 | -2.50 | -3.00 |
| Minutes left at the end of the day | +24.897 | +14.054 to +35.790 | 10.868 | 15 | 84 | 52 | 24 | -60.00 | -150.50 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | -6.583 | -9.223 to -3.985 | 2.619 | 5 | 31 | 53 | 76 | -34.50 | -54.50 |

### `lvl_top13` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.039 | +0.005 to +0.073 | 0.034 | 0.1 | 53 | 69 | 38 | -0.33 | -1.00 |
| Great or better (4-5), places a day | +0.036 | -0.032 to +0.106 | 0.069 | 0.25 | 38 | 90 | 32 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.074 | -0.055 to +0.206 | 0.131 | 0.25 | 51 | 55 | 54 | -1.00 | -2.00 |
| The day's best place | +0.050 | -0.005 to +0.106 | 0.056 | 0.25 | 27 | 113 | 20 | -0.50 | -2.00 |
| Places a day | +0.045 | -0.125 to +0.224 | 0.174 | 0.25 | 46 | 53 | 61 | -1.50 | -2.00 |
| Minutes left at the end of the day | -4.334 | -11.860 to +2.668 | 7.264 | 15 | 45 | 75 | 40 | -101.50 | -225.00 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +1.090 | -0.619 to +2.922 | 1.770 | 5 | 51 | 63 | 46 | -19.00 | -32.00 |

### `lvl_vc_top13` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.063 | +0.029 to +0.097 | 0.034 | 0.1 | 66 | 57 | 37 | -0.37 | -1.00 |
| Great or better (4-5), places a day | -0.045 | -0.113 to +0.023 | 0.068 | 0.25 | 34 | 82 | 44 | -1.00 | -2.00 |
| Fine or worse (1-2), places a day | -0.139 | -0.270 to -0.016 | 0.127 | 0.25 | 43 | 47 | 70 | -1.50 | -3.00 |
| The day's best place | -0.019 | -0.068 to +0.030 | 0.049 | 0.25 | 21 | 110 | 29 | -0.50 | -2.00 |
| Places a day | -0.406 | -0.603 to -0.210 | 0.196 | 0.25 | 32 | 46 | 82 | -2.50 | -3.00 |
| Minutes left at the end of the day | +25.529 | +15.064 to +36.100 | 10.518 | 15 | 87 | 50 | 23 | -60.00 | -150.50 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | -6.518 | -9.229 to -3.960 | 2.634 | 5 | 32 | 53 | 75 | -35.50 | -54.50 |

### `lvl_top20` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.038 | +0.003 to +0.072 | 0.034 | 0.1 | 54 | 66 | 40 | -0.38 | -1.00 |
| Great or better (4-5), places a day | +0.041 | -0.022 to +0.106 | 0.064 | 0.25 | 35 | 97 | 28 | -0.50 | -2.00 |
| Fine or worse (1-2), places a day | +0.116 | -0.017 to +0.250 | 0.133 | 0.25 | 56 | 52 | 52 | -1.00 | -2.00 |
| The day's best place | +0.062 | +0.015 to +0.111 | 0.048 | 0.25 | 28 | 114 | 18 | -0.50 | -2.00 |
| Places a day | +0.139 | -0.042 to +0.331 | 0.186 | 0.25 | 55 | 51 | 54 | -1.50 | -2.50 |
| Minutes left at the end of the day | -8.466 | -15.731 to -1.690 | 7.021 | 15 | 33 | 80 | 47 | -101.50 | -225.00 |
| NDCG@10 of the model's order | +0.012 | +0.002 to +0.023 | 0.011 | 0.02 | 58 | 67 | 35 | -0.12 | -0.18 |
| Mean rating of its top four | +0.055 | +0.004 to +0.107 | 0.052 | 0.1 | 49 | 83 | 28 | -0.62 | -1.00 |
| NDCG@10, places never answered about | +0.009 | -0.003 to +0.020 | 0.011 | 0.02 | 55 | 63 | 42 | -0.13 | -0.20 |
| Top four, places never answered about | +0.036 | -0.007 to +0.081 | 0.044 | 0.1 | 43 | 87 | 30 | -0.50 | -1.00 |
| Minutes travelled a day | +2.038 | -0.044 to +4.199 | 2.121 | 5 | 57 | 62 | 41 | -20.00 | -32.00 |

### `top13` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.008 | -0.001 to +0.019 | 0.010 | 0.1 | 11 | 144 | 5 | -0.08 | -0.27 |
| Great or better (4-5), places a day | -0.001 | -0.026 to +0.027 | 0.027 | 0.25 | 5 | 149 | 6 | +0.00 | -0.67 |
| Fine or worse (1-2), places a day | -0.019 | -0.041 to +0.006 | 0.023 | 0.25 | 7 | 142 | 11 | -0.50 | -1.00 |
| The day's best place | +0.003 | -0.015 to +0.026 | 0.020 | 0.25 | 5 | 151 | 4 | +0.00 | -0.50 |
| Places a day | -0.055 | -0.092 to -0.021 | 0.035 | 0.25 | 4 | 141 | 15 | -0.50 | -1.50 |
| Minutes left at the end of the day | +2.359 | +0.606 to +4.231 | 1.812 | 15 | 13 | 143 | 4 | -10.00 | -58.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -0.040 | -0.891 to +0.823 | 0.857 | 5 | 13 | 136 | 11 | -11.67 | -25.00 |

## What each arm adds and drops, against `base`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| vc_065 | all | 160 | 189 | 2.77 | 21% | 43% | 289 | 2.65 | 1215 | 2.94 |
| vc_065 | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_065 | balanced | 85 | 97 | 2.73 | 21% | 48% | 153 | 2.73 | 645 | 2.96 |
| vc_065 | full | 45 | 73 | 2.70 | 18% | 42% | 117 | 2.47 | 427 | 2.88 |
| vc_050 | all | 160 | 234 | 2.68 | 17% | 45% | 225 | 2.60 | 1279 | 2.94 |
| vc_050 | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_050 | balanced | 85 | 130 | 2.59 | 15% | 52% | 116 | 2.66 | 682 | 2.96 |
| vc_050 | full | 45 | 85 | 2.71 | 18% | 41% | 90 | 2.41 | 454 | 2.86 |
| vc_057 | all | 160 | 222 | 2.70 | 18% | 45% | 237 | 2.60 | 1267 | 2.94 |
| vc_057 | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_057 | balanced | 85 | 120 | 2.61 | 16% | 52% | 122 | 2.66 | 676 | 2.96 |
| vc_057 | full | 45 | 83 | 2.71 | 18% | 41% | 96 | 2.43 | 448 | 2.87 |
| vc_075 | all | 160 | 188 | 2.73 | 21% | 44% | 422 | 2.63 | 1082 | 2.98 |
| vc_075 | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_075 | balanced | 85 | 104 | 2.67 | 21% | 48% | 238 | 2.73 | 560 | 3.00 |
| vc_075 | full | 45 | 65 | 2.69 | 18% | 43% | 165 | 2.44 | 379 | 2.94 |
| vc_085 | all | 160 | 175 | 2.64 | 22% | 45% | 485 | 2.63 | 1019 | 3.01 |
| vc_085 | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_085 | balanced | 85 | 90 | 2.59 | 23% | 49% | 273 | 2.73 | 525 | 3.02 |
| vc_085 | full | 45 | 66 | 2.55 | 17% | 47% | 193 | 2.44 | 351 | 2.98 |
| rec | all | 160 | 97 | 2.89 | 28% | 39% | 87 | 2.83 | 1417 | 2.89 |
| rec | relaxed | 30 | 8 | 2.50 | 12% | 62% | 8 | 2.62 | 154 | 3.06 |
| rec | balanced | 85 | 72 | 3.01 | 32% | 33% | 67 | 2.87 | 731 | 2.92 |
| rec | full | 45 | 17 | 2.53 | 18% | 53% | 12 | 2.75 | 532 | 2.79 |
| rec_vc | all | 160 | 237 | 2.88 | 26% | 40% | 326 | 2.63 | 1178 | 2.95 |
| rec_vc | relaxed | 30 | 26 | 3.00 | 27% | 35% | 26 | 2.96 | 136 | 3.05 |
| rec_vc | balanced | 85 | 139 | 2.95 | 31% | 40% | 184 | 2.72 | 614 | 2.98 |
| rec_vc | full | 45 | 72 | 2.71 | 17% | 42% | 116 | 2.42 | 428 | 2.89 |
| lvl | all | 160 | 461 | 2.64 | 20% | 49% | 400 | 2.58 | 1104 | 2.99 |
| lvl | relaxed | 30 | 40 | 3.05 | 35% | 32% | 42 | 2.90 | 120 | 3.08 |
| lvl | balanced | 85 | 255 | 2.56 | 18% | 54% | 210 | 2.60 | 588 | 3.03 |
| lvl | full | 45 | 166 | 2.67 | 19% | 46% | 148 | 2.47 | 396 | 2.91 |
| lvl_vc | all | 160 | 374 | 2.66 | 21% | 50% | 515 | 2.64 | 989 | 3.01 |
| lvl_vc | relaxed | 30 | 43 | 3.02 | 33% | 33% | 45 | 2.98 | 117 | 3.06 |
| lvl_vc | balanced | 85 | 203 | 2.66 | 22% | 52% | 283 | 2.68 | 515 | 3.05 |
| lvl_vc | full | 45 | 128 | 2.55 | 16% | 52% | 187 | 2.49 | 357 | 2.94 |
| lvl_top13 | all | 160 | 433 | 2.63 | 20% | 50% | 419 | 2.61 | 1085 | 2.99 |
| lvl_top13 | relaxed | 30 | 40 | 3.05 | 35% | 32% | 42 | 2.90 | 120 | 3.08 |
| lvl_top13 | balanced | 85 | 252 | 2.57 | 18% | 54% | 231 | 2.61 | 567 | 3.05 |
| lvl_top13 | full | 45 | 141 | 2.62 | 19% | 48% | 146 | 2.53 | 398 | 2.88 |
| lvl_vc_top13 | all | 160 | 385 | 2.66 | 21% | 49% | 527 | 2.63 | 977 | 3.02 |
| lvl_vc_top13 | relaxed | 30 | 43 | 3.02 | 33% | 33% | 45 | 2.98 | 117 | 3.06 |
| lvl_vc_top13 | balanced | 85 | 211 | 2.65 | 21% | 51% | 290 | 2.67 | 508 | 3.06 |
| lvl_vc_top13 | full | 45 | 131 | 2.55 | 18% | 51% | 192 | 2.49 | 352 | 2.95 |
| lvl_top20 | all | 160 | 454 | 2.62 | 19% | 51% | 408 | 2.59 | 1096 | 2.99 |
| lvl_top20 | relaxed | 30 | 40 | 3.05 | 35% | 32% | 42 | 2.90 | 120 | 3.08 |
| lvl_top20 | balanced | 85 | 256 | 2.56 | 18% | 55% | 218 | 2.63 | 580 | 3.03 |
| lvl_top20 | full | 45 | 158 | 2.61 | 17% | 48% | 148 | 2.45 | 396 | 2.92 |
| top13 | all | 160 | 77 | 2.70 | 22% | 48% | 97 | 2.63 | 1407 | 2.90 |
| top13 | relaxed | 30 | 0 | – | – | – | 0 | – | 162 | 3.04 |
| top13 | balanced | 85 | 40 | 2.67 | 22% | 50% | 51 | 2.76 | 747 | 2.93 |
| top13 | full | 45 | 37 | 2.73 | 22% | 46% | 46 | 2.48 | 498 | 2.82 |

## How each day was chosen (arms with `value_choice`)

From the experiment's own log. A stretch is one planned part of a day; its first try has the number of stops asked for, the others up to the day feel's extra places. A place is a main place (not a meal, a coffee, their own time or a seated rest). "Fuller" counts the stretches where a try with more places than they asked for was worth more to the traveller and was kept. "The places asked, from a later try" is a try with more stops that holds exactly the number asked: kept because the first try fell short of it (a stop spent on a rest), or because it was worth more. "As asked, the rest left out": no try held the places asked for, so the day as asked was planned once more without the seated rests, and that day holds them. "Short" is a stretch where the day kept holds fewer places than they asked for: no try held them all. "By minutes, another day" counts the stretches where the rule without the experiment (the fewest minutes wrong) would have kept a different one of these same tries. "Refused, fewer places" counts tries that were worth more than the day kept but held fewer of the places asked for (the number asked for is never reduced). The last four columns are the re-plan that removes a crossing back across London, which still judges by minutes and runs after the choice, so the day delivered can differ from the try kept: how often it was kept, how often it dropped a place or lowered the day's worth, and the mean change in worth (utility units; 0.25 is about £10 at the population's cost weight).

| Arm | Day feel | Stretches | Kept as asked | As asked, the rest left out | Fuller: +1 | Fuller: +2 or more | The places asked, from a later try | Short | By minutes, another day | Tries with extra places | Refused, fewer places | Re-plans kept | dropped a place | worth fell | Mean change in worth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vc_065 | all | 340 | 148 | 48 | 54 | 59 | 25 | 6 | 171 | 694 | 155 | 11 | 2 | 6 | -0.190 |
| vc_065 | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_065 | balanced | 180 | 64 | 23 | 40 | 37 | 12 | 4 | 100 | 345 | 81 | 5 | 1 | 1 | -0.032 |
| vc_065 | full | 95 | 35 | 10 | 14 | 22 | 13 | 1 | 56 | 349 | 60 | 4 | 1 | 3 | -0.372 |
| vc_050 | all | 340 | 92 | 46 | 86 | 86 | 24 | 6 | 131 | 695 | 92 | 15 | 2 | 8 | -0.192 |
| vc_050 | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_050 | balanced | 180 | 24 | 22 | 64 | 54 | 12 | 4 | 74 | 345 | 52 | 7 | 1 | 2 | -0.036 |
| vc_050 | full | 95 | 19 | 9 | 22 | 32 | 12 | 1 | 42 | 350 | 26 | 6 | 1 | 4 | -0.365 |
| vc_057 | all | 340 | 107 | 46 | 73 | 83 | 25 | 6 | 135 | 695 | 139 | 16 | 2 | 10 | -0.172 |
| vc_057 | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_057 | balanced | 180 | 33 | 22 | 58 | 51 | 12 | 4 | 78 | 345 | 73 | 8 | 1 | 4 | -0.051 |
| vc_057 | full | 95 | 25 | 9 | 15 | 32 | 13 | 1 | 42 | 350 | 52 | 6 | 1 | 4 | -0.318 |
| vc_075 | all | 340 | 202 | 61 | 37 | 18 | 16 | 6 | 185 | 701 | 214 | 10 | 0 | 8 | -0.275 |
| vc_075 | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_075 | balanced | 180 | 105 | 28 | 23 | 13 | 7 | 4 | 118 | 348 | 97 | 5 | 0 | 3 | -0.319 |
| vc_075 | full | 95 | 48 | 18 | 14 | 5 | 9 | 1 | 52 | 353 | 103 | 3 | 0 | 3 | -0.239 |
| vc_085 | all | 340 | 243 | 75 | 6 | 1 | 9 | 6 | 145 | 709 | 253 | 7 | 0 | 4 | -0.186 |
| vc_085 | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_085 | balanced | 180 | 131 | 34 | 4 | 1 | 6 | 4 | 83 | 347 | 110 | 5 | 0 | 2 | -0.173 |
| vc_085 | full | 95 | 63 | 26 | 2 | 0 | 3 | 1 | 47 | 362 | 129 | 0 | 0 | 0 | – |
| rec_vc | all | 340 | 139 | 47 | 59 | 61 | 27 | 7 | 165 | 695 | 153 | 11 | 2 | 5 | -0.012 |
| rec_vc | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 13 | 2 | 0 | 1 | -0.070 |
| rec_vc | balanced | 180 | 55 | 22 | 47 | 38 | 13 | 5 | 97 | 342 | 79 | 5 | 1 | 1 | +0.190 |
| rec_vc | full | 95 | 35 | 10 | 12 | 23 | 14 | 1 | 53 | 353 | 61 | 4 | 1 | 3 | -0.235 |
| lvl_vc | all | 340 | 191 | 5 | 74 | 44 | 26 | 0 | 166 | 702 | 32 | 19 | 2 | 15 | -0.106 |
| lvl_vc | relaxed | 65 | 60 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 5 | 2 | 0 | 2 | -0.025 |
| lvl_vc | balanced | 180 | 92 | 0 | 50 | 27 | 11 | 0 | 107 | 351 | 14 | 9 | 2 | 8 | -0.089 |
| lvl_vc | full | 95 | 39 | 0 | 24 | 17 | 15 | 0 | 54 | 351 | 13 | 8 | 0 | 5 | -0.145 |
| lvl_vc_top13 | all | 340 | 188 | 7 | 78 | 42 | 25 | 0 | 154 | 703 | 44 | 18 | 2 | 14 | -0.100 |
| lvl_vc_top13 | relaxed | 65 | 60 | 5 | 0 | 0 | 0 | 0 | 5 | 0 | 5 | 2 | 0 | 2 | -0.025 |
| lvl_vc_top13 | balanced | 180 | 88 | 0 | 54 | 25 | 13 | 0 | 100 | 351 | 15 | 9 | 2 | 8 | -0.071 |
| lvl_vc_top13 | full | 95 | 40 | 2 | 24 | 17 | 12 | 0 | 49 | 352 | 24 | 7 | 0 | 4 | -0.157 |


## By scenario: mean rating of planned places, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065 | vc_050 | vc_057 | vc_075 | vc_085 | rec | rec_vc | lvl | lvl_vc | lvl_top13 | lvl_vc_top13 | lvl_top20 | top13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.12 | +0.12 | +0.12 | +0.16 | +0.17 | -0.01 | +0.08 | +0.11 | +0.10 | +0.11 | +0.13 | +0.11 | -0.00 |
| food_as_occasion |  | -0.03 | -0.03 | -0.03 | -0.03 | -0.03 | +0.02 | -0.02 | +0.01 | -0.03 | +0.01 | -0.03 | +0.01 | +0.00 |
| big_museums |  | +0.03 | -0.02 | +0.03 | +0.06 | +0.09 | -0.08 | +0.03 | -0.12 | +0.06 | -0.08 | +0.04 | -0.12 | -0.02 |
| quiet_history |  | +0.12 | -0.04 | +0.04 | +0.12 | +0.12 | -0.09 | -0.07 | -0.10 | -0.07 | -0.10 | -0.07 | -0.10 | +0.00 |
| modern_art_design |  | +0.02 | +0.04 | +0.04 | -0.14 | -0.29 | +0.00 | +0.02 | +0.06 | -0.10 | +0.04 | -0.12 | +0.06 | +0.01 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.07 | -0.07 | -0.07 | -0.07 | -0.07 | +0.00 |
| long_walkers |  | -0.03 | -0.04 | -0.04 | -0.02 | +0.07 | +0.00 | -0.03 | +0.11 | +0.15 | +0.13 | +0.15 | +0.13 | +0.00 |
| views_and_skyline |  | -0.06 | -0.06 | -0.06 | +0.03 | +0.07 | +0.00 | -0.06 | +0.14 | +0.15 | +0.14 | +0.15 | +0.14 | +0.00 |
| on_the_water |  | -0.25 | -0.26 | -0.27 | -0.27 | -0.26 | +0.00 | -0.25 | -0.09 | +0.06 | -0.06 | +0.01 | -0.02 | +0.00 |
| active_doers |  | +0.00 | +0.02 | +0.02 | +0.10 | +0.12 | +0.00 | +0.00 | -0.11 | -0.05 | -0.08 | -0.05 | -0.11 | -0.04 |
| anti_famous |  | +0.15 | +0.10 | +0.16 | +0.20 | +0.19 | +0.00 | +0.13 | -0.07 | -0.06 | -0.15 | -0.02 | -0.07 | -0.01 |
| first_time_icons |  | +0.10 | +0.14 | +0.12 | +0.08 | +0.10 | +0.00 | +0.10 | +0.18 | +0.17 | +0.09 | +0.17 | +0.15 | +0.11 |
| shops_and_streets |  | +0.04 | -0.03 | -0.02 | +0.06 | +0.06 | +0.00 | +0.04 | +0.07 | +0.05 | +0.11 | +0.07 | +0.07 | +0.00 |
| evening_buzz |  | +0.13 | +0.13 | +0.13 | +0.03 | +0.03 | +0.00 | +0.13 | +0.09 | +0.10 | +0.09 | +0.10 | +0.07 | +0.01 |
| young_children |  | -0.03 | -0.03 | -0.03 | +0.01 | -0.09 | +0.00 | -0.03 | +0.19 | +0.17 | +0.16 | +0.15 | +0.14 | +0.05 |
| teenagers |  | +0.12 | +0.05 | +0.10 | +0.21 | +0.17 | +0.04 | +0.20 | +0.22 | +0.20 | +0.25 | +0.19 | +0.22 | +0.03 |
| recharge |  | -0.05 | -0.05 | -0.05 | -0.05 | -0.05 | +0.08 | +0.03 | +0.02 | -0.02 | +0.02 | -0.02 | +0.02 | +0.00 |
| photographers |  | +0.06 | -0.03 | -0.03 | +0.06 | +0.13 | -0.09 | +0.03 | +0.13 | +0.11 | +0.11 | +0.11 | +0.13 | -0.05 |
| how_things_work |  | +0.01 | +0.00 | -0.01 | +0.07 | +0.05 | +0.02 | +0.01 | -0.01 | +0.09 | -0.03 | +0.09 | -0.01 | +0.00 |
| books_and_music |  | -0.04 | -0.06 | -0.06 | -0.04 | -0.06 | -0.08 | +0.01 | -0.14 | -0.09 | -0.13 | -0.09 | -0.17 | +0.00 |
| slow_weekend_for_two |  | +0.08 | +0.08 | +0.08 | +0.08 | +0.08 | +0.00 | +0.08 | +0.04 | +0.04 | +0.04 | +0.04 | +0.04 | +0.00 |
| free_things_only |  | +0.21 | +0.13 | +0.16 | +0.22 | +0.23 | +0.00 | +0.21 | +0.13 | +0.18 | +0.07 | +0.18 | +0.19 | +0.05 |
| special_and_bookable |  | +0.32 | +0.25 | +0.25 | +0.30 | +0.32 | +0.00 | +0.32 | +0.00 | +0.17 | +0.01 | +0.17 | +0.01 | +0.00 |
| little_walking |  | -0.01 | -0.01 | -0.01 | -0.01 | -0.01 | +0.00 | -0.01 | -0.07 | -0.12 | -0.07 | -0.12 | -0.07 | +0.00 |
| loved_but_dear | loved but expensive | +0.07 | +0.03 | +0.05 | +0.24 | +0.33 | +0.14 | +0.19 | +0.06 | +0.15 | +0.12 | +0.21 | +0.06 | +0.02 |
| loved_but_far | loved but distant | -0.01 | -0.10 | -0.06 | -0.02 | -0.02 | +0.21 | +0.26 | +0.03 | +0.09 | +0.07 | +0.09 | +0.01 | +0.00 |
| loved_against_type | loved with low category preference | +0.02 | -0.00 | -0.00 | +0.11 | +0.16 | +0.14 | +0.21 | +0.07 | +0.11 | +0.15 | +0.17 | +0.08 | +0.01 |
| promised_places | must-go vs loved | +0.15 | +0.14 | +0.09 | +0.15 | +0.15 | +0.00 | +0.15 | +0.12 | +0.08 | +0.09 | +0.13 | +0.12 | +0.02 |
| tastes_have_changed | conflicting history | +0.08 | +0.07 | +0.06 | +0.10 | +0.14 | +0.10 | +0.23 | +0.09 | +0.08 | +0.05 | +0.08 | +0.09 | +0.02 |
| hard_to_please | harsh answering style | +0.07 | +0.07 | +0.07 | +0.07 | +0.07 | -0.12 | -0.06 | +0.16 | +0.16 | +0.16 | +0.16 | +0.16 | +0.00 |
| easily_delighted | generous answering style | -0.12 | -0.13 | -0.14 | -0.00 | +0.01 | -0.09 | -0.09 | +0.08 | +0.02 | +0.08 | +0.02 | +0.08 | +0.04 |
| never_been | no history | +0.07 | -0.00 | +0.00 | +0.05 | +0.12 | +0.00 | +0.07 | -0.11 | -0.04 | -0.08 | -0.03 | -0.11 | +0.04 |

## By scenario: Great-or-better places a day, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065 | vc_050 | vc_057 | vc_075 | vc_085 | rec | rec_vc | lvl | lvl_vc | lvl_top13 | lvl_vc_top13 | lvl_top20 | top13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.00 | +0.10 | +0.10 | +0.00 | -0.10 | +0.00 | +0.00 | +0.10 | -0.10 | +0.10 | +0.00 | +0.10 | +0.00 |
| food_as_occasion |  | -0.07 | -0.07 | -0.07 | -0.07 | -0.07 | -0.07 | -0.13 | +0.00 | -0.07 | +0.00 | -0.07 | +0.00 | +0.00 |
| big_museums |  | -0.40 | -0.13 | -0.13 | -0.40 | -0.40 | -0.20 | -0.40 | -0.13 | -0.27 | -0.20 | -0.27 | -0.20 | -0.20 |
| quiet_history |  | +0.10 | +0.00 | +0.10 | +0.10 | +0.10 | -0.20 | -0.10 | -0.10 | +0.00 | -0.10 | +0.00 | -0.10 | +0.00 |
| modern_art_design |  | +0.00 | +0.10 | +0.10 | -0.20 | -0.80 | +0.00 | +0.00 | +0.20 | -0.40 | +0.10 | -0.40 | +0.20 | +0.10 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.20 | -0.20 | -0.20 | -0.20 | -0.20 | +0.00 |
| long_walkers |  | -0.20 | -0.20 | -0.20 | -0.30 | -0.30 | +0.00 | -0.20 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 | +0.00 | +0.00 | +0.00 | -0.20 | +0.00 | -0.20 | +0.00 | +0.00 |
| on_the_water |  | -0.20 | -0.20 | -0.20 | -0.40 | -0.30 | +0.00 | -0.20 | -0.10 | +0.10 | +0.00 | +0.10 | -0.10 | +0.00 |
| active_doers |  | -0.10 | +0.00 | +0.00 | -0.10 | -0.10 | +0.00 | -0.10 | -0.10 | +0.10 | -0.10 | +0.10 | -0.10 | +0.00 |
| anti_famous |  | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.00 | +0.00 | +0.20 | +0.10 | +0.00 | +0.10 | +0.10 | +0.00 |
| first_time_icons |  | +0.07 | +0.27 | +0.20 | -0.13 | -0.13 | +0.00 | +0.07 | +0.33 | +0.00 | +0.13 | +0.00 | +0.20 | +0.27 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 | +0.00 | -0.30 | -0.30 | +0.00 | +0.00 | -0.20 | -0.50 | -0.30 | -0.50 | -0.40 | +0.00 |
| young_children |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| teenagers |  | +0.10 | +0.00 | +0.10 | +0.10 | +0.00 | +0.00 | +0.20 | +0.20 | -0.10 | +0.30 | -0.10 | +0.20 | +0.10 |
| recharge |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.10 | +0.10 | +0.40 | +0.30 | +0.40 | +0.30 | +0.40 | +0.00 |
| photographers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 | +0.40 | +0.30 | +0.40 | +0.30 | +0.40 | -0.10 |
| how_things_work |  | -0.10 | -0.20 | -0.20 | -0.20 | -0.30 | +0.00 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| books_and_music |  | -0.20 | -0.13 | -0.13 | -0.27 | -0.33 | -0.13 | -0.00 | +0.07 | -0.07 | -0.00 | -0.07 | -0.13 | +0.00 |
| slow_weekend_for_two |  | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.00 | +0.10 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| free_things_only |  | -0.10 | +0.00 | -0.10 | -0.10 | -0.10 | +0.00 | -0.10 | -0.10 | -0.20 | -0.30 | -0.20 | +0.00 | -0.10 |
| special_and_bookable |  | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.00 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.00 |
| little_walking |  | -0.00 | -0.00 | -0.00 | -0.00 | -0.00 | +0.00 | -0.00 | -0.07 | -0.13 | -0.07 | -0.13 | -0.07 | +0.00 |
| loved_but_dear | loved but expensive | +0.10 | +0.00 | +0.00 | +0.00 | +0.00 | +0.20 | +0.30 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| loved_but_far | loved but distant | -0.10 | -0.10 | -0.10 | -0.20 | -0.20 | +0.40 | +0.40 | +0.20 | +0.00 | +0.20 | +0.00 | +0.20 | +0.00 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 | +0.00 | +0.10 | +0.10 | +0.50 | +0.70 | +0.10 | +0.10 | +0.30 | +0.10 | +0.10 | +0.00 |
| promised_places | must-go vs loved | +0.20 | +0.20 | +0.10 | +0.00 | -0.10 | +0.00 | +0.20 | +0.30 | +0.00 | +0.30 | +0.00 | +0.30 | -0.10 |
| tastes_have_changed | conflicting history | -0.10 | +0.10 | +0.10 | -0.20 | -0.10 | +0.20 | +0.40 | +0.20 | +0.10 | +0.20 | +0.10 | +0.20 | +0.00 |
| hard_to_please | harsh answering style | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | -0.10 | +0.00 | +0.40 | +0.40 | +0.40 | +0.40 | +0.40 | +0.00 |
| easily_delighted | generous answering style | -0.50 | -0.20 | -0.30 | -0.20 | -0.40 | -0.10 | -0.30 | +0.10 | -0.20 | +0.10 | -0.20 | +0.10 | +0.10 |
| never_been | no history | +0.10 | +0.10 | +0.10 | -0.30 | -0.20 | +0.00 | +0.10 | -0.10 | -0.40 | -0.30 | -0.40 | -0.10 | -0.10 |

## By scenario: the model's top four among places never answered about, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065 | vc_050 | vc_057 | vc_075 | vc_085 | rec | rec_vc | lvl | lvl_vc | lvl_top13 | lvl_vc_top13 | lvl_top20 | top13 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| food_markets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.30 | +0.30 | +0.30 | +0.30 | +0.30 | +0.00 |
| food_as_occasion |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.04 | +0.04 | +0.04 | +0.04 | +0.04 | +0.00 |
| big_museums |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.17 | -0.17 | -0.17 | -0.17 | -0.17 | +0.00 |
| quiet_history |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| modern_art_design |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.21 | -0.21 | -0.21 | -0.21 | -0.21 | +0.00 |
| long_walkers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| on_the_water |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| active_doers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| anti_famous |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.07 | +0.07 | +0.07 | +0.07 | +0.07 | +0.00 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.25 | +0.25 | +0.25 | +0.25 | +0.25 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| young_children |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.20 | +0.20 | +0.20 | +0.20 | +0.20 | +0.00 |
| teenagers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| recharge |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | -0.05 | -0.05 | +0.00 |
| photographers |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.10 | +0.10 | +0.10 | +0.10 | +0.10 | +0.00 |
| how_things_work |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | -0.05 | -0.05 | +0.00 |
| books_and_music |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| slow_weekend_for_two |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.28 | +0.28 | +0.28 | +0.28 | +0.28 | +0.00 |
| free_things_only |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| special_and_bookable |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.25 | +0.25 | +0.25 | +0.25 | +0.25 | +0.00 |
| little_walking |  | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.10 | -0.10 | -0.10 | -0.10 | -0.10 | +0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.05 | -0.05 | -0.05 | -0.05 | -0.05 | +0.00 |
| loved_but_far | loved but distant | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.15 | +0.15 | +0.15 | +0.15 | +0.15 | +0.00 |
| promised_places | must-go vs loved | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.20 | +0.20 | +0.20 | +0.20 | +0.20 | +0.00 |
| tastes_have_changed | conflicting history | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | -0.15 | -0.15 | -0.15 | -0.15 | -0.15 | +0.00 |
| hard_to_please | harsh answering style | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.05 | +0.05 | +0.05 | +0.05 | +0.05 | +0.00 |
| easily_delighted | generous answering style | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |
| never_been | no history | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | base: planned · mean rating of the other places | vc_065: planned · mean rating of the other places | vc_050: planned · mean rating of the other places | vc_057: planned · mean rating of the other places | vc_075: planned · mean rating of the other places | vc_085: planned · mean rating of the other places | rec: planned · mean rating of the other places | rec_vc: planned · mean rating of the other places | lvl: planned · mean rating of the other places | lvl_vc: planned · mean rating of the other places | lvl_top13: planned · mean rating of the other places | lvl_vc_top13: planned · mean rating of the other places | lvl_top20: planned · mean rating of the other places | top13: planned · mean rating of the other places |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.81 | 2 of 4 · 2.86 | 2 of 4 · 2.81 | 2 of 4 · 2.83 | 2 of 4 · 2.93 | 2 of 4 · 3.12 | 4 of 4 · 2.82 | 4 of 4 · 2.85 | 2 of 4 · 2.85 | 2 of 4 · 2.89 | 2 of 4 · 2.94 | 2 of 4 · 3.00 | 2 of 4 · 2.85 | 2 of 4 · 2.84 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.35 | 1 of 4 · 3.33 | 1 of 4 · 3.25 | 1 of 4 · 3.27 | 1 of 4 · 3.30 | 1 of 4 · 3.30 | 1 of 4 · 3.39 | 1 of 4 · 3.46 | 1 of 4 · 3.24 | 1 of 4 · 3.30 | 1 of 4 · 3.29 | 1 of 4 · 3.30 | 1 of 4 · 3.21 | 1 of 4 · 3.35 |
| loved_against_type (loved with low category preference) | 5 of 5 | 1 of 5 · 3.20 | 1 of 5 · 3.21 | 1 of 5 · 3.20 | 1 of 5 · 3.20 | 1 of 5 · 3.27 | 1 of 5 · 3.35 | 3 of 5 · 3.30 | 4 of 5 · 3.36 | 1 of 5 · 3.28 | 1 of 5 · 3.33 | 1 of 5 · 3.36 | 1 of 5 · 3.38 | 1 of 5 · 3.28 | 1 of 5 · 3.20 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
