# Batch 18, worker C: why a higher total left travellers worse, and how every benchmark reports each person (m389)

**Decision (for Abram):**
- **Never accept a planner change on a summed score.** In Batch 17 the sum rose by 2.78, but without Priya's gain it
  fell by 0.52. Every benchmark now reports each traveller (`brain/scripts/traveller_report.py`, built and tested;
  section 3).
- **Acceptance rule (proposed):** a change passes only if no traveller is worse beyond the "unchanged" threshold
  under both valuations of free time (section 3). A loss you've seen, named and accepted is the one exception.
- **The losses have three causes in the code**, in order of size (section 1):
  1. **The day is filled by the fewest "minutes wrong", and own value is never checked.** The solver also gives each
     extra place a fixed credit (1.75 on a Full day). This is 73% of what the five travellers lost.
  2. **Days are planned one after another.** A better Friday takes Saturday's best place (Margaret). 19%.
  3. **The travel target's soft cost**, which own value doesn't count. This one is deliberate. 7%.

  The popularity nudge and the history rules are not causes.
- **Your decision is needed:** what is an hour of unplanned time worth on a Full, Balanced and Relaxed day?
  - Own value treats free time as zero, which is a chance of Good of about 0.68. The solver treats it as its floor
    (a chance of Good of 0.50) less a bonus.
  - Two of the three travellers who are clearly worse, Sam and jonas+full, become better if free time is valued at
    the floor.
  - So whether a Full day should be filled with weaker places is a product choice. Own value can't settle it.
- **Recommended planner changes** (not built: this review changes no planner code). About 8 h in all (section 5):
  - choose each day's plan by own value plus that free-time value, within the gate's limits;
  - credit extra places in the solver at the same value;
  - plan a trip's scarce top places across its days.
- **Recommended evaluation changes:**
  - add an A/A run;
  - add a deterministic quality mode;
  - add a panel of synthetic travellers whose tastes are hidden from ODYS.
  - The eight gate travellers stay as regression cases. They can't accept or reject a change on individual outcomes
    (section 4).

**Everything here is synthetic.** It is ODYS's model scoring ODYS's plans for invented people. Own value is in model
units, never pounds.

## 1. The decomposition

### 1.1 Method
- **Each person's predicted enjoyment of every card on every trip day** came from the real planning code, with the
  solver replaced by a stub that records its inputs and searches nothing (`traveller_report.py utilities`, seconds).
  - It is the same for every configuration: the capture with the strongest configuration's flags equals the one
    with none, on all 1,055 card-day values.
  - It reproduces every recorded day, on 592 traveller-days across the 14 Batch 17 bundles in `data/b17-*.json.gz`
    (scratch check, not committed). Both `utility` and `own_value` match within 0.0015, which is rounding.
  - So each term below is recomputed exactly for the fixed stop sequences in the data, with no solver search.
- **Why a day was chosen** needs the plans the request tried and didn't keep, which the run files don't hold. So I
  made one instrumented run of each configuration:
  - today's planner and the strongest configuration;
  - commit `498861e`, whose planner code and data equal `016825d`'s;
  - 1 s a search, `nice -n 10`;
  - each `personal_plan` try logged (stop count, own value, D113 usual and nudged solves) by a scratch wrapper.
  - **Indicative only.** The strongest run reproduced the bundle's plans on 16 of 16 days; today's run, 13 of 16
    (section 4).

### 1.2 Which flag moved whom
Mean of three runs; own value is summed over the trip. `report-b17.md` rounds Sam's, jonas+full's, the friends' and
the family's changes to −0.81, −0.37, −0.04 and +1.08, from rounded means.
- **fast_search:** `b17-1s-fast_search` − `b17-1s-none` (worker A's runs, `5d50bdb`).
- **The other flags:** the strongest configuration without `full_discovery`, minus `b17-1s-fast_search`. These are
  history v2, daylight, meal_route and travel_said.
- **full_discovery:** the strongest configuration minus the same without `full_discovery`. All three bundles are
  `b17-final-eval-*`.
- **meal_route:** changes no trip, except the family's (+0.18, inside its run-to-run sd of 0.30).
- **The friends' −0.05** includes −0.02 between two sessions of today's planner (`b17-final-eval-base` against
  `b17-1s-none`), so the three flag columns don't quite add up for them.

| Traveller (day feel) | Today | Strongest | Change | fast_search | history v2 and the rest | full_discovery |
|---|---|---|---|---|---|---|
| Sam (Full) | −1.17 | −1.98 | **−0.80** | −0.49 | 0 | −0.32 |
| Priya (Balanced) | 4.54 | 7.84 | +3.30 | +0.32 | +2.98 | 0 |
| The family (Balanced) | 0.46 | 1.54 | +1.07 | +1.25 | −0.17 | 0 |
| Jonas (Relaxed) | −0.45 | −0.45 | 0 | 0 | 0 | 0 |
| The friends (Full) | −0.53 | −0.57 | −0.05 | −0.03 | 0 | 0 |
| Margaret (Relaxed) | 0.48 | 0.17 | **−0.31** | −0.31 | 0 | 0 |
| jonas+full (Full) | −2.26 | −2.63 | **−0.36** | 0 | 0 | −0.36 |
| friends+relaxed (Relaxed) | 0.01 | −0.06 | −0.07 | −0.07 | 0 | 0 |

### 1.3 The causes, ranked (the five travellers lost 1.59 in all)

| # | Mechanism, in the code | Travellers and days (own value) | Share |
|---|---|---|---|
| 1 | **Filling by minutes, with a per-place credit.** `api.trip_days` → `fill.tries`/`one` tries more places while a day still has "excess" and keeps the plan with the least excess (minutes ending more than 45 min early, plus avoidable waits, plus travel minutes over the pace's target). Own value is never looked at. `planner._solve` prizes each place at u − floor (+0.75) plus `EXTRA_BONUS_BY_FEEL` on extra tries (Full +1.0, Balanced +0.5). | **Sam's Friday −0.57**: fast_search finds a sixth place; Hunterian (u −0.19) gives way to Leadenhall Market (−0.57) and the British Library (−0.32). **Sam's Saturday −0.32**: full_discovery, 5 → 8 places, adding chances of Good 0.51-0.70; fast_search had already raised the day by +0.08. **jonas+full −0.36**: full_discovery adds the King's Cross canal (chance of Good 0.60) and ends the day on time. | −1.17, 73% |
| 2 | **Days planned in order** (`used` in `api.trip_days`). Each day takes the best it can; a later day gets what is left. | **Margaret −0.31**: a better Friday (National Gallery and Tate Modern, +0.20) leaves Saturday the Hunterian (u 0.56) instead of the National Gallery (0.88), −0.50. Her Friday and Saturday together: 2.81 today, 2.50 strongest. **The friends**: Friday −0.58, with St Dunstan and Alderman Stairs moved to Saturday, +0.52. | −0.31, 19% |
| 3 | **The travel target's soft cost.** `TRAVEL_OVER_COST`: 5 solver units a minute, 0.30 a utility hour. The solver pays it; own value doesn't count it. | **friends+relaxed −0.07**: the Greenwich Peninsula walk (u 0.77, a 42-min journey) gives way to an Embankment park break (u −0.28). The day's journeys fall from 156 to 107 min and G11 passes. **The friends' Friday**: 152 → 119 min, G11 passes. The friends' net −0.05 is counted here. | −0.12, 7% |
| — | **The popularity nudge (D113)**, `dayplan.personal_plan`, `NUDGE_CAP` 0.10 | Instrumented runs, the final day plans: nudged on 9 of 16 days today and 11 of 16 strongest. Own value lost against that try's usual plan: 0.14 and 0.16 over all eight trips. Gained where the half-time nudged search found the better plan: 0.45 and 2.09. | not a cause |
| — | **History rules** (D127 cap; `history_v2`) | No traveller loses. Priya's +2.98 is history v2 lifting her cap. Under today's cap her extra places are weaker non-history ones: her fill effect is −1.22 today and +1.81 with v2 (section 2). | the gain |

**What filling costs, day by day.** From the instrumented strongest run.
- "Asked" is the plan at the person's own number of places. "Chosen" is the day kept.
- Minutes are those past the 45-min early-end allowance, plus those over the travel target. Waits are not included:
  they need the day's times.

| Traveller, day | Asked: places, own value, minutes | Chosen: places, own value, minutes | Own value given up |
|---|---|---|---|
| Sam, Fri | 4, −0.02, 133 + 0 | 6, −1.39, 6 + 13 | **−1.37** |
| Sam, Sat | 4, +1.00, 162 + 0 | 8, −0.58, 0 + 11 | **−1.58** |
| jonas+full, Fri | 3, −0.45, 177 + 27 | 5, −2.63, 0 + 58 | **−2.18** |
| The friends, Fri | 5, −0.21, 75 + 0 | 7, −0.97, 0 + 0 | −0.76 |
| The friends, Sat | 5, +0.60, 75 + 0 | 6, +0.39, 0 + 9 | −0.21 |
| The family, Fri | 3, +1.93, 117 + 27 | 5, +1.98, 8 + 54 | +0.05 |
| The family, Sat | 3, −0.21, 42 + 26 | 4, −0.62, 0 + 22 | −0.41 |
| Priya, Fri | 3, +2.71, 180 + 0 | 5, +3.82, 38 + 0 | +1.11 |
| Priya, Sat | 3, +2.07, 113 + 0 | 5, +2.67, 20 + 11 | +0.60 |
| Priya, Sun | 3, +1.25, 93 + 0 | 5, +1.35, 0 + 16 | +0.10 |

Places are card stops; a food card at lunch counts.

**The cost of filling, for the whole trip:**

| Traveller | Today's planner | Strongest configuration |
|---|---|---|
| Sam | −1.54 | −2.95 |
| jonas+full | −1.81 | −2.18 |
| The friends | −0.51 | −0.97 |
| The family | −1.04 | −0.36 |
| Priya | −1.22 | +1.81 |

**How the minutes are valued:**
- **The day choice** treats minutes wrong lexicographically. Sam's Friday gave up 1.37 of own value to remove 114
  minutes: 0.72 an hour, and no limit on the price.
- **The solver** prices a minute of waiting or travel over the target at 0.30 an hour.
- **Own value** prices those minutes at nothing.

The three parts of one planner disagree on what time is worth.

### 1.4 What the solver counts that own value doesn't
Own value is `PlanNotes.value`: Σ u − Σ journey cost.

| Term | Solver (`planner._solve`) | Own value | Size |
|---|---|---|---|
| Each place | u − floor, floor −0.75 | u | +0.75 a place (for scale only: about £30 at the population's 0.25 per £10) |
| Each place on an extra try | + `EXTRA_BONUS_BY_FEEL` (`api.py`) | — | Full +1.0, so 1.75 a place in all (about £70); Balanced 1.25 |
| Lunch | + `LUNCH_BONUS` 5 | a slot 0; a food card its u | the same in every plan with lunch |
| Waiting, travel over target | 5 solver units a minute each (`WAIT_COST`, `TRAVEL_OVER_COST`) | — | 0.30 an hour |
| Setting off late, journey minutes | 1 solver unit a minute (tie-breaks) | — | 0.06 an hour |
| A loved must-do | mandatory, no prize | its u; its journey at the base cost | — |
| D113 nudge | u − 3 × share, on a second solve at half time | kept if within 0.10 | — |

**Three selection steps never look at own value:**
- **The day choice:** least excess.
- **The money loop** (`personal_day`): ranks by lunch kept, then within budget, then cheaper.
- **The m353 re-plan:** accepted if excess grows by no more than `BACK_EXCESS_MAX` (45 min).

Only the nudge has an own-value guard. m374's enjoyment guard applies to the adaptive search, which is off.

**What this means.**
- On a Full day, the solver adds a place whenever its u − journey cost is above −1.75. That is any place above the
  floor with a short walk.
- The day choice then keeps the fuller day whenever it ends nearer the end time.
- Better search makes this stronger, not weaker: `fast_search` at 4 s scores −0.55 summed against today's 1.06 at
  1 s (`b17-4s-fast_search`, one run). Four travellers are worse there: the family −1.06, the friends −0.41, Sam −0.39
  and Margaret −0.31.
- Optimising the objective harder moves the plans away from own value where the two disagree. **That is the
  definition of a proxy target**, and the fix is to make the objective say what is wanted (section 5).

## 2. Bias check: does the planner favour some travellers?

Day 1's cards and the eight travellers' answers, from the utilities capture and `GET /v1/me/weights`. "Fill effect"
is the own value of the chosen days less that of the asked-count plans, from the instrumented runs.

| Traveller | Feel | Loved / didn't enjoy | Cards with u > 0 | Cards ≥ strong bar (0.65) | Mean u of best 10 | Σ\|personal − population\| (tastes) | History interest | Change, strongest | Fill effect, today / strongest |
|---|---|---|---|---|---|---|---|---|---|
| Sam | Full | 3 / 1 | 10 of 69 | 17 | 0.31 | 3.42 | no | −0.80 | −1.54 / −2.95 |
| Priya | Balanced | 3 / 2 | 31 of 70 | 34 | 1.15 | 5.50 | yes | +3.30 | −1.22 / +1.81 |
| The family | Balanced | 3 / 1 | 25 of 68 | 27 | 0.91 | 3.46 | no | +1.07 | −1.04 / −0.36 |
| Jonas | Relaxed | 3 / 2 | 13 of 66 | 14 | 0.21 | 4.57 | no | 0 | 0 / 0 |
| The friends | Full | 4 / 1 | 10 of 69 | 13 | 0.41 | 3.57 | no | −0.05 | −0.51 / −0.97 |
| Margaret | Relaxed | 3 / 2 | 31 of 67 | 34 | 0.92 | 5.47 | yes | −0.31 | 0 / 0 |
| jonas+full | Full | 3 / 2 | 13 of 66 | 14 | 0.21 | 4.57 | no | −0.36 | −1.81 / −2.18 |
| friends+relaxed | Relaxed | 4 / 1 | 10 of 69 | 13 | 0.41 | 3.57 | no | −0.07 | 0 / 0 |

**What the data show:**
- **The gains go to the travellers with the most high-scoring places.**
  - Priya and the family have the most high-scoring opportunities: 31 and 25 cards above own value's zero.
  - Every change that lets a day hold more places raises their own value and lowers it for Sam, the friends and
    Jonas (10-13 such cards). The changes are fast_search finding fuller days, full_discovery and history v2's
    higher cap.
  - The mechanism is section 1's: each added place counts its u, and a low-opportunity traveller's next places
    have u < 0.
  - So the planner doesn't prefer "strong-signal" people by design. But a summed score systematically rewards
    changes that help the travellers with many good options, at the expense of those with few.
- **History interest has two sides.**
  - Today's D127 cap pushes Priya's extra places to weaker non-history ones (fill −1.22). v2 reverses that (+1.81).
  - A rule written for the average traveller costs the person whose interest it caps.
- **Loved swipes don't vary enough to test:** three for everyone, four for the friends.
- **The rank correlations of the fill effect are descriptive only.**
  - Against cards with u > 0: 0.48. Against the best-10 mean: 0.50. Against the size of personal weights: 0.60.
  - Eight rows, six distinct people. No test is meaningful here.

**Limits:**
- Day feel is confounded with opportunity: all three Full trips belong to low-opportunity people, and both Balanced
  trips to high-opportunity ones.
- Two pairs are the same person with another day feel.
- Everyone has one date (Friday 4 Dec), one start (Charing Cross) and no weather.
- With these eight it is impossible to tell "Full days lose" from "people with few good options lose". The pairs
  hint at both. Jonas's Relaxed day is −0.45 and his Full day −2.26 (today). The friends' Relaxed trip is 0.01
  against −0.53.

**What would settle it:**
- **A panel of 100-200 synthetic people.** `scripts/preference_truth.py`'s travellers carry tastes hidden from ODYS
  and import nothing from the Brain.
- **Each planned at all three day feels**, on several dates and starts.
- **Their changes regressed** on the opportunity measures above, with day feel and pace as factors. Report the
  share worse by quartile of opportunity.
- **Then real ratings:** Test B's per-person "fits me", and each day's "worth what you spent" and "do this day
  again".

## 3. The reporting standard (every benchmark)

`traveller_report.py` prints all of this as markdown, per traveller and overall, with run-to-run spread. Fields a
file lacks show "n/a"; they are never guessed.

| Measure | Definition | Data it needs |
|---|---|---|
| **Total own value** | Sum over the travellers, per run (mean and sd). Shown, never decisive. | `own_value` per day |
| **Per-traveller change** | Mean over runs of B − mean over runs of A, summed over the trip | the same |
| **Unchanged** | \|change\| ≤ the larger of: **0.10 a planned day** (D113's `NUDGE_CAP`, a near tie by ODYS's own rule); **2 standard errors**, √(s²_A/n_A + s²_B/n_B), from each traveller's own run-to-run spread | ≥ 2 runs a configuration |
| **Improved / unchanged / worse** | Counts of verdicts; plus mean and median per-traveller change, and the sum without the largest gain | — |
| **Runs agree** | Every B run on the same side of every A run | — |
| **Worst individual change** | The lowest per-traveller change, with "runs agree" | — |
| **Δ at floor zero** | The same change with each place counting u − floor (free time at the floor). **Zero-dependent** when its sign differs from a non-unchanged verdict. | `places` per day |
| **Extra money, extra travel** | Σ change in money per adult; Σ change in journey minutes; also places and minutes left at the end | `money_gbp`, `travel_min` |
| **Added places, weak additions** | A place in B's usual trip (the most frequent over runs) and not A's; a place moved to another day isn't added. **Weak:** chance of Good < 0.65 (`EXTRA_MIN_P`, the strong-match bar), or a match class of low confidence, poor match or not suitable. "Unknown" when neither is known. | per-stop predicted enjoyment or chance of Good (`stops_detail` or `pred`; else `--utilities`); a per-stop match class (not recorded yet) |
| **Route defects** | G12 per run and per traveller | `fails` |
| **Travel budget** | Days over the target; minutes over the target; days over the hard limit (and G11) | the lead's `travel_budget` record; without it, the pace's target and target + 20 min (G11's allowance), marked "derived" |
| **Money budget** | Money per adult; a hard money-budget breach, if the gate reports one (the solver treats the budget as hard) | `money_gbp`; a gate check |
| **Gate failures** | Per run, all checks | `fails` |

**Usage** (from `brain/`):

```
python scripts/traveller_report.py utilities --out /tmp/u.json        # optional; no search, a few seconds
python scripts/traveller_report.py report \
  --config today ../validation/planner-experiments/data/b17-final-eval-base.json.gz \
  --config strongest "../validation/planner-experiments/data/b17-final-eval-daylight+fast_search+full_discovery+history_v2+meal_route+travel_said.json.gz" \
  --utilities /tmp/u.json --out report.md
```

- `--config NAME FILES...` accepts bundles or `bench-TAG-CFG-rN.json` globs.
- `--baseline` defaults to the first configuration.
- `--per-day` and `--k` set the threshold.
- Tests: `tests/test_traveller_report.py` (4, on a synthetic fixture).

**Batch 17 under the standard** (strongest against today, `b17-final-eval-*`):

| Measure | Result |
|---|---|
| Improved / unchanged / worse | **2 / 3 / 3**: Priya and the family better; Sam, Margaret and jonas+full worse. Sam and jonas+full are zero-dependent. |
| Unchanged within the threshold | the friends (−0.05 within 0.20) and friends+relaxed (−0.07) |
| Mean / median change | +0.35 / −0.06 |
| Sum of changes | +2.78, but **−0.52 without the largest gain** |
| Worst individual change | Sam −0.80, runs agree |
| Extra money / journeys / places | +£21 an adult / −8 min / +8 |
| Places added | 18, of which **10 weak** (Sam 5 of 6) |
| Travel | Over-target minutes: 225-242 a run (today 242-251). Days over the hard limit: 4 (today 6). |
| G12 | 0, 0, 0 (today 0, 1, 1) |

Only Margaret's loss is robust to how free time is valued, and it is the order the days are planned in.

## 4. Method review of the final evaluation (three alternating runs at 1 s)

- **Within-session spread understates the noise.**
  - Six of eight travellers had a run-to-run sd of 0 in the final evaluation.
  - **An A/A comparison** of today's planner in two sessions (final evaluation against the `meal_route` session,
    `b17-final-meal-base`; same code) calls **Priya "improved" by +0.32 with every run agreeing**. That is a false
    positive. The same comparison moves Sam −1.17 → −1.30 (sd 0.44) and the friends −0.53 → −0.71 (sd 0.68).
  - My instrumented run of today's planner (`nice -n 10`) gave Sam −0.79 and differed on 3 of 16 days.
  - The 1 s limit is wall-clock time, so the plans depend on how busy the machine is. `fast_search` is steadier: my
    run of it reproduced 16 of 16 days.
- **Calling a change real for one traveller:**
  - beyond the threshold;
  - every run agrees;
  - it holds in a second session, or in a deterministic mode;
  - the verdict is reported at both zeros.
  - A one-session "worse" below about 0.4 should be read as "possibly worse" until it replicates.
- **Eight travellers can't accept a planner-wide change on individual outcomes.**
  - They are six people, on one date and one start.
  - With no real effect, 5 or more of 8 come out "worse" by chance 36% of the time (a sign test).
  - They are the right regression cases for defects (G1-G15), not a sample of travellers.
- **What to add:**
  1. **An A/A configuration in every benchmark.** Today's planner twice, interleaved; its per-traveller differences
     are the noise floor.
  2. **A deterministic quality mode.** The search stops after a fixed number of solutions, not a wall-clock limit, so
     A/B quality differences aren't machine load. Wall-clock runs stay for latency.
  3. **The hidden-taste panel** (section 2).
     - Planned through `POST /v1/me/trips/days`.
     - Scored by the hidden enjoyment as well as own value, so the benchmark isn't ODYS's model judging ODYS's plans.
     - Report the share worse, the worst 5% and the median.
  4. **Record each day's tries in `bench_quality.py`:** the count, own value, excess and nudge for each. Then the
     cost of filling is reported, not inferred.
  5. **Per-stop predicted enjoyment, chance of Good and match class** in the run files (the lead is adding the
     first two). Then weak additions are counted without the utilities capture.

## 5. Recommendations

Claude's hours; Abram's time is the decision in point 1.

**The planner objective:**
1. **Your decision: the value of free time by day feel** (about 15 min). For example:
   - Relaxed: an hour free is worth a strong match;
   - Balanced: the 0.5 chance-of-Good floor;
   - Full: the floor less a margin.

   This makes "fill the day" and "never add weaker recommendations" (m374) one rule, rather than two that conflict
   (`full_discovery` against m374).
2. **Choose each day's plan by own value plus that free-time value**, keeping the gate's limits as limits (the hard
   travel maximum and the early-end allowance). Today it is the least excess. Measured with the standard above.
   About 3 h.
3. **Align the solver's credit.** Each place earns u − its journey cost against the free-time value of the minutes
   it uses. This replaces the floor and `EXTRA_BONUS_BY_FEEL`, so the solver and the day choice want the same thing.
   About 2 h, measured with 2.
4. **Plan a trip's scarce top places together.** After the days are planned, try giving each day's best card to
   another day, and keep a swap if the trip's own value rises. Margaret: 2.81 against 2.50. About 3 h.
5. **Leave the nudge as it is.** Its measured cost is no more than 0.16 over eight trips. Keep the travel target's
   cost: it is your stated travel burden, and the standard reports it separately.

**The evaluation:**
1. **Adopt `traveller_report.py`** in every benchmark report (built). About 0.5 h to call it from
   `bench_quality_report.py`.
2. **Record the tries and the per-stop fields** in `bench_quality.py`. About 1.5 h.
3. **An A/A configuration and a second-session replication rule.** Machine time only.
4. **The deterministic quality mode.** About 2 h, with a check that two runs give identical plans.
5. **The hidden-taste trip panel.** About 5 h.

## Risks
- **Own value is model-internal and its zero is arbitrary** (D88). "Worse for Sam" means worse by Sam's estimated
  weights with free time at zero. Each person's weights come from six swipes and their answers. No real person has
  rated any of these places.
- **The instrumented runs are one run each** on a shared machine. The ranking of causes rests on the bundles'
  deterministic recomputation; the per-try numbers are indicative.
- **The threshold's 0.10 a day is ODYS's own near-tie rule**, not a measured preference. Real ratings should replace
  it.
- **Choosing by own value plus a free-time value will change plans for most travellers.** It needs the full gate and
  the standard above before any flag goes on.

**Files:**
- `brain/scripts/traveller_report.py`
- `brain/tests/test_traveller_report.py`
- this note.

Data read: `validation/planner-experiments/data/b17-*.json.gz`. The scratch capture, the instrumented runs and their
analysis are in this session's scratchpad, not committed. `traveller_report.py utilities` reproduces the capture.
