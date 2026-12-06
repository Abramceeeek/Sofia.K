# Batch 22: a trip day chosen by what it is worth, and a bar for an extra place (m403)

**6 December 2026. Branch only: `claude/place-recommendation-algo-tkoqhw`, draft PR #6 against the development branch. Nothing in production changes: both new rules are planner experiments, off by default, and with neither named a trip's output is byte for byte what it was. No real rating exists yet, so everything below is the Brain judged by its own rules (the gate) and by 160 invented travellers (the panel). None of it is evidence that real people will enjoy ODYS more.**

You asked for both of Batch 21's next steps: choose each trip day by the person's own value instead of the fewest minutes wrong, with a sweep so you can set the level with evidence; and re-set the extra-place bar so `level_free` stops adding ordinary places. Both are built, measured and reviewed five times.

## Decision first: four things for you

| # | Question | My recommendation | The evidence in one line |
|---|---|---|---|
| 1 | Add **`value_choice`** (the day chosen by its worth) to the development default? | **Yes.** | It repairs a fault: a seated rest planned as one of the places asked for. Days that hold fewer places than asked fall from 39 of 340 to 6 at every setting, and no gate day is short. At the lowest bar the days are otherwise the development planner's by the hidden ratings (Great-or-better places +0.00 a day, Fine-or-worse 0.00, places +0.03). |
| 2 | Where to set **the bar for an extra place**? It is yours to set, by day feel. | **0.65 for Balanced, 0.5 for Full.** | Up to 0.65 the panel shows no loss of Great places; at 0.75 it does (-0.09 a day, interval -0.14 to -0.04). A Balanced day at 0.65 has 0.3 fewer places, ends 23 minutes earlier and travels 5 minutes less. A Full day at 0.5 stays as full as today's, which is what that traveller asked for and what your own rule says (m346: Full ends no more than 45 minutes early). The alternative is 0.65 for both, as the code has it now. |
| 3 | Add **`level_free`** now that the bar is re-set? | **Still not yet.** Leave `extra_top` unused. | Beside `value_choice` it no longer adds ordinary places (Fine-or-worse +0.00 a day, interval -0.15 to +0.15), which was the question. But its gain in Great places goes with them (-0.02, interval -0.09 to +0.06). What is left is a better order of the cards that does not reach the plans. |
| 4 | Use `value_choice` together with Batch 21's **`loved_value`**? | **Yes**, if you took Batch 21's recommendation 1. | They add up: Great-or-better places +0.06 a day over `value_choice` alone (interval +0.00 to +0.13), and 222 of 247 loved places planned (213 today). |

If you agree with 1, 2 and 4, the development default becomes `dev_candidate + loved_value + fill_fix + value_choice`, with the bar at 0.65 for Balanced and 0.5 for Full. Measured as one configuration against the development planner (`b22/panel-recommended.md`): Great-or-better places +0.05 a day (interval -0.02 to +0.12), Fine-or-worse **-0.10 (-0.19 to -0.01)**, places -0.15, the day ends 12 minutes earlier, 2 minutes less travel, 7 days short of the places asked instead of 39, and 222 of 247 loved places planned instead of 213. On the mean rating of their places 55 travellers are better off, 31 worse and 74 the same. Production stays as it is until real ratings say otherwise.

**One thing the bar cannot do,** and you should know it before you set it: it cannot make an extra place as good as the places asked for. On the panel an extra place is Great about one time in six, against one in three for a place asked for, and Fine or worse nearly half the time, **at every bar**. The bar decides how many such places a day gets, not how good they are. The reason is in "What the bar means" below.

## What was built

| Piece | Flag | What it does | Where |
|---|---|---|---|
| The day chosen by its worth | `value_choice` | A stretch's tries (the stops asked for, then up to the day feel's extra places) are compared by what the day is worth to the person. The try kept holds the most of the places asked for and, among those, is worth the most | `api.py` (`trip_days`), `dayplan.py`, `experiments.py` |
| The bar for an extra place | `BRAIN_EXTRA_BAR_P` | The chance of Good an extra place needs, by day feel: 0.65 in the code (today's "strong match"), settable from 0.5 (the floor) to 0.95 | `experiments.py`, `config.py` |
| A rest is not a place | part of `value_choice` | Where a try spent a stop on a seated rest and no try holds the places asked for, the day as asked is planned once more with the rest left out, and kept if it holds more of them. Never a rest they asked for by name | `api.py` |
| Extras among the person's best | `extra_top` | An extra place must also be among the person's own best 13 cards. Written for `level_free` | `dayplan.py` |
| The choice's own log | none (a log) | Every try: the places it held, what it was worth, the minutes wrong, whether it was kept, and what the later crossing-back re-plan did. Dates, counts and model numbers only | `api.py` |
| The panel counts main places | none (a script) | Every arm reports its main places and the days short of the number asked, as the gate counts them | `scripts/panel_bench.py` |
| The gate at another bar | none (a script) | `BRAIN_EXTRA_BAR_P` reaches the gate; the report carries the bar in its name | `scripts/london_gate.py` |

**What a day is worth.** Each main place counts for its appeal over the bar, plus the person's own weight on a fuller day. Each meal counts for the value the solver ranks one meal against another by. Every journey is charged in full. Only what was planned counts: a stay lengthened afterwards earns nothing.

**What the rule never does.** It never keeps a day with fewer places than asked when a try holds more of them. It never adds a place under the bar, and the bar is never under the floor. A main place is what the gate counts: not a meal, a coffee, the person's own time or a seated rest.

**What it still leaves to minutes.** The re-plan that removes a crossing back across London runs after the choice and still judges by minutes. Under the experiment it can no longer leave fewer than the places asked for, but it can drop an extra place or lower the day's worth. On the panel at 0.65 it was kept on 11 of 340 days, dropped an extra place on 2 and lowered the day's worth on 6. Over the 11 its mean effect on the worth was a loss of about £8 at the population's cost weight.

## The panel (160 synthetic travellers; `b22/panel.md` has every arm, `b22/extra-tables.md` the tables by day feel and the ones below it does not draw)

**The three warnings from Batch 21 still stand.** Each traveller's answers and hidden ratings were written in one pass, so the panel flatters any rule that trusts an answer. The assessors share an idea of each place with whoever wrote the tags. A scenario's row is a mean of five people. And one more for this batch: **the panel has no value for free time.** It can count the places a bar removes and how they were rated. It cannot say whether an hour less in the day is a loss or a relief. That part is yours.

Search at 100 solutions a second for every arm; all 17 arms planned all 160 travellers with no search hitting its time cap. `base` is the development planner (`dev_candidate + fill_fix`). It gave the same plans, stop for stop and minute for minute, for all 160 travellers on two commits of this batch.

### The bar, from 0.5 to 0.85

| | `base` | 0.50 | 0.57 | **0.65** | 0.75 | 0.85 |
|---|---|---|---|---|---|---|
| Places a day | 4.45 | 4.49 | 4.41 | **4.17** | 3.77 | 3.54 |
| Great-or-better places a day | 1.30 | 1.30 | 1.29 | **1.27** | 1.21 | 1.18 |
| Fine-or-worse places a day | 1.63 | 1.63 | 1.60 | **1.50** | 1.32 | 1.22 |
| The day's best place (1 to 5) | 3.84 | 3.86 | 3.85 | **3.83** | 3.81 | 3.79 |
| Minutes left at the end of the day | 69 | 72 | 75 | **87** | 104 | 114 |
| Minutes travelled a day | 88 | 89 | 88 | **84** | 80 | 77 |
| Days over the travel target, of 340 | 79 | 80 | 75 | **63** | 46 | 39 |
| Days short of the places asked, of 340 | 39 | 6 | 6 | **6** | 6 | 6 |

Paired, traveller by traveller, against `base` (95% intervals; bold excludes zero):

| Measure | 0.50 | 0.65 | 0.75 |
|---|---|---|---|
| Great-or-better places a day | +0.00 (-0.04 to +0.04) | -0.03 (-0.08 to +0.02) | **-0.09 (-0.14 to -0.04)** |
| Fine-or-worse places a day | 0.00 (-0.09 to +0.10) | **-0.13 (-0.23 to -0.03)** | **-0.31 (-0.44 to -0.19)** |
| Places a day | +0.03 (-0.03 to +0.10) | **-0.28 (-0.39 to -0.19)** | **-0.68 (-0.85 to -0.52)** |
| Minutes left at the end of the day | +3 (-1 to +7) | **+18 (+11 to +26)** | **+35 (+24 to +47)** |
| Minutes travelled a day | +0.2 (-1.5 to +1.7) | **-4.4 (-6.7 to -2.2)** | **-8.7 (-11.7 to -5.8)** |
| Mean rating of planned places | +0.02 (-0.02 to +0.05) | **+0.04 (+0.01 to +0.08)** | **+0.06 (+0.02 to +0.10)** |

Read across: each step up the bar takes out three to four Fine-or-worse places for every Great one, and gives back about an hour of the day for each place it takes out. At 0.65 the loss of Great places cannot be told from none. At 0.75 it can.

### By day feel

A Relaxed day has no extra places, so the bar does not touch it. What changes on a Relaxed day is only the rest fault (below).

| Day feel | Setting | Places a day | Great or better | Fine or worse | Minutes left | Minutes travelled |
|---|---|---|---|---|---|---|
| Balanced (85 travellers) | `base` | 4.45 | 1.31 | 1.59 | 66 | 86 |
| | 0.50 | 4.54 | 1.30 | 1.68 | 70 | 87 |
| | **0.65** | **4.15** | **1.28** | **1.52** | **89** | **82** |
| | 0.75 | 3.70 | 1.19 | 1.33 | 109 | 76 |
| Full (45 travellers) | `base` | 5.71 | 1.61 | 2.33 | 47 | 112 |
| | **0.50** | **5.66** | **1.61** | **2.16** | **57** | **111** |
| | 0.65 | 5.26 | 1.54 | 2.01 | 73 | 105 |
| | 0.75 | 4.70 | 1.50 | 1.73 | 98 | 99 |

- **Balanced at 0.65** against `base`: places -0.30 (interval -0.41 to -0.18), minutes left +23 (+16 to +29), travel -4.7 (-7.4 to -2.1). Great -0.03 and Fine-or-worse -0.07 are both within noise. At 0.75 the Great places fall by 0.12 (-0.19 to -0.04).
- **Full at 0.5** against `base`: places -0.05, Great +0.01, Fine-or-worse -0.17 (-0.34 to +0.02), minutes left +10 (+2 to +18). The same fullness, chosen a little better. **Full at 0.65**: places -0.44 (-0.67 to -0.27), Great -0.07 (-0.20 to +0.03), Fine-or-worse -0.33 (-0.50 to -0.11), minutes left +26.
- Your m346 rules say a Full day ends no more than 45 minutes early and a Balanced day no more than 90. On average a Full day ends 47 minutes early today, 57 at 0.5 and 73 at 0.65; a Balanced day 66 today and 89 at 0.65. That is why I recommend 0.5 for Full and 0.65 for Balanced. It is a preference, and the groups are small: 0.65 for both is a fair answer too.

**The recommended setting as one arm** (Balanced 0.65, Full 0.5), against `base`: Great -0.01 (-0.06 to +0.03), Fine-or-worse -0.08 (-0.17 to 0.00), places -0.17 (-0.26 to -0.09), minutes left +14 (+7 to +20), travel -2.5 (-4.6 to -0.5), mean rating +0.04 (+0.00 to +0.07), 6 days short. The arm is composed, not run: a traveller has one day feel and the bar is read for that day feel alone, so each traveller's record is taken from the run at their own bar. `b22/panel-recommended.md` has it, with and without `loved_value`.

### What the bar means, and what it cannot do

The bar is the model's chance that the person will rate a place Good or better. On the panel that chance does not sort places until it is high:

| The model's chance of Good | Traveller-cards | Good or better by the hidden rating | Great or better |
|---|---|---|---|
| under 0.50 | 3,480 | 27% | 7% |
| 0.50 to 0.57 | 1,372 | 39% | 10% |
| 0.57 to 0.65 | 2,047 | 43% | 12% |
| 0.65 to 0.75 | 2,775 | 50% | 17% |
| 0.75 to 0.85 | 1,532 | 67% | 30% |
| 0.85 and over | 276 | 88% | 55% |

A place the model calls 0.70 is Good or better half the time. The steep part starts at 0.75, and few cards are up there: the best ones are already in the day as the places asked for. So the extra places look the same at every bar:

| Places in the plans that are not in the plans at 0.85, with the bar at | How many | Great or better | Fine or worse | Mean rating |
|---|---|---|---|---|
| 0.75 | 120 | 18% | 49% | 2.67 |
| 0.65 | 306 | 17% | 47% | 2.64 |
| 0.50 | 444 | 16% | 44% | 2.67 |
| (`base`, the minutes rule) | 485 | 16% | 45% | 2.63 |
| *For comparison: every place in the plans at 0.85, which adds almost none* | *1,194* | *33%* | *34%* | *2.95* |

This is the same limit Batch 21 named: after the short onboarding the model knows too little to tell a fifth-best place from a ninth-best. A bar is still worth having, because it is one honest setting in place of a side effect of counting minutes. Real ratings are what will sharpen it (the calibration check is ready for them).

### How each day was chosen (at 0.65)

Of 340 planned stretches: 148 kept as asked; 113 fuller (54 with one place more, 59 with two or more); 25 where a later try held the same number of places and was worth more; **48 planned again with the rest left out** (15 Relaxed, 23 Balanced, 10 Full); 6 short. In 171 of the 340 the minutes rule would have kept a different one of the same tries.

### The rest fault (in today's planner too)

There is one seated-rest card: the Royal Festival Hall's free foyers. It is free, calm and indoors, so nothing counts against it, and the model gives it a 0.68 chance of Good on average (over the 0.65 "strong match" line for three travellers in four). Travellers rate it 2.58 of 5: Great for one in nine, Fine or worse for nearly half.

- **Today's planner and the development planner both plan it for 87 of the 160 travellers** (one day each; today's planner from Batch 21's run).
- In the development planner 39 of 340 days hold fewer places than asked (Relaxed 14 of 65, Balanced 16 of 180, Full 9 of 95), and the rest is in 34 of the 39. How often it takes a place in today's planner was not measured: that run did not record what tells a meal from a place.
- With `value_choice` the short days fall to 6 (1, 4, 1). In none of the six would leaving the rest out have helped: no try held the places asked for. The rest is still planned on 61 days at 0.5, 40 at 0.65 and 13 at 0.75, nearly always beyond the places asked for.

The Brain's own choice log could not see this. Three reviews and my own tests missed it too, because they all counted places as the rule did. The gate caught it, because it counts places your way.

### `level_free`, `extra_top` and `loved_value`

| Against `base` | `level_free` | + `extra_top` 13 | + `value_choice` 0.65 | `loved_value` + `value_choice` 0.65 |
|---|---|---|---|---|
| Great-or-better places a day | +0.06 (0.00 to +0.12) | +0.04 (-0.03 to +0.11) | -0.05 (-0.12 to +0.02) | +0.03 (-0.04 to +0.10) |
| Fine-or-worse places a day | +0.12 (-0.02 to +0.25) | +0.07 (-0.06 to +0.21) | **-0.13 (-0.26 to 0.00)** | **-0.14 (-0.25 to -0.04)** |
| Places a day | +0.18 | +0.05 | **-0.40** | **-0.25** |
| The day's best place | **+0.07** | +0.05 | -0.03 | 0.00 |
| Minutes left at the end of the day | **-11** | -4 | **+25** | **+17** |
| Days short of the places asked | 4 | 7 | 0 | 7 |

- **`extra_top` alone does half the job.** The top-13 rule cuts `level_free`'s extra places from +0.18 to +0.05 a day, but two thirds of the added ordinary places stay and the gain in Great places thins. Beside `value_choice` it changes nothing measurable. I would not use it.
- **`level_free` beside `value_choice`** compared directly with `value_choice` alone: Great -0.02 (-0.09 to +0.06), Fine-or-worse 0.00 (-0.15 to +0.15), places -0.12 (-0.33 to +0.09). It re-arranges the plans of two travellers in three (57 better, 47 worse, 56 the same on mean rating) for no net gain. The cards are still ordered better (NDCG@10 +0.012), no day is short, and meal-spacing failures fall from 30 to 9. That is not enough to adopt it on a panel this tidy; real ratings can settle it.
- **`loved_value` beside `value_choice`** compared directly with `value_choice` alone: Great **+0.06 (+0.00 to +0.13)**, the mean rating of their places the same for 137 of 160 travellers, loved places planned 222 of 247 against 216.

### With a quarter of the answers scrambled (`b22/panel-noise.md`)

The repair holds: days short fall from 43 to 5 at both bars. The bar's effect weakens, as expected when the model knows less: at 0.65 Fine-or-worse places -0.07 a day (-0.15 to +0.01), Great -0.04 (-0.08 to 0.00), the day's best place -0.05 (-0.11 to 0.00), minutes left +19. At 0.5 nothing moves except places (+0.08).

### Where it hurts

At 0.65 the scenarios that lose most on the mean rating are "on the water" (-0.25) and "easily delighted" (-0.12); on Great places, "easily delighted" (-0.5 a day) and "big museums" (-0.4). Someone who enjoys most things loses by having fewer of them: for them every extra place was a fair bet. The scenarios that gain most are "special and bookable" (+0.32) and "free things only" (+0.21). These are means of five people each.

## The London gate (eight synthetic travellers, 16 trip-days)

Deterministic search at 400 solutions for each second of the usual limit; two runs of every arm, identical stop for stop. All fail, as every configuration has since Batch 13. By your rule the count decides nothing; it is here as the compliance measure.

| Arm | Total | G2a places asked | G2b day feel | G11 travel target | G15 meal spacing | Days over the travel budget | Minutes over | Unused minutes | Places |
|---|---|---|---|---|---|---|---|---|---|
| `dev_candidate + fill_fix` (`base`) | 14 | 0 | 7 | 6 | 1 | 10 of 16 | 224 | 1,699 | 85 |
| + `value_choice` at 0.50 | 12 | 0 | 7 | 5 | 0 | 9 of 16 | 187 | 1,921 | 81 |
| + `value_choice` at 0.65 | 15 | 0 | 11 | 4 | 0 | 7 of 16 | 143 | 2,244 | 76 |
| + `value_choice` at 0.75 | 16 | 0 | 12 | 3 | 1 | 5 of 16 | 91 | 2,563 | 70 |
| + `loved_value` + `value_choice` at 0.65 | 14 | 0 | 10 | 4 | 0 | 6 of 16 | 140 | 2,210 | 76 |
| **+ `loved_value` + `value_choice`, Balanced 0.65 and Full 0.5 (recommended)** | **12** | **0** | **9** | **3** | **0** | **8 of 16** | **134** | **2,164** | **78** |
| + `level_free` + `value_choice` at 0.65 | 16 | 0 | 8 | 7 | 1 | 10 of 16 | 292 | 1,849 | 83 |
| + `level_free` + `extra_top` | 11 | 0 | 6 | 4 | 1 | 12 of 16 | 266 | 1,555 | 88 |

The gate shows the trade plainly: a higher bar means fewer travel failures (6, 5, 4, 3) and more days that end early (7, 7, 11, 12). Before the rest fix, `value_choice` at 0.65 failed G2a once (Sam's first day: two places for the three asked). It now passes G2a in every arm.

**The sixteen days, one by one** (main places / places asked, and the free time in the day):

| Traveller | Day feel | Day | `base` | 0.50 | 0.65 | 0.75 |
|---|---|---|---|---|---|---|
| Sam | Full | 1 | 4/3, 97 min | 4/3, 97 min | 4/3, 97 min | 3/3, 141 min |
| | | 2 | 4/3, 79 min | 3/3, 157 min | 3/3, 157 min | 3/3, 179 min |
| Priya | Balanced | 1 | 4/3, 131 min | 4/3, 131 min | 4/3, 131 min | 3/3, 236 min |
| | | 2 | 5/3, 0 min | 5/3, 0 min | 3/3, 176 min | 3/3, 176 min |
| | | 3 | 4/3, 177 min | 3/3, 236 min | 3/3, 224 min | 3/3, 224 min |
| Family | Balanced | 1 | 5/3, 53 min | 5/3, 53 min | 5/3, 53 min | 3/3, 130 min |
| | | 2 | 4/3, 0 min | 4/3, 0 min | 3/3, 107 min | 3/3, 109 min |
| Friends | Full | 1 | 6/4, 0 min | 6/4, 23 min | 5/4, 58 min | 4/4, 150 min |
| | | 2 | 5/4, 90 min | 5/4, 56 min | 4/4, 120 min | 4/4, 120 min |
| Jonas, as Full | Full | 1 | 4/3, 60 min | 3/3, 141 min | 3/3, 141 min | 3/3, 141 min |
| Jonas, Margaret, Friends as Relaxed | Relaxed | 6 days | the same in every arm | | | |

Priya's second day is the clearest picture of the choice you are making: five places and no free time, or the three she asked for and three hours free. Nothing in the Brain can say which she would rather have.

The stored reports are `validation/planner-experiments/gate-…value_choice….md`. The `base` report is Batch 21's; the planner it ran is unchanged.

## Confirmation on the ordinary search

`value_choice` at 0.65 on production's own 1-second wall-clock search, three runs on a quiet machine: 15, 16 and 15 failures (G2a 0 in all three; G2b 10; G11 5, 6, 5), 77 places, 7 or 8 days of 16 over the travel budget. The counted search gave 15 (G2b 11, G11 4), 76 places and 7 days. The direction holds, and the wall-clock runs differ from one another as they always have.

**The recommended configuration on the same wall-clock search** (`loved_value`, Balanced 0.65, Full 0.5): 15 failures in each of three runs (G2a 0, G2b 10, G11 5), 78 places, 8 days of 16 over the travel budget. The counted search gave 12 (G2b 9, G11 3). Batch 21's recommended arm, the same without `value_choice`, had 11 on the wall clock (G2b 5, G11 6) and 87 places. So on the ordinary search the new rule ends five more days early by the gate's reckoning and saves one travel failure, where the counted search saves four. All of the extra failures are days that end early with nothing worth its journey to add, which is the rule doing what it is for. By your rule the count decides nothing, but see it before you decide. Even at the floor an extra place must be worth its journey by the person's own weights, so two of the gate's five Full days (Sam's second, Jonas as Full) lose a place the minutes rule had added and end over two hours early. On the panel a Full day at 0.5 is on average as full as today's and no worse on any rating measure. If a Full day that ends that early is a failure to you whatever the place left out was like, say so: the bar cannot express that, and I would keep the minutes rule for Full days and use `value_choice` for the others.

## Checks

- ⟦SUITE⟧
- **Production unchanged with no flag named:** three reviewers compared the full trip JSON before and after, for seven gate travellers across four flag sets without `value_choice` (one of them no flag at all); identical apart from timestamps. On the panel, `base` gave identical plans for 160 of 160 travellers on two commits, and the last review's fixes changed no plan for any of the 160 at 0.65.
- **Five independent reviews**, each by one reviewer with the code and without my conclusions; every finding was reproduced before it was fixed, and each fix has a test that a planted fault fails (17 planted faults of mine, and the reviewers' own):

| Round | What it found | What changed |
|---|---|---|
| 1 | The first version priced free time by the hour, which paid a place for being long: a 100-minute place below the floor got into a Balanced day | The bar is per place, as a chance of Good |
| 2 | Meals counted for nothing but their journeys, so a day with no dinner looked best. Nothing tested "never fewer places than asked". The crossing-back re-plan could cut a place asked for | Meals count as the solver counts them. One tested rule for the places. The re-plan is guarded and logged |
| 3 | The trip tests checked the log, not the day delivered: a planted fault that still chose by minutes passed | The test ties the day delivered to the try kept |
| The gate | Not a reviewer. A day with two places for the three asked: the rest was counted as a place | A rest is not a place; the number that counts is the number asked for |
| 4 | A probe was logged as a try (plans unaffected). The new report table had no test | Fixed, with tests |
| 5 | No plan wrong in 101 stretches. The rest-free try ran where it could not help, and did not protect a rest asked for by name | It runs only where a rest was planned; a must-go rest is never left out |

## What failed, and what is still weak

- **The bar does not pick better extras, only fewer** (above). This is the model's limit, not the rule's.
- **The gate still fails in every configuration** (12 to 16 a run), and this batch shows why it must: its "ends early" check and "an extra must be a genuine match" pull against each other, and the bar is the dial between them. Setting the bar is choosing where that conflict rests.
- **Six of 340 days are still a place short** with `value_choice`: no try held the places asked for.
- **The crossing-back re-plan still judges by minutes** and can lower the day's worth (6 of 340 days at 0.65).
- **`recovery`, the coffee stop and the adaptive search** do not check the places asked for. `recovery` puts its break in the place of a stop by its own rule, so named together with `value_choice` a day can still come out a place short. Not measured together.
- **A rest's worth is measured against the bar like a place's.** It is not counted as a place, but it still adds to or takes from the day's worth.
- **Every size is still a guess,** now including the bar. The panel's level (43% of all cards Good or better, where the model says 58%) is the assessors' level; real travellers may sit elsewhere.
- **One commit message on the branch overstates a guard** (`1c69994` says the re-plan never leaves fewer places than "the day chosen"). The rule is the places asked for. History is not rewritten.

## Process waste found

- **The full sweep was started six times** (about five hours of machine time, an estimate; the last 75 minutes produced the numbers here). Three early starts were stopped by review rounds changing the rule. One ran to the end and was then overtaken by the rest fault. Two more were stopped by reviews four and five. I started measuring before the reviews had finished. The order should have been: review, then measure.
- **The rest fault got past three reviews and my own tests,** which all counted places the way the rule did. A check written apart from the code under test found it. The same goes for the panel's "places asked" column, wrong by one a day since Batch 21: no decision used it, and nobody had looked.
- **I committed two reports while the sweep was running,** so the panel's arms carry two commit ids (`f848d5e` and `1f86be9`). Nothing under `brain/` differs between them.

## Hours

- **Yours:** 30 to 45 minutes to read this page and answer the four questions. No app build, no deploy, nothing to install.
- **Next pieces, each a GUESS of Claude's time:** a rest planned only as a break, never as a place, ~3 h with a re-measure (the best next task, below). A crossing-back fix that looks at the day's worth, ~3 h. The refit that estimates sizes from real ratings, ~12 h, needs ratings (#106).

## The best next task

**Real ratings are still the answer to most of this:** they set the bar's meaning, the place share and the rating level. Until they exist, the most useful step in the Brain is the one this batch stumbled on: **a seated rest should be planned as a break when one is due, never as a place or an extra.** Today's planner sends more than half of the panel's travellers to sit in the same foyer, a stop they rate 2.6 of 5, because nothing counts against it. `value_choice` stops it taking a place they asked for. It does not stop it being added. That is a change to what travellers see, so it needs your word first, and it would go behind its own flag.
