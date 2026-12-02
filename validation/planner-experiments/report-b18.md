# Batch 18: final decision review (m386–m390)

**The London gate: NOT PASSED in any configuration.** Every number below is synthetic (ODYS's model scoring ODYS's
plans) and was measured at production's 1 s search. Nothing was merged, deployed or switched on, and the frozen
friends' round build is untouched.

## Decisions recommended (each flag on its own)

| Flag | Recommendation | Why, in one line |
|---|---|---|
| `meal_route` | **Keep on** (approved) | G12 stays at 0 in every `fast_search` configuration; no measured cost |
| `travel_said` | **Keep on** (approved) | Wording only; the plan now separates over-target, must-go and hard-limit cases |
| `fast_search` | **Adopt, but only together with `travel_budget_v2`** | Same model, first plan in 0.01 s instead of 0.44 s; on its own it leaves Sam (−0.62) and Margaret (−0.55) worse |
| `travel_budget_v2` | **Adopt with `fast_search`** (your condition is met on the full-cost measure) | With `fast_search`: 2 travellers better, 6 unchanged, **none worse**. On the old measure, 3 are worse: see the caveat |
| `travel_steep` | **Reject** | Its 7 failures come from the family's trip: −0.63 (−3.18 on the old measure) |
| `discovery_offer` | **Keep experimental** | It does what it should for Full days, but the day doesn't yet say why it ends early, and its offers include restaurants and rest stops |
| Eastbound Greenwich boat (draft card) | **Don't add** | Never chosen in six runs, even with the westbound boat ruled out |
| `coffee_auto` | **Keep off** | Nothing in Batch 18 changes the Batch 17 finding |
| `history_v2` | **Experimental**, for its intended travellers | Not re-measured in this batch |

**The caveat that matters most.** Which measure of a traveller's trip you use decides whether `travel_budget_v2`
helps:
- **Full-cost measure:** every journey counted at its full cost, loved places included. This is your rule ("a loved
  place does not make its journey free") and the measure v2 is built on.
- **Old measure:** journeys to loved places count less.
- `travel_budget_v2` optimises the full-cost measure, so it is partly judged by its own objective.

| | Full-cost measure | Old measure |
|---|---|---|
| v2 + `fast_search` against today's planner | 2 better, 6 unchanged, 0 worse | 2 better, 3 unchanged, 3 worse; Jonas the worst at −0.44 |

Neither measure is real people's ratings. Before production, the pilot's real ratings should decide between them.

## 1. Configuration comparison

**The same for every configuration:**
- the eight gate travellers, with the same dates (Fri 4 – Sun 6 Dec 2026) and inputs;
- 1 s a search;
- commit `9d60250`, the planner code for every run;
- `meal_route` and `travel_said` on everywhere: they are now the planner's normal behaviour.

**How it was run:**
- Three matched runs of `scripts/bench_quality.py` per configuration, alternating, on a quiet 4-core machine, and the
  London gate (`scripts/london_gate.py 3`) three times.
- `travel_budget_v2` alone was asked for after the main session started. It ran in a second session, alternating with
  today's planner again, so it is compared with that session's own current runs.

**Measures:**
- **Value columns:** the travellers' own value of their trips, as each person's predicted enjoyment of their places
  less each journey's cost, summed over the eight trips, in model units.
- **Better, unchanged and worse:** each traveller's change against today's planner. "Unchanged" means within the
  larger of 0.10 a day and two standard errors (`scripts/traveller_report.py`).

| Configuration | Flags on | Gate failures, 3 runs | G2b Day Feel | G11 soft overrun | G11h hard limit | G12 route | Value, full cost | Better / unchanged / worse, full cost | Old measure | Latency median / P95 a trip | Same stops every run |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Current planner** | none | 14, 14, 14 | 7, 8, 7 | 6, 6, 6 | 0 | 1, 0, 1 | −4.76 | — | — | 10.5 / 30.0 s | 13 of 16 days |
| **Same-planner control** | none (a second set of runs) | not run as a gate (same code); its bench checks: 15, 14, 13 | | | 0 | | −4.61 | **0 / 8 / 0** | 0 / 8 / 0 | 10.5 / 30.0 s | 14 of 16 |
| **`fast_search`** | fast_search | 10, 10, 10 | 6, 5, 6 | 4, 5, 4 | 0 | 0 | −3.63 | 2 / 4 / **2** (Sam −0.62, Margaret −0.55) | 2 / 4 / 2 | 10.4 / 23.6 s | 16 of 16 |
| **`travel_budget_v2`** | travel_budget_v2 (second session) | 14, 13, 14 | 7, 6, 6 | 7, 7, 7 | 0 | 0, 0, 1 | −3.67 against −4.58 | 2 / 6 / 0 | 2 / 3 / 3 | 10.4 / 21.5 s | 13 of 16 |
| **v2 + `fast_search`** | travel_budget_v2, fast_search | 12, 12, 12 | 7 | 5 | 0 | 0 | **−1.06** | **2 / 6 / 0** (worst: Margaret −0.20, within noise) | 2 / 3 / 3 | 10.4 / 31.9 s | 16 of 16 |
| **v2 + steep + `fast_search`** | travel_budget_v2, travel_steep, fast_search | 7, 7, 7 | 5 | 2 | 0 | 0 | −3.12 | 3 / 4 / **1** (family −0.63) | 2 / 3 / 3 (family −3.18) | 10.5 / 27.6 s | 16 of 16 |
| **`discovery_offer` + `fast_search`** | discovery_offer, fast_search | 14, 14, 14 | 9 | 5 | 0 | 0 | −1.90 | 3 / 4 / 1 against today's planner (Margaret −0.55, from `fast_search`); **2 / 6 / 0 against `fast_search` alone** | 3 / 5 / 0 against `fast_search` | 10.5 / 29.6 s | 14 of 16 |
| **`discovery_offer` alone** | — | **not tested**: only with `fast_search` | | | | | | | | | |

**Notes on the table:**
- **Hard limits aren't exercised by these travellers.** No gate traveller sets a hard travel limit or asks for a
  must-go, so G11h is 0 by construction. The hard limit and must-go are verified by worker A's tests and probes
  (section 3).
- **Loved places are untouched.** Every configuration planned exactly the same loved places for every traveller, in
  every run of every configuration.
- **Extra money and journeys against today's planner,** per adult over the eight trips:

  | Configuration | Money | Journeys |
  |---|---|---|
  | `fast_search` | −£9 | −34 min |
  | v2 + `fast_search` | +£29 | −16 min |
  | v2 + steep + `fast_search` | +£29 | −112 min |
  | `discovery_offer` + `fast_search` | −£11 | −53 min |
  | `travel_budget_v2` alone | +£37 | +76 min |

- **P95 latency is noisy.** It is the second-slowest of 27 trips. Medians are 10.4-10.5 s in every configuration.
  v2 + `fast_search` makes slightly more solves a trip (19.1, against 17.7 for `fast_search`).

Full tables: `validation/planner-experiments/b18/` (each traveller against today's planner and against `fast_search`,
on both measures; the day-quality and latency tables). Raw runs: `data/b18-*.json.gz`.

## 2. Individual results: v2 + `fast_search` against today's planner

Full-cost measure; mean of three runs; every journey and every £ is the trip's total per adult.

| Traveller | Value, today | Value, v2 + fast | Change | Verdict | Journeys | £ an adult | Places | Over the soft target | Hard-limit days | Day Feel (G2b), today → new | Route defects | Places added (weak) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Sam (Full) | −1.26 | −0.09 | **+1.17** | better | +1 min | +£11 | same | 2 days, 14 min | 0 | 1 → 2 | 0 | 4 (2) |
| Priya (Balanced) | 4.34 | 4.15 | −0.20 | unchanged | +26 min | £0 | +1 | 2 days, 33 min; now one G11 day | 0 | 2 → 2 | 0 | 2 (1) |
| The family (Balanced) | −2.61 | −0.19 | **+2.41** | better | +11 min | £0 | +1 | 2 days, 89 min (G11 both days) | 0 | 0 → 0 | 0 | 4 (0) |
| Jonas (Relaxed) | −1.55 | −1.49 | +0.06 | unchanged | −4 min | +£6 | same | 1 day, 23 min (G11) | 0 | 0 → 0 | 0 | 2 (1) |
| The friends (Full) | −0.92 | −0.55 | +0.37 | unchanged (spread 0.64 today) | −24 min | £0 | +1 | 1 day, 9 min | 0 | 2 → 0 | 0 | 1 (1) |
| Margaret (Relaxed) | 0.12 | −0.09 | −0.20 | unchanged (within 0.30; every run agrees) | +28 min | +£9 | same | 1 day, 4 min | 0 | 0 → 0 | 0 | 1 (0) |
| jonas+full (Full) | −2.90 | −2.75 | +0.15 | unchanged | −5 min | +£3 | same | 1 day, 36 min (G11) | 0 | 1 → 1 | 0 | 1 (1) |
| friends+relaxed (Relaxed) | 0.02 | −0.05 | −0.07 | unchanged | −49 min | £0 | same | none | 0 | 2 → 2 | 0 | 1 (1) |

**Summary:**
- **Median change +0.11, mean +0.46, and no traveller worse.** The worst is Margaret, −0.20, within the noise for her
  trip, but every run agrees, so it is real if small.
- **The total depends on one traveller.** It is +3.70, but +1.29 without the largest gain (the family's).
- **Loved places** are the same as today for everyone.
- **No one asked for a must-go.**

**`fast_search` alone, for comparison:**
- **Worse:** Sam −0.62 (an extra weak place: Leadenhall Market) and Margaret −0.55 (a better Friday takes her
  Saturday's National Gallery). Every run agrees on both.
- **Better:** the family +1.60 and Priya +0.32.
- This is why I don't recommend `fast_search` on its own.

**Why the combination works** (worker C, `personalisation-b18.md`): `fast_search` searches better for the planner's
day-filling target, which isn't the person's value. `travel_budget_v2` makes journeys cost what they cost, so the
better search is spent on days that are actually better for the person.

## 3. The solver

**First feasible plan** (re-measured on the quiet machine at `9d60250`, median of 5, every solve feasible;
`b18/first-solution.md`):

| Day | Today's encoding | `fast_search` |
|---|---|---|
| Friends' 189-candidate day | 0.44 s | 0.01 s |
| Family's 118-candidate day | 0.06 s | 0.005 s |

The same holds with a hard limit, with v2, and with v2 + steep (0.42-0.45 s against 0.009-0.010 s).

**Total planning time per trip:**
- The median is 10.4-10.5 s in every configuration.
- The P95 is 23.6 s with `fast_search` alone and 31.9 s with v2 + `fast_search`, against 30.0 s today.
- Every search still runs to its 1 s limit; the gain is search quality, not speed.

**Repeat-to-repeat variability:**

| Configuration | Days with the same stops in all three runs | Spread of the travellers' total value |
|---|---|---|
| Today's planner | 13 of 16 | sd 0.58 |
| `fast_search` | 16 of 16 | sd 0.00 |
| v2 + `fast_search` | 16 of 16 | sd 0.00 |

So `fast_search` makes plans repeatable as well as better searched.

**Hard constraints are enforced** (`tests/test_travel_budget.py`, `tests/test_planner_fast.py`):
- A day never exceeds a hard travel limit, in either encoding; tested at 25, 45 and 60 min.
- Worker A's probes with limits of 30, 45, 60 and 80 min: every day was within its limit.
- A place the limit keeps out is named.

**The model is preserved:**
- Both encodings accept or reject the same 3,000+ sampled routes, at the same objective, including with the hard
  limit and v2's costs.
- Batch 17's rule-by-rule tests pass unchanged.

## 4. The discovery offer

**The rule:**
- On a Full day, a version of the day that adds a good discovery is kept only if the person's own value of the whole
  day beats ending earlier by at least 0.1.
- Otherwise each added discovery is listed under the day's `discoveries` as optional: "Something to discover", with
  why it was left out.
- Offers are never stops, so they never count as planned or as a completed Full day. The gate still fails those days
  on Day Feel (G2b 9 a run, against 6 with `fast_search` alone).

**Results, three runs with `fast_search`:**

| | Sam | The friends | jonas+full |
|---|---|---|---|
| **Included** (labelled on the stop) | Old Spitalfields Market, Fri, 3 of 3 runs | none | St Dunstan-in-the-East garden, Fri, 2 of 3 runs |
| **Offered instead, rejected by the value comparison** (the day's change if included) | Fri: Padella, Leadenhall Market, Wellcome Reading Room, British Library, King's Cross canal (−0.42 to −0.71). Sat: Wellcome, British Library (−0.12), Dr Johnson's House (−0.84) | Fri: Flat Iron, Villiers Street, Embankment park break, City towers walk, Beigel Bake (−0.41 to −0.76). Sat: Embankment park break (−0.28) | Fri: King's Cross canal (−1.17 to −1.67) |
| **Early finish** | Fri ends 97 min early (36 with `fast_search` alone); Sat 60 | 120 min early both days (17 and 9) | 200 min early (81) |
| **Value against `fast_search` alone** | +0.73 | +0.50 | +0.50 (within spread) |

The Balanced and Relaxed travellers are identical to `fast_search` alone.

**Why it stays experimental:**
1. **The day doesn't yet say why it ends early.** Your rule is to finish early and "explain that it could not find
   another sufficiently suitable experience". The offer text explains each discovery, but the day has no line saying
   that ODYS found nothing else suitable.
2. **The engine classes restaurants and rest stops as "good discoveries"** (Flat Iron, Padella, Beigel Bake, park
   breaks). An offer should be an experience, not a meal slot.
3. **An offer's value is the whole try's change,** shared by all the discoveries that try added, not each place's
   own.

Under your Full-day policy:
- Low confidence → optional suggestion only: built; low-confidence places are never extras.
- Poor match / unsuitable → never: built.

## 5. Greenwich and the boat

**The boat (worker B; `validation/transport/greenwich-eastbound-boat.md`):**
- Uber Boat's own winter timetable (effective 9 Nov 2026, read 2 Dec 2026): Embankment to Greenwich takes 43–52 min on
  Saturdays, every 10–29 min.
- The £12.40 fare is **UNVERIFIED**: the fare page still shows prices "effective until 31 Oct 2026", and Greenwich's
  fare zone isn't confirmed.

**Its usefulness** (`validation/transport/boat-probe-b18*.md`, three runs each with today's planner and with
`fast_search`):
- The draft eastbound card is **never chosen**.
- Even with the westbound boat ruled out, no boat is planned at all.
- **Recommendation: don't add it.**

**An oddity worth your attention:**
- With the westbound boat ruled out, the family's own value of the Saturday rises from about −1.2 to +0.3 (+0.4 with
  `fast_search`).
- Yet the family said they loved the boat.
- Own value may undervalue loved experiences that carry a ticket price (£22.90). That is another reason not to
  promote anything on own value alone.

**Journey times and licensing (`validation/transport/tfl-licence.md`):**
- TfL's terms pages refused automated reading, so licences, attribution wording, storage limits and commercial-use
  conditions are **UNVERIFIED**.
- No TfL call was made.
- The 39-leg validation sample and script are ready to run with your key once you've read the terms.
- Production's existing use of your key (D126) isn't yet shown to comply.
- The one leg checked in Batch 17 (ODYS 52 min against TfL's 41) remains the only comparison.

**The family's Saturday under the new rules** (worker A):
- **v2 + `fast_search`:** 95 min, approaching Greenwich via a nearby stop.
- **v2 + steep:** the Greenwich-only day of 72 min, but less enjoyed (−2.34 against −1.62).
- G11 still fails on that day in every configuration except steep.

## 6. Acceptance

As in the table at the top. In particular:
- **`travel_steep` is not recommended.** Its lower failure count comes from the family's enjoyment.
- **v2 + `fast_search` is recommended over `fast_search` alone,** although it has 12 gate failures to 10. It is the
  only configuration that leaves no traveller worse on the full-cost measure, keeps every hard rule and loved place,
  and keeps the median response time.

**Your decisions:**
1. Adopt `fast_search` + `travel_budget_v2` together on the branch (still not deployed)?
2. Which measure is the release standard until real ratings exist: full cost, which is your rule, or the old one?
3. `discovery_offer`: fix the three gaps in section 4 (about 3 h), then re-measure?

## 7. Verification

**Commits:**
- **Code measured:** `9d60250`, the planner code for every run.
  - `2019e82`, `07f01b0`, `c62e21e`: worker A (budget, limit, must-go, v2, steep, fast_search re-validation).
  - `de95ef8`, `c26669d`: the gate's G11 split and the bench's records.
  - `9d60250`: discovery_offer and the full-cost value.
  - Worker B: `fc51c0c`, `be311e6`. Worker C: `4231ba4`.
- Reports and data are in the commits after `9d60250`, with no planner code changed.

**Tests:** the full Brain suite, 881 passed, 0 skipped, on `9d60250`.

**The London gate, three runs each:**
- current 14, 14, 14;
- `fast_search` 10, 10, 10;
- `travel_budget_v2` 14, 13, 14;
- v2 + `fast_search` 12, 12, 12;
- v2 + steep + `fast_search` 7, 7, 7;
- `discovery_offer` + `fast_search` 14, 14, 14.

Official report: `validation/london-examples/gate.md`; the others are `validation/planner-experiments/gate-*.md`.

**PR #4** (https://github.com/Abramceeeek/Sofia.K/pull/4) is open, not merged, and its description is updated. It is marked "Not for merge yet". Nothing is deployed. `render.yaml`, the apps, CI and the friends'
round build are unchanged.

**Experiments stay off by default.** Unapproved: `fast_search`, `travel_budget_v2`, `travel_steep`,
`discovery_offer`, `full_discovery`, `coffee_auto`, `history_v2`.

**No further implementation until you've reviewed these decisions.**
