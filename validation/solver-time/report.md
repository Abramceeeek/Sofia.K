# Adaptive search time: measurement and result (batch 11, m371–m372; 29 Nov 2026)

**Abram (m371):** "Approve adaptive solver time, with strict limits and measurement… Ensure the additional time is spent only where it has a measurable benefit." "Do not increase the search time for every user without evidence that it is necessary."

**Result:** the app keeps the usual 1 s search for every stretch of a trip day. A stretch is searched once more, at 2 s, only when all of these hold:
- its plan still has **30+ minutes wrong** (an early end past 45 min, avoidable waiting, travel past the pace's budget);
- **the problem is the route, not the day:** an early end of 30 min or less;
- the search is complex (places to sequence × log2(candidates) ≥ 20, or two or more side constraints).

The longer search's plan is kept only if it lowers what's wrong **and** adds no route defect the usual plan didn't have. A request stops escalating after 45 s. **3 s is not a step:** it never improved on 2 s. Implemented in `brain/src/brain/searchtime.py`; `BRAIN_PLANNER_ADAPTIVE=0` turns it off.

## Method

- **The bench:** `brain/scripts/solver_budget_bench.py`. Every London gate traveller's trip (8 travellers, 16 days) goes through the real API (`POST /v1/me/trips/days`), 3 repeats, a fresh app each time, identical inputs.
- **Recorded:**
  - end-to-end latency;
  - every solver call (candidates, constraints, budget, runtime, stops);
  - the gate's checks;
  - each day's places, the person's own predicted utility (from the stored plans) and the time left at the end;
  - for the adaptive runs, each stretch's signals, steps and outcome (`brain.searchtime`, counts only).
- **The machine:** this container, 4 cores, nothing else running. **Latency on Render's free tier will differ:** search time is wall-clock bound, but everything around it is slower there.
- **Raw data:** `data/*.json.gz`.

## 1. Fixed budgets: 1, 2 and 3 s

| Budget (commit) | Latency per trip: median / p95 | Gate failures per repeat | G2b | G11 | G12 | Places a day | Same stops every repeat |
|---|---|---|---|---|---|---|---|
| 1 s (`51bcaf4`)\* | 10.5 / 34.0 s | 13.3 | 7.0 | 5.7 | 0.7 | 4.19 | 14 of 16 days |
| 2 s (`51bcaf4`) | 19.0 / 31.9 s | 10.0 | 4.0 | 6.0 | 0.0 | 4.31 | 16 of 16 |
| 3 s (`51bcaf4`) | 28.0 / 45.1 s | 10.7 | 4.0 | 5.7 | 1.0 | 4.31 | 15 of 16 |
| **1 s (`7d39fb8`), the baseline** | **10.1 / 17.6 s** | **13.3** | 5.0 | 7.7 | 0.7 | 4.27 | 14 of 16 |

\* **The first 1 s run is unreliable for latency.** It gave Sam 34 s and 56 solver calls. Run again alone, at that same commit and at the final one, Sam's trip takes 17.6 s and 30 calls, call for call identical (`count11.py`, kept in the session's scratchpad). Something else was using the machine during that first run, so the 1 s baseline is the run at `7d39fb8`.

**What more time changed:**
- **Only the friends traveller.** Their failures went from 3.3–3.7 to 0 at 2 s, the batch 10 finding.
- **Every other traveller's failures were the same at 1, 2 and 3 s,** so those are not search problems.
- **3 s matched 2 s** and cost 9 s more a trip.

## 2. The probe: which stretches gain from more time?

Every stretch with 15+ minutes wrong was searched again at 2 s, and then 3 s (2 repeats, `data/probe.json.gz`):

| The stretch's shortfall | Escalations | Gains |
|---|---|---|
| Mostly the route (an early end of 30 min or less) | 5 | **3** |
| An early end over 30 min | 18 | **0** |
| The 3 s step, after a gain at 2 s | 2 | 0 (28 s each) |

**A day that ends an hour early lacks places that fit it, and more search doesn't create them:**
- Margaret and Alan: 60–130 min early;
- Jonas: 115;
- Priya and Dan: 62–72;
- the friends on a Relaxed day: 70.

That is catalogue work (`research/launch/programme.md` §1.5), not search time.

## 3. Adaptive, and the two corrections the measurement forced

| Adaptive (commit) | Latency: median / p95 | Gate failures | Friends | Family | Escalations per repeat | Kept |
|---|---|---|---|---|---|---|
| First rule: 15+ min, route only (`7d39fb8`) | 10.1 / 33.1 s | 11.0 | 0 | **3** | Sam, the family, the friends | the family's and the friends' |
| **Final rule (`ae94d33`)** | **10.2 / 33.1 s** | **10.0** (G2b 4.0, G11 6.0, G12 0) | **0** | **2** | the family and the friends | **the friends' only**; the family's is rejected as a route defect, every time |

**The two corrections:**
1. **The family's longer search** cut what was wrong with their second day from 54 to 29 minutes. But it put the Millennium Bridge on the Uber Boat's own course the same day (G12), so their failures rose from 2 to 3.
   - The solver's own ride-course rule reads a stop's end point; the gate reads its pin.
   - **An escalated plan is now kept only if it adds no route defect, judged as the gate judges it** (`dayplan.on_ride_course`).
   - **Proposed, not done:** align the solver's rule with the gate's, so no search finds such a day. That changes plans at every budget, so it's Abram's call.
2. **Sam's travel 23 minutes over budget never gained,** in 8 tries over three runs. The 34 minutes (the friends) and 54 (the family) did. So searching again now needs 30+ minutes wrong.
   - **This threshold was set on these 8 travellers,** so it may not hold on real plans.
   - The logs record every stretch's signals and outcome, so it can be checked once real trips are planned.

## 4. What it costs and where

**Against the 1 s baseline at the same code** (`7d39fb8` and `ae94d33` differ only in the escalation rule; 3 repeats each):

| | 1 s | Adaptive (final) |
|---|---|---|
| Latency per trip: median / p95 | 10.1 / 17.6 s | 10.2 / 33.1 s |
| Gate failures per repeat | 13.3 | **10.0** |
| G2b / G11 / G12 | 5.0 / 7.7 / 0.7 | 4.0 / 6.0 / 0 |
| Places a day | 4.27 | 4.31 |
| The person's own predicted utility, summed over a day (mean) | 1.31 | 1.25 |
| Same stops in every repeat | 14 of 16 days | 16 of 16 |
| Stretches searched again, per repeat | — | 2 of 16 |

**Where the extra time goes, per trip:**
- **The friends (+9 s):** kept every time. Their failures go from 3.3 to 0, and their days end 17 and 9 min before the end instead of 61 and 46, with one more place.
  - **But their own predicted utility over the two days falls** from 1.44 to 1.11: the place that fills the day is a weaker match.
  - Abram's Full-day rule ("make the most of the available day", m346) is what the gate checks. Whether the trade is right for them is something a real rating will show, not this bench.
- **The family (+18.7 s):** spent, and rejected every time.
  - The longer search finds a fuller day, but with a stop on the boat's course (§3).
  - **This is the p95 cost** (17.6 → 33.1 s).
  - Aligning the solver's ride-course rule with the gate's (proposed) would turn it into a kept gain or remove it. Until then it's 18.7 s with no benefit, inside the apps' 90 s wait.
- **The other six travellers: +0 s.** They aren't searched again.

**Verdict:**
- **On.** It removes the friends' failures, makes the plans stable across repeats, and leaves the median unchanged.
- **The tail costs 15 s, and that is the family's rejected search.**
- **Abram's options:**
  1. keep it on as built;
  2. approve aligning the ride-course rule, about 1 h plus a gate re-run;
  3. switch it off (`BRAIN_PLANNER_ADAPTIVE=0`).

  Claude's recommendation: 2, then 1.

## 5. Strict limits, as built

- **The usual search is unchanged** for every stretch, and for every other endpoint (single day plans, Test B).
- **At most one escalation per stretch,** at 2× the usual time, never more than **2 s** a search (`MAX_SEARCH_S`).
- **A request stops escalating after 45 s.** The apps wait 90 s (`BrainClient`).
- **Complexity is never the candidate count alone:**
  - what is wrong (route against early end);
  - how much;
  - the places to sequence;
  - the side constraints (a must-do, own time, a travel budget, fixed-time places);
  - the stretch's length;
  - and the candidates.
- **Category-wide bans were not restored,** and the gate is unchanged.

## 6. Batch 12 (m374): the ride-course fix, two new rules, and adaptive switched off

**Abram (batch 12):**
- "Keep the experimental behaviour isolated until the measurements justify enabling it."
- "Never make days longer simply by adding weaker recommendations."

**So, at `f29265e`:**
- **The solver's ride-course rule reads a stop's start as well as its end** (`planner.on_course`), so the solver and the gate now agree. `tests/test_ride_course.py` fails under the old rule.
- **A longer search's plan is also not kept if it lowers the stretch's predicted enjoyment.**
- **Adaptive search is off by default** (`BRAIN_PLANNER_ADAPTIVE=1` turns it on).

| At `f29265e`, 3 repeats each | Latency: median / p95 | Gate failures per repeat (G2b / G11 / G12) | Predicted utility a day | Places a day |
|---|---|---|---|---|
| Fixed 1 s (the default now) | 10.2 / 17.8 s | 13.3 (5.3 / 7.7 / 0.3) | 1.314 | 4.25 |
| Adaptive on | 10.2 / 33.1 s | 13.3 (5.3 / 7.7 / 0.3) | 1.319 | 4.25 |

**What the escalations did:**
- **The family's** is now kept: their second day is 54 → 22 minutes wrong, with no defect, because the solver itself now avoids the boat's course. But no gate check changes, and it costs 18.6 s.
- **The friends'** is rejected: its extra place lowers their predicted enjoyment, the weaker-place case Abram ruled out.

**Verdict: the measurements don't justify enabling it.**
- No gate gain, utility within noise, and 15 s more at p95.
- It stays built, tested and off. The logs and the bench can re-measure it if the catalogue changes.
- **The gate's remaining failures aren't search time** (`validation/gate-diagnosis/summary.md`).
