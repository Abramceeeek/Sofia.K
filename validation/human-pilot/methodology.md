# The human pilot: evaluation method, fixed before any data (28 Nov 2026, batch 11; m371)

**Fixed now so the results can't shape the method.** It's implemented in `brain/scripts/human_pilot_analysis.py` and tested on a synthetic fixture (labelled as such; `brain/tests/fixtures/human_pilot_synthetic/`). **Any change after data arrives is logged, with its reason, before the analysis is rerun.**

## 1. What each person contributes

- **Part 1:** the inputs ODYS sees, its own onboarding answers.
- **Part 2:** the outcomes ODYS never sees: experienced ratings for places they've been to, and stated appeal for places they haven't.

The engine is run in shadow mode on each person's part-1 answers alone (`GET /v1/me/matches`), and its scores for the part-2 places are compared with their ratings.

## 2. What is evaluated, and what is left out

- **Evaluated:** the 20 held-out places (`places.yaml`).
- **The 6 reference places:** evaluated only for a person who answered "haven't been" to that place in part 1.
- **Left out, as ODYS was told about them:**
  - any place a person asked for;
  - any place they reacted to in part 1 (Abram, m371: "Otherwise we risk giving the engine credit for recommending something the person already told us they wanted").
- **Missing, never low:** "Can't remember", "Don't know" and a skipped place.

**Two datasets, analysed and reported apart:**

| Dataset | Rows | The outcome |
|---|---|---|
| **Experienced** (primary) | visited = yes, with an enjoyment rating | enjoyment, 1–5 |
| **Stated** (secondary) | visited = no or not sure, with an appeal rating | appeal, 1–5 |

## 3. The rankings compared (on the same places for each person)

1. **ODYS personalised:** the engine's score from their part-1 answers.
2. **ODYS population-only:** the engine's score for someone with no answers (the same for everyone).
3. **Population average:** the place's mean rating among the **other** participants (leave one out), in the same dataset. This is what most people like, from people, not from ODYS.
4. **A simple preference baseline:**
   - a place counts first if it belongs to an interest they picked (ODYS's interest map);
   - ties are broken by the population average.

   It shows whether the engine adds anything beyond "pick from your interests".
5. **Earlier engines** (batch 8, batch 9), run on the same part-1 answers, where the comparison is meaningful. The batch 10 benchmark found they rank almost identically, so this is a check, not a test.

## 4. Measures

- **Primary:** for each person with **at least 4** evaluable experienced places and not all the same rating:
  - the Spearman correlation (ties averaged) between each ranking's scores and their enjoyment;
  - the mean over people;
  - the paired difference, ODYS personalised minus the population average, with a 95% interval from a bootstrap over people (2,000 draws).
- **Secondary:**
  - the same on the stated dataset;
  - pairwise accuracy: the share of pairs with different ratings that a ranking orders the right way;
  - "would you go again" as an outcome, yes 1, maybe 0.5, no 0.
- **Outside the tag vocabulary:**
  - pairs of places whose card tags are near-identical (cosine ≥ 0.9) can't be told apart by the tags;
  - so on those pairs, the share people rate differently shows how much of taste the tags miss;
  - and ODYS's accuracy on them shows whether its gain extends beyond the tags (records and dislikes are its only other inputs).

  The batch 10 review's point, made measurable on people.
- **Coverage and missingness:**
  - for each place: the share who've been, "Can't remember", "Don't know" and skips;
  - for each person: their counts;
  - places with fewer than 5 experienced ratings are reported, and kept in.
- **Order effect:** the primary measure for "part 1 first" against "part 2 first".
- **By type of traveller** (from their part-1 answers: the interests picked, company, where they're based):
  - the number of people and the paired difference with its interval;
  - **no claim for any type with fewer than 10 people** (Abram, m371).

## 5. The decision rule (fixed now)

**For this pilot, ODYS is better than what most people like only if both hold:**
1. on the **experienced** dataset, the 95% interval of (ODYS personalised − population average) is above 0;
2. ODYS's accuracy on the near-identical-tag pairs is not below 0.5.

**Otherwise the result is "not shown".**
- **Not shown is not "ODYS is worse":** the pilot is small.
- **The stated dataset never decides it alone,** because stated appeal measures predicted, not experienced, enjoyment.

## 6. What this sample can and can't detect

- **Per-person correlations over 4–10 places are noisy,** with a standard deviation of about 0.4 (GUESS).
- **Detecting a mean gain of 0.1 at 80% power** needs about (1.96 + 0.84)² × 0.35² / 0.1² ≈ **96 people**. That assumes a standard deviation of the paired differences of about 0.35 (GUESS).
- **About 30 people can detect a gain of about 0.18 or more.** Below that, the result will usually be "not shown".
- **The pilot's main jobs** are to test the method, measure missingness and visit rates, and estimate the effect size for a properly sized second round.

## 7. Before any tuning

- **An independent review** of the design, the data collection and this analysis comes first (`review.md` in this folder; Abram, m371).
- **No ranking weight is changed from pilot data** until that review and Abram's approval.
- **When tuning is approved:** a held-out part of the participants (a random third, fixed before the analysis) is kept back to check any tuned version.
