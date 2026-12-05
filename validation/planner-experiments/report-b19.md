# Batch 19: consolidation and recommendation integrity (m392–m394)

**The London gate is NOT PASSED in any configuration.** All results are synthetic: ODYS's model scoring ODYS's plans,
at production's 1 s search. Nothing was merged or deployed. No production default, traveller-facing default, licence
use or friends'-round file changed. Every experiment is off unless it is named in `BRAIN_PLANNER_EXPERIMENTS`.

## Summary

- **Development configuration.** `dev_candidate` names `fast_search` and `travel_budget_v2` together; each stays its
  own flag, and both are off by default. Against today's planner, three matched runs each, all on the full-cost
  measure:
  - 3 travellers better, 5 unchanged, **none worse**. The worst change is Priya's −0.29, within her noise band of 0.30,
    and every run agrees.
  - Gate failures fall from 15 / 14 / 14 to 12 / 12 / 12.
  - Every traveller keeps exactly the same loved places in every run.
  - No day breaks a hard travel limit.
  - It costs £22 more per adult across the eight trips, with 48 fewer journey minutes.
- **The three measures are now kept apart.** `dev_candidate`'s gain comes almost entirely from **lighter journeys**,
  not from more appealing experiences.

  | Per run, model units | Today's planner | `dev_candidate` |
  |---|---|---|
  | Journey burden | 24.2 | 20.6 |
  | Experience value | 20.0 | 19.6 |

  The model's numbers are estimates, not measured satisfaction.
- **The discovery offer is fixed** (`discovery_offer`, experimental):
  - only genuine visitor experiences;
  - each discovery's own figures;
  - an honest early-ending line.
  - **The evaluation found a defect, now fixed (m394).** Sam's Friday kept 2 visitor experiences for the 3 he asked
    for, because the shorter day counted a rest stop as one of them. A discovery that only fills the asked number now
    meets the ask instead of being judged as optional.
  - **Measured against `dev_candidate`:** 2 better (jonas+full +0.57, the friends +0.24), 5 unchanged, **1 worse (Sam
    −0.21)**. No discovery was included and every one tried was offered. Gate 14 / 14 / 14: Full days now end early
    by design.
  - **It stays experimental** (section 4).
- **The family's loved boat** (worker V). A loved swipe gives a card no value of its own. It shifts the traveller's
  shared weights, makes the card a must-do and, under today's rule, cheapens its journey. So an expensive, crowded,
  tag-poor loved place scores low: the family's boat −0.05, Margaret's boat −0.62, the friends' Sky Garden −0.14, Sam's
  Borough Market −0.13. Options with hours are in section 2.
- **The British Library's Terrace Café** is added as an evidence-backed seated-break candidate (coffee experiment
  only). It has the Library's own hours and dated closures. Seating is recorded as your check, because ODYS's reader
  found no seating wording.
- **The TfL licence matrix:** only the Journey Planner endpoint is used at runtime. TfL's operative terms still
  couldn't be read, so the licence, attribution, caching and commercial-use terms stay UNVERIFIED. Eight questions for
  a legal review.

## 1. The development configuration

**What it is** (`experiments.BUNDLES["dev_candidate"]`):
- `fast_search` + `travel_budget_v2`, each still its own flag, so either can be switched off alone.
- `travel_steep` is never part of it (rejected).
- `meal_route` and `travel_said` are the planner's normal behaviour.
- A test checks the bundle, and that nothing is on by default.

**How it was evaluated:**
- Configurations: today's planner, a same-planner control (today's planner again), `dev_candidate`, and
  `dev_candidate` + `discovery_offer`.
- Three alternating runs each, on a quiet 4-core machine, commit `e44a35f`, the same eight travellers and inputs, 1 s
  a search.
- The London gate three times each.
- Tables in `b19/`, raw runs in `data/b19-*.json.gz`.

| | Today's planner | Same-planner control | `dev_candidate` |
|---|---|---|---|
| Flags on | none | none | fast_search, travel_budget_v2 |
| London gate, 3 runs | 15, 14, 14 (G2b 7, G11 8/7/7) | not run as a gate (same code) | **12, 12, 12** (G2b 7, G11 5) |
| G11h, the traveller's own hard limit | 0 | 0 | 0 |
| G12 route defects (bench) | 2, 2, 1 | 0, 0, 1 | **0, 0, 0** |
| **Full-cost measure, better / unchanged / worse** | — | **0 / 8 / 0** | **3 / 5 / 0** |
| Worst individual change | — | Sam −0.17 (unchanged) | Priya −0.29 (unchanged; every run agrees) |
| Median / mean change per traveller | — | +0.00 / +0.03 | +0.07 / +0.40 |
| Old measure, better / unchanged / worse | — | 0 / 7 / **1** (Sam −0.25: a false positive) | 3 / 2 / 3 (Jonas −0.44, Priya −0.42, Margaret −0.32) |
| Experience value, sum a run | 20.0 | 20.6 | 19.6 |
| Journey burden, sum a run | 24.2 | 24.6 | **20.6** |
| Extra money per adult, all trips | — | −£17 | +£22 |
| Extra journey minutes, all trips | — | +5 | −48 |
| Places added (weak ones) | — | 5 (2) | 13 (5) |
| Minutes left at the end, a day | 87 | 95 | 77 |
| Relaxed days over 3 h without a break | 2 | 2 | 2 |
| Latency a trip, median / P95 / max | 10.4 / 18.1 / 29.9 s | 10.3 / 27.8 / 28.0 s | 10.2 / 30.8 / 31.1 s |
| Days with the same stops in every run | 12 of 16 | 13 of 16 | **16 of 16** |

**By traveller** (full-cost measure; `b19/travellers-vs-current-full-cost.md` has every column):

| Traveller | Change | Verdict | Δ experience value | Δ journey burden | Δ journey min | Δ £ an adult | Over the soft target | G11 | G12 |
|---|---|---|---|---|---|---|---|---|---|
| Sam (Full) | **+1.01** | better | −0.37 | lighter | −13 | +£4 | 2 days, 14 min | 0 | 0 |
| Priya (Balanced) | −0.29 | unchanged (noise band 0.30; every run agrees) | −0.01 | heavier | +22 | £0 | 2 days, 33 min | 1 | 0 |
| The family (Balanced) | **+2.41** | better | −0.72 | lighter | +11 | £0 | 2 days, 89 min | 2 | 0 |
| Jonas (Relaxed) | +0.06 | unchanged | −1.17 | lighter | −4 | +£6 | 1 day, 23 min | 1 | 0 |
| The friends (Full) | **+0.23** | better | −0.30 | lighter | −34 | £0 | 1 day, 9 min | 0 | 0 |
| Margaret (Relaxed) | −0.20 | unchanged (every run agrees) | −0.18 | heavier | +28 | +£9 | 1 day, 4 min | 0 | 0 |
| jonas+full (Full) | +0.07 | unchanged | +0.12 | lighter | −9 | +£3 | 1 day, 36 min | 1 | 0 |
| friends+relaxed (Relaxed) | −0.07 | unchanged | −0.98 | lighter | −49 | £0 | none | 0 | 0 |

**Reading it:**
- **No traveller is worse on the full-cost measure,** which is now the standard.
- **On the old measure, three are**: Jonas, Priya and Margaret. Under v2 their plans pay for journeys the old measure
  counted as cheap.
- **The control's "worse" is noise.** On the old measure the control itself finds Sam "worse" (−0.25). A single
  session's per-traveller verdicts can be noise, as worker C warned in Batch 18.
- **Loved places:** exactly the same for every traveller, in every run, in every configuration.
- **Must-go and the hard limit:** no gate traveller asks for a must-go or sets a hard limit, so G11h is 0 by
  construction. Both are covered by Batch 18's tests and probes.
- **The full journey cost is always counted.** The full-cost value is computed for every day, whether or not v2 is on.
- **The +£22 per adult is visible.** It is on each day's money line and in each trip's budget block. It is within
  every traveller's budget: no G-check on budgets failed.

## 2. Travel and enjoyment measured apart

**Every benchmark day now records** (`scripts/bench_quality.py`):
- its **experience value** (its stops' predicted enjoyment, the model's estimate);
- its **journey burden** in the same units (every journey at full cost);
- its journey minutes and money;
- its travel record: soft-target overrun, hard limit, minutes to loved places and to must-go places, an accepted
  must-go exception.

The per-traveller report (`scripts/traveller_report.py`) shows each as its own column, next to hard-limit days and
must-go exception days. **The combined own value is never called satisfaction;** the report says it is the model's
estimate in model units.

**The family's boat** (worker V, `loved-value-b19.md`). A loved swipe is one observation built from the swipe item's
tags. It shifts the traveller's shared feature weights a little, so similar places move together. It then makes the
card the day's must-do and, under today's rule only, cheapens its journey. Nothing carries "they loved this one" into
the card's own score.

The family's boat scores on its own tags: cost −0.57 (£22.90 at the population's cost weight, which neither swipes nor
the budget band change), crowds −0.41, with positives for views, social pull and nature, for −0.05 in all. "Loved"
against "fine" moves it only 0.64.

**Why the day without the boat scores 1.5–1.8 higher:**
- The boat lands at Battersea, and the next stops (Burlington Arcade, 28 min away, and Liberty's) are weak for this
  family.
- Without the boat, the stops enjoyed add up to 2.28, against 0.63.

**Other low-scoring loved places:**
- Margaret's boat: −0.62.
- The friends' Sky Garden: −0.14.
- Sam's Borough Market: −0.13.

Loved places with rich tags score well: Priya's museums, the family's hill, Margaret's British Museum.

**Options** (Claude's hours; nothing built):

| Option | Hours | Note |
|---|---|---|
| A. The three measures reported apart | 3–4 | **Done for the benchmarks.** For the traveller it's your decision |
| E. Wording only ("kept because you loved it") | 1–2 | Traveller-facing, so it needs your approval |
| B. A stated-love term in experience value | 6–8 | Its size would be a guess and could double-count the swipe |
| C. A card-level offset learned from the swipe | 8–10 | |
| D. Calibrate on real ratings | 10–14 | After the friends' round |

## 3. Discovery offer: the three fixes (worker D, m393; `discovery-b19.md`)

- **A. Visitor experiences only.** `dayplan.is_visitor_experience` is the one definition. It rules out:
  - restaurants, cafés, bakeries and food streets (by catalogue kind);
  - meal cards and cards priced as food;
  - rests ("Resting") and park breaks;
  - toilets and transport;
  - every meal or coffee slot.

  Tested on real cards: Flat Iron, Padella, Beigel Bake, the Embankment park break and the foyers rest are out; the
  King's Cross canal, Leadenhall Market and the City towers walk are in.
- **B. Each discovery's own figures,** for every discovery considered, included or offered:
  - `fit`, the match class, and `p_good`;
  - `enjoyment`;
  - `added_journey_min` and `journey_cost`: leave-one-out, the legs in and out less the direct leg, at full cost under
    v2;
  - `effect_on_day`: places dropped or moved, and how much later the day ends;
  - `incremental_value`, its own;
  - `try_change`, the whole day against ending earlier, kept apart.

  The include rule is unchanged: the whole day must beat ending earlier by 0.1. A try that mixes worthwhile and
  unworthy discoveries is searched once more without the unworthy ones.
- **C. Early endings explained.** A Full day that finishes more than 45 min early says "We've found no additional
  strong matches that fit the remaining time and your travel preferences.", plus "Here is an optional nearby discovery
  you could consider." when one is offered.
- **Offers are never stops.** They never count toward the places or the Full target (tested). With the experiment off,
  nothing changes (tested).
- **m394, found by this evaluation:** a discovery that only brings the day up to the traveller's asked number of
  visitor experiences meets their request, not an option (tested).

## 4. Discovery offer: evaluated on its own

**Measured separately:** `dev_candidate` + `discovery_offer` against `dev_candidate` alone, in matched runs, so the
offer's effect isn't hidden inside the combination.

**Three measurements, because the evaluation found and fixed a defect twice.** Each row is three matched runs plus
three gate runs.

| Code | Better / unchanged / worse (full cost) | Gate, 3 runs | Sam's Friday |
|---|---|---|---|
| `e44a35f` (worker D's fixes) | 3 / 5 / 0 | 14, 15, 15 (G2a 1, G2b 8-9) | **G2a:** 2 visitor experiences for the 3 asked |
| `7804e9b` (m394: a place that only meets the ask isn't optional) | 2 / 6 / 0 | 14, 14, 14 (G2a 1) | Still G2a: the place that met the ask was in the same rejected try as an unworthy discovery |
| **`6232479` (m394: re-plan without the optional ones)** | **2 / 5 / 1** | **14, 14, 14 (G2a 0, G2b 9, G11 5)** | G2a fixed; **Sam −0.21, every run agrees** |

**The measured version, `6232479`, against `dev_candidate`:**

| Traveller | Change | Verdict | What happened |
|---|---|---|---|
| Sam (Full) | −0.21 | **worse** | Friday keeps the Wellcome Reading Room to meet his ask. Six discoveries are offered instead (British Library −0.32 on its own, Leadenhall −0.57, Old Spitalfields +0.01…) |
| The friends (Full) | +0.24 | better (depends on how free time is valued) | Villiers Street offered (its own value 0.00; the day −0.41); 2 fewer places, ends 140 min earlier |
| jonas+full (Full) | +0.57 | better | The St Dunstan garden offered: +0.40 on its own, but the day with it is −0.04 against ending earlier |
| The five Balanced and Relaxed travellers | 0 | unchanged | The offer only applies to Full days |

**Included:** none, in any run. **Offered:** every discovery tried. Each has its own enjoyment, added journey, its
effect on the day, its own value, and the reason it was offered ("the day is not better than ending earlier", or "its
own value is lower than its journey").

**Early finishes:**
- Each of these Full days ends early: Sam's Friday, the friends' Friday, jonas+full's Friday.
- They say so: "We've found no additional strong matches that fit the remaining time and your travel preferences.
  Here is an optional nearby discovery you could consider."
- The gate counts them as Day Feel failures (G2b 9 a run, against 7). That is correct: an offer never completes a
  Full day.

**Why Sam is worse, and why it stays experimental:**
- Switching `discovery_offer` on also widens which places may be extras, to the match engine's classes, as
  `full_discovery` did. So it isn't a pure "suggest instead of insert" switch.
- I tried comparing optional discoveries with the day that meets the ask rather than with the shorter day. A one-run
  check didn't help Sam (about −0.35 for his trip), so I reverted it, as unmeasured changes aren't kept.
- **Batch 20:** separate the two effects (offer without widening the extras), then measure again.

## 5. British Library Terrace Café

Added to `data/coffee.yaml`, used by the `coffee` experiment only.

**From the Library's own pages, read by ODYS on 3 Dec 2026:**
- Hours from https://www.bl.uk/visit/eat-drink-shop: "Monday – Friday 09.30 – 17.00", "Saturday 09.30 – 16.30",
  "Sunday Closed", "Bank holidays: Closed", on the "First Floor".
- The page also says "The opening times listed below are subject to changes".

**Dated exceptions kept**, from https://www.bl.uk/visit/:
- 12–13 Dec: the St Pancras site closed.
- 24–28 Dec: all sites closed.
- 1 Jan 2027: all sites closed.
- 3 Dec: 16:00, because the first-floor walkway and its seating close then.
- The 2027 bank holidays, from gov.uk's own list.

**Seating** is recorded as your check: "lots of seating, including an outdoor terrace". ODYS's reader found no seating
wording on the pages it read. So the stop says "checked by ODYS's founder" and never promises a seat.

**Price:** no price on the page, so the stop says ODYS's estimate.

A test covers the hours, the closures, and the seat as a check.

## 6. TfL (worker T, `validation/transport/tfl-licence-matrix.md`)

**Endpoints:**
- `Journey/JourneyResults` is the only endpoint ODYS uses at runtime. It combines TfL's own data, probably
  OpenStreetMap-derived walking geometry, and rail operators' data, so each part is rated separately.
- The validation sample's river-bus use and a one-off StopPoint lookup are listed too.
- Live arrivals and Line/Mode/Place aren't used.

**Confirmed (3 Dec 2026):**
- Registration with an app key (push-api.tfl.gov.uk: "register for an Application ID and Key", use allowed
  "providing they adhere to the transport data terms and conditions").
- TfL's own use of "Powered by TfL Open Data".
- The OpenStreetMap / ODbL attribution rules from OSM's own pages.
- National Rail's attribution and licensing pointers.

**UNVERIFIED:** TfL's terms page and the OGL pages refused the reader. So the licence and version for TfL's own data,
the attribution rule, the caching rule and the commercial-use clause are unconfirmed.

**ODYS's practice against it:**
- The credit is in Settings, not beside the times.
- There is no OSM or rail credit.
- The 14-day storage of about 2,000 journeys isn't checked against any limit.
- The key is yours personally; it should move to the company.

**Commercial production use stays pending legal confirmation.** The file ends with eight questions and a 20-minute
checklist for you or a lawyer.

## 7. Verification

**Commits:**
- `29e9c53` m392, the decisions.
- `6f7def5`: `dev_candidate` and the separate measures.
- `ea31892`: the TfL matrix.
- `c9588c2`: the Terrace Café.
- `b36e6b0`: the loved-value investigation.
- `9c1084d`, merged: worker D's discovery fixes.
- `e44a35f`: the bench records offers; the code measured in section 1.
- `7804e9b`, `6232479` m394: the discovery fixes; `6232479` is the code measured in section 4.

**Tests:** the full Brain suite, **889 passed, 0 skipped**, on `6232479` (888 on `e44a35f`).

**The London gate, 3 runs each:**
- today's planner 15, 14, 14;
- `dev_candidate` 12, 12, 12;
- `dev_candidate` + `discovery_offer`: 14, 14, 14 on `6232479` (14, 15, 15 on `e44a35f`).

Official report `validation/london-examples/gate.md`; the others are `validation/planner-experiments/gate-*.md`.

**Flags:**
- Off by default, unapproved for production: `fast_search`, `travel_budget_v2` (or `dev_candidate`),
  `discovery_offer`, `coffee`, `coffee_auto`, `full_discovery`, `history_v2`, `travel_steep` (rejected), `daylight`.
- Always on: `meal_route` and `travel_said`, approved.

**PR #4** (https://github.com/Abramceeeek/Sofia.K/pull/4) is open, not merged, and its description is updated. Nothing
is deployed. `render.yaml`, the apps, CI and the friends' round build are unchanged.

## 8. Batch 20 recommendation

**Release blockers that remain:**
- The London gate fails in every configuration.
- No real ratings exist yet.
- TfL's terms are unread by anyone.
- The model undervalues expensive, crowded loved places.

**Recommended for Batch 20, in this order** (Claude's hours; your time is decisions only unless stated):

1. **Your decision: make `dev_candidate` the branch's default planner.** Still not production; production needs its own
   approval and a deploy plan.
   - **The evidence:** two sessions now agree that no traveller is worse on the full-cost measure (Batch 18: 2 better /
     6 unchanged / 0 worse; Batch 19: 3 / 5 / 0).
   - Gate failures 12 a run against 14-15.
   - Every plan identical across runs.
   - About 1 h, then a full suite and gate.
2. **A deterministic evaluation mode,** a solution limit instead of the wall-clock limit, for benchmarks only. Today's
   per-traveller verdicts can flip between sessions; the control found a false "worse" on the old measure. About 2 h.
3. **The discovery offer:**
   - One more session to confirm, since a per-traveller change should count only if it repeats.
   - Then your decision on showing offers in the apps, which is traveller-facing, so it isn't built.
   - The early-ending line should also fire only when ODYS actually tried and rejected a discovery, not on every early
     Full day. About 2 h, plus the app work if approved.
4. **Loved experiences:**
   - Option E, wording such as "kept because you said you loved it". Traveller-facing, so it needs your approval;
     about 1-2 h.
   - Option B, a stated-love term, only as a labelled guess until the friends' round's real ratings can size it
     (option D).
5. **A hidden-taste traveller panel:** 100-200 synthetic travellers whose tastes are hidden from the planner, each
   planned at all three day feels. It would settle whether changes favour travellers with more high-scoring places.
   About 5 h.
6. **Recovery:**
   - A requested coffee should go inside the day's longest run (Batch 18's defect), about 2 h.
   - Then the friends' Relaxed Saturday re-tested with the Terrace Café and any further verified venues near London
     Fields or King's Cross.
7. **TfL, your step:** about 20 min with the checklist in `tfl-licence-matrix.md`, then a lawyer's confirmation.
   After that, the 39-leg journey check runs with your key.

**Not recommended:**
- `travel_steep`.
- Automatic coffee.
- The eastbound boat.
- `full_discovery` as an automatic filler.
- Any change to production defaults before the decisions above.
