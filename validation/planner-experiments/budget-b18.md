# Batch 18, worker A: travel targets, the traveller's own limit, and `fast_search` re-validated (m387)

Branch `b18-budget`, from `498861e`. Commits `2019e82` (the code and its tests), `07f01b0` (what the limit leaves
out, the longest journey named, and a variant fix), and this report. Nothing is deployed.

**All measurements here are indicative.** They come from one machine, at the production 1 s limit, one run per
configuration (two for the main ones). They use the London gate's eight synthetic travellers through the real API
(a scratch harness that calls `london_gate.check`, so the gate itself is unchanged). The lead's official three-run
comparison on a quiet machine decides.

## Summary

- **Approved behaviour is now normal behaviour.** `meal_route` and `travel_said` are always on. Their names still
  parse, as harmless no-ops, so old scripts and settings run.
- **Every planned day keeps a `travel_budget` record.** This holds in trip days and in plan-a-day, but never in the
  blind Test B plans. In every run, `minutes` equals the sum of the stops' `travel_min`.
- **The traveller's own daily maximum** (`travel_max_min`) is a hard limit in both solver encodings, enforced whether
  or not any experiment is on:
  - It was never exceeded in any test or probe.
  - A must-do it keeps out is named, with the limit.
  - A day it leaves short or empty says so, but only after checking that the limit is the cause.
- **Must-go places:**
  - Trips get a new optional `must_go` list.
  - Plan-a-day keeps D27's `intent.must_do`.
  - A must-go is the day's must-do, ahead of a place the traveller loved.
- **`travel_budget_v2`** (off by default):
  - Every journey, a loved place's too, pays its full cost for the traveller's pace.
  - A journey to a must-go is the soft target's accepted exception, and the plan explains it.
- **`travel_steep`** (a part of v2, off by default): each minute past target + 20 min costs much more, in the solver
  and in the choice between a stretch's tries. It is the robustness measure. It halves G11 and holds steady at 4 s,
  but it costs the family's trip about 3 units of their own value, and it makes Jonas's Full day end early. **This
  trade-off is yours to decide (section 4).**
- **`fast_search` re-validated with the new semantics:**
  - Both encodings accept the same routes at the same objective, with the limit and v2's costs.
  - The first solution still comes in about 0.01 s instead of about 0.44 s.
  - Every configuration plans the same loved places for every traveller.
- **Found and fixed:** a loved card whose variant the trip already held was still made a day's must-do. It then
  dropped out without a word (section 7).

## 1. What changed, and behind which flag

| Change | Flag |
|---|---|
| `meal_route`: the whole sequence is checked for a return, meals included | always on (approved) |
| `travel_said`, now from the record: over the target, the must-go exception, and the limit, said apart | always on (approved) |
| `travel_budget` record on every planned plan object | always on (reporting only) |
| `travel_max_min`, the hard daily maximum (solver capacity, both encodings) | always on when the traveller sets it |
| `must_go` for trips; `intent.must_do` is plan-a-day's must-go | always on when sent |
| A loved card whose variant the trip already holds is never made a day's must-do | always on (a fix) |
| Loved journeys at full pace cost; a must-go journey left out of the soft target's cost | `travel_budget_v2` |
| +`STEEP_OVER_COST` (50) per minute past target + `STEEP_AFTER` (20) on the soft count; the same weight (×10) in the trip's choice between tries | `travel_steep` (needs v2) |

**Why the hard maximum is enforced without the flag.** It is a restriction the traveller sets themselves. Ignoring
it while an experiment is off would override it silently, which you ruled out. No app sends it yet, so enforcing it
changes no current plan, and the lead's three configurations are unaffected (the gate's travellers don't set it).

**Why must-go isn't behind the flag either.** It is also the traveller's own input, so it is honoured whenever it is
sent. Only how its journey is costed is experimental.

## 2. Fields added

**Requests:**
- `TripDaysIn.travel_max_min`: an int, 10-720, or null.
- `TripDaysIn.must_go`: a list of card ids, at most 10. Unknown or excluded ids are ignored.
- `PlanRequest.travel_max_min`: an int, 10-720, or null. Plan-a-day's must-go is the existing `intent.must_do`.

**Responses:**
- Each plan object has `travel_budget`. That is the trip day's `plan` and `before`, and the plan-a-day response, but
  never a blind plan. Its keys are exactly:
  ```
  {"minutes": int, "target": int, "hard_max": int|null, "over_target_min": int, "to_loved_min": int,
   "to_must_go_min": int, "exception": "must_go"|null, "hard_violation": bool}
  ```
  - `minutes` is the sum of that plan's `travel_min`.
  - `to_loved_min` counts journeys to loved places that weren't asked for. A must-go's journey counts only under
    `to_must_go_min`.
  - `exception` is `"must_go"` only when the day is over its target and within it without the must-go journeys:
    `minutes − to_must_go_min ≤ target`.
  - `hard_violation` also counts an earlier stretch of the same day (the place on the way from the airport).
- A trip day's entry gains `travel_note` (a string) when nothing fits within the limit. This is said only after
  checking.
- The explanations go in each plan's `summary`.

**Internal:**
- `Brief`: `travel_max_min`, `must_go`, `travel_v2`, `travel_steep`.
- `PlanNotes`: `value_full` and `limit_out`. `value` keeps its definition, so it compares with Batch 17.
- `DayPlan.limit_out`.
- `LegWeights.loved_free`.
- `planner`: `STEEP_AFTER`, `STEEP_OVER_COST` and `LIMIT_PROBE_S`.
- `experiments`: `travel_budget_v2`, `travel_steep` and `APPROVED`.

**The wording, with examples from the runs:**
- A soft overrun with a loved trade-off: "More travel than your usual today: about 72 min of journeys, against about
  60 for your pace. 15 min of it is getting to … and The Uber Boat …, kept because they're places you said you
  loved. The longest journey, about 54 min, is out to Ships, maps and great voyages at the National Maritime Museum,
  close to The whole of London from General Wolfe's hill, Greenwich Park, a place you said you loved."
- The must-go exception: "… 41 min of it is getting to The whole of London from General Wolfe's hill, Greenwich
  Park, which you asked for, so we've allowed the extra travel." Over the target but not within the exception, it
  ends "…which you asked for." with no "allowed".
- The limit kept: "… It stays within the 80-min limit you set." This is said only when the record says the limit
  held.
- The limit left a place out: "The Uber Boat … isn't in today's plan: getting there would take the day past the
  45-min travel limit you set. Raise the limit to include it."
- The limit left the day short: "Fewer stops than you asked for today: more wouldn't fit within the 10-min travel
  limit you set. Raise the limit for a fuller day."
- Nothing fits: "Nothing fits this day within the 30-min travel limit you set. Raise the limit to plan it."

## 3. The decisions, and why

**The hard maximum is a capacity on the solver's travel dimension.** It covers every journey the plan shows (the
journey back to the stay isn't one of the day's). It works the same way in both encodings, and the greedy seed
respects it too.
- If a must-do can't fit within the maximum, `plan_day` plans without it. It then asks one 0.5 s question: does the
  same day without the limit hold the must-do and travel past the limit? Only then does `limit_out` name the place,
  and the plan says so.
- On a trip, a place the limit kept out is said once, on the day it was tried. It isn't tried again on later days,
  so it can't block the other loved places.

**A must-go is costed as the exception, and the rest of the day is held to the usual target.** Under v2, a journey
into a must-go is left out of the soft target's count (a second travel dimension). It still counts in full:
- towards the traveller's own maximum;
- in the record;
- in its per-leg pace cost, so the planner still approaches it from close by.

Every other journey is held to the target, and with `travel_steep` to target + 20. This matches the record's
definition of an accepted exception exactly, so what the solver accepts and what the plan says can't disagree.

**Loved places pay the full journey cost under v2.** This follows your rule: preference value lives in the place's
predicted enjoyment. Measured against the same configuration with loved journeys at the old cost (one run, steep on):
- G11: 3 failures, against 4 with loved journeys at the old cost.
- Own value with every journey at full cost: −4.25, against −3.93.
- Loved places planned: the same.

The difference is within run-to-run noise. **No loved place is prohibited:**
- On a trip, the day's loved place stays a must-do. The solver only arranges the rest of the day around it.
- In plan-a-day, the familiar favourite is still forced.

**Own value.** `PlanNotes.value` (what `bench_quality.py` reports) still charges a loved place's journey only the
base transfer cost, so it stays comparable with Batch 17. Under v2 it is unfair: the same Greenwich day scores −0.35
when the 52-min leg goes to the hill, and −2.34 when it goes to the museum beside it.
- `value_full` charges every journey its full cost, and it is the fair measure across these configurations.
- Both are reported below.
- Under v2, the popularity nudge's "no worse than £4" check uses `value_full`, as the solver judges.

## 4. Measurements (indicative)

**Gate failures by check, at 1 s.** Each cell is runs 1 / 2 / 3:
- Runs 1 and 2 are commit `2019e82` plus the wording change.
- Run 3 is the final code, `07f01b0`.
- No other check failed in any run (G3, G3b and G12 were 0 unless shown).

| Config | Total | G2a | G2b | G11 | G12 |
|---|---|---|---|---|---|
| current (meal_route, travel_said on) | 15 / 14 / 14 | 0 | 6 / 5 / 7 | 8 / 8 / 7 | 1 / 1 / 0 |
| `fast_search` | 10 / 10 / 10 | 0 | 6 / 6 / 6 | 4 / 4 / 4 | 0 |
| `travel_budget_v2` + `fast_search` | 12 / 12 / 12 | 0 | 7 / 7 / 7 | 5 / 5 / 5 | 0 |
| v2 + `travel_steep` + `fast_search` | 7 / 8 / 7 | 0 / 1 / 0 | 5 / 5 / 5 | 2 / 2 / 2 | 0 |

**Robustness to search depth: the same configurations at 4 s, one run.**

| Config | Total | G11 | Others |
|---|---|---|---|
| `fast_search` | 11 | 6 (4 at 1 s) | G2b 4, G15 1 |
| v2 + `fast_search` | 12 | 5 | G2b 6, G15 1 |
| v2 + steep + `fast_search` | 9 | 3 | G2b 6 |

- **A deeper search makes `fast_search` worse on travel.** Priya's Saturday reaches 143 min, Jonas Full 134 min and
  the friends' Friday 145 min. This is Batch 17's risk: the objective prefers those days.
- **v2 alone doesn't change that.**
- **With `travel_steep`, travel holds at 2-3 G11 failures.** The longer search finds the same compact days.

**The steep cost, swept** (v2 + `fast_search`, one or two runs at 1 s):

| Steep cost a minute | Total | G2a | G2b | G11 | Own value, full cost (sum) |
|---|---|---|---|---|---|
| 0 (v2 alone) | 12 / 12 | 0 | 7 / 7 | 5 / 5 | −1.06 / −1.06 |
| 20 | 12 / 12 | 0 | 9 / 9 | 3 / 3 | −1.73 / −1.73 |
| **50 (`travel_steep`)** | 7 / 8 | 0 / 1 | 5 / 5 | 2 / 2 | −3.12 / −3.81 |
| 100 (before the trip-level weight) | 10 | 1 | 7 | 2 | −3.49 |

At 20 the steep cost moves G11 but adds G2b failures. At 50 it cuts G11 the most. 100 is no better and adds a G2a
failure. So 50 is kept as `travel_steep`'s value.

**Own value per traveller, every journey at full cost (`value_full`), run 1 at 1 s:**

| Traveller | current | `fast_search` | v2 + fast | v2 + steep + fast |
|---|---|---|---|---|
| Sam | −1.01 | −1.88 | −0.09 | −0.89 |
| Priya | 4.34 | 4.66 | 4.15 | 4.68 (4.15 in run 2) |
| family | −2.61 | −0.32 (−1.01 in run 2) | −0.19 | −3.24 |
| Jonas | −1.55 | −1.55 | −1.49 | −1.49 |
| friends | −0.50 | −0.55 | −0.55 | −0.55 |
| Margaret | 0.12 | −0.43 | −0.09 | −0.09 |
| Jonas choosing Full | −2.82 | −2.82 | −2.75 | −1.49 |
| friends choosing Relaxed | 0.02 | −0.05 | −0.05 | −0.05 |
| **sum** | −4.01 | −2.94 | **−1.06** | −3.12 |

`PlanNotes.value` (today's definition), same order: current 1.47 · `fast_search` 1.91 · v2 + fast 1.04 · v2 + steep +
fast −1.06.
- **v2 without steep is the best trip quality by full cost.** It recovers Sam (Batch 17's −0.49 risk with
  `fast_search`) and Margaret, but it has one more G11 failure than `fast_search` alone.
- **v2 with steep costs the family about 3.** Their Friday goes from 114 to 75 min and loses the City gardens they
  are predicted to enjoy. Their Saturday becomes the Greenwich-only day (section 6).
- **And Jonas choosing Full ends 141-173 min early.** In one run that is two places of the three asked for (G2a).
  This is the failure mode m333's sweep warned of: a steep travel cost ends days early.

**Recommendation:** keep `travel_steep` off. The lead should compare v2 with and without it on the quiet machine. Its
gain is real and it holds up with a deeper search, but it buys G11 with the family's enjoyment and Jonas's Full day.
That is a policy choice (your gentle target versus the family's own weights), not a tuning one.

**Travel a day and loved places** (run 1). Every configuration plans the same loved places for every traveller, in
all twelve runs checked, with G3 and G3b at 0.

| Traveller | current | `fast_search` | v2 + fast | v2 + steep + fast |
|---|---|---|---|---|
| Sam | 101/113 | 103/89 | 93/101 | 101/90 |
| Priya | 90/96/91 | 90/96/99 | 90/114/99 | 90/96/99 |
| family | 102/96 | 114/99 | 114/95 | 75/72 |
| Jonas | 87 | 87 | 83 | 83 |
| friends | 154/150 | 119/129 | 119/129 | 119/129 |
| Margaret | 25/25/64 | 40/40/64 | 40/38/64 | 40/38/64 |
| Jonas choosing Full | 105 | 105 | 96 | 83 |
| friends choosing Relaxed | 115/156 | 115/107 | 115/107 | 115/107 |

**Latency per trip at 1 s** (median / max / total over the eight trips, run 1):

| Config | Median | Max | Total |
|---|---|---|---|
| current | 10.3 s | 16.5 s | 78 s |
| `fast_search` | 10.3 s | 25.1 s | 86 s |
| v2 + fast | 9.6 s | 27.0 s | 85 s |
| v2 + steep + fast | 9.1 s | 28.5 s | 88 s |

The new rules add nothing measurable. The limit's extra searches run only when a traveller sets a limit and it binds.

## 5. `fast_search` re-validated with the new semantics

**Same model** (`tests/test_planner_fast.py`, four new tests):
- **3,000 sampled routes**, each holding the must-do, on a day using every rule plus a 60-min limit, the must-go
  exception and the steep cost. Both encodings accept or reject each route alike, at the same objective. Every
  accepted route travels at most 60 min, and at least 20 routes are rejected for the limit alone.
- **A route at the limit is accepted at its old objective; one minute under, it is rejected.** In both encodings, the
  limit adds no cost of its own.
- **v2's cost, route by route, against the same day with no target:**
  - The difference is exactly 5 a minute past the target and 50 more past target + 20, counting every journey except
    the must-go's.
  - Without v2, the difference is 5 a minute over every journey.
  - Checked on more than 20 real routes, in both encodings.
- **A searched day never passes a 25- or 45-min limit, in either encoding.**
- **A must-do beyond the limit is left out and named in `limit_out`.** With room, it is planned with status "ok".

**No rule weakened.** Batch 17's rule-by-rule tests still pass unchanged:
- one of a variant;
- one of a kind;
- one area;
- history never in a row;
- no rest first;
- no lunch first;
- one lunch;
- no stop on a ride's own course;
- the traveller's own time once;
- the must-do.

On the gate, G4, G5, G9, G12 and G15 stay at 0 at 1 s in every v2 run.

**The first-feasible improvement remains.** Time to OR-Tools' first solution, median of 5 at the 1 s limit, on the
largest solved day of each trip, recorded from a `fast_search` run:

| Day | Rules | Today's encoding | `fast_search` |
|---|---|---|---|
| friends' Friday, 189 candidates | as today | 0.443 s | 0.009 s |
| | with a limit (target + 20) | 0.444 s | 0.009 s |
| | v2 | 0.442 s | 0.009 s |
| | v2 + steep | 0.474 s | 0.010 s |
| | v2 + steep + limit | 0.427 s | 0.010 s |
| family's day, 118 candidates | as today | 0.065 s | 0.005 s |
| | v2 + steep + limit | 0.049 s | 0.005 s |

**No loved or must-go place is lost without an explanation** in the gate's runs. Every configuration plans the same
loved places, and G3 and G3b are 0 everywhere.

## 6. The family's Saturday 5 Dec and Jonas's Friday 4 Dec

**The family:** gentle, Balanced, 10:00-17:00, starting at Charing Cross, with a target of 60 min (the gate allows 80).
Their Saturday's must-do is a place they loved, General Wolfe's hill, and the Uber Boat (also loved) is in the pool.

| Config | The day (journey minutes) | Travel | Own value / full cost | What it says |
|---|---|---|---|---|
| current | hill (52), boat (6), lunch, Burlington Arcade (28), Liberty (10) | 96 | −1.22 / −3.03 | 58 min of it to the two loved places |
| `fast_search` | Hunterian (20), lunch, hill (49), Queen's House (9), boat (10); run 2: 82 min with the Soane | 99 | −0.10 / −1.74 | 59 min to the loved places |
| v2 + fast | Greenwich Peninsula walk (55), lunch, Queen's House (25), hill (9), boat (6) | 95 | −1.62 / −1.62 | 15 min to the loved places; the longest journey is 55 min, to the Peninsula walk |
| v2 + steep + fast | National Maritime Museum (54), lunch, Queen's House (3), hill (9), boat (6) | **72** | −2.34 / −2.34 | 15 min to the loved places; the 54-min journey out to the museum is "close to" the hill |
| v2 + steep + fast at 4 s | hill (52), Queen's House (9), lunch, Maritime (0), boat (8) | **72** | −0.35 / −2.16 | 60 min to the loved places |

**Why:**
- The hill is about 50 min from the start, and the only boat card runs west, away from both. So any day with both
  starts with a 50-min journey.
- **Under v2 that journey is no longer cheaper for going to the loved place**, so the solver goes to Greenwich
  through a neighbour as readily as to the hill itself. This is why `value` (loved journeys at the old cost) drops
  while `value_full` doesn't.
- **Without the steep cost, nothing holds the rest of the day to 80**, so v2 makes a 95-min day.
- **With it, the planner makes Batch 17's Greenwich-only day itself**, in every run (72 min, 12 over the target, within
  the gate). It costs about 0.4-0.7 of value against the `fast_search` days, because the Maritime Museum is predicted
  to please the family less than the Hunterian.

**With a limit:**
- With the family's own 80-min limit and no experiment, the day is 77 min: Hunterian, lunch, hill, boat. It says "It
  stays within the 80-min limit you set".
- With the limit and steep, it is the 72-min Greenwich-only day.
- With the hill asked for as a must-go, it moves to Friday (must-go first). That day is 99 min under steep, and is the
  accepted exception: 99 − 41 = 58, within 60.

**Jonas:** gentle, Relaxed, one day, starting at Charing Cross. His must-do is the loved Serpentine park break.

| Config | The day | Travel | Own value / full cost |
|---|---|---|---|
| current, `fast_search` | Garden at 120 (29), St Dunstan (6), lunch (13), park (39) | 87 | −0.45 / −1.55 |
| v2, with or without steep, at 1 s and 4 s | Hunterian (20), lunch (16), Wellcome Reading Room (17), park (30) | **83** | −0.89 / −1.49 |
| his own limit of 60, v2 + steep | Hunterian (20), lunch (10), park (30): one place fewer | 60 | −0.71 / −1.31 |

**Why:**
- His quiet-day matches are in Bloomsbury and the City. The park he loves is 30-39 min from any of them.
- **v2 moves the day to Bloomsbury and saves 4 min.** By full cost it is slightly better (−1.49 against −1.55).
- It stays 3 min over the gate's 80 at every depth and steep setting, so G11 still fails. Under the steep cost those
  3 min cost 0.15, less than any cheaper third place loses.
- **His own 60-min limit gives a better day by full cost, with one place fewer** (G2a). So the third place he asked
  for is worth less than its journey to him.
- With his own 80-min limit, the planner's best day is 71 min (Hunterian, lunch, the Royal Festival Hall rest, the
  park). It holds two places, not three, and is −1.65 by full cost. So no three-place day with the park was found
  within 80: the 83-min day is the cheapest full one.
- The plan says: "… 30 min of it is getting to A park break: the Serpentine in Hyde Park, kept because it's a place
  you said you loved."

## 7. The limit and must-go probes, and the variant fix

**The probes,** on the family and Jonas:
- **Limits of 80 and 60:** every day is within its limit, and the overruns within it are said with "It stays within
  the … limit you set".
- **Tight limits of 45 and 30:** every day is within its limit.
  - The family's Saturday must-do, the boat, is named as beyond the 45-min limit.
  - Jonas gets one place and lunch within 30 min. The day now says the limit left it short, checked before saying.
- **Must-go:** the family's hill and Jonas's park are planned in both configurations.
  - Jonas's day is the accepted exception in both.
  - The family's Friday is the exception with v2 + steep (99 − 41 ≤ 60). It is not the exception today (112 − 41 =
    71), which the plan says without "allowed".

**Found and fixed: a loved place silently dropped.**
- In the family's must-go probe, the loved Serpentine was Saturday's must-do, but the trip had already planned
  another park break. All seven park breaks share `variant_of: park_break`, and a trip excludes the variants of what
  it holds. So the must-do was "not available that day", and the day went without a loved place and without a word.
- **The fix:** a card whose variant the trip holds is never made a day's must-do, so the next loved place is asked for
  instead. There is a test, which fails without the fix.
- **This predates Batch 18.** Gate runs with the fix (run 3 above) match the earlier runs for `fast_search`, v2 and v2 + steep, and plan the same loved places in every configuration. In the must-go probe, the family's Saturday now has the loved boat (88 min, said as a loved trade-off) instead of a day with no loved place.

**Known limits, not changed:**
- One must-do a day: a place asked for comes before a loved place, so a short trip with must-go places plans fewer
  loved ones.
- Only the day's must-do is named when the limit keeps it out. Other loved places that the limit puts out of reach
  aren't named.
- A must-go whose variant was planned earlier as an ordinary stop is skipped. This is rare: must-go places are assigned
  from the first day.

## 8. Tests

- New: `tests/test_travel_budget.py` (16 tests: the record, the wording, the flags, the schemas, and the API for trip
  days, plan-a-day, the blind plan, v2, `meal_route` always on, and the variant fix).
- Extended: `tests/test_planner_fast.py` (six new tests).
- Targeted runs pass.
- Full suite, once, with `nice`: **869 passed, none skipped** (6 min 40 s).

## 9. Risks, and what the lead must run

- **Run three times on a quiet machine:** current, `fast_search`, `travel_budget_v2,fast_search` and
  `travel_budget_v2,travel_steep,fast_search`.
  - `london_gate.py`, with `BRAIN_PLANNER_EXPERIMENTS`.
  - `bench_quality.py run --budget 1.0 --repeat 1 --experiments …` for own value and latency. It reports
    `PlanNotes.value` (today's definition). For v2, also read `value_full` (section 3).
- **G11 and the exception.** The gate still counts every minute. Whether a day whose record says `exception:
  "must_go"` passes G11 is the lead's decision. The record gives the minutes needed for it.
- **The steep cost is a trade-off,** not a free win (section 4). Watch the family's own value, and early ends on Full
  days.
- **Priya's Saturday at 114 min** appears in most v2 runs: an extra place is chosen by the trip's "what's wrong"
  measure. With steep it appears in one run of two.
- **Not changed:** the gate, the bench scripts, the data, the apps, `render.yaml` and CI.
