# Batch 21: a place of its own, tastes without the answering style, and an evaluation that repeats (m400–m402)

**5 December 2026. Branch only: `claude/place-recommendation-algo-tkoqhw`, draft PR #6 against the development branch. Nothing in production changes: every new rule is a planner experiment, off by default. No real rating exists yet, so everything below is the Brain judged by its own rules (the gate) and by 160 invented travellers (the panel). None of it is evidence that real people will enjoy ODYS more.**

Your brief was to analyse the place-picking algorithm deeply, then improve and finish it. Batch 20 (m396) had left two of its three pieces unbuilt: the loved-place model and the deterministic evaluation with a 100–200 traveller panel. Both are built here, measured, and independently reviewed.

## Decision first: four things for you

| # | Question | My recommendation | The evidence in one line |
|---|---|---|---|
| 1 | Add **`loved_value`** (a place of its own) to the development default? | **Yes.** | General taste is untouched by construction. Where it acts it helps: the model's order of the cards improves (NDCG@10 +0.018, interval +0.011 to +0.026, and it holds when a quarter of the answers are scrambled). A loved-but-dear place is planned for 4 of 4 travellers instead of 2. A loved-but-far place is still not forced. Plans are unchanged for 133 of 160 travellers; 14 better, 13 worse. Gate 14 → 12. |
| 2 | Add **`level_free`** (tastes without the answering style)? | **Not yet.** One more step first: re-set the extra-place bar under it (GUESS: Claude ~3 h). | It orders the cards better (NDCG@10 +0.012) and cuts day-shape failures (gate 14 → 10). But it does so partly by letting more cards over the bar: +0.18 places a day, of which more are ordinary (+0.12 Fine-or-worse a day), and +2.3 min of travel a day. With a quarter of the answers scrambled (measured with the place effect on) the gain in the rating of planned places disappears (-0.003) and the ordinary places remain (+0.21 a day). |
| 3 | Switch on **`loved_choice`** (a loved place is no longer forced into the day)? | **No, not at this size of place effect.** This is the one result that pulls against m396's "Don't convert Loved into Must-go", so it is yours to weigh. | Without the force, 85 of 247 loved places are planned instead of 218, and days get worse by the hidden ratings (mean -0.06, interval -0.10 to -0.02; Great-or-better places -0.10 a day). Journeys get lighter: -7.4 min a day, and days over the travel target fall from 80 to 41. |
| 4 | Adopt **`fill_fix`** and **`det_search`** for development? | **Yes to both.** | `fill_fix` repairs a real defect the panel caught: one traveller's Saturday came back empty under today's planner and the development default; with the fix both days are planned, and 157 of 160 travellers are unchanged. `det_search` gave identical plans in every repeat of every arm, including runs made on a machine loaded to twice its cores. |

If you agree with 1 and 4, the development default becomes `dev_candidate + loved_value + fill_fix`, evaluated with `det_search`. Production stays as it is until real ratings say otherwise.

## What the analysis found (the map)

Six read-only passes over the Brain (the person model, the match engine, the solver, the day and trip layer, the evaluation harness, Batches 13–20). The findings that shaped this batch:

1. **One answer about one place moved only shared weights.** "I loved the boat" lifted every boat-like card and said nothing about the boat. The family's loved boat scored -0.05. The planner made up for it by force (a loved place became the day's must-do). The Batch 20 hook for this returned its input unchanged.
2. **How a person answers was read as what they like.** Every tag is zero or more, so generous answers raise every card: "loved" on six places lifts the average card by 0.75; one "didn't enjoy" puts 69 of 74 cards under the planner's floor.
3. **The evaluation could not be trusted or even run.** The search stopped on a wall clock, so plans changed with machine load (an A/A comparison had called a traveller "improved" by +0.32). The gate's trips were pinned to 4 December and the API refuses a trip that has ended, so from 5 December nothing ran. The only preference benchmark's "independent" truth copied the tags (food r = 0.98).
4. **The calibration check scored the wrong event.** It counted "rating 4 or 5" as Good-or-better; on the app's scale Good is 3. The first real read-out would have shown over-confidence that isn't there.
5. **Two fallback bugs in filling a day** (meal slots counted as places; the last retry returned instead of the best).
6. **What limits personalisation most is information, not arithmetic.** After the short onboarding a card's predicted appeal is known to about ±1.3 against a spread of 0.65 between cards. On the panel, today's tags can reach about 30% of what a traveller's ratings vary by. This batch does not change that; the follow-on list does (#106, #111, #112 in `decisions/after-9-nov.md`).

Not addressed here, and the largest known planner loss: a trip day is chosen by "fewest minutes wrong", not by the person's own value (Batch 18: 73% of measured losses). It waits on your value for an hour of free time (#108).

## What was built

| Piece | Flag | What it does | Where |
|---|---|---|---|
| The evaluation clock (m400) | `BRAIN_EVAL_TODAY` | The date the planning paths take as today, for evaluation only | `config.py`, `api.py` |
| A place of its own (m401) | `loved_value` | Each place a person answered about gets a bounded share (0.4, a guess) of what their shared weights left unexplained. General taste is today's, to the last digit. Price and journeys are charged in full | `preference.py`, `decisions/person-place-model.md` |
| Tastes without the answering style (m401) | `level_free` | Answers about a place are read against the average card, so tastes re-order cards instead of lifting or sinking all of them | `preference.py` |
| Loved is not must-go (m401) | `loved_choice` | A loved place is planned when its own value earns it; a place asked for by name is unchanged | `api.py` |
| A search that repeats (m401) | `det_search` | Each search ends on a count of solutions, not the clock | `planner.py`, `search-budget-b21.md` |
| Two fallback fixes (m401) | `fill_fix` | Meal and coffee slots are not places; the fullest retry is returned | `planner.py` |
| The calibration fix (m401) | none (evaluation only) | Good-or-better is rating 3, 4 or 5, from one definition | `evaluation.py` |
| The synthetic panel (m402) | none (a script) | 160 travellers in 32 scenarios, hidden ratings cast without sight of tags or scores | `benchmarks/panel/`, `scripts/panel_bench.py` |

## The London gate (eight synthetic travellers, 16 trip-days)

Deterministic search at 400 solutions for each second of the usual limit; two runs of every arm, identical stop for stop. All fail, as every configuration has since Batch 13. Failures a run:

| Arm | Total | G2b day feel | G11 travel target | G15 meal spacing | G3, G3b loved places | Days over the travel budget | Minutes over | Places |
|---|---|---|---|---|---|---|---|---|
| Today's planner (`legacy`) | 13 | 7 | 5 | 1 | 0 | 9 of 16 | 188 | 83 |
| `dev_candidate` | 14 | 7 | 6 | 1 | 0 | 10 of 16 | 224 | 85 |
| + `loved_value` | 12 | 4 | 7 | 1 | 0 | 9 of 16 | 276 | 86 |
| + `level_free` | 10 | 4 | 5 | 1 | 0 | 12 of 16 | 286 | 90 |
| + `loved_value` + `level_free` | 11 | 4 | 6 | 1 | 0 | 11 of 16 | 297 | 91 |
| + both + `loved_choice` | 13 | 4 | 3 | 0 | 3 + 3 | 8 of 16 | 157 | 93 |
| + `fill_fix` | 14 | 7 | 6 | 1 | 0 | 10 of 16 | 224 | 85 |
| + `history_v2` | 12 | 6 | 5 | 1 | 0 | 10 of 16 | 218 | 86 |
| + `discovery_offer` (Batch 20) | 14 | 7 | 6 | 1 | 0 | 10 of 16 | 224 | 85 |

- **`discovery_offer` plans exactly the days `dev_candidate` does.** That closes Batch 20's open check: a suggestion does not change the itinerary.
- **`fill_fix` changes nothing for the gate's eight.** Its case is in the panel.
- **`dev_candidate` + `history_v2`**, never measured before, removes one of Priya's day-feel failures and one travel failure (14 → 12).
- By your rule the count decides nothing on its own. It is here as the compliance measure.

The stored reports are `validation/planner-experiments/gate-det_search+….md`.

## The panel (160 synthetic travellers; `b21/panel.md` has every table)

**Three warnings first, from the independent review.** (1) Each traveller's answers and hidden ratings were written in one pass, so a "loved" place has a hidden rating of 4 or 5 nine times in ten; real recall is noisier, which flatters any rule that trusts an answer. (2) The assessors never saw a tag, but they share an idea of each place with whoever wrote the tags. (3) A scenario's row is a mean of five people.

Search at 100 solutions a second for every arm. All differences are paired, traveller by traveller, against `dev_candidate`; intervals resample scenarios.

**Does answering anything help at all?** Yes, clearly, on this panel:

| | No answers | `dev_candidate` | Difference (95% interval) |
|---|---|---|---|
| Mean hidden rating of planned places | 2.50 | 2.88 | +0.38 (+0.30 to +0.46) |
| Great-or-better places a day | 0.65 | 1.31 | +0.66 (+0.51 to +0.82) |
| Fine-or-worse places a day | 2.49 | 1.63 | -0.87 |
| NDCG@10 of the model's order | 0.50 | 0.62 | +0.12 |
| Minutes travelled a day | 68.6 | 88.8 | +20.2 |

The ceiling is far off: each traveller's own best four cards average 4.43; the model's top four average 3.04.

**The experiments, each against `dev_candidate`:**

| Measure | `loved_value` | `level_free` | both | both + `loved_choice` | `loved_value` + `loved_choice` | `fill_fix` |
|---|---|---|---|---|---|---|
| Mean rating of planned places | +0.005 | +0.034 | +0.034 | -0.029 | **-0.059** | -0.004 |
| Great-or-better places a day | +0.016 | +0.047 | +0.046 | -0.035 | **-0.101** | -0.013 |
| Fine-or-worse places a day | +0.009 | +0.119 | +0.122 | **+0.267** | **+0.186** | +0.003 |
| The day's best place | -0.008 | **+0.066** | **+0.066** | -0.020 | **-0.103** | 0.000 |
| Places a day | +0.030 | **+0.182** | **+0.183** | **+0.298** | **+0.132** | +0.003 |
| NDCG@10 of the model's order | **+0.018** | **+0.012** | **+0.029** | **+0.029** | **+0.018** | 0 |
| Mean rating of its top four | **+0.082** | **+0.055** | **+0.127** | **+0.127** | **+0.082** | 0 |
| Top four, places never answered about | 0 (exactly) | +0.036 | +0.036 | +0.036 | 0 (exactly) | 0 |
| Minutes travelled a day | -0.0 | **+2.3** | **+2.5** | **-3.4** | **-7.4** | -0.4 |
| Travellers better / same / worse (mean rating, line 0.10) | 14 / 133 / 13 | 54 / 65 / 41 | 55 / 62 / 43 | 49 / 50 / 61 | 30 / 79 / 51 | 0 / 158 / 2 |

Bold: the 95% interval excludes zero. The panel can detect a mean-rating difference of about 0.04.

**Your named cases (m396).** Each traveller here has the loved place on file as an earlier rating of Great or better:

| Case | Travellers with it | Planned under `dev_candidate` | With `loved_value` | With `loved_value` + `loved_choice` |
|---|---|---|---|---|
| Loved but expensive (£10 or more) | 4 | 2 | **4** | 2 |
| Loved but distant (over 6 km out) | 4 | 1 | 1 | 0 |
| Loved with low category preference | 5 | 1 | **3** | 4 |

The place effect behaves as you asked. A dear loved place earns its ticket. A far one is not dragged in, because its journey is charged in full. A loved place of a kind the person usually avoids is planned more often. The mean rating of the other places in those days is unchanged (2.81 → 2.82, 3.35 → 3.39, 3.20 → 3.30).

**With a quarter of the answers scrambled** (`b21/panel-noise.md`): `loved_value` keeps its ordering gain (NDCG@10 +0.017) and still plans the dear loved place 4 of 4 times. `level_free` keeps its ordering gain (+0.025 with the place effect) but its plans are no better (mean rating -0.003), with +0.21 Fine-or-worse places and +4.5 min of travel a day. That is why recommendation 2 is "not yet".

**Where it hurts.** The scenarios where both experiments together lower the mean rating most: books and music (-0.16), quiet history (-0.15), big museums (-0.14), on the water (-0.11), active doers (-0.11), never been (-0.11). The common thread is extra places: these travellers have few strong cards, and a fuller day is a more ordinary one.

**The defect `fill_fix` repairs.** One traveller (a karting and climbing enthusiast, short onboarding, a day to 21:00) got **no Saturday at all** under today's planner and under `dev_candidate`: too few cards cleared the floor, the dinner slots hid that from the fallback, and six searches ran to their time cap finding nothing. With `fill_fix` both days are planned in 9 seconds instead of 385.

## Checks

- **Whole suite: 953 passed** on commit `1cb1b2b`. Before this batch there were 901 tests, five of them failing since 5 December (the expired dates). New: `test_eval_clock` (4), `test_preference_model` (23), `test_planner_det` (9), `test_planner_fill` (8), `test_panel` (7), one in `test_evaluation`.
- **On GitHub:** both test jobs pass on the head commit (`0bef215`), on SQLite and on Postgres. They had been red since m374 for a reason outside this batch: one data-pipeline test needs `lxml`, which was never declared, so it was missing on the CI machine (the base branch fails the same way). It is now declared as a development dependency; the app never imports it.
- **Production unchanged with no flag named:** a reviewer planned a single day and a two-day trip for two gate travellers on the commit before this batch and on this one, with a repeatable search patched into both; the API's JSON was identical byte for byte. The Test B pair cannot see any new flag.
- **Independent review:** three reviewers (the statistics, the wiring, the panel). Each finding was reproduced with a script. The model's maths held. Fixed before any result here was produced: a loved place's journey was still discounted under `loved_value` alone; a calibration bias under `level_free`; stored plans gaining an empty key; six flaws in the panel harness (different cards compared between arms, a provenance flag that never fired, means compared across days of different length, named cases that were not in the cast, ties decided by the alphabet, an interval that counted variance twice).
- **On the ordinary 1-second search:** see "Confirmation on the ordinary search" below.

## Confirmation on the ordinary search

The comparisons above use the counted search so that they repeat. To check they are not an artefact of it, three arms were run through the gate on production's own 1-second wall-clock search, three runs each, on a quiet machine:

| Arm (1 s wall clock) | Failures a run | G2b day feel | G11 travel target | G15 | Days over the travel budget | Minutes over | Places | Runs identical |
|---|---|---|---|---|---|---|---|---|
| `dev_candidate` | 12, 12, 12 | 7 | 5 | 0 | 10 of 16 | 208 | 84 | yes |
| + `loved_value` + `fill_fix` (recommendation 1 and 4) | 11, 11, 11 | 5 | 6 | 0 | 9 of 16 | 244 | 87 | yes |
| + `loved_value` + `level_free` | 11, 11, 11 | 3 | 7 or 8 | 1 or 0 | 11 of 16 | 322 to 352 | 91 or 92 | no |

- `dev_candidate` gives the 12 that Batch 19 recorded, so the baseline has not moved.
- The direction holds on the ordinary search: the recommended arm has one fewer failure, two fewer day-feel failures and one more travel-target failure. As with every arm here, it trades a fuller day for some travel.
- The wall-clock runs of the third arm differ from one another, which is the reason for the counted search.
- **The one traveller whose searches hit their time cap** was planned again on a quiet machine: the same plan, stop for stop, with the same six capped searches. So those plans did repeat; the cap is still worth closing (#113).

## What failed, and what is still weak

- **The gate still fails in every configuration** (10 to 14 a run). Its day-feel and travel checks conflict with rules you have set; that needs your decision, not a better search (Batch 19's open question).
- **`level_free` did not earn adoption** (recommendation 2).
- **Under `det_search` a search that finds no plan waits for its time cap** (10 to 20 s) instead of 1 s. It cost one panel traveller 6 minutes in five arms. The plans were the same on a repeat (see Confirmation), but the cap is the one place machine load could still reach. A count of failed branches would close it (GUESS: Claude ~2 h).
- **Every size is a guess:** the place share (0.4), its cap (1.5), the rating-level spread (1.0), the search budget's equivalence to one second.
- **The panel is half-independent and too tidy** (the three warnings above). Two scenarios (food markets, young children) were seen in a 10-traveller trial before the measures were final.
- **Other parts of the Brain still score with the stored fit** under the new experiments: trip length, discovery suggestions, the extra-place classes, group trips.

## Process waste found

- Two of eight map readers were lost to a usage limit; I read those areas directly.
- I built the place effect first as extra variance on top of the fitted error, measured it, and found it shifted the model's own answer chances (P(loved) 66% → 62%). The second version (a share of the fitted error, fitted in two steps) is the one here. About an hour of machine time was spent on runs of the first.
- A cancelled panel run left two worker processes burning CPU for eight minutes before I noticed.

## Hours

- **Yours:** about 1 hour to read this page and `b21/panel.md`'s first screen, and answer the four questions. No app build, no deploy, nothing to install.
- **Next pieces, each a GUESS of Claude's time:** re-set the extra-place bar under `level_free` and re-measure, ~3 h. The refit that estimates the place share from real ratings, ~12 h, needs ratings (#106). One appeal function, ~8 h (#107). The day chosen by own value, ~6 h, needs your free-time value (#108).

## The best next task

**Get real ratings.** Every number above is the model, or a model of people. The friends' round is the first source. Two things would make its ratings count for more, and neither changes the frozen build: the calibration check now scores the right event, and a traveller who swipes a place and later rates it gives the first estimate of the place share. Until then, the cheapest useful step is recommendation 2's: re-set the extra-place bar under `level_free`.
