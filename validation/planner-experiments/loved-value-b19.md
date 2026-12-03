# How the model values a loved experience that needs a long journey (batch 19, worker V)

Read-only investigation of the family's Saturday 5 December 2026 (Batch 18: `validation/transport/boat-probe-b18.md`, `-fast.md`). Every number below was computed by the planner's own code (`personal_plan`, `LegWeights.penalty`, `moment_features`, `PopulationModel.b_person`) for the gate traveller `family`, through the real API with the 1 s search, by scratch scripts only (no code, data or test changed). Utilities are in model units. Weather is not in these numbers: the brief carries no temperature or rain here.

## Decision first

**The family's own value of -1.2 is not a verdict on the boat. It is the sum of a low per-stop enjoyment for the boat (-0.05) and two weak stops chosen to follow it, minus journey penalties.** The "loved" answer does two things and neither is "this experience is worth a long journey":

1. It nudges the person's shared feature weights (δ), so everything with similar tags moves a little. For the boat it is +0.40 against "haven't been" and +0.64 against "fine". It adds no boat-specific term.
2. It makes the card the day's must-do (`loved_for`, `api.py` ~1572) and, in today's rule, makes the journey **to it** cheaper (`LegWeights.penalty(..., loved=True)` with `loved_free`, `planner.py` 121-126). With `travel_budget_v2` that exemption is off.

The reported **experience value** (predicted enjoyment, `u_hat`) never carries the loved signal beyond (1), so a loved place that costs £22.90 and is crowded scores below the family's median planned place. The model does what it was built to do; what is missing is a way to say "this is what they asked for" in the number.

## Q1. How a loved card's predicted enjoyment is computed

`u_hat[card] = pop.vector(moment_features(card, conditions, aspiration_match)) @ b_person` minus any similar-place penalty (`dayplan.py` 972). `b_person = b_pop + δ`, and δ is fitted from every answer (`api.py` `observations`).

- A swipe is one ordinal observation (`SWIPE_LEVELS` didn't enjoy 0, fine 1, loved 2; `scoring.py` 14, 56-62). Its x is the **swipe item's own tags** from `swipe_items.yaml` (item 2 "Uber Boat on the Thames": movement_views 2, crowds 1, awe 1 ...) plus a personal `swipe_level` term. It is not tied to the card id. Items map to cards only for planning (`cards: [m_uber_boat_west_day, m_uber_boat_west_night]`).
- The card's score uses the **card's** tags. The boat card's terms for the family (x × weight): cost -0.573 (x = £22.90 / 10 = 2.29, weight -0.25 per £10, the population value; budget band and loved answers never change it), crowds -0.413, movement_views +0.355, social_pull +0.256, green_nature +0.219, iconic -0.156, photo +0.103, other small terms; **total -0.047**.
- Duration (62 min) is not a feature at all. It only uses up clock time. The ticket price is a plain cost term, the same for a loved card as for any other.
- Effect of the loved answer (refit with the boat swipe changed, everything else equal): boat `u_hat` -0.047 as loved, -0.451 "haven't been", -0.691 "fine", -1.288 "didn't enjoy". The same change moves Burlington Arcade from -0.249 to -0.488 (haven't been), so most of it is spill-over onto similar places, not the boat itself. With no swipes at all (profile answers only) the boat is -0.41 and the hill +0.345; the three loved swipes lift the hill to +1.286.
- The population weights for the place tags are 0 (`named_weights`: population 0.0 for movement_views, crowds -0.4, and so on), so a family's tastes come almost wholly from three swipes plus profile feelings. One swipe can only move shared weights a little against the prior.

## Q2. The family's two Saturdays, term by term

Final plans of each run (1 s search, today's rule; `PlanNotes.value` legacy, `value_full` every journey in full):

| | Boat version (as planned) | Boat ruled out |
|---|---|---|
| Stops, `u_hat` | hill 1.286, boat -0.047, Burlington -0.249, Liberty's -0.356 | Millennium Bridge 0.099, hill 1.286, Queen's House 0.112, Peninsula walk 0.783 |
| Sum of enjoyment | **0.634** | **2.280** |
| Journeys (min) | hill 52 (loved), boat 6, Burlington 28, Liberty's 10 | bridge 24, hill 46 (loved), Queen's House 9, Peninsula 25 |
| Journey penalty, today's rule | 1.07 + 0 + 0.78 + 0 = **1.85** | 0.54 + 0.86 + 0 + 0.60 = **2.00** |
| Journey penalty, full cost (`travel_budget_v2`) | 2.88 + 0 + 0.78 + 0 = **3.66** | 0.54 + 2.34 + 0 + 0.60 = **3.48** |
| Own value (`value` / `value_full`) | **-1.216 / -3.026** | **+0.279 / -1.201** |

Journey penalties are `LegWeights` at the family's own weights (transfer 15-30 -0.3, 30+ -0.7) with the gentle pace (x2.0 plus 0.02 per minute past 15). They reproduce the reported values exactly.

**Why the version without the boat scores higher: the enjoyment, not the journeys.** The gap is +1.495 (today's rule) and +1.825 (full cost). Enjoyment accounts for +1.646 of it; journeys go the other way (-0.15 today, +0.18 full cost). Both days contain the hill; the boat day also contains the boat (-0.047) and, because the boat lands at Battersea, Burlington Arcade (-0.249) and Liberty's (-0.356); the other day holds the Peninsula walk (0.783) and two near-neutral places. The boat's own contribution is small; the cost is the day built round it, and the crowds term it shares with the other two stops.

The faster search (`boat-probe-b18-fast.md`) shows the same shape: -0.6213 with the boat last (Hunterian, Soane's, hill, boat), +0.4192 without.

## Q3. Is the loved signal lost, and who else is affected

The signal reaches the plan as (1) shifted weights, (2) must-do and (3) a cheaper journey; it never reaches the **reported experience value**, and in the full-cost rule it also loses (3). So a person's own value of a day can be dragged down by the very place they asked for. A person would value the boat as something they came for ("we're going on the boat") and weigh the 50-minute trip to Greenwich against that; the model weighs it against a -0.05 stop.

Each gate traveller's loved cards, from the same run (`u_hat` with no weather; rank among 74 ready cards; "planned mean" is the mean predicted enjoyment of that traveller's planned places):

| Traveller | Loved card | `u_hat` | Rank /74 | Planned mean |
|---|---|---|---|---|
| family | boat (day) | **-0.047** | 27 | 0.56 |
| family | hill | 1.286 | 4 | |
| family | Hyde Park | 0.503 | 9 | |
| margaret | boat (day) | **-0.617** | 42 | 0.62 |
| margaret | Tate Modern | 0.354 | 19 | |
| margaret | British Museum | 1.005 | 2 | |
| friends | Sky Garden | **-0.138** | 15 | 0.07 |
| sam | Borough Market | **-0.125** | 23 | 0.03 |
| sam | Beigel Bake | 0.779 | 1 | |
| priya | British Museum / Natural History Museum | 1.282 / 1.060 | 3 / 7 | 0.49 |
| jonas | Hyde Park | 0.096 | 8 | 0.33 |

Affected most: **margaret**, whose Sunday (6 Dec) is -2.33 with a loved boat (-0.617) after a 54-minute leg to Queen's House; her cost weight is the same -0.25 as the family's although her budget band is 70+, so the £22.90 ticket costs her -0.573 too. Also **family** (boat), **friends** (Sky Garden below the planned mean), **sam** (Borough Market). Priya's and Margaret's museum picks, and the family's hill, score well, so the model is not wrong across the board. It is wrong where a loved card is expensive, crowded or tag-poor. (Last capture per day; the app's solver ran several searches per request, the final ones are the ones shown.)

## Q4. Options (no code written; hours are Claude's build and test time, not Abram's)

Abram asked for three separate measures: experience value, journey burden, constraint compliance.

| Option | Changes | Risk | Hours |
|---|---|---|---|
| **A. Three measures, reported only** | `PlanNotes` carries experience value (Σ`u_hat`), journey burden (Σ full leg penalties, with the target's over-run) and compliance (target and gate, must-dos kept, budget, hours) as separate numbers; `boat_probe`, the gate and `pipeline_shadow` print all three. The planner chooses nothing differently. | None to plans. It shows the family's day as +0.63 experience, -3.66 journey, compliance fail, instead of one -1.2 or -3.0. | 3-4 |
| **B. Stated-love term in experience value** | A per-person bonus on cards at places they loved (and must-go requests), added to `u_hat`. Needs a size: the family's gap to flip the plan is 1.5 (today) or 1.8 (full cost); the whole loved-versus-fine effect is 0.64. | A big constant is a guess and would double-count the swipe's own spill-over; it also moves rankings, popularity and the gate. Mark it a GUESS until real ratings arrive. | 6-8 (with a re-run of the six travellers, 3 repeats) |
| **C. Card-level effect from the swipe** | Learn a small per-card offset from the swipe at that item's cards (item 2 to boat day and night), shrunk to zero without evidence, so a swipe says something about that experience as well as about tags. | More parameters per person; with one swipe each it moves little and needs a prior width chosen on data. | 8-10 |
| **D. Calibrate on real ratings** | After the friends' round, fit how much a stated "loved" is worth against per-stop 1-5 ratings (`rating_observation`), and set B or C's size from that. | Needs enough people who rated loved places; none yet. | 10-14, after the round |
| **E. Say it, don't score it** | In the day's text and the report, state the loved place as asked for and its journey as a cost taken on purpose ("kept because you loved it", already in `travel_lines`). | Does not change the number. | 1-2 |

Suggested order: A now (no change to plans, and it makes B-D measurable), E alongside, then B only as a labelled guess if Abram wants the planner to value loved places beyond must-do; D decides its size.
