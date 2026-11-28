# The preference benchmark, version 2: design, assumptions and limits (28 Nov 2026, batch 10; m370)

**What it's for.** Abram (m369): "establish whether ODYS genuinely ranks places better for individual travellers, rather than merely producing more plausible explanations". It measures engines; it never tunes them. **Synthetic travellers only: never evidence about real people or real enjoyment.**

## How a run works

1. **Synthetic travellers** (`brain/scripts/preference_truth.py`):
   - 16 archetypes, 6 of them unusual on purpose: avoids famous sights, loves crowds, doesn't care for food, wants thrills, wants it slow, and mixed tastes.
   - 5 sealed test travellers per archetype (seeds 100–104), 80 in all.
   - Each has a hidden taste over 18 attributes, a price sensitivity, and a private part for every place (sd 0.5) that no attribute explains.
2. **Two truth sources,** run separately:
   - **A:** Claude's attributes from the catalogue kind and the card's words (`hidden_truth.py`, version 1).
   - **B:** a separate assessor's ratings (`independent_attributes.yaml`). The assessor saw only each card's title and its description of the visit (`independent_attributes_input.yaml`), never ODYS's tags, kinds, records or engine.
   - The two agree on food (correlation 0.96), shopping (0.90), views (0.88) and science (0.87), and much less on art (0.59) and crowds (0.55).
   - **Corrected after the review:** B is independent in access, not in content. Its ratings nearly copy the cards' tags (food r = 0.98, nature 0.91), because the assessor read descriptions written by the same team that set the tags. So agreement between A and B doesn't rule out a shared bias (`results.md` §2).
3. **Onboarding through the app's own API**, noisy and incomplete:
   - reactions with noise;
   - a quarter "haven't been";
   - one in ten reactions contradicts their own taste;
   - one in ten picks an interest they don't hold;
   - "this or that" answered from the hidden taste with logistic noise ("no preference" only when near-equal).
4. **What's judged:**
   - the engine's ranking (`GET /v1/me/matches`) on the places they never swiped, hard rules left out;
   - one planned day (`POST /v1/me/plans`) on the same brief for everyone.
5. **Baselines on the same places:**
   - random;
   - **population only** (the engine's ranking for someone with no answers);
   - **the old kind ban** (the population's order, with every place of a disliked place's kind put last);
   - and the earlier engines, batch 8 (`ecba269`) and batch 9 (`3ab2b73`).
6. **Scenario tests:**
   - **one answer flipped:** where do the ranks move?
   - **a disliked place:** never recommended, and similar places still eligible;
   - **two swipes only:** does the engine say it doesn't know more often?
   - **a category ruled out:** a visitor's "Not for me" on big museums.

## What it measures, each apart

| Measure | Question | Good is |
|---|---|---|
| Rank correlation with the hidden truth | Does the order match their real taste? | higher |
| Engine − population, paired, with a 95% bootstrap interval | Is personalisation better than what most people like, for these travellers? | interval above 0 |
| Share of travellers served better than by the population | Is the gain broad or a few travellers? | higher |
| By archetype, and unusual against usual | Does it help people unlike the average? | the engine's gain largest for the unusual |
| The old kind ban against the population | **Does the bench reward category bans?** | at or below 0; above 0 means the truth ties taste to kinds, and the result is flagged |
| Disliked place in the top 10 | Does a dislike hold? | 0 |
| Places of a disliked place's kind still eligible | Do similar places disappear? | all of them, bar hard rules |
| Flip one answer: share of rank movement on that place and its kind | Does one answer change only what it should? | **mis-specified** (the review): "near" should be the truth's own relatedness, not the catalogue kind |
| Two swipes against full: share "low confidence" | Does it admit when it doesn't know? | **mis-specified** (the review): counting labels rewards labelling more; it should be calibration |
| "Not for me" big museums | Is an explicit category respected, and only it? | museums 1.00, others 0 |
| The planned day's percentile in their own taste | Does the planner pick places they'd like more than the population's day? | higher than the population's |

## Assumptions and how they could mislead

- **The hidden tastes are synthetic.**
  - The archetypes and every number are GUESSES.
  - A real traveller is the only real test; `scripts/evaluate_export.py` is ready for the first real export.
- **Both truth sources are AI judgements.** Source B is independent of ODYS's data, not of a model's general knowledge of London.
- **Source A shares the catalogue's kinds** with the engine's similarity fallback and the old kind rule. That's why the kind-ban baseline is reported, and why source B exists.
- **The flip and dislike tests define "similar" by catalogue kind,** the engine's own fallback notion, so they test the rule as built. Whether kind is the right notion is the truth's question, answered by the rank measures.
- **One date (Friday 4 December) and one brief.** Weather and evenings aren't varied yet.
- **The sealed travellers are a resample of the same generator,** not a different population. That's why the two sources matter more than the seeds.

## Rules for using it

- **The test seeds are run once per engine, for the report.** Nothing in the engine is chosen by looking at them (Abram, m369).
- **No ranking weight changes until an independent reviewer has checked this design and its implementation** (`validation/benchmark/review.md`), and Abram has read the review.
