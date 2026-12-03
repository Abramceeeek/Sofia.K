# The human pilot: evaluation method, fixed before any data (28 Nov 2026, batch 11; m371; revised 29 Nov after the independent review, m372)

**Fixed now so the results can't shape the method.**
- It's implemented in `brain/scripts/human_pilot_analysis.py`.
- It's tested on synthetic fixtures generated inside `brain/tests/test_human_pilot_analysis.py`, labelled as such and never participant data.
- **Any change after data arrives is logged, with its reason, before the analysis is rerun.**

**What changed after the review** (`review.md`):
- the engine calls and every value are checked, and bad data stops the run;
- ODYS is scored without the price;
- there are three co-primary comparisons, with t and bootstrap intervals and a leave-one-place-out check;
- the analysis needs at least 20 people;
- the near-tag measure is reported, never decisive;
- there are tests that can fail.

## 1. What each person contributes

- **Part 1:** the inputs ODYS sees, its own onboarding answers.
- **Part 2, a week later:** the outcomes ODYS never sees.
  - Experienced ratings, for moments they've done.
  - Stated appeal, for moments they haven't.

The engine is run in shadow mode on each person's part-1 answers alone (`GET /v1/me/matches`), and its scores for the 20 places are compared with their ratings.

**Every engine call must succeed** (201, 204 or 200). A refused call stops the analysis. The review found that a value such as "alone" for "solo" silently dropped a whole profile, and the person was scored as someone with no answers.

## 2. What is evaluated, and what is left out

- **Evaluated:** the 20 held-out places (`places.yaml`). Any other place in the data stops the run.
- **Left out, as ODYS was told about them:** any place whose card belongs to a swipe place they reacted to in part 1 (Abram, m371: "Otherwise we risk giving the engine credit for recommending something the person already told us they wanted").
- **Missing, never low:** "Can't remember", "Don't know" and a skip.
- **In neither dataset:** "Only passed through" and "Not sure".
- **Checked values:** every answer must be one the form offers and the engine accepts (`ALLOWED`, the interest and feeling ids, the app's 10 swipe items). Anything else stops the run, with the row named.

**Two datasets, analysed and reported apart:**

| Dataset | Rows | The outcome |
|---|---|---|
| **Experienced** (primary) | done = yes, with an enjoyment rating | enjoyment, 1–5 |
| **Stated** (secondary) | done = no, with an appeal rating | appeal, 1–5 |

**The primary cohort is UK-based people** (London or elsewhere in the UK). Visitors from abroad are a separate cohort in the product (D116), and appear here only by type.

## 3. The rankings compared (on the same places for each person)

1. **ODYS personalised:** the engine's score from their part-1 answers, **minus its price term** (`cost_term`, the person's cost weight × the price).
   - The outcome is enjoyment, not value for money.
   - Karting (£35) or the Cutty Sark (£22) shouldn't lose for a cost nobody rated.
2. **ODYS population-only:** the same, for someone with no answers. It's the same for everyone.
3. **Population average:** the place's mean rating among the **other** participants (leave one out), in the same dataset.
4. **A simple preference baseline:**
   - a place counts first if it belongs to an interest they picked (ODYS's interest map);
   - ties are broken by the population average.

**Sensitivities, never decisive:**
- ODYS with the price;
- ODYS in the product's own order (`match.rank`: a must-go first, not suitable last);
- recent visits only (the last 3 years);
- "would you do it again" as the outcome (yes 1, maybe 0.5, no 0).

## 4. Measures

**Who counts:** a person with **at least 4** evaluable experienced places and not all the same rating.
- If a ranking gives all their places the same score, it orders nothing, so its correlation counts as 0.
- So every ranking covers the same people, and the comparisons are on equal denominators (the review).

**Primary:**
- the Spearman correlation (ties averaged) between each ranking's scores and the person's enjoyment;
- its mean over people;
- **three paired co-primary differences,** each with:
  - a **t** 95% interval;
  - a **percentile bootstrap** over people (2,000 draws).

| Co-primary | What it shows |
|---|---|
| ODYS personalised − population average | Better than what most people like |
| ODYS personalised − ODYS population-only | The personal answers add something (not just the population weights) |
| ODYS personalised − simple preference baseline | More than "pick from your interests" |

**Leave one place out:** the mean difference is recomputed with each of the 20 places left out in turn. Its minimum shows whether one place (karting, say) carries the result.

**Secondary:**
- the same on the stated dataset;
- pairwise accuracy;
- the sensitivities above.

**Near what they told ODYS:** pairwise accuracy (ODYS − population), person by person, separately on two kinds of pair:
- pairs of places both near a place they reacted to (tags cosine ≥ 0.9);
- pairs both far from one.

**Outside the tag vocabulary (reported, never decisive):**
- **The pairs:** place pairs whose card tags are near-identical (cosine ≥ 0.9). The review counts few, mostly museum-like.
- **Rated differently:** the share of those pairs people rate **2 or more points apart**, a noise floor so a 4 against a 5 doesn't count.
- **ODYS against the population:** ODYS's accuracy on those pairs minus the population average's, person by person, with a t interval.
- **It no longer gates the decision.** It passed automatically with no pairs. And ODYS's only other inputs on those pairs are price, the interest map and small tag gaps, which isn't taste outside the tags.

**Coverage and missingness:**
- for each place: answered, done, only passed through, not sure, experienced, stated, missing;
- places with fewer than 5 experienced ratings are reported, and kept in.

**By type of traveller** (the interests picked, company, where they're based):
- the number of people and the paired difference with its t interval;
- **no claim for any type with fewer than 10 people** (Abram, m371).

**For the next round:**
- participants and the share analysable;
- done and missing rates;
- **the SD of the paired differences;**
- the people a gain of 0.1 would need at 80% power;
- the days between the parts.

## 5. The decision rule (fixed now)

**Not read at all below 20 analysable UK-based people,** or before the close date. No interim looks.

**For this pilot, ODYS's personalisation is better than what most people like only if, on the experienced dataset:**
1. ODYS personalised − population average:
   - both 95% intervals (t and bootstrap) are above 0;
   - and the leave-one-place-out minimum is above 0;
2. ODYS personalised − ODYS population-only passes the same tests.

**Otherwise the result is "not shown".**
- **Beyond picking from their interests** (co-primary 3) gets its own verdict, reported beside it.
- **"Not shown" is not "ODYS is worse":** the pilot is small.
- **"Shown" is "worth a properly sized round",** not proof: with about 25 people, a gain that clears the bar is likely an overestimate (the winner's curse).
- **The stated dataset never decides it,** because stated appeal measures predicted, not experienced, enjoyment.

## 6. What this sample can and can't detect

- **Per-person correlations over 4–10 places are noisy.**
  - With 4 places, ρ's SD under no relationship is 0.58 (the review).
  - The 0.35 assumed below for the paired differences implies the two rankings' ρs correlate at about 0.6 (GUESS).
- **Detecting a mean gain of 0.1 at 80% power** needs about (1.96 + 0.84)² × 0.35² / 0.1² ≈ **96 people**.
- **About 30 people can detect a gain of about 0.18 or more.**
- **At the synthetic benchmark's +0.09,** an upper bound from a world shaped by the tags, power is about 14–29% (the review).
- **The pilot's main jobs** are to test the method, measure missingness and visit rates, and estimate the SD for a properly sized second round.

## 7. Before any tuning

- **An independent review** of the design, the data collection and this analysis came first (`review.md`, 28 Nov). Its changes are in this version.
  - A second short review of the revised design is recommended before data collection (about 1 h).
- **No ranking weight is changed from pilot data:** a third of 30 people, on the same 20 places, tests neither new people nor new places (the review).
- **Tuning waits for a properly sized round,** on new places and people, and Abram's approval.
- **Only people who ticked the optional tuning consent** (protocol §4) are ever used for it.
