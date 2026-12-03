# Batch 9 evaluation: preference intelligence, uncertainty and place understanding (28 Nov 2026)

**Product commit for every final result: `3ab2b73`.** Everything below ran on that one commit, in a clean checkout of it:
- the full suite (702 passed);
- the London gate, three runs;
- the examples;
- the engine bench;
- the hidden-preference bench, on two sets of travellers;
- the Android (run 64) and iPhone (run 124, no upload) builds, both successful.

The batch 8 engine is `ecba269`.

**Shadow mode throughout.**
- The engine (`brain/src/brain/match.py`, `GET /v1/me/matches`) changes no plan.
- Since batch 8, no planner file and no card has changed.
- The gate's answer is the planner's own: **NOT PASSED**, with G2b 5 and G11 5 in all three runs, as before.
- On a quiet machine, the old and new checkouts plan the same places except one lunch, a solver-timing difference.

**Three kinds of evidence, kept apart** (`decisions/person-to-place-engine.md` §4):
- **[R] rules:** tests and checks of what the engine says.
- **[S] synthetic recovery:** hidden tastes the engine was never shown.
- **[H] people:** none yet. **Nothing here is evidence about real travellers or real enjoyment.**

## The central questions

**Can ODYS now tell what a traveller dislikes, might dislike, explicitly wants, and simply doesn't know?** Mostly yes, by its rules [R], and with an honest limit [S].

| The traveller… | ODYS now… | Evidence |
|---|---|---|
| **explicitly wants** a place | `must_go`: "Included because you specifically asked to visit." It wins over an older dislike; never over a hard rule. | [R] `test_a_current_must_go_beats_an_older_dislike`, `test_a_request_never_beats_a_hard_rule`; engine bench 7 of 7 feasible requests planned |
| **explicitly excludes** a place or a kind ("not this place", "no museums") | `not_suitable`, basis "your instruction", until a newer request changes it. A later swipe doesn't lift it. | [R] `test_an_explicit_category_dislike_is_respected_until_changed`, `test_a_request_beats_recorded_evidence_however_recent` |
| **disliked** a place (a swipe or a low rating) | A strong negative, never a ban. Ratings are averaged, never "newest wins". | [R] `test_a_place_dislike_is_a_strong_negative_never_a_ban`, `test_ratings_are_combined_not_newest_wins`; [S] no traveller had a place they disliked in their top 10 recommended |
| **might dislike** it (a similar place, a clear lean away from what it's about, crowds when they avoid them) | A smaller negative, by how similar; a poor match only when their own answers drive it | [R] `test_one_disliked_museum_doesnt_exclude_all_museums`, `test_a_clear_negative_on_a_primary_appeal_is_a_poor_match`; [S] poor matches truly in the traveller's top quarter: 15% (batch 8: 20%) |
| **hasn't told ODYS** (missing) | Low confidence, never poor: "whether you enjoy trying food: ODYS doesn't know yet" | [R] `test_missing_is_not_negative`, `test_the_history_enthusiast_at_borough_market_is_unknown_not_poor`; [S] low-confidence places truly in the top quarter: 21% against the 25% base rate (batch 8: 4%, so its "low confidence" places were mostly bad ones) |
| **gives conflicting evidence** (likes food, avoids crowds, a Saturday afternoon) | Low confidence, with both sides said | [R] `test_conflicting_evidence_is_low_confidence_with_both_sides` |

**The honest limit [S]: ODYS knows *that* it doesn't know, but not yet *how much*.**
- Its confidence level doesn't separate good judgements from bad on fresh travellers.
- Its ranking doesn't beat most people's weights.
- Details in §2.

**Can ODYS understand the experiences a place holds, not just its category?** For seven places, yes:
- **19 experiences, each with its own appeals.** The Natural History Museum has five; Tate Modern four; the British Museum three.
- **Every claim has its source and status:** 38 verified, 17 researched, 9 inferred, 3 unknown.
- **The engine judges each experience**, and a strong match needs an appeal the experience is organised around, from a verified or researched source.
- **For the other 67 places, no:** they are still known only by their cards' hand-set tags, which the engine now treats as inferred.

## 1. What changed, what already worked, what was defective

**Built in batch 9** (m364–m368):
- **The place standard in code** (`brain/src/brain/experiences.py`): Place → Experience → Claim. It checks:
  - the vocabulary and the 0–2 rubric;
  - at most two primary appeals, each a sourced 2 the experience is organised around;
  - interpretations capped (researched at most; "romantic" and similar inferred at most), and crowd labels and estimates inferred at most;
  - expiry by fact type.

  Hard rules use verified, current facts only.
- **Seven reference places** from their official pages (`brain/data/places/`; `validation/place-knowledge/reference-places.md`):
  - **Tate Modern** is art, not history.
  - **Borough Market's history** is a sourced 1, secondary to food: its own story page gives about 1,000 years, and the site since 1756.
  - **The British Museum** is researched only, because its site refused every fetch. So no hard rule comes from it.
- **The engine** (`decisions/person-to-place-engine.md`, "What batch 9 built"):
  - requests with times and newest-wins;
  - recorded evidence combined;
  - three dislike levels;
  - context;
  - positive, negative, missing and conflicting evidence for each appeal;
  - a confidence axis;
  - experience-level matching;
  - verified closures;
  - ranking by score.
- **A hidden-preference bench** (`brain/scripts/hidden_truth.py`, `hidden_bench.py`). Its generator imports nothing from the Brain, which a test checks.
- **A blind second scoring** of the 15 ready experiences (`validation/place-knowledge/consistency-review.md`).
- **An Overture sample of 50** (`validation/place-knowledge/overture-sample.md`).
- **Two independent AI reviews** (`decisions/engine-review-batch9.md`), kept apart from the implementation.

**Already working, and kept:**
- the person model (δ with its Laplace posterior);
- the planner;
- the evidence rule for shown reasons (batch 8);
- shadow mode;
- the London gate.

**Defective, found and fixed this batch:**

| Defect | Found by | Fix |
|---|---|---|
| One "didn't enjoy" banned a whole kind (15 museums) | batch 8 review | A penalty by similarity (engine only) |
| "Basis: verified" for the kind rule | batch 8 review | Verified only for a verified fact |
| "Your answers" from any δ over 0.15, without reading `delta_sd` | batch 8 review | Needs a clear sign (0.8 on its side) |
| Low confidence class pushed places below poor matches | hidden bench | `rank` orders by score; the class is the label |
| "You loved British Museum, which is about architecture" as Liberty's reason | hidden bench | A loved place speaks clearly only for what most of it is about |
| History enthusiast's Borough Market "poor" on the population's weights | engine bench | Low confidence unless their own answers drive the negative (m367) |
| Newest swipe or rating overrode the rest; replaced items still spoke for other places; a swipe lifted "no museums" | batch 9 review | Requests separate from evidence; evidence combined (m368) |
| An afternoon window applied to all of Saturday; one spot's crowds to the whole museum | batch 9 review | Time windows only when the visit's time matches; spots are cautions |
| The predictive spread missed the cost weight's log-scale Jacobian | batch 9 review | Added |
| Card-only reasons said "that's what this place is about"; 185 called galleries history | batch 9 review | Worded as "ODYS's first reading"; a gallery's history tag never said as history |
| An annual closure lapsed silently | batch 9 review | Warns, never applied until re-checked |

**Defective, found, not fixed (for Abram):**
- **The planner would plan the Natural History Museum on 24–26 December, and St Dunstan-in-the-East on 25–26 December.** Their cards' text says closed, but their structured dates don't. The engine now applies the verified closure. **Fixing the cards changes real plans, so it waits for Abram's go.**
- **The planner still bans a whole kind after one dislike** (`dayplan.kept_out`). The engine reports the difference; changing the planner waits for Abram.

## 2. Before and after: the synthetic benchmarks [S]

**The hidden-preference bench.**
- **The travellers:** 40 synthetic travellers in each set (10 archetypes × 4), each with a hidden taste. The tastes include ones the person model can't see: art, science, shopping, nightlife, architecture.
- **The test:** each answers onboarding through the app's API with noise and gaps, and is judged on the places they never swiped.
- **Two sets:**
  - travellers 0–3, where two confidence thresholds were set;
  - **fresh travellers 4–7, the independent check.**
- **Reports:** `hidden-travellers-0-3.md` and `hidden-travellers-4-7.md`. The raw results are the `.json.gz` files beside them.

| Measure (fresh travellers 4–7) | Random | Population only | Batch 8 `ecba269` | Batch 9 `3ab2b73` | Better is |
|---|---|---|---|---|---|
| Rank correlation with the hidden truth | −0.02 | 0.22 | **0.25** | 0.23 | higher |
| Top-10 precision (in their true top quarter) | 0.26 | 0.34 | 0.35 | 0.33 | higher |
| Overlap of two travellers' top 10 | 0.14 | 1.00 | 0.31 | 0.35 | relevance, not difference |
| Overlap tracks hidden similarity | −0.03 | – | 0.17 | 0.18 | higher |
| Poor matches truly below their median | – | – | 0.58 | **0.60** | higher |
| Poor matches truly in their top quarter (wrongly poor) | – | – | 0.20 | **0.15** | lower |
| Low-confidence places truly in their top quarter | – | – | 0.04 | **0.21** | near 0.25 (unknown, not bad) |
| A disliked place in their top 10 recommended | – | – | 0 | 0 | 0 |
| Score gap from the truth: low / medium confidence | – | – | 0.96 / 0.93 | 0.97 / 0.96 | low should be larger |

**What this says, plainly:**
1. **Batch 9 is more honest, not more accurate.**
   - Its poor matches are more often right (15% wrongly poor, against 20%).
   - Its low-confidence places are no longer secretly bad (21% truly top-quarter, against 4%).
   - That is Abram's decision 5 (missing is not negative), measured.
2. **Its ranking is a little below batch 8's** (0.23 against 0.25, and 0.20 against 0.22 on travellers 0–3), **and close to the population's** (0.22).
   - The batch 9 review, over 200 travellers: 0.219 against the population's 0.228.
   - Most of batch 8's edge came from its kind bans. In this synthetic world, kinds carry taste by construction.
   - A penalty large enough to act as a ban recovered most of it (0.21 at 2.5 on travellers 0–3). Abram's rule (no ban from one dislike) costs about 0.02 here.
3. **Personalisation from about 10 noisy swipes doesn't beat most people's weights yet.**
   - It helps food and history lovers. It hurts budget travellers and shoppers.
   - In this bench, three quarters of travellers answer "no preference" to every "this or that", so the strongest real signal is mostly missing. That's a bench limit to fix.
4. **Confidence doesn't work yet.**
   - The thresholds set on travellers 0–3 separated good from bad judgements there (1.06 against 0.91). On fresh travellers they don't (0.97 against 0.96).
   - The review found the spread measures the place more than the traveller: 80% of its variance is between places.
   - Low confidence now covers about 55% of judgements, too often to guide anyone.
   - **m366's log said the thresholds were "checked on fresh travellers": the check was run and failed, and the log now says so.**

**The engine bench** (14 fixed travellers, raw results in `3ab2b73.json`; batch 8 in `2c0b964.json`):
- **Rules:**
  - 0 planned stops at a place the traveller or the planner's rule excludes (true by construction, as in batch 8);
  - 7 of 7 feasible must-go requests planned.
- **Agreement with the planner:** the engine and the planner now agree on the request for a place the traveller didn't enjoy. In batch 8 they disagreed.
- **Explanations:** 57% of recommended places have a reason strong on both sides; the rest say nothing.
- **Strong matches:** none on a card-only place unless the traveller loved it.
- **Borough Market, Friday:**

  | Traveller | Class | Why |
  |---|---|---|
  | The food enthusiast, and the gate's Sam (both loved it) | strong match | "You loved Borough Market." |
  | The history enthusiast | **low confidence** (batch 8: poor match, "Your answers lean away from good food") | ODYS doesn't know whether they enjoy trying food |
  | The quiet traveller | low confidence | "You picked quieter days, and this place is busy on Saturday afternoons" (the market's own page). On a Saturday afternoon it's a poor match |
  | All 10 others | low confidence | |

## 3. Place knowledge [R and AI judgement]

- **The seven reference places pass the standard.** Their derived legacy tags are compared with the cards (`validation/place-knowledge/reference-places.md`):
  - Tate Modern's history_culture would be 0, not 2;
  - the Natural History Museum's would be 0 (it's science).

  The planner still reads the cards.
- **The blind second scoring** (`consistency-review.md`):
  - **92% agreement** where both assessors scored; 96% on whether an appeal is there at all; primary appeals overlapping in 15 of 15.
  - **The rubric's ambiguity:** 0 against unknown, which was 135 of the 148 disagreements. It's now an operational rule.
  - **Four definitions tightened.**
  - **13 other disagreements** resolved in writing.
- **The Overture sample** (`overture-sample.md`):
  - **Coordinates are good:** median 34 m from the cards' own sourced points.
  - **Categories and existence are weak:**
    - 15 right, 7 approximately right and 12 wrong of 45 in the visitor kinds;
    - 4 of 10 checked couldn't be found.
  - **No experiences, hours or prices.**
  - **Licence:** permissive, with per-source notices.
  - **Use:** candidates only, as inferred, never imported.

## 4. Limitations

- **No real people.**
  - Every number in §2 is synthetic. The hidden truth is Claude's construction: independent of the engine's code, not of Claude's judgement.
  - The review found shared assumptions: catalogue kinds, and words that mirror the records written the same day.
- **The engine bench's travellers answer by fixed rules.** Its rule measures are partly true by construction.
- **Seven of 74 places have records.** The other 67 rest on hand-set tags, now labelled inferred.
- **Requests live in the query.** They aren't stored or scoped to a trip yet.
- **Swipes map to cards, not experiences.** Swipe 12, the walk from South Kensington tube, lands on the Mammals hall.
- **The penalty sizes, the sign threshold and the strong cut-off are GUESSES.** `STRONG` is the old 75% line relabelled, never shown as a chance.
- **Both reviews and the second assessor are AI.**

## 5. The next stage, prioritised (Claude's hours are GUESSES)

1. **Abram's go on two planner fixes that change real plans:**
   - the Christmas closures on two cards;
   - whether the planner's kind ban becomes the engine's penalty.

   About 1 h of Claude's work, after the go.
2. **Make the bench test what it claims (about 6 h):**
   - travellers who answer "this or that" from their hidden taste;
   - request streams with times, and weekend, rain and evening days;
   - results against the population with a paired interval;
   - a second, independently written generator.

   **Without this, no ranking change can be shown to help.**
3. **Rebuild confidence (about 4 h):**
   - one "ODYS doesn't know yet" flag instead of three levels;
   - from what the traveller said about the place's own appeals, tested within each place;
   - kept only if it separates on fresh travellers and a second generator.
4. **The other 67 places to the record standard (about 8–10 h), first re-scoring the seven under the new 0 rule (about 1 h).**
   - This is where the engine gains most: strong matches and honest reasons need records.
   - Swipes then map to experiences (data, about 2 h, with about 30 min of Abram's).
5. **Store requests with a trip scope (about 3 h, Brain and both apps).**
6. **Keep the planner off the engine** until real ratings exist. The friends' round stays behind the gate (G2b, G11).

**Hours this batch:** Claude about 17 h:
- the design: 2 h;
- the places: 3 h;
- the engine: 7 h;
- the benches, the Overture sample, the consistency review and the verification: 5 h.

Abram: none yet. His review of this report and the decisions above.
