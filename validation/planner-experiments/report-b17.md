# Batch 17: one-second reliability and better day construction (m384, m385)

**The London gate: NOT PASSED.**
- Today's planner, three runs at production's 1 s: **15, 14, 14** failures.
- The strongest experimental configuration, three runs: **6, 6, 6**. It is every flag below, all off by default:
  `fast_search`, `history_v2`, `daylight`, `meal_route`, `full_discovery` and `travel_said`.
- Same commit and the same 1 s for both.

**Summary:**
- **The solver (worker A).** The 1 s limit was mostly spent finding a first solution: about 0.45 s of each
  search went there, and 9 of 29 searches on the friends' trip found nothing.
  - The fix is `fast_search`: the same model, handed to OR-Tools in the form its own checks read. The first
    solution now comes in about 0.01 s.
  - It is proved to be the same model, route by route.
  - Failures fall from 14-15 to 10 in every run, and the four failures that depended on search time pass every
    time.
  - Latency doesn't grow: the median stays at 10.4-10.5 s a trip, and the P95 falls from 30.4 to 22.7 s in the
    final configuration.
- **Dinner routing.** The planner's back-and-forth check now covers meals and the coffee, and a slot that comes back
  is ruled out and the whole day planned again.
- **Full days.** The match engine's class now decides which places may be extras. This fixes two more Day Feel
  checks, at a measured cost in predicted enjoyment for the two travellers concerned (section 4).
- **Coffee.** A coffee the traveller asks for is planned at a verified café when it costs nothing real. Automatic
  insertion found no sensible case and stays off.
- **The family's Greenwich Saturday** is over its travel budget for structural reasons.
  - The trip starts in the centre, Greenwich is about 50 min away by ODYS's estimate (41 by TfL's), and the only
    boat card goes west, away from both.
  - The planner's own Greenwich-only day takes 72 min instead of 96, which is within the gate's 80 and 12 over the
    target, and it is better by the family's own weights.
  - Today's 1 s search doesn't find it.
- **Tests:** 847 passed, none skipped.
- **Trip quality.** A lower failure count isn't enough on its own. In the strongest configuration, five of the eight
  travellers' trips are slightly or clearly worse by their own weights; Priya's and the family's are better (section
  9). **Nothing should be promoted without your approval of these trade-offs.**

## 1. Commit and baseline

- **The code measured:** `016825d`. It is worker A's `fast_search` merged with Batch 17's planner changes.
  - Every run is at production's 1 s a search, with nothing live changed.
  - The gates and the final evaluation ran on `016825d`.
  - The `meal_route` pairs, the Greenwich runs, the discovery check and the suite ran on `5909f01`, which changed
    only probe scripts and reports. So the planner code is the same.
  - The report, data and scripts are in `67fbf6e` and the commit after it.
- **Batch 17's commits:**
  - `cc88173` meal_route;
  - `b43c421` the cafés and the deterministic quote test;
  - `e7b6d4a` the coffee as the traveller's choice;
  - `452d1d2` full_discovery;
  - `0e499fd` and `5d50bdb` fast_search and the travel look-ups (worker A);
  - `01b643b` travel_said;
  - `811f5c6` the Greenwich probe;
  - `56856b0` worker A's report and data;
  - `016825d` the merge.
- **The baseline:**
  - **Today's planner, measured beside each experiment:** the same commit with no experiment on.
  - **The frozen Batch 11 baseline:** 13.3 failures a run on the gate's eight travellers, under the old break
    measure (`gate-baseline.md`, m376).
- **Every experiment is off by default** (`BRAIN_PLANNER_EXPERIMENTS` is unset in production):
  - new in this batch: `fast_search`, `meal_route`, `full_discovery`, `travel_said`, `coffee` (now only when the
    traveller asks) and `coffee_auto`;
  - from before: `history_v1`, `history_v2` and `daylight`.
- **Nothing was merged or deployed.** Production, `render.yaml`, TestFlight and the frozen friends-round build are
  unchanged.

## 2. The one-second solver (worker A, `validation/planner-experiments/solver-b17.md`)

**Cause.** Worker A profiled the friends' trip at production settings, with every `_solve` call timed.
- Each search spent about 0.45 s of its 1 s finding a first solution (89% of the limit).
- The cause wasn't the Python callbacks. It was the rules added as solver constraints, which OR-Tools checks by full
  propagation on every insertion its first-solution heuristic tries. On the friends' 189-candidate Friday, 150
  candidates are "lunch near X" and "dinner near X" slots.
- 9 of the trip's 29 searches found no solution in time. Three of those dropped the friends' loved Sky Garden for
  lack of search time alone.

**The change** (`fast_search`, an experiment, off by default):
- The same model, encoded for OR-Tools' own filters:
  - journey and time values as matrices instead of callbacks;
  - each "at most k of these" rule as a capacity dimension;
  - each "never straight after" rule as an arc removed from the stop's domain.
- The first solution now comes in about 0.012 s.
- **Proof that it's the same model.** Both encodings accept the same routes at the same objective: 6,000+ sampled
  routes, plus one route per broken rule (`tests/test_planner_fast.py`).
- **Always on, with identical numbers:** each distinct pair of points is now looked up once per solve. Set-up fell
  from 0.155 to 0.066 s a solve; a test checks the matrices are equal.
- **Not done, and why:**
  - Warm starts: the greedy seed is rejected on days with a must-do, and after the change the first solution is
    instant anyway.
  - A different first-solution strategy: worse or no solution.
  - Stopping a search once it stalls: it saves time but costs quality, so it needs its own flag and measurement.
- **The catalogue and the rules are untouched.**
- **Timebox:** about 1.4 h of the 4 h.

**Worker A's matched pairs at 1 s** (same commit and inputs, alternating, six runs each):
- Gate failures fell from 14, 15, 14, 14, 14, 14 to 10 in all six runs.
- The four search-time day-checks passed in every run: friends' Friday G11 and G12, friends' Saturday G2b, and
  friends+relaxed's Saturday G11.
- Latency per trip went from 10.4 s median / 30.4 s P95 to 10.5 / 25.4 s.

**The risks it found:**
- **Predicted enjoyment moves.** For six of the eight travellers, `fast_search` at 1 s gives exactly the trip that
  today's planner gives with a 4 s search. So it is what the planner already prefers when its search finishes: less
  travel and fuller Full days.
- **Sam's trip is worse on both measures,** and Margaret's Saturday loses its National Gallery to a better Friday.
- **Some passes depend on search depth.** In a 4 s diagnostic with `fast_search`, G11 came back on two days, because
  the travel budget is only a soft cost in the objective.

## 3. Dinner routing (experiment `meal_route`)

**The defect** (Batch 16): the planner's back-and-forth check (m353) skipped meal stops. So the friends' Friday
could go from lunch on the South Bank to the City, and come back to the South Bank or the Strand for dinner. The
gate's G12 counts that; the planner never saw it.

**The fix** (`dayplan.backtracks(..., meals=True)`; `api.py`, the m353 step):
- **What is checked:** the whole sequence (places, lunch, dinner, a sit-down coffee). A meal or coffee that comes
  back within 600 m of an earlier stop, after going more than 3 km away, is caught.
- **What happens then:** a slot that comes back ("dinner near Waterloo Bridge") is ruled out for that day, and the
  **whole day is planned again** around that. The restaurant isn't just moved, and meals stay in the route
  calculation. A place that comes back is left out, as before.
- **What is respected:**
  - a meal at a place the traveller chose (a card they loved);
  - their own time.

  A generic "dinner near X" slot isn't a choice they made, so it is checked.
- **Tests** (`tests/test_meal_route.py`), on the friends' exact Friday route:
  - today's check misses the dinner; the whole-sequence check names it;
  - a chosen restaurant isn't flagged;
  - own time is never flagged, and nor is a day that never leaves its area.

**Result:**

`meal_route` alone on today's planner: three matched runs each at 1 s. They ran after a container restart, so
compare them with each other, not with section 9's runs. The code is identical; one run of each is on `5909f01`,
which changed only probe scripts and reports.

| | Today's planner | With `meal_route` |
|---|---|---|
| G12 per run | 1, 0, 0 | **0, 0, 0** |
| Days it caught and re-planned | — | **friends+relaxed's Saturday, every run**, and the friends' Friday once (below) |
| Gate failures per run | 15, 13, 15 | 14, 14, 14 (the G2b and G11 differences are the 1 s search's run-to-run variation) |
| Own value, eight trips | 0.85 (sd 0.18) | 1.34 (sd 0.12) |
| Predicted enjoyment | 19.92 | 20.59 |
| Journeys | 1,574 min | 1,571 min |
| Latency, median / P95 | 10.4 / 25.4 s | 10.3 / 17.9 s |

**What it caught:**
- **friends+relaxed's Saturday, every run:**
  - the day went from the river to Soho or Covent Garden, then came back for a "dinner near Covent Garden" (or near
    Soho) slot and the Villiers Street walk to the river;
  - the dinner slot was ruled out and the day planned again;
  - the re-planned day has no back-and-forth;
  - the gate's G12 didn't count it in these runs (its pins for the day may differ from the planner's; not
    investigated further).
- **The friends' Friday (run 1):** the Royal Festival Hall foyers came back after the City. That is a place, so it is
  left out as before, and the re-planned day passes G12.

**With `fast_search` underneath** (section 9's strongest configuration):
- `meal_route` changes nothing in G12, because `fast_search` already avoids the friends' Friday back-and-forth.
- It still catches friends+relaxed's Saturday dinner every run, at no cost in own value.

**No latency cost was measured.** The re-plan happens on one day in eight trips. The P95's fall is within run-to-run
variation and isn't claimed as a gain.

## 4. Full days: Good Discovery as the lowest eligible class (experiment `full_discovery`)

**The rule** (your decision; Full days only; Balanced and Relaxed unchanged):
- On a Full day, the match engine's class decides which places may be **extra** places, beyond those asked for.
  - **Eligible:** a must-go, a strong match or a good discovery.
  - **Never eligible:** low confidence, poor match or not suitable.
  - For eligible places only, the bar for an extra drops from the strong-match bar (a 65% chance of Good) to the
    floor (`planner._weak`, `weak_ids`).
- The hard rules (hours, age, budget, exclusions) are unchanged.
- **A Full day may still end early;** the plan's free-time line says so.
- **An added discovery says it is one** on its stop: "Something to discover: added because you chose a Full day. It
  fits your answers less closely than your other stops."

**Result** (matched runs at 1 s, three each: the strongest configuration with and without `full_discovery`):

| | Without `full_discovery` | With it |
|---|---|---|
| G2b (Day Feel) failures per run | 4, 4, 4 | **2, 2, 2** |
| Days fixed | — | Sam's Saturday and jonas+full's Friday, every run |
| Places in the eight trips | 71 | 75 (Sam +3, jonas+full +1) |
| Minutes left at the end, per day | 78 | 66 |
| Own value, the eight trips (model units) | 4.54 | 3.86 |
| Predicted enjoyment of the places | 20.80 | 20.28 |
| Money per adult, the eight trips | £517 | £526 |
| Journeys, the eight trips | 1,490 min | 1,515 min |
| Places labelled "Something to discover" | 0 | 9 a run (Sam 5, the friends 3, jonas+full 1) |

**Who pays for it:**
- **Sam's trip:** own value falls from −1.66 to −1.98, and the places' enjoyment from −0.37 to −0.52. The places added
  are the British Library, Leadenhall Market, Old Spitalfields, London Fields Lido and an Embankment park break.
- **jonas+full's Friday:** own value falls from −2.26 to −2.63, and enjoyment from −0.78 to −1.15. The place added is
  the King's Cross canal walk, and the day now runs to its end.
- **The friends' trip is unchanged.** Their three labelled places were already in the plan; they are now marked as
  discoveries.
- **The labelled places' predicted enjoyment** (one run, the same configuration):
  - Sam: Embankment park break −0.73, Leadenhall Market −0.57, British Library −0.32, Old Spitalfields 0.01 and
    London Fields Lido 0.08. Sam's other places range from −0.35 to 0.78.
  - jonas+full: King's Cross canal −0.36.
  - The friends: −0.33, −0.28 and 0.03.

  So the discoveries are mostly the day's weakest places, as their label says.

**What the engine sees.**

| | Good discoveries | Strong matches | Low confidence |
|---|---|---|---|
| Sam, Friday | 37 | 2 | 30 |
| The friends, Friday | 39 | 1 | 15 (and 17 poor matches) |
| jonas+full | 13 | 1 | 49 |

**Reading it.**
- The rule does what you decided, and every added place is one the engine classes as a good discovery.
- But by the planner's own model, the places added are worth less than their journeys for these two people. Each
  added place lowers the day's own value.
- That is the price of "weaker recommendations within a quality floor": about 0.3-0.4 of own value for each of the
  two Full trips it changes.
- **It fixes two gate checks partly by adding weaker matches.** So I have not counted it as an improvement, and I
  recommend it stays off until you decide whether that price is acceptable. Batch 18, option (c), adds a test that
  would avoid it.

## 5. Loved places and the travel budget

**What was already true:**
- Every journey, to a loved place or not, counts in full towards the day's travel target. The solver's travel
  dimension sums every leg, and the gate's G11 counts every minute.
- The person's money budget counts fares, and is a hard limit in the solver.
- v0 has no user-set hard travel limit: the pace's travel budget is a soft target. So no hard limit is ever
  overridden.

**What a loved place changes:** only the preference side. Its journey isn't penalised for the person's pace
(`LegWeights.penalty(..., loved=True)`), because they said it's worth going to. That is preference value, kept apart
from travel burden, as you asked.

**What was missing, now built** (experiment `travel_said`, which only adds a line and never changes a plan):
- A day over its pace's target says so on its summary, with the minutes.
- It names the journeys to the places the person loved, and how much of the travel they are. Example from the
  family's Friday: "More travel than your usual today: about 102 min of journeys, against about 60 for your pace. 42
  min of it is getting to A park break: the Serpentine, kept because it's a place you said you loved."

**The trade-off on each day over its target** (the strongest configuration; the same in all three runs):

| Day | Journeys | Target (gate) | To loved places | Without those journeys | G11 |
|---|---|---|---|---|---|
| family, Fri | 114 min | 60 (80) | 29 min | 85 min | fails, and would fail without the loved place |
| family, Sat (Greenwich) | 82 min | 60 (80) | 58 min | 24 min | fails because of the loved places |
| Jonas, Fri | 87 min | 60 (80) | 39 min | 48 min | fails because of the loved place |
| jonas+full, Fri | 118 min | 60 (80) | 29 min | 89 min | fails, and would fail without it |
| Sam, Fri / Sat | 103 / 101 min | 90 (110) | 26 / 11 min | 77 / 90 min | passes |
| Priya, Sat / Sun | 101 / 106 min | 90 (110) | 31 / 0 min | 70 / 106 min | passes |
| friends, Sat | 129 min | 120 (140) | 0 | 129 min | passes |
| Margaret, Sun | 64 min | 60 (80) | 10 min | 54 min | passes |

So two of the four G11 failures are the cost of a place the person said they loved, and the plan now says so. The
gate still counts them. Whether an explained excess for a must-go should pass G11 is yours to decide (Batch 18).

## 6. The cafés and the sit-down coffee

**The venues** (`data/coffee.yaml`; worker C's evidence, `validation/pipeline/b17-cafe-research.md`):
- **The West Café, British Museum.**
  - Its operator's page (Benugo, read 1 Dec 2026) says "There's plenty of seating options…", and gives daily hours of
    10:00-17:00.
  - It states no price, so the stop says "about £4, ODYS's estimate".
  - It doesn't say whether you need a ticket to reach the café, and the stop says that too.
- **The Ballroom Café, Royal Festival Hall.**
  - Every fact is your check (1 Dec 2026), because the Southbank Centre's pages refused ODYS's reader (HTTP 403).
    The stop says "checked by ODYS's founder".
  - Its seating, Tue-Sun 10:00-20:00, and the Americano at £3.75 come from your check.
  - The hall's closure from 7pm on 1 Dec to 10am on 3 Dec is stored as dated hours, with a test.
- **The Energy Café, Science Museum,** from Batch 16.
- **Pending:**
  - St Paul's Crypt Café: no seating statement; the cathedral's page refused the reader.
  - Sky Garden café: no seating statement, and no word on whether it needs a garden ticket.

**What the activity is:**
- An optional 30-minute pause at a real venue. It is never a meal or an attraction, and never rated.
- Its utility is 0, so it is never judged by an attraction's score and has no invented coefficient.
- A coffee that adds more than 15 min of journey (artificial travel) is refused.
- A coffee that adds any avoidable wait (artificial waiting) is refused.
- A coffee that costs the other places more than D113's tolerance is refused.

**The traveller asks for one** (experiment `coffee` with `coffee_break`; the strongest configuration underneath; three
matched pairs, identical each time; `coffee-b17-request.md`):

| Day | Longest run without a break: without → with | Coffee | Own value without → with | Travel |
|---|---|---|---|---|
| friends+relaxed, Sat | 279 → 257 min | the West Café, 13:31-14:01 | 0.14 → 0.24 | +11 min |
| friends+relaxed, Fri (the 182-min day) | 182 | refused: the other places would lose 0.275, and the run would get longer (195) | — | — |
| Margaret, Fri | 125 | the Ballroom Café, 12:51-13:21 | 1.11 → 1.09 | +2 min |
| Margaret, Sat | 80 | the West Café, 11:39-12:09 | unchanged | 0 |
| Margaret, Sun | 151 | none: no verified café within 1 km | — | — |
| Jonas, Fri | 106 | refused: the Science Museum café would add more than 15 min of journey | — | — |

A request that can't be met says so on the day's summary.

**Automatic insertion** (`coffee_auto`, `coffee-b17-auto.md`): **none kept in any run.** On both of the friends'
long Relaxed days, no venue brought the run under 3 h. **It stays off**, as you set. The coffee helps the friends'
Saturday (279 → 257 min), but it doesn't bring that day within the Relaxed limit.

**What the "£11" in Batch 16 meant:**
- It was the model's money-equivalent of 0.275 of predicted enjoyment, at the population's average cost weight
  (D113's "0.1 ≈ £4").
- It is not money anyone would spend or lose. The person's own cost weight is uncertain: its 95% range spans about 20
  times (D127).
- From this batch, enjoyment losses are given in the model's own units only.

## 7. The family's Greenwich Saturday

Files: `greenwich-b17.md` (today's planner) and `greenwich-b17-strongest.md`, from `brain/scripts/greenwich_probe.py`.
Each is three runs through the real API at 1 s.
- **The family:** gentle pace, Balanced, 10:00-17:00, three places a day, two adults and two children.
- **Their travel target is 60 min a day.** The gate allows 80.
- **Their Saturday holds two places they loved:** General Wolfe's hill in Greenwich, and the Uber Boat from Greenwich
  to Battersea.

**The Saturday three ways** (today's planner, identical in all three runs):

| | Journeys | Against 60 (gate 80) | Own value | Places' enjoyment | £ an adult | Ends |
|---|---|---|---|---|---|---|
| As planned: hill, boat, lunch at Battersea, then Burlington Arcade and Liberty | 96 min (52 + 6 + 0 + 28 + 10) | **+36, over the gate** | −1.22 | 0.63 | £34.90 | 16:12 |
| The far afternoon ruled out: Hunterian, lunch, hill, boat | 86 min | +26, over the gate | −0.21 | 1.06 | £31.90 | 15:33 |
| **Greenwich only** (the planner's own day once every place more than 2 km from the hill is ruled out): hill, Maritime Museum, lunch beside it, Queen's House, boat | **72 min (52 + 7 + 0 + 3 + 10)** | **+12, within the gate** | −0.35 | 0.72 | £31.90 | 16:31 |

**With the strongest configuration**, the Saturday the planner makes varies between runs:
- 82 min: Hunterian, Soane, hill, boat; own value −0.62.
- 99 min: Hunterian, lunch, hill, Queen's House, boat; own value −0.10.
- The Greenwich-only day is again 72 min, with own value −0.35.

**The cause**, by your list:
- **Geography and transport: the main cause.**
  - The two loved places are about 50 min from the trip's start by ODYS's estimate.
  - The only boat card runs west, Greenwich to Battersea. So the day ends at Battersea, away from both the start and
    Greenwich, and anything after the boat needs another journey: 28 min to Burlington Arcade today.
- **Start.** The gate's trip names no stay, so every day starts at London's default centre, Charing Cross (the Test
  B start, D104). A stay east of the centre would shorten the first leg. That is a fact about the test traveller,
  not a defect.
- **Budget allocation.** Getting to the loved places takes 58 of the 60 minutes (section 5). Their journeys aren't
  penalised for pace, because the family said they loved them. So the soft travel cost is all that pushes back on
  the rest of the day.
- **Restaurant: not a cause.** Lunch is 0 min from the stop before it in every version.
- **Journey estimation: part of it.**
  - For the first leg, ODYS estimates 52 min from Charing Cross to Cutty Sark.
  - TfL's Journey Planner gives 41 min as the fastest for Sat 5 Dec 2026 at 10:00 (the TfL Unified API's Journey
    Planner, `api.tfl.gov.uk/Journey/JourneyResults`; accessed 1 Dec 2026; one query, one leg).
  - With TfL's figure, today's day would be about 85 min (still over), and the Greenwich-only day about 61 min.
- **The search: also part of it.** Today's planner at 1 s keeps a Saturday that is worse than the Greenwich-only day
  on both measures: 24 min more travel, and own value −1.22 against −0.35.

**The alternative and its actual saving.**
- **The Greenwich-only day** saves 24 min against today's plan (96 → 72) and brings the day within the gate's 80. It
  remains 12 min over the gentle target, all of it the 52-min journey to the loved hill.
- **Against the strongest configuration's 82-99 min plans,** it saves 10-27 min but loses 0.25 of own value against
  the 99-min day: the Hunterian is predicted to please them more than the Maritime Museum.
- **Nothing is hidden.** With `travel_said` on, the plan says the 52-min journey is for a place they loved.

**Two ways to make the good day the planner's own choice,** both Batch 18:
- make G11's allowance hard, so the planner looks for this day itself;
- add an eastbound boat card, so a day can go out by river and come back by train.

## 8. History v1 and v2 after the changes

**Tests:** the history tests and the flag-bundle tests pass (`test_experiments.py`, in the full suite).

**Priya's history-heavy day** (2 runs each at 1 s, today's planner with the switch):
- History v1: 4 history places a day; enjoyment 4.44, 4.36 and 3.72. This is identical to Batch 15's runs.
- History v2: 4 a day; enjoyment 5.17, 4.00 and 2.79. This is identical to Batch 15's runs 1 and 3.

**The gate's eight travellers:**

| | Failures per run | Own value | Enjoyment |
|---|---|---|---|
| History v1 | 12, 12 | 4.01 | 22.49 |
| History v2 | 13, 12 | 4.27 | 22.62 |
| Today's planner | 14, 15, 15 | 1.07 | 19.79 |

Against Batch 15 at `b4bb545`:
- v1 13, 13, 13; v2 13, 13, 13; today's planner 15, 15, 14.
- The planner's enjoyment of the places moved by about the same amount in all three (today −0.78, v1 −0.65, v2
  −0.52), from the changes since then that every configuration shares.

**No regression.** Batch 17's code is all behind flags that these runs didn't switch on. The history day comes out
exactly as before. v2 stays experimental, as you decided.

## 9. Tests and the London gate

**Tests:**
- The full Brain suite: **847 passed, 0 skipped**, on `5909f01`. That is the measured code plus the probe scripts.
- Batch 16's skipped café quote test is now deterministic. It checks each café's seating quote against a small
  fixture of the official page (`tests/fixtures/coffee_pages.yaml`), and checks that the fixture's hash is the page
  the pipeline stored. A seat ODYS couldn't read must name who checked it.
- New tests:
  - `test_meal_route.py` (5);
  - `test_planner_fast.py` (5, worker A);
  - two dated-closure and quote tests in `test_coffee.py`;
  - the good-discovery rule in `test_experiments.py`.

**The London gate** (`scripts/london_gate.py 3`): every check, G1-G15 with G14's re-plan; commit `016825d`; 1 s a
search, as in production.

| | Run 1 | Run 2 | Run 3 | G2b | G11 | G12 | Every other check |
|---|---|---|---|---|---|---|---|
| Today's planner (`validation/london-examples/gate.md`) | 15 | 14 | 14 | 8, 7, 8 | 6, 6, 6 | 1, 1, 0 | 0 |
| The strongest configuration (`gate-daylight+fast_search+full_discovery+history+history_heavy+history_similar+meal_route+travel_said.md`) | 6 | 6 | 6 | 2, 2, 2 | 4, 4, 4 | 0, 0, 0 | 0 |

**The baseline.** The frozen Batch 11 baseline is 13.3 failures a run, under the old break measure. Today's planner
is now at 14.3 a run.

**The six left in the strongest configuration,** the same in every run:
- G11 on four days:
  - the family's Friday (114 min of journeys) and Saturday (82);
  - Jonas's Friday (87);
  - jonas+full's Friday (118).
- G2b on friends+relaxed's two days: 182 and 279 min without a scheduled break.

**The final evaluation:**
- `scripts/bench_quality.py`, which is `solver_budget_bench.py` with each day's own value, money and labels recorded.
- The tables come from `scripts/bench_quality_report.py`.
- The raw runs are in `data/b17-final-*.json.gz`, which `solver_budget_bench.py compare` also reads.
Matched runs, alternating: three of each configuration on the same commit, inputs and quiet 4-core machine, all at 1
s. The columns are the gate's eight travellers.
- Own value is each day's predicted enjoyment of its places less each journey's cost, by the person's own weights,
  in model units. It is never pounds.
- Money is per adult: places and meals at their stated or estimated prices, plus fares.

| Measure | Today's planner | Strongest | Strongest without `meal_route` | Strongest without `full_discovery` |
|---|---|---|---|---|
| Gate failures per run | 14, 15, 15 | **6, 6, 6** | 6, 6, 6 | 8, 8, 8 |
| G2b per run | 8, 8, 8 | 2, 2, 2 | 2, 2, 2 | 4, 4, 4 |
| G11 per run | 6, 6, 6 | 4, 4, 4 | 4, 4, 4 | 4, 4, 4 |
| G12 per run | 0, 1, 1 | 0, 0, 0 | 0, 0, 0 | 0, 0, 0 |
| Own value, sum of 8 trips (sd over runs) | 1.07 (0.03) | 3.86 (0.25) | 3.68 (0.00) | 4.54 (0.25) |
| Predicted enjoyment of the places, sum | 19.79 (0.00) | 20.28 (0.20) | 20.14 (0.00) | 20.80 (0.20) |
| Places in the 8 trips | 67 | 75 | 75 | 71 |
| Enjoyment per place (candidate quality) | 0.295 | 0.270 | 0.269 | 0.293 |
| Places labelled "Something to discover" | 0 | 9 | 9 | 0 |
| Journeys, 8 trips | 1,523 min | 1,515 min | 1,509 min | 1,490 min |
| Money per adult, 8 trips | £506 | £526 | £526 | £517 |
| Minutes left at the end, per day (early ending) | 96 | 66 | 67 | 78 |
| Days ending 60+ min early | 10.7 | 8 | 8 | 10 |
| Scheduled breaks per day (recovery opportunities) | 1.38 | 1.38 | 1.38 | 1.31 |
| Longest run without a break, mean | 192 min | 219 min | 220 min | 212 min |
| Relaxed days over 3 h without a break | 2 | 2 | 2 | 2 |
| Latency per trip, median / P95 / max (27 trips) | 10.5 / 30.4 / 30.8 s | 10.4 / 22.7 / 22.7 s | 10.4 / 22.9 / 23.2 s | 10.5 / 23.5 / 25.5 s |
| Solves per trip | 19.3 | 17.3 | 17.3 | 17.7 |
| Days with the same stops in all 3 runs (repeat variability) | 15 of 16 | 15 of 16 | 16 of 16 | 15 of 16 |

**By traveller** (mean of three runs over the trip: own value · places' enjoyment · places · journey min · £ an adult ·
min left at the end):

| Traveller | Today's planner | Strongest | Change in own value |
|---|---|---|---|
| Sam (Full) | −1.17 · 0.33 · 11 · 193 · £66 · 160 | −1.98 · −0.52 · 14 · 204 · £73 · 43 | **−0.81** |
| Priya (Balanced) | 4.54 · 6.93 · 13 · 277 · £63 · 259 | 7.84 · 9.77 · 15 · 290 · £83 · 138 | +3.30 |
| The family (Balanced) | 0.46 · 4.48 · 8 · 198 · £56 · 123 | 1.54 (sd 0.25) · 4.92 · 9 · 202 · £53 · 68 | +1.08 |
| Jonas (Relaxed) | −0.45 · 1.00 · 3 · 87 · £12 · 160 | the same | 0 |
| The friends (Full) | −0.53 · 1.44 · 12 · 278 · £115 · 102 | −0.57 · 1.11 · 13 · 248 · £115 · 26 | −0.04 |
| Margaret (Relaxed) | 0.48 · 3.72 · 6 · 114 · £74 · 535 | 0.17 · 3.53 · 6 · 144 · £71 · 445 | **−0.31** |
| jonas+full (Full) | −2.26 · −0.78 · 4 · 105 · £12 · 81 | −2.63 · −1.15 · 5 · 118 · £12 · 0 | **−0.37** |
| friends+relaxed (Relaxed) | 0.01 · 2.67 · 10 · 271 · £108 · 115 | −0.06 · 1.61 · 10 · 222 · £108 · 182 | −0.07 |

**Reading it, with your standard** ("A lower gate-failure count is not sufficient to accept a change if it damages
trip quality"):
- **Better.**
  - Gate failures fall from 14-15 to 6, every run.
  - P95 latency falls by 8 s.
  - Summed own value rises from 1.07 to 3.86.
  - Full days end later.
  - The friends+relaxed Saturday's longest run without a break falls from 397 to 279 min.
- **Worse:**
  - **Most of the own-value gain is Priya's** (+3.30, history v2) **and the family's** (+1.08).
  - **Five of the eight trips are worse by their own weights:**
    - Sam −0.81 (`fast_search` −0.49 and `full_discovery` −0.32);
    - jonas+full −0.37 (`full_discovery`);
    - Margaret −0.31 (`fast_search`: a better Friday takes her Saturday's National Gallery);
    - friends+relaxed −0.07;
    - the friends −0.04.
  - **The places are weaker on average:** 0.270 per place against 0.295, because Full days carry more of them.
  - Money rises by £20 per adult over the eight trips, from the extra places.
  - The longest run without a break grows on Full days, where G2b doesn't apply. Relaxed days don't improve: two
    still exceed 3 h.
- **So the configuration is not ready to promote as a whole.** Section 10 separates what the evidence supports from
  what needs your decision.
- **Nothing here is real-world quality.** These are synthetic travellers, scored by ODYS's own model.

## 10. Remaining release blockers and Batch 18

**Release blockers that remain (London):**
1. **The London gate is not passed.** Today's planner fails 14-15 checks a run, and the strongest configuration 6.
   The six left:
   - four G11 days, two of them caused by journeys to loved places, now explained on the plan;
   - two G2b days on the friends' Relaxed trip, where no verified seated venue breaks the long run.
2. **No experiment is on in production, and none should be switched on without your approval** of the trade-offs in
   section 9.
3. **Journey estimates are unchecked against a real planner, except one leg.** On that leg, Charing Cross to Cutty
   Sark, ODYS estimates 52 min and TfL's Journey Planner gives 41 min (section 7). G11 judges ODYS's own estimates.
4. **No real-world quality evidence.** Every number here is synthetic: ODYS's model scoring ODYS's plans. The
   participant pilot isn't approved, and nothing was collected.

**What the evidence supports, for your decision** (nothing switched on):

| Flag | Evidence | My recommendation |
|---|---|---|
| `fast_search` | The same model, proved. Failures fall from 14-15 to 10 on its own. P95 latency falls (30.4 → 22.7-25.4 s) and the median holds. For six of eight travellers the trip is what a 4 s search gives. Sam (−0.49) and Margaret (−0.31) are worse by their own weights. | Approve as the next default **after** Batch 18 item 1, so a deeper search can't undo G11 |
| `meal_route` | G12 goes from 1, 0, 0 to 0, 0, 0 on today's planner. It catches a dinner return the gate misses, in every run, and re-plans the whole day. No measured cost in own value or latency. | Approve |
| `travel_said` | Wording only; plans never change. It names the loved journeys on four days over the gate's limit. | Approve with `fast_search` |
| `full_discovery` | Fixes two G2b days by adding places the engine classes as good discoveries. They lower those two trips' own value by 0.32 and 0.37. | Your decision on the price (section 4); off until then |
| `history_v2` | Unchanged; Priya +3.30 | Stays experimental, as you decided |
| `coffee` (traveller asks) | A verified café is planned when it costs nothing real, and declined with a reason when it would | Ready for the app's "add a coffee break" option, once the apps carry it (not built) |
| `coffee_auto` | Never kept: no case where it fixed a long Relaxed run | Stays off |

**Batch 18, recommended in this order** (Claude's hours; your time is review only unless stated):
1. **Make G11 hard in the model,** with `fast_search`: a capacity at the pace's budget + 20 min. The exception is a
   journey to a must-go, which keeps today's soft cost and the explained excess.
   - Measure at 1 s and 4 s, with the same table as section 9.
   - It is the one change that stops search depth deciding G11.
   - About 3 h.
2. **Why a better objective can be worse for the person.** For Sam and Margaret, `fast_search` finds plans that score
   higher on the solver's objective but lower on their own value.
   - The candidate causes, to measure one at a time: D113's variety nudge (now kept on 7 of 10 of the friends'
     plans), the extra-place bonus, and days planned one after another (Margaret's National Gallery).
   - The likely fixes are m374's enjoyment guard on extra-place tries, and planning the trip's scarce top places
     together.
   - About 4 h.
3. **A discovery must pay its way,** if you want Full days filled. Keep `full_discovery`'s classes, and add the
   planner's own test: an added place's predicted enjoyment must exceed its journey's cost by the person's own
   weights. Measured as in section 4. About 2 h.
4. **Calibrate ODYS's journey estimates** against TfL's Journey Planner on the gate's 50-odd legs. It answered
   without a key on 1 Dec.
   - **Licence first:** TfL's open-data terms must be confirmed before anything beyond an offline check.
   - About 3 h, plus 15 min of yours to read the terms summary.
5. **Greenwich:** an eastbound boat card (Embankment or Westminster to Greenwich), from the operator's own timetable.
   Then a family day can go out by river and come back by train. About 2 h, plus your check of the card.
6. **Relaxed days:** seating evidence for the two pending cafés (St Paul's Crypt, Sky Garden), and a verified seated
   rest near the City. Then re-run the friends' Relaxed trip. About 2 h, plus your check of pages that refuse ODYS's
   reader.
7. **Your decisions** (about 30 min, with this report):
   - (a) may an explained excess for a must-go pass G11?
   - (b) is section 4's price acceptable for Full days?
   - (c) which flags, if any, to promote, and when?
