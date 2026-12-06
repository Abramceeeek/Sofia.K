# Batch 23: the seated rest, the read-out for the first real ratings, and where better place features could come from (m404)

**6 December 2026. Branch only: `claude/place-recommendation-algo-tkoqhw`, draft PR #6 against the development branch. Nothing in production changes: the one new rule is a planner experiment, off by default, and with it not named a trip's output is byte for byte what it was. No real rating exists yet, so the results below are the Brain judged by its own rules (the gate) and by 160 invented travellers (the panel). None of it is evidence that real people will enjoy ODYS more.**

You said "step by step". These are steps 2 to 4 of the four I proposed after the outside review; step 1 (your answers to the eight open questions in `report-b21.md` and `report-b22.md`) is still yours. Three independent reviewers checked this report, the new code and the step 4 method. They found no wrong number and one cost I had left out, which changed question 2 below.

## Decision first: four things for you

| # | Question | My recommendation | The evidence, and what it costs |
|---|---|---|---|
| 1 | Add **`rest_not_place`** (a seated rest is not one of the places a day is planned from) to the development default? | **Yes**, together with `fill_fix`, knowing the cost on Relaxed days (question 2). | It is your m384 in code: "a rest stop is optional, never an attraction". On the development planner the days short of the places asked fall from 39 of 340 to 6, with no day newly short. By the hidden ratings nothing detectable changes. **It costs:** 4 more Relaxed days of 65 run over three hours of visits with no scheduled break; about 1 more minute of travel a day; 3 more days of 340 over the travel target; 7 more Full days of 95 that end over 45 minutes early. |
| 2 | **On a Relaxed day, when the places asked for and a scheduled break cannot both be had, which gives way?** | **The break**, as your standing rule has it (the places asked for are never reduced). Leave both break experiments off. | The foyer rest had taken a place the traveller asked for on 14 Relaxed days. With the rule 13 of them get the place back, and on 4 of those 13 the rest had also been the day's only scheduled break. Neither existing break experiment gives the 4 breaks back without a cost: `recovery` restores 2 and leaves 7 more days short of the places asked; `coffee_auto` restores none of the 4, because no verified café is near those routes (four are on file). |
| 3 | Two cards to check: **the Hunterian Museum for families with young children**, and **Young V&A for adults without children**. | Yours to decide; I changed no card. | The Hunterian's own FAQ, quoted on the card, says its displays of human remains "some young people may find upsetting". The card has no rule about children. The development planner gave it to 7 panel families, 3 of them with children aged 4 and 7 (9 and 4 with `rest_not_place`). Young V&A's card calls it "a free museum built for children"; it was given to 4 adult-only parties and a family with teenagers, who rate it 1 or 2 of 5. Whether Young V&A admits adults without children is UNVERIFIED (I did not check its site). |
| 4 | **Regenerate the plan-variety table** (`brain/data/popularity.yaml`, D113)? | **Not during a test round.** Between rounds, as its own task with your word. | It was written on 30 September and knows 24 cards; 74 are ready now. But the same table feeds the personal plan of the blind Test B pair, so a new table changes what later testers are shown. About 1 hour of my time (GUESS) plus a gate and panel run. |

**What would change recommendation 1 or 2.** Real travellers saying they liked being given the foyer rest, or rating Relaxed days without a break lower. The panel cannot say: its ratings leave tiredness out. If you want Relaxed days to keep a break without losing a place, the lever is more verified cafés for `coffee_auto` (your check, m384), not a new rule: beside the rest rule it planned 2 coffees on the panel and changed nothing else.

## Step 2: the rest rule, measured

**The rule (`rest_not_place`).** The one seated-rest card (the Royal Festival Hall's free foyers) is no longer a card a day is planned from: not a place, not an extra, not a rain backup, not a "left out" suggestion, and no meal is planned "near" it. It stays when the traveller asks for it by name, when it is a place they loved, and when a plan being changed already holds it. It never applies to the blind Test B pair. It adds no fatigue number and plans no break by itself (m384).

**On the panel, each planner with the rule against the same planner without it** (`b23/extra-tables.md`; every run on one commit):

| Planner | Travellers given the rest | Days short of the places asked, of 340 | Great-or-better places a day | Fine-or-worse places a day | Minutes travelled a day |
|---|---|---|---|---|---|
| Today's planner | 87 → 0 | 43 → 15 (2 newly short) | +0.00 | +0.01 | -0.4 |
| The development planner | 87 → 0 | 39 → 6 | -0.00 | -0.02 | +1.0 |
| with `loved_value` | 84 → 0 | 38 → 7 | -0.00 | -0.03 | +1.1 (interval +0.1 to +2.0) |
| with `loved_value` and `value_choice` | 44 → 0 | 7 → 7 | +0.00 | -0.05 (interval -0.09 to -0.00) | -0.0 |

No rating difference in the first three rows is outside its interval.

- **It does what it is for.** In the first three rows every day that was short belonged to a traveller whose plan held the rest. With `fill_fix` (the development planner) 33 of the 39 are repaired and none is newly short.
- **It does not make days more enjoyable by the hidden ratings.** The day is planned again without the rest, so more changes than the one stop: on the development planner 147 places come in (mean rating 2.63; 26 Great or better, 67 Fine or worse) and 74 go (2.72); the rest itself was rated 2.60. The gain is the places asked for, not the ratings.
- **What comes in is often another free, central card.** The British Library's treasures for 12 travellers (rated 3.0), Burlington Arcade for 11 (1.7), Liberty for 9 (2.1), the Wellcome Collection for 9 (2.7), the Hunterian for 8 (2.1). The rule moves the problem of step 4 onto other cards; it does not solve it.
- **Relaxed days: 13 regain a place, and 4 of those 13 lose their only scheduled break.** The gate's own check for a Relaxed day (no more than three hours of visits without a seated rest, a seated meal or a café) fails on 12 panel days instead of 8. All four new failures are days that had the rest and were a place short; with the rule they hold the places asked for.
- **Meals:** two substantial meals under three hours apart on 30 panel days instead of 28 (both more on Relaxed days).
- **Without `fill_fix` it can leave a later day short.** On today's planner 2 days became short: the first day took a place the second needed. This is the fault `fill_fix` repairs, so I recommend the rule only with it.
- **Beside `value_choice` it repairs nothing more,** because `value_choice`'s own rest-free try had already repaired those days. What it removes there is the rest as a filler, for 44 travellers who rate it 2.45. For those 44 the day's best place is slightly lower (-0.07, interval -0.13 to -0.00) and the day ends 10 minutes earlier.
- **Plans that never held the rest mostly stay the same** (66 of 73 on the development planner). The few that move do so because the search no longer looks at the rest; their measures barely move (a few hundredths of a place a day fewer).

**The rule beside the two break experiments** (the development planner; `b23/extra-tables.md`, section 8):

| Planner | Travellers given the rest | Sit-down coffees | Days short of the places asked | Relaxed days failing the day-feel check |
|---|---|---|---|---|
| The development planner | 87 | 0 | 39 | 8 |
| with the rest rule | 0 | 0 | 6 | 12 |
| with the rest rule and `recovery` | 9 | 0 | 13 | 10 |
| with the rest rule and `coffee_auto` | 0 | 2 | 6 | 10 |

`recovery` plans its break in the place of a stop, so it gives 2 of the 4 breaks back and takes a place on 7 days. `coffee_auto` adds its coffee as an extra stop and costs nothing, but its 2 coffees are on two other long days that failed with or without the rule; near the 4 days it found no verified café. Neither moves the hidden ratings.

**On the London gate** (8 synthetic travellers, 16 days; failures in a run, counted search, every run on commit `6d90144`):

| Planner | Without the rule | With it | What changed |
|---|---|---|---|
| Today's planner | 13 | 12 | The friends' travel failure and their dinner too soon after lunch gone; a new travel failure for Priya (117 minutes against 90) |
| The development planner | 14 | 10 | Sam's two Full days no longer end early; the friends' travel failure and dinner too soon after lunch gone |
| with `loved_value` | 12 | 10 | The friends' travel failure and dinner too soon after lunch gone |
| with `loved_value` and `value_choice` | 14 | 15 | One day worse on travel (below) |

Two days that failed on travel before still fail and got longer, on the development planner and with `loved_value`: Priya's from 114 to 121 minutes, and the family's from 114 to 124 against a gentle pace's 60. With the ordinary 1-second search, three runs each: with `loved_value` 11, 11, 12 → 10, 10, 10; with `value_choice` as well 16, 15, 15 → 14, 14, 15. Beside `recovery` or `coffee_auto` the gate's count is the rule's own (10).

**The one day that got worse.** Sam, Full, second day, with `value_choice`. Before: lunch at Wahaca, the foyer rest, the Hunterian, a Covent Garden wander, Burlington Arcade, dinner at Dishoom; 81 minutes of travel. After: the Hunterian, lunch at Wahaca, the Wellcome Collection, the British Library, the King's Cross canal, dinner at Padella in Borough; four main places instead of three and a rest, but 122 minutes of travel against a target of 90, 34 of them the ride to dinner. `value_choice` judged the fuller day worth the travel. On the panel the same pair shows no more days over the travel target (65 of 340 both ways).

## Step 3: ready for the first real ratings

- **Each stored plan now records what made it** (step 3a): the planner experiments named and the population version, beside the Brain commit already kept. A blind plan and the Test B pair always record no experiments. Without this, ratings of days planned by different rules could not be told apart later.
- **The read-out** (step 3b, `brain/scripts/learning_milestones.py`). Most of it existed since November: each rated stop against the prediction its plan was made with, and against the population's weights alone (with the person's stated interests, nothing else of theirs). I added:
  - the gain over every rated stop, with a 95% interval from resampling people (a person's stops are not independent);
  - the same for each configuration apart (commit, experiments, population version); where plans come from several, the line for all of them together says so;
  - a plan made with another population version is left out and counted, because its stored prediction is on that version's scale;
  - a dry run on the panel (`--panel-run`), stored in `b23/readout-dry-run.md`. It runs end to end. Its numbers say nothing about real travellers.
- **Not built:** an estimate of how a different rule's plans would have been rated, from ratings of the plans people were actually given (after-9-Nov #106). It needs the planner to record how likely each place was to be chosen, which it does not. About 12 hours (GUESS), and not worth starting before real ratings exist.

## Step 4: where better place features could come from

I proposed two or three new place features, chosen by evidence. **I added none.** What the evidence says (`b23/reach.md`, from `brain/scripts/panel_reach.py`):

| What explains a traveller's hidden ratings (each card left out of its own fit) | Share explained (median) |
|---|---|
| Today's 16 tag and price columns | 0.38 |
| + the catalogue's own categories | 0.38 |
| + two columns made by hand, after the fact: "made for children", and the "Finance & tech" cards | 0.42 |
| Today's 16 + what everyone else rates the card (an upper bound) | 0.45 |
| + also what the travellers most like them rate it (an upper bound) | 0.53 |

- **The catalogue's categories and types add nothing** beyond today's tags (+0.006 at best).
- **Two facts already on file do help,** and neither is a taste. I chose both after reading which cards the tags get most wrong, on the same data, so the gains are optimistic (+0.04 together, interval +0.02 to +0.07).
  - *Made for children* (Young V&A, the Diana playground) is about who a card is for: a rule, which is question 3, not a weight.
  - *The "Finance & tech" cards:* the 30 travellers who picked that interest rate them 3.1 to 3.6; the 130 who did not rate the two towers walks 1.7 and 2.1. Today the interest adds for those who picked it and takes nothing from the rest (after-9-Nov #127).
- **A card's own general appeal is the largest thing still missing,** and it is not a tag: it is learned from other people's ratings of that card. The 0.45 is an upper bound: a noise-free mean from 159 complete raters, all written by one model. Real ratings will be few and people may agree less.
- **So the levers are an audience rule now and real ratings later, not more tagging.** With today's model a free, calm, central card with nothing against it is planned for many travellers almost whatever they think of it: the foyer rest for 87 of 160 (rated 2.60), the Hunterian for 84 (2.27), Burlington Arcade for 35 (1.91).

## Checks

- **Three independent reviews** of this batch after it was built: no number wrong; one cost missing (the Relaxed days), now question 2; the read-out had rules no test would catch if broken, now 13 planted faults each caught; "the evidence supports no new tag" was too strong and is reworded above.
- **Before measuring,** a reviewer found trip output byte-identical with `rest_not_place` not named, and with it named no rest on any of 96 gate days and never fewer places than asked.
- **One commit.** Every panel run and every gate run in this report is on `6d90144`. The gate runs without the rule were first taken from earlier commits; run again on this one, the four with the counted search came out identical. The 1-second runs vary by nature (11, 11, 11 before; 11, 11, 12 now).
- **Tests:** 8 for the rest rule, 4 for the plan's record, 17 in the read-out's file. The whole suite's count is in the PR.

## Process waste, and what is still at risk

- **Waste:** I wrote this report's first recommendation before reading the gate's checks by day feel, which is where the Relaxed cost was; a reviewer found it. Step 3b was estimated at 12 hours because I had not read the November read-out first.
- **Risk:** the panel's ratings leave tiredness and journeys out, so it cannot value a rest or a break. Today's planner hit its search time cap 6 times in one panel run, so that one arm is not exactly repeatable.

## Best next task

**A card's own appeal, learned from ratings and held back until there are enough.** Build the estimate (each card's mean error against the model, shrunk towards zero when ratings are few), behind a flag, zero until ratings exist, and test on the panel whether it helps travellers it has not seen. About 8 hours (GUESS). It is the largest gap step 4 found, and the read-out in step 3 is where it would first show.

Before that, your answers: the eight open questions in the two earlier reports, and the four above.
