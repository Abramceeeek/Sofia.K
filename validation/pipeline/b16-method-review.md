# Batch 16, worker C: review of the shadow method, gate diagnosis and data (1 Dec 2026)

Read-only, against Abram's production-benefit standard (m382). Evidence: the code and outputs cited, plus short probes I ran in scratch (Jonas, jonas+full, family, friends+relaxed; one pair each at 1 s, `daylight` on; about 2 min in all). The 4 s Jonas run was still running when I finished: **not reviewed**.

## Decision

**Yes with changes, not as it stands.** The design is right: the real API, matched pairs at 1 s, 4 s as a diagnostic only, and "never credit an unplanned record". Two blockers stop today's verdicts carrying a promotion:
- **F1:** the measure isn't the standard's measure.
- **F2:** the verdict ignores enjoyment loss.

Corrected, Jonas's gain holds: about **+1.9** by his own utilities (reported +1.56), and about **+1.6** with typical park tags. It is still one December date with no weather, so it isn't yet "stable" (F3, F4). The fixes are about 7–9 h of Claude time plus machine runs; Abram's part is two reviews of about 10 min each.

## Shadow method (`brain/scripts/pipeline_shadow.py`)

**F1. Blocker: "value" includes the D113 nudge offsets.** `plan_all` sums `db.Plan.value` (line 160), which is the solver's `DayPlan.value` (api.py:1843 → planner.py:424). When the nudged plan is kept, its utilities are lowered by 3 × popularity share (dayplan.py:828); the person's own `notes.value` (dayplan.py:1063) is never stored. Offsets reach 1.2 a card, against a 0.1/day tolerance. Probed:
- **friends+relaxed, 5 Dec:** reported +0.77, own utilities **−0.06**. The base kept the nudge and the shadow arm didn't, so the change is the Garden at 120's 0.825 offset.
- **family, 4 Dec:** reported +2.46, own **+0.75**. All of the own gain is the extra stop; about 1.71 of the reported gain is offsets.
- **Jonas:** understated, own **+1.92** against +1.56 reported.

*Change:* value each day as Σ(own u − floor + pace) − journey penalties, and report per day whether the nudge was kept. **1.5 h**

**F2. Blocker: the verdict can pass a day whose enjoyment falls.** `verdict` (lines 183–192) reads value only, and the report dropped Batch 15's enjoyment column.
- **The family is a "stable gain" (+2.95)** while its places' predicted enjoyment fell 4.47 → 3.80 (JSON `utility`). The parks displaced its two best places (1.57 and 1.31 → 0.83 each). Its real own gain, about +0.9, is lower journey cost plus a sixth stop (each stop above the floor adds about 0.75).
- **Priya:** −0.45 to −0.72 enjoyment and +32–40 min of travel, named only as "more G11".

*Change:* decompose the change into Σ(u − floor), journey penalty, stop count, waits and spend; add "material enjoyment loss" (Σu down > 0.1/day); list places displaced and added. **1.5 h**

**F3. Should fix: the pairs measure solver noise only, and n = 3 can't separate a gain from it.**
- **No replicates.** Jonas and the family have base spread 0.00: three identical solves are one observation.
- **Noise is large.** Sam's spread is 1.22. Margaret moves 2.94 ↔ 3.37 between identical arms in `coffee-probe.md`.
- **False positives.** A no-effect traveller shows 3 of 3 gains 1 time in 8.
- **Order and load.** The base always runs first (lines 233–235). Concurrent workers' jobs share 4 CPUs under a time-limited search.
- **Unused cards move the search.** friends+relaxed has no record planned in any pair.
- **Per-trip attribution.** A record planned in 1 of 3 pairs counts as planned (`any`, line 267).

*Change:* at least 5 ABBA pairs with no concurrent jobs; a **placebo arm** (the same cards closed every date); the gain must beat 0.1/day and the placebo and base ranges; a sign test across travellers × pairs; credit only pairs where the record is planned. **2 h, plus about 1 h of machine time per 1 s set**

**F4. Should fix: one date, no weather.**
- Every arm plans Fri 4 Dec 2026.
- With no forecast, `cold_outdoor` and `rain_outdoor` are 0, so Jonas's 10:24–15:18 day in three parks is valued as mild and dry. A day at or below 8 °C (features.py:14) would trigger the cold term; how often December gets that cold isn't checked here.

*Change:* at least 3 dates across seasons, plus a cold/wet forecast stub. **1 h**

**F5. Should fix: unknown tags read as 0 (line 97), and the day's composition isn't judged.**
- **Unknown tags.** Both parks carry only green_nature 2. The fully tagged Hyde Park break scores 0.096 for Jonas (crowds −0.44); the parks score 1.038.
- **Sensitivity.** With crowds 1, walking 1, outdoor 2 and photo 1 (my assumption of a typical park), the parks score 0.866 and Jonas's own gain is about +1.6. **The direction holds; the size is uncertain.**
- **Composition.** His day is Green Park → Serpentine → lunch → Kensington Gardens: three green walks, the last two in adjoining parks (map knowledge, **UNVERIFIED**). The additive model credits each in full, and parks have no near-copy rule.

*Change:* report a conservative and a typical tag fill; a reviewer sets the parks' tags (**10 min**); report the day's feel words; consider a park near-copy pair. **1 h**

**F6. Should fix: new cards dodge the nudge.** The `pl_*` cards have no popularity share, so the nudged solve favours them. It was kept on 7 of the 12 days I probed, including Jonas's park days. *Change:* regenerate popularity in the shadow copy, or report nudge-kept (F1). **0.5 h**

**F7. Note: "value" is a fair measure, but not the objective.**
- The solver also charges travel minutes and waits (planner.py:258, 241) and adds lunch and extra-place bonuses (line 304).
- The trip keeps among stop counts by minutes wrong (api.py `one`), so Batch 15's "what the planner maximises" is wrong. Report waits.
- Jonas's cost 12 → 18 is the lunch tier (£6 → £15 once fares fell £6 → £3, consistent with his under-£20 band). Value can't see it, so say so in the report.

**0.25 h**

## Gate diagnosis (`brain/scripts/gate_diagnose.py`)

**G1. Should fix: utility-blind isn't the least-travel day of the same shape.** A constant 3.0 (line 38) lifts every place over the floor and the m333 bar, and each prize (3.75 or more) dwarfs journey costs.
- **Blind days add places:** friends 8 vs 6, sam 7 vs 6, jonas+full 5 vs 4.
- **jonas+full's "structural" G11 is unsupported:** it rests on a 5-place blind day at 91 min, against the 80-minute travel limit.
- **Real preferences leak in:** lunch candidates use the real `liked`, and the nudge is accepted on real utilities.

*Change:* run blind at the real day's stop count; classify only same-count comparisons; ≥3 blind runs. **1 h**

**G2. Should fix: n = 2 at 4 s.** friends 5 Dec G11 fails 1 of 3 at 1 s, so passing 2 of 2 at 4 s happens 44% of the time with no effect at all. *Change:* label a day "intermittent" unless it fails ≥2 of 3 at 1 s, and need 3 of 3 passes at 4 s. **0.5 h**

**G3. Note: the G2b label is too narrow.** Blind removes both the floor and the m333 bar, so say "below the floor or the extra-place bar". The first cause found hides any second one. **0.25 h**

## Data that would enter planning

**D1. Should fix: a known closure is recorded as unknown.** `data/coffee.yaml:25` has `closed: []`. The same cached page (`9098e418…`) says "Open daily 10.00–18.00 (except for 24-26 December)", so the slot could be planned on Christmas Day. **0.1 h**

**D2. Should fix: the coffee slot is forced in and displaces a place.**
- **Mechanism:** it is a must-stop (api.py:1635) inside the fixed stop count (dayplan.py:866), and it counts in "Stops" (planner.py:267) where dinner doesn't. On a Relaxed day it removes a place the person asked for, against m346.
- **Missed by the check:** the loss check passes when the dropped place has u ≤ 0.1.
- **Passes:** it can't invent a venue (only `coffee.yaml` entries with a seating quote load), and it never counts as a meal (`breaks.classify` → "café").

*Change:* its own slot, like dinner, and a test that the places count is unchanged. **0.75 h**

**D3. Should fix: café entry is unknown, and its quotes are unchecked.**
- **Entry:** the café is inside the Science Museum. Worker B lists the ticket as unknown, and the page says "Book your free general admission tickets". The stop says nothing.
- **Quotes:** the header says the quotes are "checked by tests/test_coffee.py", but lines 63–68 check only that a quote exists.

*Change:* show entry on the stop; test that every quote is in the cache. **0.75 h**

**D4. Should fix: Kensington Gardens' gates (6am–4:30pm "as currently shown") apply all year.** The daylight clip keeps December safe; other months are wrong. *Change:* record "valid as read 1 Dec 2026" and re-check by date. **0.5 h**, plus Abram on the 2026 hours PDF if wanted (**10 min**)

**D5. Note: smaller claim and price issues.**
- `gp_price` adds toilets and refreshments, which its quote doesn't mention.
- The BOA price is picked by claim order, not linked to its experience.
- Household Cavalry charges every party member the £11 adult price, and its last admission (60 min before closing) isn't in the window.
- NMM's "Astronomers Take Over" venue is supported only by the page's label, which the quote should include.
- The Kensington Gardens sheet's £2.80 and £11.20 are car parking (checked).

**0.75 h**

**D6. Note: daylight handling is sound.**
- `clip_to_light` intersects access with sunrise–sunset and drops short windows. No stop fell outside daylight.
- Sunrise has no sourced test, unlike sunset (tests/test_sun.py:8): **UNVERIFIED**; add one (**0.25 h**).
- Worker B's "dusk about 15:55" is the sunset. Sourced dusk is about 33 min later (research/sources.csv:426), so "16:30 ≈ dusk" holds, for that reason.
- The coffee trigger measures 279 min where the gate reports 397 (coffee-probe.md). Use the gate's function. **0.25 h**

## Message to the lead

- Verdict: **yes with changes**. The shape is right, but two blockers stop any promotion resting on today's tables.
- **F1 (blocker):** `Plan.value` holds D113 nudge offsets (up to 1.2 a card). By own utilities:
  - friends+relaxed's +0.76 is really −0.06;
  - the family's +2.95 is about +0.9;
  - Jonas's +1.56 is about +1.9.
  - Use the person's own utilities plus the floor term.
- **F2 (blocker):** the family is a "stable gain" while its enjoyment fell 4.47 → 3.80 and the parks displaced its two best places. Add an enjoyment-loss rule and a per-day decomposition.
- **F3–F4:** 3 identical deterministic solves are one observation. Add a placebo arm (cards closed every date), ≥5 ABBA pairs, no concurrent jobs, ≥3 dates and a cold/wet forecast. Today's park result is December-only with no weather.
- **F5:** the parks' unknown tags read as 0. Jonas's gain survives a typical fill (+1.6), but his day is three green walks; consider a park near-copy rule.
- **G1–G2:** blind days add places (jonas+full 5 vs 4), so its "structural" label is unsupported. 0/2 at 4 s doesn't make a 1-of-3 failure "search time".
- **Data:**
  - the Energy Café's own page says closed 24–26 Dec, but `coffee.yaml` has `closed: []`;
  - the coffee slot sits inside the fixed stop count and displaces a place;
  - the coffee quote test doesn't check the cache;
  - Kensington Gardens' gates need a validity date.
- About 7–9 h of Claude time; Abram only for two 10-minute reviews.
