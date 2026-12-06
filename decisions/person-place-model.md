# A place of its own: the person × place model (Batch 21, m401)

**Decided by Abram (m396): a loved place gets its own bounded value, apart from general taste, journeys and must-go; no double count; nothing in production changes until an experiment shows an improvement. Built here as three experiments, all off by default.** The measurements and the recommendation are in `validation/planner-experiments/report-b21.md`.

## What was missing

One answer about one place ("I loved the Uber Boat") moved only the person's **shared** weights, the ones every card with those tags uses. So the answer lifted every boat-like card a little and said nothing about the boat itself. The family's loved boat scored -0.05 and their Saturday was worth more without it (`validation/planner-experiments/loved-value-b19.md`). The planner made up for it by force: a loved place became the day's must-do.

A second problem sits beside it. Every tag is zero or more, so a person who answers generously raises every weight and every card. "Loved" on the six places asked first lifts the average card by about 0.8 and puts 65 of 74 cards in the strong band. One "didn't enjoy" puts 69 of 74 under the planner's floor. The model was reading **how** a person answers as **what** they like.

## The model, in your terms

Today: `S = x·(b_pop + δ_person) + ε`. An answer's ε is treated as chance.

**1. A place effect (`loved_value`).** Part of ε is not chance. It is this person's own liking of that place, and it would be there again next visit. So ε is split:

`ε = α_person,place + e`, with `Var(α) = 0.4 × Var(ε)`.

This is a crossed random effect: person × place, beside person × kind-of-place. It is fitted the way a random effect is:
- **first the shared weights**, with the place effects integrated out. Since ε was fitted without a place effect, that is today's fit exactly;
- **then each place's effect** given those weights, from that place's own answers (one concave problem in one unknown per place).

What follows, each pinned by a test (`brain/tests/test_preference_model.py`):
- **Bounded.** One answer moves a place by less than 1.7; a cap of 1.5 holds for any number of answers.
- **Surprise, not a constant.** α is about 0.4 × what the answer said beyond the tags. A loved place the weights already predict gets almost nothing. A loved place they predict against (dear, crowded, "not my kind of thing") gets more.
- **No double count.** General taste is untouched to the last digit: a card at a place the person never answered about scores exactly as before. The place takes a share of what the weights left unexplained, never the same evidence twice. In the linear case this is exactly E[appeal of the place | the answers].
- **Price and journeys are charged in full.** α is appeal only. The older rule that charged a loved place's journey at a discount (m331) is off whenever `loved_value` is named: a cheaper journey on top of the place's own value would count the same answer twice.
- **The model's own chances are unchanged.** The chance of "loved", "fine" and "didn't enjoy" stays within 2 points of the fitted model's, because the split keeps Var(ε).

On the gate's six travellers a "loved" gives +0.2 to +0.6, a "fine" 0 to -0.5 and a "didn't enjoy" -1.0 to -1.5. The family's boat goes from -0.05 to +0.40.

**2. Level-free tastes (`level_free`).** Answers about a place are read against the average card: δ acts on `x − x̄` (x̄ is the ready catalogue's mean of each tag), in the answer and in the prediction. A uniform shift goes to the person's answering level (`swipe_level`, and a new `rating_level` for ratings, which the plan never reads). Tastes then only re-order the cards. A person with no answers scores exactly as before.

**3. Loved is not must-go (`loved_choice`).** With it on, a loved place is no longer the day's must-do or the single-day plan's forced favourite. It is planned when its own value earns it. A place asked for by name is unchanged.

## The sizes are guesses, and what would fix them

| Size | Value | Why this value | What estimates it |
|---|---|---|---|
| `PLACE_SHARE` | 0.4 | At 0.4 a "didn't enjoy" gives -1.0 to -1.5, the size of the one place-specific number you have approved (the match engine's 1.5 for a place they didn't enjoy, m369) | People who swiped a place and later rated it: the correlation between what each answer said beyond the tags **is** the share |
| `PLACE_CAP` | 1.5 | The same approved size, either way | The same data |
| `RATING_LEVEL_SD` | 1.0 | A guess: how far one person's ratings sit above another's for the same appeal | Any person with several ratings |

No real rating exists yet, so none of these can be estimated today.

## Known limits

- **Several answers about one place** are each still read by the shared weights as separate evidence about its tags, as today. With one answer a place, which is nearly every case now, the two steps are the model's own answer. A refit that treats a place's answers together is the fuller version (after-9-Nov).
- **Only 10 of the 74 ready cards** sit at one of the 16 onboarding places, so a place effect can reach few cards until ratings feed it.
- **Other parts of the Brain still score with the stored fit**: trip length, the discovery suggestions, which cards may be an extra place (the match engine's classes), group trips and the shadow match engine. Under the experiments a suggestion can be scored slightly differently from the plan beside it. One appeal function for all of them is on the after-9-Nov list.
- **Under `level_free` a stop's stored prediction leaves out the person's own rating level** (the plan is chosen without it). It is kept beside the prediction (`predicted_level`) and the calibration check adds it back, so a harsh rater is not promised too much.
- **A visitor's "would you like to try it?"** has no level term, so a uniform yes or no to every kind is dropped under `level_free` rather than moved into a level.
- **`own value` is not comparable across these experiments**, because each changes what a card is worth. The panel's hidden ratings and the gate's rules are the yardsticks.
