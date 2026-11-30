# Planner rule conflicts: the experiments (batch 13, m376)

> **Correction (batch 14, m378):** this report's comparison counted nine travellers: the gate's eight plus a second
> Priya asking for a history-heavy day. Her results were therefore counted twice.
> - On the gate's eight travellers, today's planner has 13.3 failures (as the frozen Batch 11 baseline), not 15.3.
> - The history cap is +15% predicted enjoyment, not +21%.
> - The fewest-failures combination is −32%, not −18%.
>
> The conclusions stand. See `baseline-reconciled.md`. The text below is unchanged.

**Recommendation (for Abram's approval; nothing is adopted):**
- **Adopt the personalised history cap of three** for a stated history-and-culture interest, together with
  `history_kinds` (no two history stops of the same kind in a day) — see §3 for the kinds result.
- **Don't adopt** loved-place anchoring (hard or soft) or the recovery-break rule as built. Every version reduced
  gate failures somewhere and lowered predicted enjoyment.
- **Two decisions for you:** the explicit history-heavy day (a cap of four) can't take effect while D127's "never two
  in a row" stands; and the gate counts a quiet museum visit as a break, which your batch 13 definition doesn't.

Nothing live changed: every rule is off unless named in `BRAIN_PLANNER_EXPERIMENTS`, which is never set in Render.
The friends' round build, `main` and `render.yaml` are untouched.

## 1. How it was measured

- **Bench:** `brain/scripts/solver_budget_bench.py run --budget 1.0 --repeat 3 --experiments …`.
  - Every London-gate traveller, plus Priya and Dan asking for a history-heavy day (`history_day`).
  - The real API, a fixed 1 s search, a fresh app each repeat, identical inputs.
  - The gate's own checks score each trip.
- **Data:** the runs are in `data/`; every configuration side by side is in `compare.md`.
- **Commits:**
  - `3205091`: the five configurations A–E as specified;
  - `ce4d0ab`: the revised recovery rule, the soft anchor and the combinations;
  - `59c5d9c`: `history_kinds`.
- **The baseline reproduces:**
  - A at `ce4d0ab` equals A at `3205091`: 15.3 failures and 1.48 utility a day.
  - On the gate's eight travellers, A has 13.3 failures, the same as the frozen Batch 11 baseline at fixed 1 s
    (`validation/baselines/batch-11.md`).
- **Solver noise:** a traveller the rule doesn't touch can move by about 0.7 failures between configurations. The
  friends (interest: food, so their cap stays at two) went from 3.3 to 4.0 under the history cap. Smaller differences
  than that are noise.
- **Predicted utility is the model's estimate**, not a measured feeling. Synthetic travellers can't show that a day
  feels better (CLAUDE.md: never claim real-world quality from synthetic results).

## 2. Every configuration (3 repeats each)

| Configuration | Gate failures (8 travellers) | Day Feel G2b | Travel G11 | Route G12 | Other | Utility a day | Median / p95 s |
|---|---|---|---|---|---|---|---|
| **A** current planner | 15.3 (13.3) | 7.3 | 7.7 | 0.3 | 0 | **1.48** | 10.2 / 17.7 |
| **B** hard anchor | 17.0 (13.0) | 8.0 | 5.0 | 0 | 4.0 (G2a) | 1.11 | 15.9 / 21.6 |
| **C** history cap | 12.0 (12.0) | 4.0 | 7.7 | 0.3 | 0 | **1.79** | 10.2 / 17.8 |
| **D** recovery, first version | 13.3 (11.3) | 6.3 | 6.7 | 0.3 | 0 | 1.38 | 10.3 / 24.9 |
| **E** B + C + D | 8.3 (8.3) | 4.0 | 2.3 | 0 | 2.0 | 1.29 | 13.4 / 21.6 |
| recovery, revised | 15.0 (13.0) | 7.3 | 7.7 | 0 | 0 | 1.48 | 12.4 / 33.3 |
| soft anchor | 13.3 (10.3) | 11.7 | 1.7 | 0 | 0 | 1.00 | 11.7 / 20.8 |
| history + revised recovery | 11.3 (11.3) | 3.3 | 7.7 | 0.3 | 0 | 1.78 | 12.8 / 32.9 |
| history + soft anchor | 7.0 (7.0) | 6.0 | 1.0 | 0 | 0 | 1.21 | 10.1 / 20.7 |
| history + soft anchor + revised recovery | 7.3 (7.3) | 6.3 | 1.0 | 0 | 0 | 1.22 | 13.1 / 40.5 |
| **history + kinds** (`59c5d9c`) | 12.0 (12.0) | 4.3 | 6.7 | 1.0 | 0 | **1.72** | 10.3 / 20.2 |

**The fewest gate failures (7.0, history plus the soft anchor) come with 18% less predicted enjoyment than today.**
By Abram's rule ("No configuration should be accepted simply because it reduces the number of gate failures"), it is
not accepted. Only the history cap improves both. A loved place was planned in every trip of every configuration
(27 of 27): anchoring never changed whether a loved place was included, only how the day around it was built.

## 3. Each rule

### History capacity: improved

- **Gate failures:** 15.3 → 12.0. All the change is Day Feel (7.3 → 4.0): Priya's Balanced days stop ending early.
- **Priya:**
  - **Enjoyment:** her trip's predicted enjoyment rises from 7.20 to 9.97 (+38%), with no failures left.
  - **History stops:** three a day, never two in a row (D127's other rule), each day with 3.8 kinds of stop.
- **Margaret** (also history): +0.12.
- **Everyone else:** unchanged. Their cap stays at two, so the rule never touches them.
- **Latency:** unchanged.
- **The official gate, 3 runs at `89798cc`**, with the cap (`gate-history.md`) and without it (`gate-baseline.md`, the
  same commit):
  - **Day Feel:** 4 / 5 / 4 with the cap, against 6 / 6 / 6 without it.
  - **Travel:** 7 / 6 / 7 against 7 / 7 / 7.
  - **Route defects:** 1 / 1 / 1 against 1 / 0 / 1. It's the friends' Friday in both: back to dinner near the river
    after going more than 3 km away. The friends' inputs don't change under this rule, so it's solver variance on a
    day the cap doesn't touch.
  - Every other check passes in every run of both. **NOT PASSED** either way: Day Feel and travel failures remain.
- **Similar museums (Abram: "prevent ODYS from treating four very similar museums as four genuinely different
  experiences"):**
  - On Priya's Sunday under the cap of three, the Courtauld and the National Portrait Gallery were planned on the
    same day: two painting galleries, counted as two experiences.
  - `history_kinds` (`brain/data/history_kinds.yaml`) puts the 28 history cards into 11 kinds of experience, and the
    experiment allows one of a kind a day. The classification is Claude's, from each card's own text: Abram reviews
    it.
  - **Result, 3 repeats:**
    - **Repeated kinds:** days where Priya or Margaret had two history stops of one kind fall from 7 of 27 to
      0 of 27.
    - **Priya's Sunday:** Dickens's house, British Library Treasures and the Courtauld, in place of two painting
      galleries.
    - **Cost:** her trip's predicted enjoyment is 0.2 lower (9.97 → 9.77), still +36% on today.
    - **Gate failures:** unchanged (12.0).
    - **Kinds a day:** 4.04 (was 3.84).
  - **The official gate, 3 runs at `b9e8bb5`** (`gate-history+history_kinds.md`; the planner code is the same as
    `89798cc` with no experiment on):
    - **Day Feel:** 3 / 5 / 4, against the baseline's 6 / 6 / 6.
    - **Travel:** 6 / 6 / 7, against 7 / 7 / 7.
    - **Route defects:** 0 / 1 / 1, against 1 / 0 / 1.
    - Every other check passes in every run. NOT PASSED: Day Feel and travel failures remain. Nothing is worse than
      the baseline.
  - **Route defects 1.0:** all three are the friends' (back to dinner near the river). The friends are untouched by
    the rule. Their trip flips between two solver outcomes in every configuration (1.44 or 2.39), and only the 1.44
    plan has the defect.
- **The history-heavy request (a cap of four) never takes effect.** With D127's "never two in a row", a five- or
  six-place day holds at most three history stops. Priya's history-heavy day was the same as her ordinary one in
  every repeat. Making four possible means relaxing D127's adjacency rule for that request: Abram's decision.

### Loved-place anchoring: regressed

- **Hard anchor (B):**
  - **What it does:** the stretch's places come only from within 2–3 km of the loved place.
  - **Travel:** better (7.7 → 5.0).
  - **Days:** four more days with fewer places than asked (G2a), because the anchored pools didn't hold enough
    suitable places.
  - **Enjoyment:** 1.48 → 1.11.
    - The family's trip fell from 4.48 to 0.10.
    - Jonas's fell from 1.00 to −0.39.
  - **Latency:** +5.7 s median.
- **Soft anchor:**
  - **What it does:** every place stays, and each km beyond 1.5 km from the loved place costs 0.25 utility, at most
    1.0.
  - **Travel:** the best result of any rule (7.7 → 1.7).
  - **Day Feel:** much worse (7.3 → 11.7).
  - **Enjoyment:** 1.48 → 1.00.
    - Jonas 1.00 → −0.92.
    - The friends 2.07 → 0.46.
    - The family 4.48 → 1.91.
- **Why:** the planner already charges each journey by the person's own travel weights (`LegWeights`). An anchor adds
  a second, fixed charge for distance, and so trades the person's enjoyment for the gate's travel budget. The
  conflict is between G11's fixed budget per pace and the person's own trade-off. No anchor can resolve it without
  costing enjoyment.
- **Signals stay distinct:** an explicit must-go, a loved place, positive feedback and an unknown preference are
  untouched by both versions. A loved place is never a hard requirement (m331 unchanged).

### Recovery and breaks: no improvement as built

- **First version (D):**
  - **What it did:** it planned British Library Treasures (a Quiet museum) as the friends' Relaxed "break".
  - **Effect:** that cleared their Day Feel failure and cut their trip's predicted enjoyment from 2.67 to 0.57.
  - **The flaw:** a museum visit is visiting, not resting (Abram's separation of travel, walking, visiting, resting
    and waiting).
- **Revised rule (`ce4d0ab`):**
  - **What it does:** breaks are only places to rest (parks, gardens, a seated foyer: Resting or Calm), with little
    walking. A break is kept only if the day loses at most 0.1 utility (D113's tolerance, about £4).
  - **It never applied, in 45 tries:**
    - the solver left the break out 27 times;
    - the run stayed too long 12 times;
    - the break cost 0.28–2.69 utility 6 times.
  - **Latency:** p95 rose from 17.9 to 33.3 s for no change.
- **Why:** the model has no fatigue term (`β9·fatigue` isn't estimated yet). A break's cost (a place left out) is
  visible to it and its benefit isn't. Synthetic utility can't settle this trade-off.
  - It needs real ratings: the human pilot's per-stop ratings (`validation/human-pilot/methodology.md`), with "time
    since the last break" added as a covariate. The pilot design doesn't record it yet; adding it is a small change
    once the pilot is approved.
- **Needs stay traveller-specific:**
  - a Relaxed day (Day Feel) 120 min;
  - a gentle pace (Pace) 150 min;
  - children 120 min;
  - nobody else.
  - Day Feel and Pace stay separate inputs. No waiting, no compulsory identical breaks.
- **The gate's measure differs from Abram's definition:** G2b counts a Quiet stop (a museum gallery) as a break. A
  stricter measure would be a tightening, never a weakening, but it changes a release blocker: Abram's decision.

## 4. Pipeline and the new places

See `validation/pipeline/pilot-report.md` (runs 1 and 2) and `shadow.md`.

- **Run 2 for Jonas** (quiet, free or cheap, within 1.6 km of the centre):
  - **First selection:** 29 "parks", mostly not visitor places or not official sites. It had other-language copies
    of St James's Park, a tube station, a cocktail bar, a medical practice and encyclopaedia links, and no church.
    This Overture release names churches `christian_place_of_worship`, never `church_cathedral`.
  - **Fixed deterministically, kept as a test fixture:**
    - discover warns about such categories;
    - the categories take turns;
    - directory sites and station or clinic names are filtered;
    - one official page is one place;
    - a park matches its card from its edge.
  - **Result:** 26 candidates, nine of them central churches.
- **Research (one Sonnet worker, six records):**
  - **Quotes:** 85 of 85 found in the stored pages.
  - **Missing on the pages:** three churches state no visiting hours or price on their stored pages. St James's
    Piccadilly's only page is a 2008 copy on a listings site. They stay research-ready: unknown is never free.
- **Planner-safe** now also needs:
  - hours the planner can read;
  - no open conflict between official pages (Benjamin Franklin House's own pages disagree on its hours);
  - dates on every closure (the Household Cavalry Museum is closed 5–6 Dec, two of the gate's dates).
- **Is the rule over-restrictive?** For a free, always-open garden that quotes "free" and "open 24 hours", no:
  it passes. A garden open "to dusk" needs a person to write the times. A church whose page never says "free" stays
  out, as Abram ruled.
- **Planner-safe: 3 of 16** (the Household Cavalry Museum, the British Optical Association Museum, the National
  Maritime Museum).
- **Did the new places help? Not yet.** Shadow evaluation (`validation/pipeline/shadow.md`): every gate traveller
  planned once with today's cards and once with the 3 planner-safe records added, in a copy of the data, with one run
  each.
  - **Only the British Optical Association Museum was planned:** it went into 6 of 8 trips, because it is free and
    central.
  - **Gate failures:** fewer for Jonas (1 → 0) and Jonas on a Full day (2 → 1).
  - **Predicted enjoyment:** lower in 5 of those 6 trips (Jonas 1.00 → −0.11, Sam 0.86 → −0.28, the friends'
    Relaxed trip 2.67 → 1.80).
  - **Why:** the same conflict as the anchor. A central place cuts travel, so the planner takes it over farther
    places the person would enjoy more.
  - **Two caveats:**
    - the museum's tags are derived from its record, with unknown as 0, and its 60-minute visit is a default
      guess;
    - it is booking-only, and the shadow card doesn't model tour times.
  - The friends' trip, which planned no new card, moved 4 → 1 failures in the same single run: one shadow run is
    within the solver's noise.
- **What Jonas actually lacks:** central **green** places. His stated interest is nature; quiet churches and small
  museums aren't it. Run 3 should target central gardens with official pages (the Royal Parks, the City of London's
  gardens), not Overture's noisy "park" category.

## 5. Blockers and what needs Abram

Hours are Abram's.

1. **Approve (or not) the history cap of three with `history_kinds`, and review the 11 kinds**
   (`brain/data/history_kinds.yaml`). About 20 min. If approved, making it permanent is about 1 h of engineering:
   - the experiment flag becomes the default;
   - tests;
   - the gate three times.
2. **The history-heavy day:** relax D127's adjacency rule for an explicit request, or drop the cap of four. About
   5 min.
3. **Whether G2b should stop counting a Quiet museum visit as a break** (a tightening). About 5 min.
4. **G11 versus enjoyment:** the remaining travel failures conflict with the person's own trade-off. Anchoring can't
   resolve it without costing enjoyment. Either the budget per pace is reviewed against real ratings, or the failures
   stay as an honest signal. No hours now.
5. **Recovery:** wait for the pilot's ratings before any break rule. None now.
6. **Pipeline:** the three planner-safe records wait in the review queue (D91: a person marks them ready). About
   15 min. Run 3 (central gardens for Jonas) is about 2 h of engineering and a Sonnet worker, and needs no decision.
