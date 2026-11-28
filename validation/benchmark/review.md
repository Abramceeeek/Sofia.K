# Independent review of the preference benchmark v2 (28 Nov 2026)

*This is an AI review (Claude, working read-only) of synthetic results. It is not user evidence.* The numbers come from read-only probes of the raw `results/*.json.gz` files and the truth code.

## Verdict

The benchmark is careful in form: the truth code imports nothing from the Brain, the baselines are paired, the test seeds are sealed and the disclaimers are honest. It is **not yet fit for tuning**:

1. **Source B is independent in access, not in content.** On the dimensions the engine models, it nearly copies ODYS's card tags, and all of the engine's gain over the population lies in that tag-shaped part of the truth.
2. **Most scenario measures are true by construction**, and two are mis-specified (flip, "says it doesn't know").
3. **The intervals ignore the 16 archetypes × 5 structure.** Clustered by archetype, source A's interval includes 0.

The +0.09 on B shows that answers move the ranking the right way in a world shaped like ODYS's tags. It does not show that ODYS ranks places better for people.

## Independence and leakage

- **Code: met.** The truth code imports nothing from the Brain (`tests/test_preference_bench.py:25-40`).
- **B against the card tags** (Pearson r over 74 cards): food 0.98, nature 0.91, views 0.88, active 0.85, busy–crowds 0.83, history 0.80, famous–iconic 0.76.
  - B is closer to the tags than A on busy (0.83 vs 0.52) and history (0.80 vs 0.62).
  - Predicted leave-one-out from the 15 tags plus price: food R² 0.95, nature and views 0.78, busy 0.74. Dimensions the engine has no feature for (science, kids, culture, art, shopping): ≤ 0.24.
- **Why:** the assessor read `what_you_do`, `why_it_works` and `approach`, sentences written by the same team that set the tags. Both are AI. B's model, prompt and rubric aren't recorded anywhere.
- **What follows:**
  - On B, a median 66% of each traveller's systematic taste lies in the span of the tags.
  - On that part, the engine scores 0.39 and the population 0.30. On the rest, 0.01 and −0.02.
  - So the bench rewards re-weighting ODYS's own tags and cannot see whether the tags are right.
- **Answers share the engine's vocabulary.** An interest is picked when the hidden weight on the same-named dimension exceeds 1.0 (`preference_truth.py:131-139`), and the engine maps that word onto the tag the dimension copies. The generator sets how informative the answers are (80% hit, 10% false picks); it isn't measured.
- **Source A is a function of catalogue kind** (`hidden_truth.py:30-44,100`), which the engine's similarity fallback reads.
  - Same-kind attribute cosine is 0.91, against 0.33 across kinds.
  - A has no `famous` or `local` attribute (`preference_truth.py:80-83`). So on A, `anti_famous` is a generic traveller and `mixed` loses a term.
- **A has already shaped the engine** (thresholds at `match.py:68-72`; ranking by score at `match.py:851-857`). The sealed seeds are new draws over the same place tables, so they guard travellers, not the tables.

## Does it measure what it claims

- **Held-out set** (`preference_bench.py:151-152`): sound. But 3 of the 10 shown swipe items have no card, so they are always "haven't been" (`hidden_truth.py:148`): nobody can dislike Big Ben. Everyone is judged on the same ~65 places.
- **Population baseline: fair.** It matches the generator's own popularity (mean truth of the other archetypes: 0.211 vs 0.204). The gain is personal: the average of other travellers' engine orders scores only 0.18.
- **Bootstrap** (184-189): independent draws. Clustered, the gain is B +0.091 (+0.018 to +0.169) and A +0.047 (−0.007 to +0.106).
- **Kind ban: underpowered.** The ban is applied only to the population. Directly, the batch 8 engine (which bans kinds) against `bc02052`, on travellers with a dislike: B −0.007 (−0.023 to +0.008), A +0.011 (−0.005 to +0.027). A whole-list rank correlation can't see ~6 moved places.
- **Dislike** (208-221): "0 in the top 10" and "446 of 446 eligible" follow from the rules themselves. Nothing checks the similar-place penalty against the truth.
- **Flip** (223-240): mis-specified.
  - 59 of 80 flips on B are the same answer (British Museum → didn't enjoy).
  - "Near" means the same kind. Museums are 20% of places; the share of movement counted as near is 0.25 (0.22 without the flipped card).
  - In the truth, enjoying the British Museum correlates 0.43 with museums and 0.34 with others. Only 2 of its 10 most related places are museums (galleries, bridges and historic sites lead).
  - The engine's rank moves correlate 0.70 with that truth relatedness. The metric calls truth-consistent behaviour poor locality.
- **"Says it doesn't know"** (242-247): counts labels, so labelling more places scores better. The "two swipes" traveller keeps every this-or-that answer and the profile (90-92, 112-115). The labels carry no information: rank error is 17.7 at low confidence and 17.6 at medium.
- **Category** (117-123, 249-254): five identical visitors (in effect n = 1), checked with the engine's own mapping. It only shows the rule exists.
- **Planner** (258-276): leaks.
  - 15 of the 175 planned stops on B are places the traveller loved in their swipes. Without them, the result is 0.557 vs 0.543, not 0.58 vs 0.54.
  - The population's day is one fixed day; there is no interval.
- **Minor:** A and B use different travellers (salted by source, 99).

## The founder's requirements

The committed decision-log row m369 has no Part C or numbered list. I assessed against the requirements quoted in `design.md`, the test file and commit `c56c0a2`. The ten requirements should be recorded.

| # | Requirement | Status |
|---|---|---|
| 1 | Hidden tastes independent of the engine's input | **Partly.** The code is; the content isn't |
| 2 | Don't reward category bans | **Partly.** A +0.019 (interval includes 0); underpowered |
| 3 | Better ranking, not just plausible explanations | **Partly.** The evidence is confined to the tag space |
| 4 | Unusual travellers | **Partly.** Generic on A. On B the gain is smaller for them (+0.05 vs +0.11), unflagged |
| 5 | Noisy, contradictory answers | **Met.** The levels are GUESSES |
| 6 | "This or that" from the hidden taste | **Met.** Prices are £/60 for days but £/20 for places |
| 7 | Baselines | **Met** |
| 8 | Paired intervals, results by type | **Partly.** Unclustered; 5 per type gives SEs of 0.03–0.16 |
| 9 | Scenarios | **Partly.** Mostly true by construction |
| 10 | Sealed seeds, no tuning, no real-world claims | **Partly.** A has already shaped the engine; `baseline.md` reuses the sealed set for "every later change" |

## Reading the sealed results

- **+0.09 is a sound description of this generator.** It survives clustering and a stronger popularity baseline (+0.083).
- **What could make it an artefact:**
  1. The truth lies largely in the tag space, and the answers use the same vocabulary.
  2. **Popularity is weak by construction.** Travellers' truths correlate 0.12 on average, so the GUESSES `TASTE_SD`, `BASE` and `PLACE_SD` set how much room personalisation has.
  3. **The archetype mix sets the mean.** On B, the engine is worse than the population for 6 of 16 types (anti_famous −0.19, mixed −0.06, budget, science, thrill, no_food). The gain sits in crowd_lover +0.40, food +0.35, shopper +0.26 and history +0.22, mostly types with a close tag.
  4. **The fuller onboarding adds little.** Two swipes plus this-or-that and the profile already reach 0.256; the other swipes and the interests add +0.038 (−0.004 to +0.080).
- **Headroom:** exact taste (without the private part) reaches 0.78, the best ranking within the tag space 0.59, the engine 0.29.
- **Why the three engines match:**
  - All three rank by the same score from the same posterior. Batches 9–10 changed classes, confidence, wording and rules, which move few scores.
  - Batch 8 against `bc02052`: rank correlation 0.95. Batch 9 and `bc02052`: identical orders for 66 of 80 travellers.
  - So the bench is blind to most of what changed.

## What it can and can't show

**It can show** whether answers move the ranking toward a synthetic person's weights in a world that agrees with ODYS's tags, and catch rule regressions and gross breakage.

**It can't show** whether the tags, kinds or interest mapping match what anyone enjoys, anything about taste outside the tags, whether the confidence labels are worth anything, how good the planner is, or anything about real people.

## Top 5 changes

1. **A content-independent truth** (GUESS 5–8 h, plus Abram's time if people rate):
   - ratings from text ODYS didn't write, with the rubric, prompt and model recorded;
   - ideally people rating 20 places;
   - every result reported in two parts, the tag-space part and the rest.
2. **Statistics** (GUESS 3–4 h):
   - a bootstrap clustered by archetype, and ~20 travellers per archetype;
   - a primary metric and threshold fixed in advance;
   - sensitivity runs over `TASTE_SD`, `PLACE_SD`, `BASE`, answer informativeness and the archetype mix.
3. **Truth-based scenarios**, with the rule checks moved to unit tests (GUESS 3–4 h):
   - flip moves against the truth's relatedness, with flips sampled across items;
   - confidence as calibration;
   - the kind-ban effect measured on same-kind places.
4. **Planner** (GUESS 1–2 h): leave out swiped places, compare with a population-weight plan under the traveller's own constraints, and add intervals.
5. **Protect the test set** (GUESS 2 h):
   - a dev set and a place-level hold-out for any tuning;
   - a fresh test salt for each decision, and a log of every sealed run;
   - add `famous` and `local` to source A, and record B's provenance.

Changes 1 and 2 are the minimum before any tuning: about 8–12 h (GUESS).
