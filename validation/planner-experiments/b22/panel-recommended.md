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
| rec | `dev_candidate,det_search,fill_fix,loved_value` at 100 solutions/s | theirs | 1f86be9 | 160/160 | 0 | 206 |
| vc_mixed | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 (balanced), 0.5 (full) | theirs | f848d5e | 160/160 | 0 | 571 |
| rec_vc_mixed | `dev_candidate,det_search,fill_fix,loved_value,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 (balanced), 0.5 (full) | theirs | 1f86be9, f07ed93 | 160/160 | 0 | 459 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| base | 2.876 | 1.30 | 1.63 | 3.84 | 4.45 | 64% |
| rec | 2.881 | 1.31 | 1.64 | 3.83 | 4.48 | 64% |
| vc_mixed | 2.914 | 1.29 | 1.55 | 3.85 | 4.28 | 65% |
| rec_vc_mixed | 2.933 | 1.34 | 1.53 | 3.86 | 4.31 | 65% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| base | 0.616 | 3.04 | 0.607 | 2.95 |
| rec | 0.633 | 3.12 | 0.607 | 2.95 |
| vc_mixed | 0.616 | 3.04 | 0.607 | 2.95 |
| rec_vc_mixed | 0.633 | 3.12 | 0.607 | 2.95 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| base | 88.4 | 79 of 340 | 0 | 69.0 |
| rec | 88.4 | 80 of 340 | 0 | 68.7 |
| vc_mixed | 85.9 | 73 of 340 | 0 | 82.5 |
| rec_vc_mixed | 86.3 | 73 of 340 | 0 | 80.8 |

## Constraint compliance and coverage

| Arm | Main places planned / asked | Days short of the places asked | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|---|
| base | 1286 / 1065 | 39 of 340 | 289 | 24 | 0 | 8/10 | 213/247 | 3.69 |
| rec | 1299 / 1065 | 38 of 340 | 289 | 23 | 0 | 8/10 | 218/247 | 3.69 |
| vc_mixed | 1270 / 1065 | 6 of 340 | 295 | 20 | 0 | 7/10 | 216/247 | 3.69 |
| rec_vc_mixed | 1278 / 1065 | 7 of 340 | 291 | 18 | 0 | 7/10 | 222/247 | 3.68 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| base | 76 | 3 | 11 | 28 | 39 | 92 | 38 | 3 | 2 |
| rec | 77 | 3 | 10 | 32 | 38 | 89 | 38 | 3 | 2 |
| vc_mixed | 71 | 2 | 9 | 32 | 6 | 137 | 37 | 2 | 1 |
| rec_vc_mixed | 71 | 2 | 9 | 35 | 7 | 129 | 37 | 2 | 1 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.

A main place is a planned stop that is not a meal (a slot, or a food card planned as the lunch or dinner), a coffee, the person's own time or a seated rest; the number asked is each day's own (their places a day; lunch is extra). A day is short when it holds fewer main places than that, a day with nothing planned included. The experience measures above count every card with a hidden rating, a food card planned as the meal included.


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| base | relaxed | 30 | 2.58 | 3.079 | 0.80 | 0.69 | 3.73 | 109 | 59 |
| base | balanced | 85 | 4.45 | 2.849 | 1.31 | 1.59 | 3.79 | 66 | 86 |
| base | full | 45 | 5.71 | 2.792 | 1.61 | 2.33 | 4.00 | 47 | 112 |
| rec | relaxed | 30 | 2.58 | 3.075 | 0.79 | 0.71 | 3.73 | 112 | 58 |
| rec | balanced | 85 | 4.47 | 2.865 | 1.35 | 1.58 | 3.78 | 65 | 86 |
| rec | full | 45 | 5.76 | 2.785 | 1.60 | 2.37 | 3.99 | 46 | 113 |
| vc_mixed | relaxed | 30 | 2.58 | 3.088 | 0.82 | 0.70 | 3.78 | 102 | 60 |
| vc_mixed | balanced | 85 | 4.15 | 2.886 | 1.28 | 1.52 | 3.78 | 89 | 82 |
| vc_mixed | full | 45 | 5.66 | 2.850 | 1.61 | 2.16 | 4.04 | 57 | 111 |
| rec_vc_mixed | relaxed | 30 | 2.58 | 3.084 | 0.81 | 0.72 | 3.78 | 103 | 59 |
| rec_vc_mixed | balanced | 85 | 4.21 | 2.919 | 1.38 | 1.50 | 3.80 | 85 | 83 |
| rec_vc_mixed | full | 45 | 5.65 | 2.859 | 1.63 | 2.14 | 4.03 | 58 | 111 |

## Each arm against `base`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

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

### `vc_mixed` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.037 | +0.002 to +0.071 | 0.034 | 0.1 | 47 | 86 | 27 | -0.25 | -0.64 |
| Great or better (4-5), places a day | -0.009 | -0.055 to +0.034 | 0.045 | 0.25 | 23 | 114 | 23 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.084 | -0.171 to +0.000 | 0.085 | 0.25 | 28 | 91 | 41 | -1.00 | -2.50 |
| The day's best place | +0.013 | -0.041 to +0.061 | 0.051 | 0.25 | 21 | 124 | 15 | -0.50 | -1.50 |
| Places a day | -0.171 | -0.259 to -0.085 | 0.087 | 0.25 | 27 | 83 | 50 | -1.50 | -2.00 |
| Minutes left at the end of the day | +13.501 | +7.157 to +19.508 | 6.176 | 15 | 53 | 89 | 18 | -26.00 | -142.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -2.535 | -4.623 to -0.506 | 2.058 | 5 | 28 | 89 | 43 | -26.50 | -44.50 |

### `rec_vc_mixed` minus `base`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.056 | +0.017 to +0.094 | 0.039 | 0.1 | 55 | 74 | 31 | -0.33 | -0.64 |
| Great or better (4-5), places a day | +0.048 | -0.019 to +0.119 | 0.069 | 0.25 | 36 | 99 | 25 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.097 | -0.189 to -0.005 | 0.092 | 0.25 | 34 | 79 | 47 | -1.00 | -2.50 |
| The day's best place | +0.021 | -0.034 to +0.075 | 0.055 | 0.25 | 24 | 121 | 15 | -0.50 | -1.50 |
| Places a day | -0.145 | -0.232 to -0.058 | 0.087 | 0.25 | 32 | 78 | 50 | -1.50 | -2.00 |
| Minutes left at the end of the day | +11.859 | +5.533 to +17.933 | 6.200 | 15 | 55 | 80 | 25 | -30.00 | -142.00 |
| NDCG@10 of the model's order | +0.018 | +0.011 to +0.026 | 0.008 | 0.02 | 47 | 101 | 12 | -0.03 | -0.09 |
| Mean rating of its top four | +0.082 | +0.040 to +0.126 | 0.043 | 0.1 | 32 | 123 | 5 | +0.00 | -0.50 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -2.139 | -4.107 to -0.228 | 1.940 | 5 | 34 | 81 | 45 | -24.50 | -44.50 |

## What each arm adds and drops, against `base`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| rec | all | 160 | 97 | 2.89 | 28% | 39% | 87 | 2.83 | 1417 | 2.89 |
| rec | relaxed | 30 | 8 | 2.50 | 12% | 62% | 8 | 2.62 | 154 | 3.06 |
| rec | balanced | 85 | 72 | 3.01 | 32% | 33% | 67 | 2.87 | 731 | 2.92 |
| rec | full | 45 | 17 | 2.53 | 18% | 53% | 12 | 2.75 | 532 | 2.79 |
| vc_mixed | all | 160 | 201 | 2.77 | 20% | 43% | 262 | 2.65 | 1242 | 2.93 |
| vc_mixed | relaxed | 30 | 19 | 3.21 | 32% | 21% | 19 | 3.11 | 143 | 3.03 |
| vc_mixed | balanced | 85 | 97 | 2.73 | 21% | 48% | 153 | 2.73 | 645 | 2.96 |
| vc_mixed | full | 45 | 85 | 2.71 | 18% | 41% | 90 | 2.41 | 454 | 2.86 |
| rec_vc_mixed | all | 160 | 251 | 2.88 | 26% | 39% | 302 | 2.65 | 1202 | 2.94 |
| rec_vc_mixed | relaxed | 30 | 26 | 3.00 | 27% | 35% | 26 | 2.96 | 136 | 3.05 |
| rec_vc_mixed | balanced | 85 | 139 | 2.95 | 31% | 40% | 184 | 2.72 | 614 | 2.98 |
| rec_vc_mixed | full | 45 | 86 | 2.74 | 19% | 40% | 92 | 2.41 | 452 | 2.87 |

## How each day was chosen (arms with `value_choice`)

From the experiment's own log. A stretch is one planned part of a day; its first try has the number of stops asked for, the others up to the day feel's extra places. A place is a main place (not a meal, a coffee, their own time or a seated rest). "Fuller" counts the stretches where a try with more places than they asked for was worth more to the traveller and was kept. "The places asked, from a later try" is a try with more stops that holds exactly the number asked: kept because the first try fell short of it (a stop spent on a rest), or because it was worth more. "As asked, the rest left out": no try held the places asked for, so the day as asked was planned once more without the seated rests, and that day holds them. "Short" is a stretch where the day kept holds fewer places than they asked for: no try held them all. "By minutes, another day" counts the stretches where the rule without the experiment (the fewest minutes wrong) would have kept a different one of these same tries. "Refused, fewer places" counts tries that were worth more than the day kept but held fewer of the places asked for (the number asked for is never reduced). The last four columns are the re-plan that removes a crossing back across London, which still judges by minutes and runs after the choice, so the day delivered can differ from the try kept: how often it was kept, how often it dropped a place or lowered the day's worth, and the mean change in worth (utility units; 0.25 is about £10 at the population's cost weight).

| Arm | Day feel | Stretches | Kept as asked | As asked, the rest left out | Fuller: +1 | Fuller: +2 or more | The places asked, from a later try | Short | By minutes, another day | Tries with extra places | Refused, fewer places | Re-plans kept | dropped a place | worth fell | Mean change in worth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vc_mixed | all | 340 | 132 | 47 | 62 | 69 | 24 | 6 | 157 | 695 | 121 | 13 | 2 | 7 | -0.215 |
| vc_mixed | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 14 | 2 | 0 | 2 | -0.221 |
| vc_mixed | balanced | 180 | 64 | 23 | 40 | 37 | 12 | 4 | 100 | 345 | 81 | 5 | 1 | 1 | -0.032 |
| vc_mixed | full | 95 | 19 | 9 | 22 | 32 | 12 | 1 | 42 | 350 | 26 | 6 | 1 | 4 | -0.365 |
| rec_vc_mixed | all | 340 | 124 | 46 | 69 | 70 | 24 | 7 | 152 | 696 | 119 | 13 | 2 | 6 | -0.090 |
| rec_vc_mixed | relaxed | 65 | 49 | 15 | 0 | 0 | 0 | 1 | 15 | 0 | 13 | 2 | 0 | 1 | -0.070 |
| rec_vc_mixed | balanced | 180 | 55 | 22 | 47 | 38 | 13 | 5 | 97 | 342 | 79 | 5 | 1 | 1 | +0.190 |
| rec_vc_mixed | full | 95 | 20 | 9 | 22 | 32 | 11 | 1 | 40 | 354 | 27 | 6 | 1 | 4 | -0.330 |


## By scenario: mean rating of planned places, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | rec | vc_mixed | rec_vc_mixed |
|---|---|---|---|---|
| food_markets |  | -0.01 | +0.12 | +0.12 |
| food_as_occasion |  | +0.02 | -0.03 | -0.02 |
| big_museums |  | -0.08 | +0.03 | +0.03 |
| quiet_history |  | -0.09 | +0.12 | -0.07 |
| modern_art_design |  | +0.00 | +0.02 | +0.02 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 |
| long_walkers |  | +0.00 | -0.04 | -0.04 |
| views_and_skyline |  | +0.00 | -0.06 | -0.06 |
| on_the_water |  | +0.00 | -0.25 | -0.25 |
| active_doers |  | +0.00 | +0.02 | +0.02 |
| anti_famous |  | +0.00 | +0.10 | +0.08 |
| first_time_icons |  | +0.00 | +0.14 | +0.14 |
| shops_and_streets |  | +0.00 | +0.04 | +0.04 |
| evening_buzz |  | +0.00 | +0.13 | +0.13 |
| young_children |  | +0.00 | -0.03 | -0.03 |
| teenagers |  | +0.04 | +0.05 | +0.09 |
| recharge |  | +0.08 | -0.05 | +0.03 |
| photographers |  | -0.09 | +0.06 | +0.03 |
| how_things_work |  | +0.02 | +0.01 | +0.01 |
| books_and_music |  | -0.08 | -0.04 | +0.01 |
| slow_weekend_for_two |  | +0.00 | +0.08 | +0.08 |
| free_things_only |  | +0.00 | +0.13 | +0.17 |
| special_and_bookable |  | +0.00 | +0.32 | +0.32 |
| little_walking |  | +0.00 | -0.01 | -0.01 |
| loved_but_dear | loved but expensive | +0.14 | +0.07 | +0.19 |
| loved_but_far | loved but distant | +0.21 | -0.01 | +0.26 |
| loved_against_type | loved with low category preference | +0.14 | +0.02 | +0.21 |
| promised_places | must-go vs loved | +0.00 | +0.15 | +0.15 |
| tastes_have_changed | conflicting history | +0.10 | +0.08 | +0.23 |
| hard_to_please | harsh answering style | -0.12 | +0.07 | -0.06 |
| easily_delighted | generous answering style | -0.09 | -0.13 | -0.10 |
| never_been | no history | +0.00 | +0.07 | +0.07 |

## By scenario: Great-or-better places a day, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | rec | vc_mixed | rec_vc_mixed |
|---|---|---|---|---|
| food_markets |  | +0.00 | +0.10 | +0.10 |
| food_as_occasion |  | -0.07 | -0.07 | -0.13 |
| big_museums |  | -0.20 | -0.40 | -0.40 |
| quiet_history |  | -0.20 | +0.10 | -0.10 |
| modern_art_design |  | +0.00 | +0.00 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 |
| long_walkers |  | +0.00 | -0.20 | -0.20 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 |
| on_the_water |  | +0.00 | -0.20 | -0.20 |
| active_doers |  | +0.00 | +0.00 | +0.00 |
| anti_famous |  | +0.00 | +0.10 | +0.00 |
| first_time_icons |  | +0.00 | +0.27 | +0.27 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 | +0.00 |
| young_children |  | +0.00 | +0.00 | +0.00 |
| teenagers |  | +0.00 | +0.00 | +0.10 |
| recharge |  | +0.10 | +0.00 | +0.10 |
| photographers |  | -0.10 | +0.00 | -0.10 |
| how_things_work |  | +0.00 | -0.10 | -0.10 |
| books_and_music |  | -0.13 | -0.20 | -0.00 |
| slow_weekend_for_two |  | +0.00 | +0.10 | +0.10 |
| free_things_only |  | +0.00 | +0.00 | +0.00 |
| special_and_bookable |  | +0.00 | +0.10 | +0.10 |
| little_walking |  | +0.00 | -0.00 | -0.00 |
| loved_but_dear | loved but expensive | +0.20 | +0.10 | +0.30 |
| loved_but_far | loved but distant | +0.40 | -0.10 | +0.40 |
| loved_against_type | loved with low category preference | +0.50 | +0.00 | +0.70 |
| promised_places | must-go vs loved | +0.00 | +0.20 | +0.20 |
| tastes_have_changed | conflicting history | +0.20 | -0.10 | +0.40 |
| hard_to_please | harsh answering style | -0.10 | +0.10 | +0.00 |
| easily_delighted | generous answering style | -0.10 | -0.20 | -0.10 |
| never_been | no history | +0.00 | +0.10 | +0.10 |

## By scenario: the model's top four among places never answered about, each arm minus `base`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | rec | vc_mixed | rec_vc_mixed |
|---|---|---|---|---|
| food_markets |  | +0.00 | +0.00 | +0.00 |
| food_as_occasion |  | +0.00 | +0.00 | +0.00 |
| big_museums |  | +0.00 | +0.00 | +0.00 |
| quiet_history |  | +0.00 | +0.00 | +0.00 |
| modern_art_design |  | +0.00 | +0.00 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 | +0.00 |
| long_walkers |  | +0.00 | +0.00 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 | +0.00 |
| on_the_water |  | +0.00 | +0.00 | +0.00 |
| active_doers |  | +0.00 | +0.00 | +0.00 |
| anti_famous |  | +0.00 | +0.00 | +0.00 |
| first_time_icons |  | +0.00 | +0.00 | +0.00 |
| shops_and_streets |  | +0.00 | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 | +0.00 |
| young_children |  | +0.00 | +0.00 | +0.00 |
| teenagers |  | +0.00 | +0.00 | +0.00 |
| recharge |  | +0.00 | +0.00 | +0.00 |
| photographers |  | +0.00 | +0.00 | +0.00 |
| how_things_work |  | +0.00 | +0.00 | +0.00 |
| books_and_music |  | +0.00 | +0.00 | +0.00 |
| slow_weekend_for_two |  | +0.00 | +0.00 | +0.00 |
| free_things_only |  | +0.00 | +0.00 | +0.00 |
| special_and_bookable |  | +0.00 | +0.00 | +0.00 |
| little_walking |  | +0.00 | +0.00 | +0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.00 | +0.00 | +0.00 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 | +0.00 |
| promised_places | must-go vs loved | +0.00 | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.00 | +0.00 | +0.00 |
| hard_to_please | harsh answering style | +0.00 | +0.00 | +0.00 |
| easily_delighted | generous answering style | +0.00 | +0.00 | +0.00 |
| never_been | no history | +0.00 | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | base: planned · mean rating of the other places | rec: planned · mean rating of the other places | vc_mixed: planned · mean rating of the other places | rec_vc_mixed: planned · mean rating of the other places |
|---|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.81 | 4 of 4 · 2.82 | 2 of 4 · 2.86 | 4 of 4 · 2.85 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.35 | 1 of 4 · 3.39 | 1 of 4 · 3.33 | 1 of 4 · 3.46 |
| loved_against_type (loved with low category preference) | 5 of 5 | 1 of 5 · 3.20 | 3 of 5 · 3.30 | 1 of 5 · 3.21 | 4 of 5 · 3.36 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
