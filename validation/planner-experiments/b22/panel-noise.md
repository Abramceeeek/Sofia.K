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
| base_noise | `dev_candidate,det_search,fill_fix` at 100 solutions/s | theirs, 25% replaced | 1f86be9 | 160/160 | 0 | 183 |
| vc_065_noise | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.65 | theirs, 25% replaced | 1f86be9 | 160/160 | 0 | 254 |
| vc_050_noise | `dev_candidate,det_search,fill_fix,value_choice` at 100 solutions/s; an extra place needs a chance of Good of 0.5 | theirs, 25% replaced | 1f86be9 | 160/160 | 0 | 256 |

## Experience value, by the hidden ratings (higher is better, except "Fine or worse")

| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Places a day | Good or better |
|---|---|---|---|---|---|---|
| base_noise | 2.785 | 1.12 | 1.73 | 3.73 | 4.31 | 59% |
| vc_065_noise | 2.798 | 1.08 | 1.66 | 3.68 | 4.05 | 59% |
| vc_050_noise | 2.793 | 1.15 | 1.79 | 3.74 | 4.40 | 59% |

An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can raise it, so read the mean beside the per-day counts and the day's best place.

## The model's order of the cards, no solver in the way (higher is better)

| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |
|---|---|---|---|---|
| base_noise | 0.584 | 2.96 | 0.581 | 2.90 |
| vc_065_noise | 0.584 | 2.96 | 0.581 | 2.90 |
| vc_050_noise | 0.584 | 2.96 | 0.581 | 2.90 |

The best four cards by each traveller's own hidden ratings average 4.43 (a ceiling no plan can reach: it ignores hours, journeys and money). "Never answered about" leaves out the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: it is inference, not memory. Cards the model scores the same count as their average over any order.

## Journey burden, and the time left at the end of the day

| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | Minutes left at the end of the day |
|---|---|---|---|---|
| base_noise | 85.4 | 64 of 340 | 0 | 72.5 |
| vc_065_noise | 81.9 | 52 of 340 | 0 | 91.7 |
| vc_050_noise | 86.9 | 66 of 340 | 0 | 75.1 |

## Constraint compliance and coverage

| Arm | Main places planned / asked | Days short of the places asked | Gate failures | Travellers with none | Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |
|---|---|---|---|---|---|---|---|---|
| base_noise | 1269 / 1065 | 43 of 340 | 288 | 30 | 0 | 9/10 | 210/244 | 3.33 |
| vc_065_noise | 1221 / 1065 | 5 of 340 | 287 | 28 | 0 | 8/10 | 211/244 | 3.34 |
| vc_050_noise | 1318 / 1065 | 5 of 340 | 261 | 31 | 0 | 8/10 | 211/244 | 3.34 |

| Gate failures by check | G11 | G11x | G12 | G15 | G2a | G2b | G3 | G3b | G8 |
|---|---|---|---|---|---|---|---|---|---|
| base_noise | 62 | 2 | 4 | 33 | 43 | 99 | 38 | 6 | 3 |
| vc_065_noise | 50 | 2 | 0 | 30 | 5 | 156 | 38 | 6 | 2 |
| vc_050_noise | 63 | 3 | 3 | 30 | 5 | 115 | 38 | 6 | 1 |

The gate's checks were written for its own six travellers. A loved place counts for the gate only when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.

A main place is a planned stop that is not a meal (a slot, or a food card planned as the lunch or dinner), a coffee, the person's own time or a seated rest; the number asked is each day's own (their places a day; lunch is extra). A day is short when it holds fewer main places than that, a day with nothing planned included. The experience measures above count every card with a hidden rating, a food card planned as the meal included.


## By day feel

Plain means over the travellers of each day feel (the scenarios' own "day_feel"), a description with no interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a test.

| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |
|---|---|---|---|---|---|---|---|---|---|
| base_noise | relaxed | 30 | 2.53 | 2.880 | 0.68 | 0.99 | 3.43 | 110 | 54 |
| base_noise | balanced | 85 | 4.41 | 2.830 | 1.23 | 1.64 | 3.80 | 65 | 86 |
| base_noise | full | 45 | 5.31 | 2.634 | 1.21 | 2.40 | 3.79 | 62 | 105 |
| vc_065_noise | relaxed | 30 | 2.53 | 2.871 | 0.69 | 1.01 | 3.48 | 107 | 56 |
| vc_065_noise | balanced | 85 | 4.15 | 2.847 | 1.20 | 1.60 | 3.72 | 87 | 82 |
| vc_065_noise | full | 45 | 4.86 | 2.657 | 1.13 | 2.20 | 3.74 | 91 | 100 |
| vc_050_noise | relaxed | 30 | 2.53 | 2.871 | 0.69 | 1.01 | 3.48 | 107 | 56 |
| vc_050_noise | balanced | 85 | 4.58 | 2.837 | 1.25 | 1.72 | 3.79 | 66 | 88 |
| vc_050_noise | full | 45 | 5.30 | 2.658 | 1.24 | 2.44 | 3.81 | 71 | 106 |

## Each arm against `base_noise`, traveller by traveller

Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each keeping its travellers). "Detectable" is half the interval's width: a true difference smaller than that can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes travelled), and whether more free time at the end of a day is good is the founder's to say.

### `vc_065_noise` minus `base_noise`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.013 | -0.017 to +0.043 | 0.030 | 0.1 | 39 | 86 | 35 | -0.23 | -0.40 |
| Great or better (4-5), places a day | -0.037 | -0.079 to +0.004 | 0.042 | 0.25 | 15 | 117 | 28 | -0.50 | -1.00 |
| Fine or worse (1-2), places a day | -0.074 | -0.151 to +0.008 | 0.080 | 0.25 | 33 | 84 | 43 | -1.00 | -1.50 |
| The day's best place | -0.048 | -0.106 to +0.001 | 0.054 | 0.25 | 14 | 125 | 21 | -0.50 | -1.50 |
| Places a day | -0.263 | -0.378 to -0.149 | 0.115 | 0.25 | 23 | 79 | 58 | -1.50 | -2.50 |
| Minutes left at the end of the day | +19.184 | +11.249 to +27.175 | 7.963 | 15 | 56 | 84 | 20 | -30.50 | -54.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | -3.560 | -5.628 to -1.485 | 2.071 | 5 | 27 | 80 | 53 | -25.50 | -46.50 |

### `vc_050_noise` minus `base_noise`

| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |
|---|---|---|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.009 | -0.020 to +0.040 | 0.030 | 0.1 | 33 | 95 | 32 | -0.25 | -0.40 |
| Great or better (4-5), places a day | +0.024 | -0.018 to +0.073 | 0.045 | 0.25 | 21 | 121 | 18 | -0.50 | -0.50 |
| Fine or worse (1-2), places a day | +0.059 | -0.023 to +0.144 | 0.083 | 0.25 | 42 | 88 | 30 | -0.67 | -1.50 |
| The day's best place | +0.009 | -0.041 to +0.053 | 0.047 | 0.25 | 19 | 129 | 12 | -0.50 | -1.00 |
| Places a day | +0.084 | +0.023 to +0.146 | 0.061 | 0.25 | 44 | 89 | 27 | -0.67 | -1.50 |
| Minutes left at the end of the day | +2.649 | -0.731 to +6.433 | 3.582 | 15 | 33 | 96 | 31 | -35.00 | -61.00 |
| NDCG@10 of the model's order | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Mean rating of its top four | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| NDCG@10, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.02 | 0 | 160 | 0 | +0.00 | +0.00 |
| Top four, places never answered about | +0.000 | +0.000 to +0.000 | 0.000 | 0.1 | 0 | 160 | 0 | +0.00 | +0.00 |
| Minutes travelled a day | +1.511 | +0.017 to +2.930 | 1.457 | 5 | 41 | 90 | 29 | -18.00 | -33.50 |

## What each arm adds and drops, against `base_noise`

A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden ratings of those cards; "Great or better" is 4-5 and "Fine or worse" 1-2, as a share of the places added. The day-feel rows describe a few scenarios each; they are not tests.

| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | Mean rating dropped | Kept | Mean rating kept |
|---|---|---|---|---|---|---|---|---|---|---|
| vc_065_noise | all | 160 | 197 | 2.56 | 17% | 53% | 289 | 2.61 | 1170 | 2.85 |
| vc_065_noise | relaxed | 30 | 15 | 3.00 | 27% | 33% | 15 | 3.07 | 143 | 2.84 |
| vc_065_noise | balanced | 85 | 115 | 2.56 | 17% | 53% | 163 | 2.64 | 630 | 2.95 |
| vc_065_noise | full | 45 | 67 | 2.48 | 13% | 57% | 111 | 2.49 | 397 | 2.71 |
| vc_050_noise | all | 160 | 255 | 2.62 | 16% | 49% | 230 | 2.55 | 1229 | 2.85 |
| vc_050_noise | relaxed | 30 | 15 | 3.00 | 27% | 33% | 15 | 3.07 | 143 | 2.84 |
| vc_050_noise | balanced | 85 | 152 | 2.59 | 14% | 49% | 125 | 2.50 | 668 | 2.96 |
| vc_050_noise | full | 45 | 88 | 2.61 | 18% | 52% | 90 | 2.53 | 418 | 2.69 |

## How each day was chosen (arms with `value_choice`)

From the experiment's own log. A stretch is one planned part of a day; its first try has the number of stops asked for, the others up to the day feel's extra places. A place is a main place (not a meal, a coffee, their own time or a seated rest). "Fuller" counts the stretches where a try with more places than they asked for was worth more to the traveller and was kept. "The places asked, from a later try" is a try with more stops that holds exactly the number asked: kept because the first try fell short of it (a stop spent on a rest), or because it was worth more. "As asked, the rest left out": no try held the places asked for, so the day as asked was planned once more without the seated rests, and that day holds them. "Short" is a stretch where the day kept holds fewer places than they asked for: no try held them all. "By minutes, another day" counts the stretches where the rule without the experiment (the fewest minutes wrong) would have kept a different one of these same tries. "Refused, fewer places" counts tries that were worth more than the day kept but held fewer of the places asked for (the number asked for is never reduced). The last four columns are the re-plan that removes a crossing back across London, which still judges by minutes and runs after the choice, so the day delivered can differ from the try kept: how often it was kept, how often it dropped a place or lowered the day's worth, and the mean change in worth (utility units; 0.25 is about £10 at the population's cost weight).

| Arm | Day feel | Stretches | Kept as asked | As asked, the rest left out | Fuller: +1 | Fuller: +2 or more | The places asked, from a later try | Short | By minutes, another day | Tries with extra places | Refused, fewer places | Re-plans kept | dropped a place | worth fell | Mean change in worth |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| vc_065_noise | all | 340 | 147 | 54 | 57 | 50 | 27 | 5 | 172 | 685 | 206 | 14 | 4 | 10 | -0.137 |
| vc_065_noise | relaxed | 65 | 51 | 12 | 0 | 0 | 0 | 2 | 12 | 0 | 11 | 1 | 0 | 0 | +0.023 |
| vc_065_noise | balanced | 180 | 67 | 25 | 39 | 36 | 13 | 0 | 103 | 343 | 88 | 7 | 1 | 5 | -0.024 |
| vc_065_noise | full | 95 | 29 | 17 | 18 | 14 | 14 | 3 | 57 | 342 | 107 | 6 | 3 | 5 | -0.295 |
| vc_050_noise | all | 340 | 92 | 48 | 83 | 84 | 28 | 5 | 143 | 688 | 122 | 20 | 8 | 12 | -0.143 |
| vc_050_noise | relaxed | 65 | 51 | 12 | 0 | 0 | 0 | 2 | 12 | 0 | 11 | 1 | 0 | 0 | +0.023 |
| vc_050_noise | balanced | 180 | 25 | 21 | 64 | 54 | 16 | 0 | 79 | 342 | 52 | 12 | 3 | 6 | +0.026 |
| vc_050_noise | full | 95 | 16 | 15 | 19 | 30 | 12 | 3 | 52 | 346 | 59 | 7 | 5 | 6 | -0.458 |


## By scenario: mean rating of planned places, each arm minus `base_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065_noise | vc_050_noise |
|---|---|---|---|
| food_markets |  | +0.04 | +0.04 |
| food_as_occasion |  | +0.00 | +0.00 |
| big_museums |  | +0.10 | +0.11 |
| quiet_history |  | -0.04 | -0.04 |
| modern_art_design |  | -0.17 | -0.03 |
| green_and_quiet |  | +0.00 | +0.00 |
| long_walkers |  | +0.07 | +0.11 |
| views_and_skyline |  | -0.02 | +0.01 |
| on_the_water |  | -0.05 | -0.11 |
| active_doers |  | -0.02 | -0.01 |
| anti_famous |  | +0.08 | -0.00 |
| first_time_icons |  | +0.10 | +0.13 |
| shops_and_streets |  | -0.13 | -0.18 |
| evening_buzz |  | -0.02 | +0.00 |
| young_children |  | -0.05 | +0.05 |
| teenagers |  | -0.05 | +0.01 |
| recharge |  | +0.00 | +0.00 |
| photographers |  | +0.04 | +0.08 |
| how_things_work |  | +0.08 | +0.06 |
| books_and_music |  | -0.07 | -0.07 |
| slow_weekend_for_two |  | +0.00 | +0.00 |
| free_things_only |  | +0.03 | -0.06 |
| special_and_bookable |  | +0.12 | +0.08 |
| little_walking |  | -0.15 | -0.15 |
| loved_but_dear | loved but expensive | +0.11 | -0.03 |
| loved_but_far | loved but distant | +0.24 | +0.27 |
| loved_against_type | loved with low category preference | +0.05 | -0.02 |
| promised_places | must-go vs loved | -0.03 | -0.06 |
| tastes_have_changed | conflicting history | +0.00 | -0.03 |
| hard_to_please | harsh answering style | +0.10 | +0.10 |
| easily_delighted | generous answering style | -0.03 | -0.01 |
| never_been | no history | +0.11 | +0.03 |

## By scenario: Great-or-better places a day, each arm minus `base_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065_noise | vc_050_noise |
|---|---|---|---|
| food_markets |  | -0.10 | -0.10 |
| food_as_occasion |  | +0.00 | +0.00 |
| big_museums |  | -0.20 | +0.07 |
| quiet_history |  | +0.00 | +0.00 |
| modern_art_design |  | -0.20 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 |
| long_walkers |  | -0.10 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 |
| on_the_water |  | -0.10 | +0.00 |
| active_doers |  | -0.10 | +0.00 |
| anti_famous |  | +0.10 | +0.10 |
| first_time_icons |  | +0.07 | +0.27 |
| shops_and_streets |  | -0.10 | -0.10 |
| evening_buzz |  | +0.10 | +0.10 |
| young_children |  | +0.10 | +0.00 |
| teenagers |  | -0.20 | -0.10 |
| recharge |  | +0.00 | +0.00 |
| photographers |  | +0.00 | +0.20 |
| how_things_work |  | +0.00 | -0.10 |
| books_and_music |  | -0.13 | -0.13 |
| slow_weekend_for_two |  | +0.00 | +0.00 |
| free_things_only |  | -0.20 | -0.10 |
| special_and_bookable |  | +0.00 | +0.10 |
| little_walking |  | -0.13 | -0.13 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.20 | +0.50 |
| loved_against_type | loved with low category preference | +0.00 | -0.10 |
| promised_places | must-go vs loved | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | -0.20 | -0.10 |
| hard_to_please | harsh answering style | +0.20 | +0.20 |
| easily_delighted | generous answering style | -0.30 | +0.10 |
| never_been | no history | +0.10 | +0.10 |

## By scenario: the model's top four among places never answered about, each arm minus `base_noise`

Each cell is the mean of five travellers' paired differences: a description, with no interval.

| Scenario | Written to exercise | vc_065_noise | vc_050_noise |
|---|---|---|---|
| food_markets |  | +0.00 | +0.00 |
| food_as_occasion |  | +0.00 | +0.00 |
| big_museums |  | +0.00 | +0.00 |
| quiet_history |  | +0.00 | +0.00 |
| modern_art_design |  | +0.00 | +0.00 |
| green_and_quiet |  | +0.00 | +0.00 |
| long_walkers |  | +0.00 | +0.00 |
| views_and_skyline |  | +0.00 | +0.00 |
| on_the_water |  | +0.00 | +0.00 |
| active_doers |  | +0.00 | +0.00 |
| anti_famous |  | +0.00 | +0.00 |
| first_time_icons |  | +0.00 | +0.00 |
| shops_and_streets |  | +0.00 | +0.00 |
| evening_buzz |  | +0.00 | +0.00 |
| young_children |  | +0.00 | +0.00 |
| teenagers |  | +0.00 | +0.00 |
| recharge |  | +0.00 | +0.00 |
| photographers |  | +0.00 | +0.00 |
| how_things_work |  | +0.00 | +0.00 |
| books_and_music |  | +0.00 | +0.00 |
| slow_weekend_for_two |  | +0.00 | +0.00 |
| free_things_only |  | +0.00 | +0.00 |
| special_and_bookable |  | +0.00 | +0.00 |
| little_walking |  | +0.00 | +0.00 |
| loved_but_dear | loved but expensive | +0.00 | +0.00 |
| loved_but_far | loved but distant | +0.00 | +0.00 |
| loved_against_type | loved with low category preference | +0.00 | +0.00 |
| promised_places | must-go vs loved | +0.00 | +0.00 |
| tastes_have_changed | conflicting history | +0.00 | +0.00 |
| hard_to_please | harsh answering style | +0.00 | +0.00 |
| easily_delighted | generous answering style | +0.00 | +0.00 |
| never_been | no history | +0.00 | +0.00 |

## The named cases: is the loved place planned, and what does the day around it look like?

In these scenarios each traveller has one card on file as an earlier rating of Great or better that is dear (£10 or more), far (over 6 km from Charing Cross) or of the kind of place they rate lowest. "Has the case" counts the travellers with such a card. The no-answers arm never sees it.

| Scenario | Has the case | base_noise: planned · mean rating of the other places | vc_065_noise: planned · mean rating of the other places | vc_050_noise: planned · mean rating of the other places |
|---|---|---|---|---|
| loved_but_dear (loved but expensive) | 4 of 5 | 2 of 4 · 2.78 | 3 of 4 · 2.79 | 2 of 4 · 2.73 |
| loved_but_far (loved but distant) | 4 of 5 | 1 of 4 · 3.03 | 1 of 4 · 3.29 | 1 of 4 · 3.19 |
| loved_against_type (loved with low category preference) | 5 of 5 | 2 of 5 · 3.38 | 2 of 5 · 3.42 | 2 of 5 · 3.37 |

## What this can and cannot show

- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each invented traveller would enjoy, by scenario, with the worst cases named.
- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are all cast by a language model, whose idea of a place overlaps with the tags' author's.
- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.
- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures were final; nothing was tuned on them, but they are not a clean hold-out.
