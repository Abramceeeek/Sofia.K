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
| dev_noise | `dev_candidate,det_search` at 100 solutions/s | theirs, 25% replaced | c7c2b32 | 160/160 | 6 | 588 |
| place_noise | `dev_candidate,det_search,loved_value` at 100 solutions/s | theirs, 25% replaced | c7c2b32 | 160/160 | 6 | 576 |
| both_noise | `dev_candidate,det_search,loved_value,level_free` at 100 solutions/s | theirs, 25% replaced | c7c2b32 | 160/160 | 0 | 241 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| dev_noise | 2.785 | 1.12 | 1.72 | 3.73 | 4.30 | 59% |
| place_noise | 2.790 | 1.13 | 1.70 | 3.73 | 4.30 | 60% |
| both_noise | 2.782 | 1.11 | 1.93 | 3.75 | 4.57 | 59% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| dev_noise | 0.584 | 2.96 | 0.581 | 2.90 |
| place_noise | 0.600 | 3.00 | 0.581 | 2.90 |
| both_noise | 0.608 | 3.02 | 0.588 | 2.89 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| dev_noise | 85.3 | 64 of 339 | 0 | 73.6 |
| place_noise | 85.8 | 66 of 339 | 0 | 72.9 |
| both_noise | 89.8 | 75 of 340 | 0 | 59.3 |

## Constraint compliance and coverage

| Arm | Places planned / asked (meals apart) | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|
| dev_noise | 1450 / 722 | 289 | 30 | 0 | 9/10 | 210/244 | 3.33 |
| place_noise | 1451 / 722 | 289 | 32 | 0 | 9/10 | 215/244 | 3.33 |
| both_noise | 1544 / 725 | 230 | 35 | 0 | 9/10 | 215/244 | 3.34 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| dev_noise | 62 | 2 | 4 | 32 | 45 | 99 | 38 | 6 | 3 |
| place_noise | 64 | 2 | 3 | 32 | 47 | 96 | 38 | 6 | 3 |
| both_noise | 73 | 2 | 8 | 24 | 7 | 74 | 36 | 5 | 3 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| dev_noise | relaxed | 30 | 2.53 | 2.880 | 0.68 | 0.99 | 3.43 | 110 | 54 |
| dev_noise | balanced | 85 | 4.39 | 2.832 | 1.23 | 1.63 | 3.80 | 67 | 86 |
| dev_noise | full | 45 | 5.29 | 2.634 | 1.21 | 2.38 | 3.78 | 62 | 105 |
| place_noise | relaxed | 30 | 2.53 | 2.864 | 0.66 | 1.01 | 3.42 | 113 | 53 |
| place_noise | balanced | 85 | 4.39 | 2.842 | 1.24 | 1.59 | 3.81 | 66 | 86 |
| place_noise | full | 45 | 5.30 | 2.644 | 1.25 | 2.38 | 3.78 | 60 | 107 |
| both_noise | relaxed | 30 | 2.59 | 2.845 | 0.65 | 1.03 | 3.53 | 105 | 57 |
| both_noise | balanced | 85 | 4.63 | 2.801 | 1.17 | 1.88 | 3.72 | 55 | 89 |
| both_noise | full | 45 | 5.77 | 2.706 | 1.31 | 2.62 | 3.96 | 38 | 113 |

## Each arm against `dev_noise`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

### `place_noise` minus `dev_noise`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.005 | -0.010 to +0.022 | 0.016 | 0.1 | 9 | 146 | 5 | -0.06 | -0.67 |
| Great or better (4-5), places a day | +0.012 | -0.016 to +0.047 | 0.031 | 0.25 | 7 | 147 | 6 | +0.00 | -0.67 |
| Fine or worse (1-2), places a day | -0.017 | -0.048 to +0.009 | 0.029 | 0.25 | 4 | 148 | 8 | -0.33 | -1.00 |
| The day's best place | +0.003 | -0.019 to +0.029 | 0.024 | 0.25 | 4 | 152 | 4 | +0.00 | -0.67 |
| Places a day | +0.001 | -0.018 to +0.021 | 0.019 | 0.25 | 6 | 148 | 6 | +0.00 | -0.50 |
| Minutes left at the end of the day | -0.627 | -2.615 to +1.027 | 1.821 | 15 | 6 | 147 | 7 | -15.00 | -56.00 |
| NDCG@10 of the model's order | +0.017 | +0.009 to +0.025 | 0.008 | 0.02 | 47 | 101 | 12 | -0.04 | -0.11 |
| Mean rating of its top four | +0.037 | -0.003 to +0.082 | 0.042 | 0.1 | 31 | 110 | 19 | -0.25 | -1.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +0.473 | -0.350 to +1.375 | 0.863 | 5 | 10 | 142 | 8 | -5.50 | -20.00 |

### `both_noise` minus `dev_noise`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | -0.003 | -0.045 to +0.039 | 0.042 | 0.1 | 48 | 64 | 48 | -0.47 | -1.00 |
| Great or better (4-5), places a day | -0.010 | -0.072 to +0.058 | 0.065 | 0.25 | 33 | 91 | 36 | -0.67 | -2.00 |
| Fine or worse (1-2), places a day | +0.211 | +0.049 to +0.373 | 0.162 | 0.25 | 58 | 61 | 41 | -1.00 | -2.50 |
| The day's best place | +0.028 | -0.053 to +0.118 | 0.085 | 0.25 | 31 | 102 | 27 | -1.00 | -2.00 |
| Places a day | +0.275 | +0.080 to +0.490 | 0.205 | 0.25 | 55 | 67 | 38 | -1.00 | -2.50 |
| Minutes left at the end of the day | -14.245 | -22.768 to -6.293 | 8.238 | 15 | 38 | 63 | 59 | -108.50 | -244.50 |
| NDCG@10 of the model's order | +0.025 | +0.014 to +0.036 | 0.011 | 0.02 | 73 | 58 | 29 | -0.11 | -0.28 |
| Mean rating of its top four | +0.062 | +0.001 to +0.126 | 0.062 | 0.1 | 56 | 65 | 39 | -0.64 | -1.50 |
| NDCG@10, places never answered about | +0.007 | -0.001 to +0.016 | 0.009 | 0.02 | 52 | 68 | 40 | -0.10 | -0.18 |
| Top four, places never answered about | -0.012 | -0.059 to +0.034 | 0.046 | 0.1 | 38 | 84 | 38 | -0.50 | -1.50 |
| Minutes travelled a day | +4.458 | +2.056 to +7.095 | 2.519 | 5 | 65 | 64 | 31 | -21.00 | -29.00 |

## What each arm adds and drops, against `dev_noise`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| place_noise | all | 160 | 61 | 2.97 | 31% | 36% | 60 | 2.78 | 1390 | 2.81 |
| place_noise | relaxed | 30 | 5 | 2.80 | 20% | 60% | 5 | 3.40 | 153 | 2.84 |
| place_noise | balanced | 85 | 39 | 3.03 | 31% | 28% | 39 | 2.77 | 751 | 2.90 |
| place_noise | full | 45 | 17 | 2.88 | 35% | 47% | 16 | 2.62 | 486 | 2.66 |
| both_noise | all | 160 | 475 | 2.60 | 17% | 50% | 381 | 2.69 | 1069 | 2.85 |
| both_noise | relaxed | 30 | 51 | 2.75 | 18% | 43% | 46 | 2.80 | 112 | 2.88 |
| both_noise | balanced | 85 | 256 | 2.57 | 15% | 50% | 213 | 2.79 | 577 | 2.93 |
| both_noise | full | 45 | 168 | 2.60 | 21% | 51% | 122 | 2.48 | 380 | 2.72 |


## By scenario: mean rating of planned places, each arm minus `dev_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | place_noise | both_noise |
|---|---|---|---|
| food_markets |  | -0.04 | +0.17 |
| food_as_occasion |  | -0.13 | +0.02 |
| big_museums |  | -0.04 | -0.11 |
| quiet_history |  | +0.00 | +0.00 |
| modern_art_design |  | +0.00 | -0.26 |
| green_and_quiet |  | +0.00 | -0.13 |
| long_walkers |  | +0.00 | +0.18 |
| views_and_skyline |  | +0.04 | +0.04 |
| on_the_water |  | +0.00 | -0.13 |
| active_doers |  | -0.02 | +0.01 |
| anti_famous |  | +0.00 | -0.11 |
| first_time_icons |  | +0.00 | +0.13 |
| shops_and_streets |  | -0.02 | +0.08 |
| evening_buzz |  | +0.00 | +0.12 |
| young_children |  | +0.00 | +0.18 |
| teenagers |  | +0.00 | -0.04 |
| recharge |  | +0.00 | -0.02 |
| photographers |  | +0.01 | +0.02 |
| how_things_work |  | +0.00 | -0.06 |
| books_and_music |  | +0.01 | -0.16 |
| slow_weekend_for_two |  | +0.00 | -0.01 |
| free_things_only |  | +0.00 | +0.04 |
| special_and_bookable |  | +0.00 | +0.02 |
| little_walking |  | +0.00 | -0.22 |
| loved_but_dear | loved but expensive | +0.12 | +0.17 |
| loved_but_far | loved but distant | +0.03 | +0.09 |
| loved_against_type | loved with low category preference | +0.00 | -0.05 |
| promised_places | must-go vs loved | +0.00 | -0.06 |
| tastes_have_changed | conflicting history | +0.02 | -0.17 |
| hard_to_please | harsh answering style | +0.03 | +0.15 |
| easily_delighted | generous answering style | +0.15 | +0.15 |
| never_been | no history | +0.00 | -0.13 |

## By scenario: Great-or-better places a day, each arm minus `dev_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | place_noise | both_noise |
|---|---|---|---|
| food_markets |  | -0.10 | +0.20 |
| food_as_occasion |  | -0.13 | -0.13 |
| big_museums |  | -0.13 | -0.13 |
| quiet_history |  | +0.00 | +0.00 |
| modern_art_design |  | +0.00 | -0.30 |
| green_and_quiet |  | +0.00 | -0.20 |
| long_walkers |  | +0.00 | +0.00 |
| views_and_skyline |  | +0.10 | -0.10 |
| on_the_water |  | +0.00 | -0.10 |
| active_doers |  | +0.00 | -0.20 |
| anti_famous |  | +0.00 | -0.10 |
| first_time_icons |  | +0.00 | +0.27 |
| shops_and_streets |  | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.30 |
| young_children |  | +0.00 | +0.10 |
| teenagers |  | +0.00 | -0.10 |
| recharge |  | +0.00 | +0.10 |
| photographers |  | -0.10 | +0.20 |
| how_things_work |  | +0.00 | -0.20 |
| books_and_music |  | +0.07 | -0.27 |
| slow_weekend_for_two |  | +0.00 | -0.20 |
| free_things_only |  | +0.00 | +0.10 |
| special_and_bookable |  | +0.00 | +0.10 |
| little_walking |  | +0.00 | -0.07 |
| loved_but_dear | loved but expensive | +0.10 | +0.00 |
| loved_but_far | loved but distant | +0.10 | +0.20 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 |
| promised_places | must-go vs loved | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.10 | -0.20 |
| hard_to_please | harsh answering style | +0.00 | +0.30 |
| easily_delighted | generous answering style | +0.40 | +0.40 |
| never_been | no history | +0.00 | -0.30 |

## By scenario: the model's top four among places never answered about, each arm minus `dev_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | place_noise | both_noise |
|---|---|---|---|
| food_markets |  | +0.00 | +0.20 |
| food_as_occasion |  | +0.00 | +0.11 |
| big_museums |  | +0.00 | -0.30 |
| quiet_history |  | +0.00 | +0.10 |
| modern_art_design |  | +0.00 | +0.12 |
| green_and_quiet |  | +0.00 | -0.16 |
| long_walkers |  | +0.00 | +0.20 |
| views_and_skyline |  | +0.00 | -0.05 |
| on_the_water |  | +0.00 | -0.01 |
| active_doers |  | +0.00 | +0.14 |
| anti_famous |  | +0.00 | +0.00 |
| first_time_icons |  | +0.00 | +0.05 |
| shops_and_streets |  | +0.00 | -0.10 |
| evening_buzz |  | +0.00 | -0.15 |
| young_children |  | +0.00 | +0.10 |
| teenagers |  | +0.00 | -0.12 |
| recharge |  | +0.00 | -0.25 |
| photographers |  | +0.00 | -0.05 |
| how_things_work |  | +0.00 | -0.15 |
| books_and_music |  | +0.00 | +0.05 |
| slow_weekend_for_two |  | +0.00 | +0.23 |
| free_things_only |  | +0.00 | -0.05 |
| special_and_bookable |  | +0.00 | -0.05 |
| little_walking |  | +0.00 | +0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.00 | -0.10 |
| loved_against_type | loved with low category preference | +0.00 | +0.20 |
| promised_places | must-go vs loved | +0.00 | -0.05 |
| tastes_have_changed | conflicting history | +0.00 | -0.05 |
| hard_to_please | harsh answering style | +0.00 | -0.25 |
| easily_delighted | generous answering style | +0.00 | +0.00 |
| never_been | no history | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | dev_noise: planned · mean rating of the other places | place_noise: planned · mean rating of the other places | both_noise: planned · mean rating of the other places |
|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.78 | 4 of 4 · 2.82 | 4 of 4 · 2.87 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.03 | 1 of 4 · 3.03 | 1 of 4 · 3.11 |
| loved_against_type (loved with low category preference) | 5 of 5 | 2 of 5 · 3.38 | 2 of 5 · 3.38 | 4 of 5 · 3.33 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
