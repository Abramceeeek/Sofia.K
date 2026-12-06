# Batch 22: a trip day chosen by what it is worth, and a bar for an extra place (m403)

**6 December 2026. Branch only: `claude/place-recommendation-algo-tkoqhw`, draft PR #6 against the development branch. Nothing in production changes: both new rules are planner experiments, off by default, and with neither named a trip's output is byte for byte what it was. No real rating exists yet, so everything below is the Brain judged by its own rules (the gate) and by 160 invented travellers (the panel). None of it is evidence that real people will enjoy ODYS more.**

You asked for both of Batch 21's next steps: choose each trip day by the person's own value instead of the fewest minutes wrong, with a sweep so you can set the level with evidence; and re-set the extra-place bar so `level_free` stops adding ordinary places. Both are built and measured. The code was reviewed five times and this report once, each by an independent reviewer.

## Decision first: four things for you

| # | Question | My recommendation | The evidence, and what it costs |
|---|---|---|---|
| 1 | Add **`value_choice`** (the day chosen by its worth) to the development default? | **Yes.** | It applies rules you have already set, through one stated setting: the places asked for are never reduced, an extra place must be a strong match (m335), every journey is charged in full. At your 0.65 line, against the development planner on the panel: Fine-or-worse places -0.13 a day, Great places -0.03 (within noise), 18 more minutes left in the day, 4 minutes less travel, days short of the places asked 39 of 340 → 6. **It costs:** more days that end early (see 2), planning about a third longer, and a different day from the development planner's in half of all cases. |
| 2 | Where to set **the bar for an extra place**? It is yours to set, by day feel. | **Keep 0.65 for every day feel: it is your standing line (m335).** If you want Full days fuller, 0.57 for Full is the alternative. | 0.65 is the highest bar tested with no detectable loss of Great places; at 0.75 they fall (-0.09 a day, interval -0.14 to -0.04). From 0.5 to 0.65 the panel shows no loss of Great places at any setting; they differ mainly in how full the day is. At 0.65 a Full day ends more than 45 minutes early on 65 of 95 days (36 in the development planner); at 0.57 on 50. |
| 3 | Add **`level_free`** now that the bar is re-set? | **Still not yet.** Leave `extra_top` unused. | Beside `value_choice` the panel cannot tell it from `value_choice` alone on any rating measure, yet it changes the plan of 149 of 160 travellers. In its favour: no day short (0 against 6) and fewer meal-spacing failures (9 against 30). Against the development planner it no longer adds ordinary places (-0.13 a day), which was the question. |
| 4 | Use `value_choice` together with Batch 21's **`loved_value`**? | **Yes, with one caution**, if you took Batch 21's recommendation 1. | Great-or-better places +0.06 a day over `value_choice` alone, at the edge of what the panel can detect (interval +0.003 to +0.13); 222 of 247 loved places planned against 216. The caution: this is the kind of rule the panel flatters most, and I ran no scrambled-answers arm for the pair. |

If you agree with 1, 2 and 4, the development default becomes `dev_candidate + loved_value + fill_fix + value_choice` at 0.65. Measured as one configuration against the development planner: Great-or-better places +0.03 a day (interval -0.04 to +0.10), Fine-or-worse **-0.14 (-0.25 to -0.04)**, places -0.25, the day ends 17 minutes earlier, 4 minutes less travel, 7 days short of the places asked instead of 39, and 222 of 247 loved places planned instead of 213. The mean rating of their places is higher for 60 travellers, lower for 31 and the same for 69; part of that rise is simply fewer places. Production stays as it is until real ratings say otherwise.

**What would change each recommendation.**
1. If a fuller day matters more to you than each extra place earning its journey, keep the minutes rule and take only the rest repair (the best next task, below). The panel has no value for free time, so it cannot make this choice for you.
2. If real travellers rate fuller days higher, or say a day "was worth it" more often with the extra place, lower the bar. If they don't, 0.65 holds.
3. Real ratings from which the answering level can be fitted.
4. A scrambled-answers run of the pair that loses the gain.

**Two things the bar cannot do,** and you should know them before you set it.
- **It cannot make the places a lower bar brings in as good as the rest of the day.** On the panel those places are Great about one time in six at every bar tested, against one in three for the places in the days as asked. The bar decides how many such places a day gets much more than how good they are.
- **It is a count, not a test of each place.** m335's rule, unchanged here: a fuller day holds at most as many places under the bar as the number asked for. So a day with one place more holds at least one place over the bar, not necessarily the one that was added.

## What was built

| Piece | Flag | What it does | Where |
|---|---|---|---|
| The day chosen by its worth | `value_choice` | For each planned part of a day the planner makes several attempts: one at the number of stops asked for, then fuller ones up to the day feel's extra places. They are compared by what the day is worth to the person. The attempt kept holds the most of the places asked for and, among those, is worth the most | `api.py` (`trip_days`), `dayplan.py`, `experiments.py` |
| The bar for an extra place | `BRAIN_EXTRA_BAR_P` | The chance of Good that m335's rule counts against, by day feel: 0.65 in the code, settable from 0.5 (the floor) to 0.95 | `experiments.py`, `config.py` |
| A rest is not a place | part of `value_choice` | Where an attempt spent a stop on the seated rest and no attempt holds the places asked for, the day as asked is planned once more with the rest left out, and kept if it holds more of them (or as many, and is worth more). Never a rest they asked for by name, nor the day's loved place | `api.py` |
| Extras among the person's best | `extra_top` | An extra place must also be among the person's own best 13 cards. Written for `level_free` | `dayplan.py` |
| The choice's own log | none (a log) | Every attempt: the places it held, what it was worth, the minutes wrong, whether it was kept, and what the later re-plan did. Dates, counts and model numbers only | `api.py` |
| The panel counts main places | none (a script) | Every arm reports its main places and the days short of the number asked, as the gate counts them | `scripts/panel_bench.py` |
| The gate at another bar; the extra tables | none (scripts) | `BRAIN_EXTRA_BAR_P` reaches the gate. `scripts/panel_b22_tables.py` writes `b22/extra-tables.md` from the stored runs | `scripts/` |

**What a day is worth.** Each main place counts for its appeal over the bar, plus the person's own weight on a fuller day. Each meal counts for the value the solver ranks one meal against another by. Every journey is charged in full. Only what was planned counts: a stay lengthened afterwards earns nothing.

**What the rule never does.** It never keeps a day with fewer of the places asked for when an attempt holds more of them. It never lets a fuller day hold more places under the bar than the number asked for, and the bar is never under the floor. A main place is what the gate counts: not a meal, a coffee, the person's own time or a seated rest.

**What it leaves as it was.**
- A day that holds the person's own plans, and the stretch before check-in on an arrival day, are still chosen by minutes, and the rest repair does not run there.
- The fuller attempts are searched for half as long as the day as asked (m326, unchanged), which leans the comparison a little towards the day as asked.
- The re-plan that removes a crossing back across London runs after the choice and still judges by minutes. Under the experiment it never holds fewer of the places asked for than the day chosen did, but it can drop an extra place or lower the day's worth. On the panel at 0.65 it was kept on 11 of 340 days, dropped an extra place on 2 and lowered the day's worth on 6; over the 11 its mean effect was a loss of about £8 at the population's cost weight.
- `recovery`, the coffee stop and the adaptive search (other experiments) do not check the places asked for. Not measured together with this one.

## The panel (160 synthetic travellers)

`b22/panel.md` has every arm. `b22/extra-tables.md` has the tables by day feel and the others below that the panel report does not draw; `scripts/panel_b22_tables.py` writes it from the stored runs.

**The three warnings from Batch 21 still stand.** Each traveller's answers and hidden ratings were written in one pass, so the panel flatters any rule that trusts an answer. The assessors share an idea of each place with whoever wrote the tags. A scenario's row is a mean of five people. And one more for this batch: **the panel has no value for free time.** It can count the places a bar removes and how they were rated. It cannot say whether an hour less in the day is a loss or a relief. That part is yours.

Every arm planned all 160 travellers, with a search that ends on a count of solutions so that runs repeat (`det_search`, at 100 solutions a second). `base` is the development planner (`dev_candidate + fill_fix`); it gave the same plans, stop for stop and minute for minute, for all 160 travellers on two commits of this batch.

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

Read across: each step up the bar takes out three to four Fine-or-worse places for every Great one, and gives back about an hour of the day for each place it takes out. At 0.65 the loss of Great places cannot be told from none. At 0.75 it can. The mean rating rises partly because there are fewer places to average.

### By day feel

A Relaxed day has no extra places, so the bar does not touch it. What changes on a Relaxed day is only the rest fault (below). The intervals here are over the scenarios of one day feel, so they are wide.

| Day feel | Setting | Places a day | Great or better | Fine or worse | Minutes left | Days that end early, by the gate's line |
|---|---|---|---|---|---|---|
| Balanced (85 travellers; the line is 90 min) | `base` | 4.45 | 1.31 | 1.59 | 66 | 48 of 180 |
| | 0.57 | 4.45 | 1.30 | 1.65 | 74 | 59 of 180 |
| | **0.65** | **4.15** | **1.28** | **1.52** | **89** | **77 of 180** |
| | 0.75 | 3.70 | 1.19 | 1.33 | 109 | 101 of 180 |
| Full (45 travellers; the line is 45 min) | `base` | 5.71 | 1.61 | 2.33 | 47 | 36 of 95 |
| | 0.50 | 5.66 | 1.61 | 2.16 | 57 | 48 of 95 |
| | 0.57 | 5.57 | 1.60 | 2.11 | 60 | 50 of 95 |
| | **0.65** | **5.26** | **1.54** | **2.01** | **73** | **65 of 95** |
| | 0.75 | 4.70 | 1.50 | 1.73 | 98 | 79 of 95 |

- **Balanced at 0.65** against `base`: places -0.30 (interval -0.41 to -0.18), minutes left +23 (+16 to +29), travel -4.7 (-7.4 to -2.1). No rating measure moves detectably: Great -0.03 (-0.10 to +0.04), Fine-or-worse -0.07 (-0.19 to +0.05). On a Balanced day the bar changes fullness and free time, not measurable quality. At 0.75 the Great places fall by 0.12 (-0.19 to -0.04).
- **Full at 0.65** against `base`: Fine-or-worse **-0.33 (-0.50 to -0.11)**, Great -0.07 (-0.20 to +0.03), places -0.44 (-0.67 to -0.27), minutes left +26. This is where the clearest quality result is: fewer ordinary places on Full days.
- **Full at 0.57:** Fine-or-worse **-0.22 (-0.40 to -0.02)**, Great -0.01, places -0.13 (-0.26 to +0.02), minutes left +13. Nearly as full as the development planner's, with fewer ordinary places. It is the fair alternative for Full if a day that ends early bothers you more than an extra place under your strong-match line.
- **The gate's own lines (m347) say a Full day ends no more than 45 minutes early and a Balanced day no more than 90.** The development planner's days already break them often, and every setting of `value_choice` breaks them more. That is the trade, stated in your own terms: m335 asks that extras be strong matches, m347 that days be filled, and the bar is the dial between them.

I first leaned to 0.65 for Balanced and 0.5 for Full. The report's reviewer showed that choice rested on the gate's line, which is not how you decide, and that it gave up the clearest quality result. `b22/panel-recommended.md` and two gate reports still hold that mixed setting, should you want it.

### What the bar means, and what it cannot do

The bar is the model's chance that the person will rate a place Good or better. On the panel that chance sorts places, but gently until it is high, and it runs well above what happens:

| The model's chance of Good | Traveller-cards | Good or better by the hidden rating | Great or better |
|---|---|---|---|
| under 0.50 | 3,480 | 27% | 7% |
| 0.50 to 0.57 | 1,372 | 39% | 10% |
| 0.57 to 0.65 | 2,047 | 43% | 12% |
| 0.65 to 0.75 | 2,775 | 50% | 17% |
| 0.75 to 0.85 | 1,532 | 67% | 30% |
| 0.85 and over | 276 | 88% | 55% |

A place the model calls 0.70 is Good or better half the time; over all cards it says 58% where the panel says 43%. The steep part starts at 0.75, and few cards are up there once the places asked for are chosen. So the places a lower bar brings in look much the same at every bar:

| Main places in the plans that are not in the plans at 0.85, with the bar at | How many | Great or better | Fine or worse | Mean rating |
|---|---|---|---|---|
| 0.75 | 103 | 18% | 48% | 2.70 |
| 0.65 | 250 | 18% | 46% | 2.67 |
| 0.50 | 369 | 17% | 43% | 2.69 |
| (`base`, the minutes rule) | 378 | 17% | 46% | 2.63 |
| *For comparison: every main place in the plans at 0.85, which adds almost none* | *1,065* | *33%* | *34%* | *2.95* |

These are the places that differ from the plans at 0.85: the extras, and places swapped for others. A description, with no interval. Two things are behind it. The best cards are already in the day as the places asked for. And after the short onboarding the model knows too little to tell a fifth-best place from a ninth-best, the limit Batch 21 named. A bar is still worth having, because it is one stated setting where there was a side effect of counting minutes. Real ratings are what will sharpen it; the calibration check is ready for them.

### How each day was chosen (at 0.65)

Of 340 planned stretches (a stretch is one planned part of a day):

- 148 were kept as asked;
- 113 were fuller, and worth more (54 with one place more, 59 with two or more);
- 48 were planned again with the rest left out, because no attempt held the places asked for (15 Relaxed, 23 Balanced, 10 Full);
- 25 kept a later attempt that held exactly the places asked for: in 18 the first attempt had fallen short of them (a stop spent on the rest), in 7 the later attempt was worth more;
- 6 are short: no attempt held the places asked for.

In 171 of the 340 the minutes rule would have kept a different one of the same attempts. So this is a different chooser, not a small repair.

### The rest fault (the seated rest is in today's planner too)

There is one seated-rest card: the Royal Festival Hall's free foyers. It is free, calm and indoors, so nothing counts against it, and the model gives it a 0.68 chance of Good on average (0.65 or more for three travellers in four). Travellers rate it 2.58 of 5: Great for one in nine, Fine or worse for nearly half.

- **Today's planner and the development planner both plan it for 87 of the 160 travellers** (one day each; today's planner from Batch 21's run).
- In the development planner 39 of 340 days hold fewer places than asked (Relaxed 14 of 65, Balanced 16 of 180, Full 9 of 95), and the rest is in 34 of the 39. How often it takes a place in today's planner was not measured: that run did not record what tells a meal from a place.
- With `value_choice` the short days fall to 6 (1, 4, 1). In none of the six would leaving the rest out have helped. The rest is still planned on 61 days at 0.5, 40 at 0.65 and 13 at 0.75, nearly always beyond the places asked for.

The Brain's own choice log could not see this. Three reviews and my own tests missed it too, because they all counted places as the rule did. The gate caught it, because it counts places your way. On the gate's own eight travellers no day was short before or after; the fault showed there only while the rule was wrong.

### `level_free`, `extra_top` and `loved_value`

| Against `base` | `level_free` | + `extra_top` 13 | + `value_choice` 0.65 | `loved_value` + `value_choice` 0.65 |
|---|---|---|---|---|
| Great-or-better places a day | +0.06 (0.00 to +0.12) | +0.04 (-0.03 to +0.11) | -0.05 (-0.12 to +0.02) | +0.03 (-0.04 to +0.10) |
| Fine-or-worse places a day | +0.12 (-0.02 to +0.25) | +0.07 (-0.06 to +0.21) | **-0.13 (-0.26 to 0.00)** | **-0.14 (-0.25 to -0.04)** |
| Places a day | +0.18 | +0.05 | **-0.40** | **-0.25** |
| The day's best place | **+0.07** | +0.05 | -0.03 | 0.00 |
| Minutes left at the end of the day | **-11** | -4 | **+25** | **+17** |
| Days short of the places asked | 4 | 7 | 0 | 7 |

- **`extra_top` alone does part of the job.** The top-13 rule cuts `level_free`'s extra places from +0.18 to +0.05 a day and its extra Fine-or-worse places from +0.12 to +0.07 (both within noise), and the gain in Great places thins. Beside `value_choice` it changes nothing measurable. I would not use it.
- **`level_free` beside `value_choice`,** compared directly with `value_choice` alone: Great -0.02 (-0.09 to +0.06), Fine-or-worse 0.00 (-0.15 to +0.15), places -0.12 (-0.33 to +0.09). Those intervals are wide: the panel cannot say whether it still adds ordinary places or still finds more Great ones. It changes the plan of 149 of 160 travellers; on the mean rating of their places 57 are higher, 47 lower and 56 the same. What can be said for it: no day is short, meal-spacing failures fall from 30 to 9, and the model's order of the cards scores better against the hidden ratings (NDCG@10, a ranking score, +0.012). I would not adopt a rule that re-plans nearly everyone for a gain the panel cannot show; real ratings can settle it.
- **`loved_value` beside `value_choice`,** compared directly with `value_choice` alone: Great **+0.06 (+0.003 to +0.13)**, the mean rating of their places the same for 137 of 160 travellers, loved places planned 222 of 247 against 216. The panel flatters this kind of rule (the first warning above). Batch 21's scrambled-answers run held for `loved_value` alone; none was made for the pair.

### With a quarter of the answers scrambled (`b22/panel-noise.md`)

The repair holds: days short fall from 43 to 5 at both bars. The rating gains do not. At 0.65 the mean-rating gain goes (+0.01, interval -0.02 to +0.04), Fine-or-worse places -0.07 a day (-0.15 to +0.01), and Great places and the day's best place lean to a small loss (-0.04, interval -0.08 to 0.00; -0.05, interval -0.11 to 0.00); minutes left +19, travel -3.6. At 0.5 only places (+0.08) and travel (+1.5 minutes, a borderline interval) move. So with noisier answers, which real ones will be, the case for the rule is the repair, less travel and the stated setting, not better-rated days.

### Where it hurts

- **"On the water" loses about 0.25 on the mean rating at every bar** (0.5, 0.65 and 0.85 alike), so its loss comes from the new choice itself, not from fewer places. A few places are swapped for ones these five travellers rate lower.
- **"Easily delighted" loses Great places as the bar rises** (-0.2 a day at 0.5, -0.5 at 0.65): someone who enjoys most things loses by having fewer of them. "Big museums" loses 0.4 Great places a day at 0.65.
- The scenarios that gain most at 0.65 are "special and bookable" (+0.32) and "free things only" (+0.21). All of these are means of five people.

### What it costs to run

With `value_choice` every attempt of a stretch is searched, where the minutes rule stops once no minutes are wrong, and a short stretch may be planned once more. On the panel planning took about a third longer (214 seconds for the 160 travellers against 281 to 303; rough, the machine was shared). On the ordinary 1-second search a trip request would take longer by the same sort of share.

## The London gate (eight synthetic travellers, 16 trip-days)

The gate's checks are named by code: G2a (the places asked for), G2b (the day matches its day feel, which includes not ending early), G11 (travel within the pace's target), G15 (meals spaced). Search on a count of solutions (400 for each second of the usual limit); two runs of every arm, identical stop for stop. All fail, as every configuration has since Batch 13. By your rule the count decides nothing; it is here as the compliance measure.

| Arm | Total | G2a | G2b | G11 | G15 | Days over the travel budget | Minutes over | Unused minutes | Places |
|---|---|---|---|---|---|---|---|---|---|
| `dev_candidate + fill_fix` (`base`) | 14 | 0 | 7 | 6 | 1 | 10 of 16 | 224 | 1,699 | 85 |
| + `value_choice` at 0.50 | 12 | 0 | 7 | 5 | 0 | 9 of 16 | 187 | 1,921 | 81 |
| + `value_choice` at 0.65 | 15 | 0 | 11 | 4 | 0 | 7 of 16 | 143 | 2,244 | 76 |
| + `value_choice` at 0.75 | 16 | 0 | 12 | 3 | 1 | 5 of 16 | 91 | 2,563 | 70 |
| **+ `loved_value` + `value_choice` at 0.65 (recommended)** | **14** | **0** | **10** | **4** | **0** | **6 of 16** | **140** | **2,210** | **76** |
| + `loved_value` + `value_choice`, Balanced 0.65 and Full 0.5 | 12 | 0 | 9 | 3 | 0 | 8 of 16 | 134 | 2,164 | 78 |
| + `level_free` + `value_choice` at 0.65 | 16 | 0 | 8 | 7 | 1 | 10 of 16 | 292 | 1,849 | 83 |
| + `level_free` + `extra_top` | 11 | 0 | 6 | 4 | 1 | 12 of 16 | 266 | 1,555 | 88 |

The gate shows the trade plainly: a higher bar means fewer travel failures (6, 5, 4, 3) and more days that end early (7, 7, 11, 12).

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

Priya's second day is the clearest picture of the choice you are making: five places and no free time, or the three she asked for and three hours free. Nothing in the Brain can say which she would rather have. Note too that even at the floor two Full days (Sam's second, Jonas as Full) lose a place the minutes rule had added: at any bar an extra place must be worth its journey by the person's own weights.

The stored reports are `validation/planner-experiments/gate-…value_choice….md`. The `base` report is Batch 21's; the planner it ran is unchanged.

## Confirmation on the ordinary search

The comparisons above use the counted search so that they repeat. Production's search stops on the clock (1 second), so the gate was run on that too, three runs each on a quiet machine:

| Arm (1 s on the clock) | Failures a run | G2a | G2b | G11 | Days over the travel budget | Places |
|---|---|---|---|---|---|---|
| Batch 21: `dev_candidate` | 12, 12, 12 | 0 | 7 | 5 | 10 of 16 | 84 |
| Batch 21: + `loved_value` + `fill_fix` | 11, 11, 11 | 0 | 5 | 6 | 9 of 16 | 87 |
| + `value_choice` at 0.65 | 15, 16, 15 | 0 | 10 | 5, 6, 5 | 7 or 8 of 16 | 77 |
| **+ `loved_value` + `value_choice` at 0.65 (recommended)** | **16, 15, 15** | **0** | **10** | **6, 5, 5** | **8, 6, 6 of 16** | **77** |
| + `loved_value` + `value_choice`, Balanced 0.65 and Full 0.5 | 15, 15, 15 | 0 | 10 | 5 | 8 of 16 | 78 |

On the ordinary search the direction holds: no day short, three to five more days that end early, and seven to ten fewer places over the sixteen days. The saving in travel failures does not show there (within one either way, where the counted search saves two or three). The extra failures are all days that end early because the model found nothing over the bar worth its journey; whether those places would have been worth it cannot be told from the gate.

## Checks

- **Whole suite: 979 passed** on commit `20b3782`. Batch 21 ended at 953. New here: 21 tests in `test_value_choice` and 5 more in `test_panel`.
- **Production unchanged with no flag named:** three reviewers compared the full trip JSON before and after, for seven gate travellers across four flag sets without `value_choice` (one of them no flag at all); identical apart from timestamps. On the panel, `base` gave identical plans for 160 of 160 travellers on two commits, and the last review's fixes changed no plan for any of the 160 at 0.65.
- **Five independent reviews of the code,** each by one reviewer with the code and without my conclusions; every finding was reproduced before it was fixed, and each fix has a test that a planted fault fails (17 planted faults of mine, and the reviewers' own):

| Round | What it found | What changed |
|---|---|---|
| 1 | The first version priced free time by the hour, which paid a place for being long: a 100-minute place below the floor got into a Balanced day | The bar is per place, as a chance of Good |
| 2 | Meals counted for nothing but their journeys, so a day with no dinner looked best. Nothing tested "never fewer places than asked". The crossing-back re-plan could cut a place asked for | Meals count as the solver counts them. One tested rule for the places. The re-plan is guarded and logged |
| 3 | The trip tests checked the log, not the day delivered: a planted fault that still chose by minutes passed | The test ties the day delivered to the attempt kept |
| The gate | Not a reviewer. A day with two places for the three asked: the rest was counted as a place | A rest is not a place; the number that counts is the number asked for |
| 4 | A probe was logged as an attempt (plans unaffected). The new report table had no test | Fixed, with tests |
| 5 | No plan wrong in 101 stretches. The rest-free attempt ran where it could not help, and did not protect a rest asked for by name | It runs only where a rest was planned; a rest asked for by name is never left out |

- **One independent review of this report** (three reviewers: two checked every number against its source and recomputed five tables from the stored runs; one read it as your decision document). No number was wrong. One statement about the code was: that an extra place is never under the bar. About a dozen others said more than the numbers supported, among them my first recommendation for the bar and a summary of `level_free` that read an inconclusive result as a clear one. All are corrected above.

## What failed, and what is still weak

- **The rating gains are small and do not survive noisier answers** (above). What survives is the repair, less travel and a stated setting.
- **The bar barely sorts the places it lets in,** and it is a count, not a test of each place.
- **The gate still fails in every configuration** (12 to 16 a run), and this batch shows why it must: m347's "does not end early" and m335's "an extra must be a strong match" pull against each other. Setting the bar is choosing where that conflict rests.
- **Six of 340 days are still a place short** with `value_choice`: no attempt held the places asked for.
- **Planning takes about a third longer.**
- **A rest's worth is measured against the bar like a place's.** It is not counted as a place, but it still adds to or takes from the day's worth.
- **Every size is still a guess,** now including the bar. The panel's level (43% of all cards Good or better, where the model says 58%) is the assessors' level; real travellers may sit elsewhere.
- **One commit message on the branch overstates a guard** (`1c69994` says the re-plan never leaves fewer places than "the day chosen"). The rule is: never fewer of the places asked for than the day chosen held. History is not rewritten.

## Process waste found

- **The full sweep was started six times** (about five hours of machine time, an estimate; the last 75 minutes produced the numbers here). Three early starts were stopped by review rounds changing the rule. One ran to the end and was then overtaken by the rest fault. Two more were stopped by reviews four and five. I started measuring before the reviews had finished. The order should have been: review, then measure.
- **The rest fault got past three reviews and my own tests,** which all counted places the way the rule did. A check written apart from the code under test found it. The same goes for the panel's "places asked" column, wrong by one a day since Batch 21: no decision used it, and nobody had looked.
- **I recommended before the report was reviewed.** The first version of this page recommended 0.5 for Full days on the strength of a gate line and a mean. The report's reviewer caught it; two gate runs and one panel run were spent on that setting.
- **I committed reports while runs were going,** so the panel's arms carry three commit ids (`f848d5e`, `1f86be9`, `f07ed93`). Nothing under `brain/src` differs between them; only the gate script changed (its option to name a mixed bar), which does not touch a plan.
- **One test had a calendar date in it** (a flight on 5 December) and failed the day after. It now asks for a date thirty days ahead. Not from this batch, but it would have turned the checks red.

## Hours

- **Yours:** 30 to 45 minutes to read this page and answer the four questions. No app build, no deploy, nothing to install.
- **Next pieces, each a GUESS of Claude's time:** a rest planned only as a break, never as a place, ~3 h with a re-measure (the best next task, below). A crossing-back fix that looks at the day's worth, ~3 h. The places guard for `recovery` and the coffee stop when named with this rule, ~2 h. The refit that estimates sizes from real ratings, ~12 h, needs ratings (#106).

## The best next task

**Real ratings are still the answer to most of this:** they set the bar's meaning, the place share and the rating level, and only they can say what free time is worth to a traveller. Until they exist, the most useful step in the Brain is the one this batch stumbled on: **a seated rest should be planned as a break when one is due, never as a place or an extra.** Today's planner sends more than half of the panel's travellers to sit in the same foyer, a stop they rate 2.6 of 5, because nothing counts against it. `value_choice` stops it taking a place they asked for. It does not stop it being added. That fix would also repair the short days without changing how a day is chosen, so it stands whichever way you answer question 1. It is a change to what travellers see, so it needs your word first, and it would go behind its own flag.
