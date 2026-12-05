# The preference benchmark v2: what the sealed results show, after the independent review (28 Nov 2026)

**Decision first.** The benchmark was built, run once on the sealed travellers for three engine versions, and independently reviewed (`review.md`). **It is not yet fit for tuning the engine.** Its one positive finding holds only inside ODYS's own tag space, so it doesn't show that ODYS recommends better places for people. No engine weight was changed (Abram, m369).

**Synthetic travellers only: never evidence about real people.**

## 1. The numbers (80 sealed travellers per truth source; `results/sealed-test.md`, raw `results/*.json.gz`)

| | Truth A (Claude's) | Truth B (a separate assessor's) |
|---|---|---|
| Engine `bc02052` (the baseline) | 0.27 | 0.29 |
| Population only (no answers) | 0.22 | 0.20 |
| Random | 0.01 | 0.03 |
| **Engine − population, intervals as first reported** | +0.047 (+0.002 to +0.096) | +0.091 (+0.039 to +0.143) |
| **The same, clustered by archetype** (the review's correction) | +0.047 (**−0.007** to +0.106) | +0.091 (+0.018 to +0.169) |
| Travellers served better than by the population | 55% | 62% |
| Types the engine serves worse than the population | — | **6 of 16:** avoids famous sights −0.19, mixed −0.06, budget, science, thrill, no food |
| Batch 8 `ecba269` / batch 9 `3ab2b73` / baseline | 0.27 / 0.27 / 0.27 | 0.29 / 0.29 / 0.29 |

## 2. What the review found, and what it changes (the reviewer's probes, confirmed against the raw files)

1. **Truth B is independent in access, not in content.**
   - **The overlap:** its ratings nearly copy the cards' tags (food r = 0.98, nature 0.91, views 0.88, crowds 0.83). The assessor read descriptions written by the same team that set the tags.
   - **Where the gain lives:** a median 66% of each traveller's taste lies in the tags' span.
     - On that part, the engine scores 0.39 and the population 0.30.
     - On the rest, 0.01 and −0.02.
   - **So:** the bench rewards re-weighting ODYS's own tags. It can't see whether the tags are right, or anything about taste outside them.
2. **The three engines tie because they rank by the same score.** Batches 9 and 10 changed classes, confidence, wording and rules, not the score. Batch 9 and the baseline give identical orders for 66 of 80 travellers. **The bench is blind to most of what changed.**
3. **Most scenario checks are true by construction:**
   - a disliked place never in the top 10;
   - similar places all eligible;
   - "Not for me" respected.

   They confirm the rules exist, not that they're right. They belong in unit tests, where they already are.
4. **Two scenario measures are mis-specified:**
   - **Flip one answer:** "near" meant the same catalogue kind. The truth says enjoying the British Museum relates more to galleries, bridges and historic sites than to other museums. The engine's rank moves follow the truth's relatedness (r = 0.70), and the metric scored that as poor.
   - **"Says it doesn't know":** it counts labels. The labels don't predict error (rank error 17.7 at low confidence, 17.6 at medium), as batch 9 found.
5. **The planner measure leaked swiped places.** Without them the personal day is 0.557 against the population's 0.543 (not 0.58 against 0.54), and there's no interval.
6. **The sealed set is weaker than it looks.**
   - Source A has already shaped the engine: two thresholds were set on it in batch 9.
   - `baseline.md` proposed reusing the sealed travellers for every later change; corrected below.

## 3. What can and can't be said

- **Can:**
  - In a world shaped like ODYS's tags, its answers move the ranking toward each synthetic traveller's taste, by about +0.09 over the population on B (clustered interval +0.02 to +0.17).
  - The fixed rules hold: dislikes, categories, closures.
  - The planner's choice of places is barely better than the population's day (+0.014, no interval).
- **Can't:**
  - That ODYS ranks better for people;
  - anything about taste outside the tags;
  - that the confidence labels mean anything;
  - that the planner picks better days.
- **Abram's central promise is still unproven.** Two people with different tastes get different places for good, explainable reasons, and better than what most people like. The milestone (m369) is not met.

## 4. Before the benchmark can be used to tune anything (the review's top changes; Claude's hours are GUESSES)

1. **A content-independent truth (5–8 h, plus Abram's time):**
   - ratings from text ODYS didn't write, with the model, prompt and rubric recorded;
   - ideally people rating about 20 places;
   - every result reported in two parts, the tag-space part and the rest.
2. **Statistics (3–4 h):**
   - a bootstrap clustered by archetype, and about 20 travellers per type;
   - one primary measure and threshold fixed in advance;
   - sensitivity runs over the generator's GUESSES.
3. **Truth-based scenarios (3–4 h):**
   - flips across many items, judged against the truth's own relatedness;
   - confidence judged as calibration;
   - the kind-ban effect measured on same-kind places.
4. **The planner measure (1–2 h):** swiped places left out, a population plan under the traveller's own constraints, and intervals.
5. **Protect the test set (2 h):**
   - a development set and a place-level hold-out for any tuning;
   - a fresh test salt for each decision, and a log of every sealed run.

**Changes 1 and 2 are the minimum before any tuning: about 8–12 h.**
