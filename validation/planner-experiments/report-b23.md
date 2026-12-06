# Batch 23: the seated rest, the read-out for the first real ratings, and where better place features could come from (m404)

**6 December 2026. Branch only: `claude/place-recommendation-algo-tkoqhw`, draft PR #6 against the development branch. Nothing in production changes: the one new rule is a planner experiment, off by default, and with it not named a trip's output is byte for byte what it was. No real rating exists yet, so the results below are the Brain judged by its own rules (the gate) and by 160 invented travellers (the panel). None of it is evidence that real people will enjoy ODYS more.**

You said "step by step". These are steps 2 to 4 of the four I proposed after the outside review; step 1 (your answers to the eight open questions in `report-b21.md` and `report-b22.md`) is still yours.

## Decision first: three things for you

| # | Question | My recommendation | The evidence, and what it costs |
|---|---|---|---|
| 1 | Add **`rest_not_place`** (a seated rest is not one of the places a day is planned from) to the development default? | **Yes**, together with `fill_fix`. | It is your m384 in code: "a rest stop is optional, never an attraction". On the development planner the days short of the places asked fall from 39 of 340 to 6, with no day newly short. By the hidden ratings nothing detectable changes: the places that take the rest's stop are rated about the same as the rest was (2.63 against 2.60 of 5). **It costs** about 1 more minute of travel a day (2 for the travellers who had the rest), 3 more days of 340 over the travel target, and 7 more Full days of 95 that end over 45 minutes early. |
| 2 | Two cards to check, from the panel: **the Hunterian Museum for families with young children**, and **Young V&A for adults without children**. | Yours to decide; I changed no card. | The Hunterian's own FAQ, quoted on the card, says its displays of human remains "some young people may find upsetting". The card has no rule about children, and the development planner gave it to 7 panel families, 3 of them with children aged 4 and 7. Young V&A's card calls it "a free museum built for children"; it was given to 4 adult-only parties and a family with teenagers, who rate it 1 or 2 of 5. Whether Young V&A admits adults without children is UNVERIFIED (I did not check its site). |
| 3 | **Regenerate the plan-variety table** (`brain/data/popularity.yaml`, D113)? | **Yes, as its own small task with your word**, because it is production data. | The table was written on 30 September and knows 24 cards; 74 are ready now. Its own header says to regenerate it when the cards change. The Hunterian, given to 84 of 160 panel travellers who rate it 2.27 of 5, is not in it. About 1 hour of my time (GUESS) plus a run of the gate and the panel. |

**What would change recommendation 1.** If real travellers say they liked being given the foyer rest, or rate days with it higher, plan it again. The panel cannot say: its ratings leave tiredness out.

## Step 2: the rest rule, measured

**The rule (`rest_not_place`).** The one seated-rest card (the Royal Festival Hall's free foyers) is no longer a card a day is planned from: not a place, not an extra, not a rain backup, not a "left out" suggestion, and no meal is planned "near" it. It stays when the traveller asks for it by name, when it is a place they loved, and when a plan being changed already holds it. It never applies to the blind Test B pair. It adds no fatigue number and plans no break by itself (m384).

**On the panel, each planner with the rule against the same planner without it** (`b23/extra-tables.md`):

| Planner | Travellers given the rest: without → with | Days short of the places asked, of 340 | Great-or-better places a day | Fine-or-worse places a day | Minutes travelled a day |
|---|---|---|---|---|---|
| Today's planner | 87 → 0 | 43 → 15 (2 newly short) | +0.00 | +0.01 | -0.4 |
| The development planner | 87 → 0 | 39 → 6 | -0.00 | -0.02 | +1.0 |
| with `loved_value` | 84 → 0 | 38 → 7 | -0.00 | -0.03 | +1.1 (interval +0.1 to +2.0) |
| with `loved_value` and `value_choice` | 44 → 0 | 7 → 7 | +0.00 | -0.05 (interval -0.09 to -0.00) | -0.0 |

No rating difference in the first three rows is outside its interval.

- **It does what it is for.** Every day that was short belonged to a traveller whose plan held the rest. With `fill_fix` (the development planner) 33 of the 39 are repaired and none is newly short.
- **It does not make days more enjoyable by the hidden ratings.** The day is planned again without the rest, so more changes than the one stop: on the development planner 147 places come in (mean rating 2.63; 26 Great or better, 67 Fine or worse) and 74 go (2.72). The gain is the places asked for, not the ratings.
- **Without `fill_fix` it can leave a later day short.** On today's planner 2 days became short: the first day took a place the second needed. This is the fault `fill_fix` repairs, so I recommend the rule only with it.
- **Beside `value_choice` it repairs nothing more,** because `value_choice`'s own rest-free try had already repaired those days. What it removes there is the rest as a filler, for 44 travellers who rate it 2.45. For those 44 the day's best place is slightly lower (-0.07, interval -0.13 to -0.00) and the day ends 10 minutes earlier.
- **Plans that never held the rest mostly stay the same** (66 of 73 on the development planner). The few that move do so because the search no longer looks at the rest; their measures do not move.

**On the London gate** (8 synthetic travellers, 16 days; failures in a run, counted search):

| Planner | Without the rule | With it | What changed |
|---|---|---|---|
| Today's planner | 13 | 12 | A dinner gap gone; one travel failure gone, one new |
| The development planner | 14 | 10 | Sam's two Full days no longer end early; a travel failure and a dinner gap gone |
| with `loved_value` | 12 | 10 | A travel failure and a dinner gap gone |
| with `loved_value` and `value_choice` | 14 | 15 | One day worse on travel (below) |

With the ordinary 1-second search, three runs each: with `loved_value` 11, 11, 11 → 10, 10, 10; with `value_choice` as well 16, 15, 15 → 14, 14, 15.

**The one day that got worse.** Sam, Full, second day, with `value_choice`. Before: lunch at Wahaca, the foyer rest, the Hunterian, a Covent Garden wander, Burlington Arcade, dinner at Dishoom; 81 minutes of travel. After: the Hunterian, lunch at Wahaca, the Wellcome Collection, the British Library, the King's Cross canal, dinner at Padella in Borough; four main places instead of three and a rest, but 122 minutes of travel against a target of 90, 34 of them the ride to dinner. `value_choice` judged the fuller day worth the travel. On the panel the same pair shows no more days over the travel target (65 of 340 both ways).

**Not measured:** the rule beside the `recovery` experiment, which plans a break when a day needs one. A break planned that way stays under the rule (tested), but whether such breaks are sensible is a separate question, and m384 keeps them off.

## Step 3: ready for the first real ratings

- **Each stored plan now records what made it** (step 3a): the planner experiments named and the population version, beside the Brain commit already kept. A blind plan and the Test B pair always record no experiments. Without this, ratings of days planned by different rules could not be told apart later.
- **The read-out** (step 3b, `brain/scripts/learning_milestones.py`). Most of it existed since November: each rated stop against the prediction its plan was made with, and against the prediction with no answers. I added three things:
  - the gain over every rated stop, with a 95% interval from resampling people (a person's stops are not independent);
  - the same for each configuration apart, so days planned by different rules are never read as one;
  - a dry run on the panel (`--panel-run`), stored in `b23/readout-dry-run.md`. It runs end to end. Its numbers say nothing about real travellers.
- **Not built:** an estimate of how a different rule's plans would have been rated, from ratings of the plans people were actually given (after-9-Nov #106). It needs the planner to record how likely each place was to be chosen, which it does not. About 12 hours (GUESS), and not worth starting before real ratings exist.

## Step 4: where better place features could come from

I proposed two or three new place features, chosen by evidence. **The evidence supports none**, so I added none (`b23/reach.md`, from `brain/scripts/panel_reach.py`):

| What explains a traveller's hidden ratings (each card left out of its own fit) | Share explained (median) |
|---|---|
| Today's 16 tag and price columns | 0.38 |
| + the catalogue's own categories and types | 0.38 |
| + what everyone else rates the card | 0.45 |
| + also what the travellers most like them rate it | 0.53 |

- **The catalogue's categories and types add nothing** beyond today's tags (+0.006 at best; a "shopping" column helps the travellers who came for shops).
- **A card's own general appeal is the largest thing missing,** and it is not a tag: it is learned from other people's ratings of that card. The same goes for "people like you" (the last row is an upper bound, since the panel's groups are given).
- **So the lever is real ratings, not more tagging.** With today's model a free, calm, central card with nothing against it is planned for half the travellers whatever they think of it: the foyer rest for 87 of 160 (rated 2.60), the Hunterian for 84 (2.27), Burlington Arcade for 35 (1.91).

## Checks

- With `rest_not_place` not named, an independent reviewer found trip output byte-identical to the commit before it; with it named, no rest on any of 96 gate days and never fewer places than asked. That review found no blocker and four small points, all fixed before measuring.
- Tests: 8 for the rest rule, 4 for the plan's record, 3 more for the read-out (16 in its file); each new rule has a test that a planted fault fails. The whole suite's count is in the PR.
- All eight panel runs are on one commit (`6d90144`) and stored (`data/b23-panel-<arm>.json.gz`).

## Process waste, and what is still at risk

- **Waste:** none of the sweep was repeated this time; the review came before the measurement. Step 3b was estimated at 12 hours because I had not read the November read-out first; reading it took the step down to a few hours.
- **Risk:** the panel's ratings leave tiredness and journeys out, so it cannot value a rest. Today's planner hit its search time cap 6 times in one run, so that one arm is not exactly repeatable.

## Best next task

**A card's own appeal, learned from ratings and held back until there are enough.** Build the estimate (each card's mean error against the model, shrunk towards zero when ratings are few), behind a flag, zero until ratings exist, and test on the panel whether it helps travellers it has not seen. About 8 hours (GUESS). It is the largest gap step 4 found, and the read-out in step 3 is where it would first show.

Before that, your answers: the eight open questions in the two earlier reports, and the three above.
