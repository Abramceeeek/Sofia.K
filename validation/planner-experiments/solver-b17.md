# Batch 17, worker A: the solver at one second (m384)

**Decision: adopt `fast_search` behind its flag (off by default). It is a reliable improvement at production's 1 s limit.**
The London gate's failures fall from 14, 14, 14, 14, 15 and 14 (today's planner, six runs) to 10 in each of six runs,
in matched pairs on the same commit and inputs. All four search-time failures pass in every run. End-to-end latency
doesn't grow: the median is the same (10.4 s to 10.5 s a trip), and the P95 is lower (30.4 s to 25.4 s). The model is unchanged.
Every rule and every cost is the same; only the way it is handed to OR-Tools differs (proved route by route, below).
The catalogue isn't touched.

**Two things for Abram before the flag goes on:**

1. **Predicted enjoyment moves, by the planner's own objective.** Summed over the gate's eight trips, the person's own
   value rises from 1.06 to 1.73, but predicted enjoyment falls from 19.8 to 18.4. For six of the eight travellers,
   `fast_search` at 1 s gives exactly the trip that today's planner gives with a 4 s search. So for them the change is
   what the planner already chooses when its search finishes: less travel (within the travel budget), and fuller Full
   days. It is not a new trade-off. The exceptions are Sam (worse than the 4 s plan: own value −1.66 against −0.79)
   and the family (better: 1.71 against 1.06). Margaret's trip loses 0.31 of own value because a better Friday takes
   the National Gallery from her Saturday: the days are planned one after another (see "Next").
2. **Some gate passes depend on how deep the search goes, and the solver can't settle that.** With `fast_search` at
   4 s (a diagnostic only), three failures come back: friends' Friday G11, friends' Saturday G15 and Priya's Saturday
   G11. Two others pass: Sam's Saturday G11 and jonas+full G2b. G11's limit is a soft cost in the objective
   (TRAVEL_OVER_COST). A search that optimises the objective harder will sometimes pay it.

Code: `brain/src/brain/planner.py` (`_solve`, `_matrices`), `experiments.KNOWN`, `dayplan.Brief.fast_search`, and
`api.py` (the trip-days fill and plan-a-day; never the Test B pair). Tests: `brain/tests/test_planner_fast.py`.
Commits: `0e499fd` (the flag), `5d50bdb` (the travel look-ups and tests); the measurements ran on those commits.

## 1. The profile: the friends' trip at 1 s (where the time goes)

The friends' trip runs 11:00-21:00, Full, with four places a day, plus extra places and dinner. Production settings,
one request (`POST /v1/me/trips/days`); every `_solve` call is timed and its caller recorded (scratch script
`profile_friends.py`). Measured on `0e499fd` before the travel change; `5d50bdb` gives the same picture.

| | Today's search | `fast_search` (`5d50bdb`) |
|---|---|---|
| Request | 14.7 s | 11.6 s |
| Solver calls | 29 | 24 |
| Set-up per call (Python: travel matrix and model) | 0.07-0.18 s, 2.7 s in all | 1.4 s in all |
| Search | 11.2 s (every search runs to its limit) | 9.5 s (likewise) |
| First solution found at | 0.43 s median (89% of its limit) | 0.012 s median (3%) |
| Calls with no solution | 9 of 29 | 4 of 24 (the hard minimum, by design) |
| Python callbacks per search (median) | 18,700 (up to 280,000) | 0 |

**Why each call is made (today's search, one trip).** For each stop count (4 asked plus lunch makes 5, then extra
places up to 9 for a Full day), `personal_plan` solves the usual plan and the D113 nudged plan, the second at half
time. On a day with a fixed count, `plan_day` first tries the hard minimum. The minimum always fails at once (the
first-solution heuristic can't meet it), and the day is solved again without it.

Calls by step:
- 18 extra-place tries, at 0.5 s and 0.3 s;
- 4 hard-minimum solves, each 0.1 s of set-up thrown away;
- 4 retries without the minimum;
- 3 retries without the loved must-do (the Sky Garden). These came after a 0.3-0.5 s search found *no* first
  solution, so the loved place was dropped for lack of search time.

**The candidates.** Friday has 189 nodes: 37 places, 75 "lunch near X" slots and 75 "dinner near X" slots. Saturday
has 155.

**Where the 1 s goes.** Into the first solution, and it isn't the Python callbacks. The callbacks were the first
suspect, but matrices alone (callbacks removed) still took 0.39-0.42 s to the first solution. As a diagnostic only
(the plans are invalid), the same solves with the solver-level constraints removed found it in 0.008 s. The cost is
the rules added with `solver.Add`, which OR-Tools checks by full propagation for every insertion the
cheapest-insertion heuristic tries:
- the one-lunch and one-dinner sums over 75 slots each;
- 10 variant groups;
- about 380 "never straight after a far stop" arcs for the two rides;
- 97 ride-course pairs;
- the history, area, rest and lunch-first rules.

So the extra-place tries (0.5 s) were first solutions with no improvement, and the nudged tries (0.3 s) often found
nothing.

## 2. Changes tried, one at a time

| # | Change | Flag | Measured on | Result |
|---|---|---|---|---|
| 1 | **Encoding**: arc and time values as matrices, per-stop values as vectors; each "at most k of these" rule as a capacity dimension; each "never straight after" rule as an arc removed from the stop's domain; the ride-course pairs as one weighted dimension per ride | `fast_search` | 40 dumped friends' solves; then the gate's travellers, 3+3 matched pairs | First solution 0.45 s → 0.013 s. On every dumped solve the objective at the same limit is equal or better: the 0.5 s 6-stop try 762,456 → 762,234; the 7-stop try 763,521-763,949 → 760,781, with 8 stops instead of 7. Adopted, behind the flag. |
| 2 | First-solution strategy sweep (with matrices only) | none | 3 dumped solves | LOCAL_CHEAPEST_INSERTION: first solution at 0.35-0.38 s. GLOBAL_CHEAPEST_ARC: 0.03 s, but worse on the 0.5 s try (762,420 against 762,234). PATH_CHEAPEST_ARC and ALL_UNPERFORMED: no solution on a day with a must-do. Not pursued: #1 removes the cause and keeps today's strategy. |
| 3 | Warm start from the greedy seed (`seeded`, today only on days with the person's own time) | none | 2 dumped solves | The seed is rejected on a day with a must-do (the greedy route doesn't force it), and the search falls back. Without a must-do the first solution came at 0.002 s. Not pursued: after #1 the first solution takes 0.01 s anyway. |
| 4 | **Travel look-ups**: each distinct pair of points asked once per solve (lunch and dinner slots share their place's point: about 5,250 distinct pairs instead of 36,000 look-ups); `fast_search`'s arc costs memoised per (minutes, loved, far) | none (identical matrices, tested) | set-up of a dumped 189-candidate solve | Set-up per solve 0.155 → 0.066 s today; 0.25 → 0.08 s with `fast_search`. The plans can't change: the solver gets the same numbers, and set-up is outside its time limit. |
| 5 | Stop the search when it stalls (analysed, **not built**) | — | 24 `fast_search` solves of the friends' trip | 18 of 20 solves that find a solution reach their best within 0.07 s. Two improve late (at 0.31 s and 0.47 s). A 0.3 s stall rule would stop one of them 0.12 utility units short; a 0.05-0.2 s rule, two or three. See "Next". |

**Proof that #1 is the same model.** Both encodings of a day were built fresh, never searched (a search leaves bounds
behind). Each was asked to read the same routes, through OR-Tools' own `ReadAssignmentFromRoutes`. Both accepted the
same routes, at the same objective, for:
- 3,000 routes on five real friends' solves (236 of them feasible);
- 3,000 routes on the test day, which uses every rule the planner has;
- one route per rule broken.

These are the first three tests in `test_planner_fast.py`. A fourth checks that a `fast_search` day keeps every rule.
A fifth checks that the memoised travel matrices equal the values asked one by one.

## 3. Matched pairs at 1 s (the gate's checks, own value, enjoyment, latency)

`scripts/solver_budget_bench.py run --budget 1.0 --repeat 1`, today's planner and `fast_search` alternating, three
rounds each. Commit `5d50bdb`, data unchanged, `nice -n 5` on an otherwise quiet 4-core machine. Own value is the
person's own enjoyment less each journey's cost by their own weights (`PlanNotes.value`, as
`pipeline_shadow._capture_own_value`). Enjoyment is the predicted utility of the day's places. Both are summed over
the trip. The eight gate travellers; Priya's history-day request is left out, as `--gate-only`.

| Configuration | Failures per run | G2b | G11 | G12 | Own value (sum of 8 trips) | Enjoyment (sum) | Latency per trip, median / P95 / max | Same stops in all 3 runs |
|---|---|---|---|---|---|---|---|---|
| Today, 1 s | 14, 15, 14 | 8, 8, 8 | 6, 6, 6 | 0, 1, 0 | 1.06 | 19.79 | 10.4 / 30.4 / 30.7 s | 15 of 16 days |
| `fast_search`, 1 s | **10, 10, 10** | 6, 6, 6 | 4, 4, 4 | 0, 0, 0 | 1.73 | 18.37 | 10.5 / 25.4 / 25.8 s | 15 of 16 days |
| *Diagnostic:* today, 4 s | 10, 10 | 5, 5 | 5, 5 | 0, 0 | 1.95 | 19.12 | 37.2 / 54.0 s | — |
| *Diagnostic:* `fast_search`, 4 s | 11 | 4 | 6 | 0 (+1 G15) | −0.55 | 19.70 | 43.1 / 68.9 s | — |

The same pairs on `0e499fd`, before the travel look-up change: today 14, 14, 14 and `fast_search` 10, 10, 10. The
latency median then went from 10.6 to 11.1 s, which change #4 removed. The P95 went from 34.4 to 28.5 s.

**The four search-time failures (gate-diagnosis.md), failing runs out of 3 (B) / 3 (A):**

| Day-check | Today, 1 s | `fast_search`, 1 s | Today, 4 s |
|---|---|---|---|
| friends 2026-12-04 G11 | 3/3, 3/3 | **0/3, 0/3** | 0/2 |
| friends 2026-12-04 G12 | 1/3, 1/3 | **0/3, 0/3** | 0/2 |
| friends 2026-12-05 G2b | 3/3, 3/3 | **0/3, 0/3** | 0/2 |
| friends+relaxed 2026-12-05 G11 | 3/3, 2/3 | **0/3, 0/3** | 0/2 |

Of the intermittent ones:
- friends' Friday G2b went from 3/3 and 3/3 to 0/3 and 0/3;
- Sam's Saturday G2b went from 3/3 and 3/3 to 3/3 and 2/3;
- Sam's Saturday G11 went from 0/3 and 0/3 to 0/3 and 1/3 (it appeared in one run of pair A only).

The other failures are the same with both searches:
- the family's two G11;
- Jonas's G11;
- jonas+full's G11 and G2b;
- Priya's two G2b;
- friends+relaxed's two G2b (no seated break).

`fast_search` at 1 s has the same set of failing day-checks as today's planner at 4 s, except Sam's Saturday. That
day fails G2b with `fast_search` at 1 s, and G11 with today's planner at 4 s.

**By traveller** (pair B, mean of 3 runs: own value · enjoyment · places · minutes of travel, over the trip):

| Traveller | Today, 1 s | `fast_search`, 1 s | Today, 4 s |
|---|---|---|---|
| sam | −1.17 · 0.33 · 11 · 193 | −1.66 · −0.37 · 11 · 192 | −0.79 · 0.86 · 12 · 214 |
| priya | 4.54 · 6.94 · 13 · 277 | 4.86 · 7.20 · 13 · 285 | 4.86 · 7.20 · 13 · 285 |
| family | 0.46 · 4.48 · 8 · 198 | 1.71 · 5.06 · 9 · 207 (sd 0.25) | 1.06 · 4.59 · 8 · 184 |
| jonas | −0.45 · 1.00 · 3 · 87 | same | same |
| friends | −0.54 · 1.44 · 12 · 275 | −0.57 · 1.11 · 13 · 248 | −0.57 · 1.11 · 13 · 248 |
| margaret | 0.48 · 3.72 · 6 · 114 | 0.17 · 3.53 · 6 · 144 | 0.17 · 3.53 · 6 · 144 |
| jonas+full | −2.26 · −0.78 · 4 · 105 | same | same |
| friends+relaxed | 0.01 · 2.67 · 10 · 271 | −0.06 · 1.62 · 10 · 222 | −0.06 · 1.62 · 10 · 222 |

**Run-to-run spread.**
- With `fast_search`, every run scored 10 failures. Each traveller's own value had a standard deviation of 0, except
  the family's (0.25).
- With today's search, failures were 14-15 a run. The friends' own value varied (sd 0.03), and friends+relaxed's
  enjoyment varied in pair A (sd 0.45).

**Latency.** Median and P95 are per trip, end to end (the whole request), over 27 trips per configuration. Every
search still runs to its limit; `fast_search` makes fewer calls (17.9 against 19.3 a trip), because no try ends
without a solution and fewer extra-place tries are needed. Sam's trip, the P95, went from 30.5 to 25.8 s.

**With the other experiments** (the configuration Batch 16 measured: `history_v2`, `daylight`, `coffee`; same method,
three alternating rounds):

| Configuration | Failures per run | G2b | G11 | G12 | Own value (sum) | Enjoyment (sum) | Latency median / P95 |
|---|---|---|---|---|---|---|---|
| history_v2 + daylight + coffee | 12, 13, 12 | 5, 6, 6 | 6, 6, 6 | 1, 1, 0 | 4.17 | 22.53 | 10.4 / 30.3 s |
| + `fast_search` | **8, 8, 8** | 4, 4, 4 | 4, 4, 4 | 0, 0, 0 | 4.36 | 20.66 | 10.5 / 25.0 s |

The same four search-time day-checks pass in every run, and the friends' Friday G2b and G12 too. Priya's own value and
enjoyment are unchanged or up; the per-traveller pattern is otherwise as above.

**The London gate itself** (`BRAIN_PLANNER_EXPERIMENTS=fast_search scripts/london_gate.py 3`, all checks G1-G15
with G14's re-plan): **10, 10 and 10 failures** (G2b 6, G11 4 in each run), identical runs, against m383's 15, 14
and 14 for today's planner. Report: `gate-fast_search.md`. Raw runs: `data/b17-*.json.gz` (each day's stops, gate
failures, own value and enjoyment; `solver_budget_bench.py compare` reads them).

## 4. Risks

- **A different trip for most travellers.** Read section 3's per-traveller table with Abram's standard:
  - Friends' and friends+relaxed's enjoyment falls by 0.33 and 1.05 for less travel (27 and 49 minutes). Those
    trips are what today's planner gives at 4 s.
  - Sam's trip is worse on both measures.
  - Margaret's Saturday is weaker because Friday is better.
  - None of this breaks a hard rule.
- **Gate passes that depend on search depth** (Decision, point 2). The objective, not the solver, decides G11 when
  the search is deep enough.
- **Plan variety (D113) works more often on long days.** The second, half-time search for the nudged plan is now a
  real search.
  - Friends' trip: the nudged plan was kept for 7 of 10 plans with `fast_search`, against 3 of 11 today. Today's
    0.3 s search found no nudged plan for 3 of 11.
  - Sam's and Margaret's rates are unchanged (10 of 22 against 13 of 28; 3 of 3).
  - Each kept plan loses at most D113's tolerance by the person's own weights. This is the design working, not a new
    rule, but it is part of why enjoyment moves.
- **The hard minimum still fails at once.** 4 calls a friends' trip, ~0.07 s each of set-up. Harmless, but it is
  wasted work.
- **Domain removal** (`NextVar.RemoveValue`) is permanent on the model. Each `_solve` builds a fresh model, and the
  peak-end loop (off) builds one per final stop, so nothing leaks between solves.

## 5. Next (recommended, in order)

1. **Final evaluation with `fast_search` in the strongest configuration** (m384's three gate runs). The pair above
   shows it composes with the other experiments.
2. **Make the gate's hard checks hard in the model, or calibrate the soft costs**, so a deeper search can't fail them.
   The candidate is G11's 20-minute allowance: a capacity on the Travel dimension at budget + 20, with the soft cost
   kept below it. `fast_search` makes this cheap to try, because a capacity is checked natively. Measure it at 1 s
   and at 4 s.
3. **Sam's Saturday and the trip-level choice.** The tries pick the least-excess plan day by day. Two options, for
   Abram's standard ("Never make days longer simply by adding weaker recommendations", m374):
   - apply m374's enjoyment guard to the extra-place tries;
   - plan the trip's days jointly for the scarce top cards (Margaret's National Gallery).

   This is product logic, not solver work.
4. **Latency, if wanted:** stop a `fast_search` solve after 0.3 s without improvement, within the same 1 s limit.
   Expected to cut most of the search time; it would cost 0.12 utility units on 1 of 20 friends' solves. Measure it
   as its own flag, in matched pairs, before any use.

## Hours

About 1.4 h of the 4 h timebox (22:32-23:55 by the clock): profile 0.3 h; change #1 and its proof 0.4 h; the
look-ups and tests 0.2 h; measurement and report 0.6 h. The measurement was 21 bench runs, the 4 s references and
3 gate runs, one at a time, about 70 min of machine time, overlapped with analysis. Stopped well inside the
timebox: the remaining ideas (section 5) change product logic or trade quality for latency, and need Abram's call or
their own measured flag.

Full Brain suite on the final commit: 839 passed, 1 skipped (the café quote check that needs the uncommitted page
cache, as in m383; worker B owns its fixture). Targeted: `test_planner.py`, `test_planner_fixes.py`,
`test_experiments.py` and `test_planner_fast.py` pass.
