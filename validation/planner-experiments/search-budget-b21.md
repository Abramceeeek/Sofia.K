# Search budget for a deterministic plan (m401, Batch 21)

## Decision

**Use `solutions_per_s = 1000` for deterministic evaluation runs.** It is the only rate measured that meets the bar
(at least 95% of solves no worse than the 1 s wall-clock search, and a mean gap of 0 or below): 100% no worse, mean
gap -0.000263. **400 is the closest below it** (93.3% no worse, mean gap -0.000030, worst +0.2%) and costs
about 40% less time; use it where speed matters more than that last 2 points. 200 and below fall short (79% and under).

This is an evaluation setting. **Production's wall-clock limit is unchanged**: `solutions_per_s` is off by default,
and with it off the search parameters are exactly as before (tested). The lead wires the flag.

Cost of 1000: a median of 1.19 s per solve against 0.40 s for the wall-clock search (which splits its 1 s limit
between searches), so a deterministic run takes about three times as long as the wall-clock one.

## Method

`scripts/search_budget_curve.py` runs the 8 gate travellers (`london_gate.travellers()`) through the real API with
`dev_candidate`. Every routing solve of a trip is solved on the same model at each solution limit
N = round(rate x the planner's time limit in seconds) with a 30 s cap, then once exactly as production does (wall-clock
limit only), and that last answer is the one the trip goes on with. The gap is (objective at the rate - objective by
wall clock) / max(1, |wall objective|); the solver minimises, so a gap at or below 0 is as good or better.
150 solves had both a wall-clock plan and a plan at every rate (192 wall-clock solves in all; the rest found no plan,
for example a hard minimum the first-solution heuristic cannot meet, and are left out).

| rate (solutions/s) | solves | share no worse than wall | mean gap | worst gap | median s | total s |
|---|---|---|---|---|---|---|
| 25 | 150 | 46.7% | +0.000700 | +0.005193 | 0.033 | 6.0 |
| 50 | 150 | 53.3% | +0.000616 | +0.005193 | 0.047 | 10.4 |
| 100 | 150 | 66.0% | +0.000484 | +0.005193 | 0.092 | 21.7 |
| 200 | 150 | 79.3% | +0.000219 | +0.003582 | 0.197 | 43.9 |
| 400 | 150 | 93.3% | -0.000030 | +0.002034 | 0.462 | 89.8 |
| 1000 | 150 | 100.0% | -0.000263 | +0.000000 | 1.187 | 236.6 |
| wall clock | 192 | - | - | - | 0.401 | 75.0 |

Every gap is under 0.6% of the objective, so even the low rates give a nearly equal plan; the table says how often
they are equal or better, not how much worse they can be.

## Facts and caveats

- Code commit: `96f19f7` (planner, tests, script). Machine: 4 CPUs, OR-Tools 9.15.
- The wall-clock side was measured on a shared machine, one run per solve. Its plan depends on CPU load, which is the
  reason for this change, so the "share no worse" figures carry that noise: a quieter machine would give the wall
  clock more search, and the rates would look slightly worse against it.
- The seeded two-search split (0.8 / 0.2) becomes a split of the count; each rate was measured per solve as the planner
  asks it, so those are included.
- `DayPlan.search_capped` is True if a counted search ran into its safety cap (the larger of 10 s and 20 times the
  limit); a capped plan is not guaranteed to repeat. The tests' small days are never capped.
- The objective is the solver's own cost, not the person's utility; it ranks searches of one model, not plans of
  different models.

## As used in Batch 21 (the lead's note)

- **The gate ran at 400** (the flag's default): 93% of solves no worse than the 1 s search, at about the same time a solve. 1000 would take three times as long.
- **The panel ran at 100**, because 160 travellers in 12 arms at 400 would have taken about four hours. At 100, 66% of solves are no worse than the 1 s search and the mean gap is 0.05% of the solver's cost. Every arm had the same budget, so the differences between arms hold; the two leading arms were then run through the gate on the ordinary 1 s search (`report-b21.md`, Confirmation).
- **A search that finds no plan waits for its time cap** (10 to 20 s) instead of 1 s. One panel traveller hit it six times in each arm without `level_free` or `fill_fix` (after-9-Nov #113).
