# Why the London gate still fails: the ranked causes (batch 12, workstream 2; 29 Nov 2026)

**Measured at `f29265e`** (adaptive search off, the ride-course fix in) by `brain/scripts/gate_diagnose.py`:
- **The funnel:** each failing day's path from ready cards to plannable places, observed in the real planner (`report.md`).
- **The counterfactuals:** each failing traveller's trip again, with one rule relaxed at a time. They're diagnostic only, one run each, so a single check appearing or vanishing is weak evidence.

**The gate at this commit, 3 runs:** G2b 6/6/5, G11 7/7/8, G12 1/1/0; every other check 0. **NOT PASSED.**

**The headline: the remaining failures are mostly rules pulling against each other, not missing places.** Every failing day had 30–41 plannable places, so more places alone won't fix them. Two data gaps are real and narrow.

| # | Cause | Kind | The evidence | Fails it explains | What would fix it (whose call) |
|---|---|---|---|---|---|
| 1 | **A loved place pulls the day across London.** m331 makes one loved place a day's must-do and never refuses it for distance. But the day starts at the centre, so the other places are near the centre, not near the loved place | Rule conflict: m331 against G11 | Relaxing the loved-place pull removes 8 of the 14 G2b/G11/G12 failures. But it breaks other checks (G3, a loved place reflected), so all-check failures rise 14 → 17, and utility falls 21.62 → 20.60. Jonas: the Garden at 120 and St Dunstan (the City), then Hyde Park (loved). The family the same | Most G11: the family ×2, Jonas, Sam, the friends; and two G2b | **Abram:** build the day around the loved place's area, either by starting the plan there or by choosing its other places near it (a planner change). **Data:** more places near the loved places that suit these travellers (gap A below) |
| 2 | **The history cap fights a history lover.** D127 allows at most two history-and-culture stops a day. Priya and Dan's best remaining places are all history: the V&A, the Natural History Museum, the British Library, Evensong, the Queen's House | Rule conflict: D127 against G2b | Relaxing the cap removes both of their G2b days (ending 107 and 117 min early), and **utility rises most of any test, 21.62 → 24.58** | Priya ×2 | **Abram:** keep the cap for most people, but lift it (to 3 or 4) for someone whose stated interest is history and culture (a planner change) |
| 3 | **A Relaxed day has no break rule in the solver.** The gate wants a break within every 3 h of visits; the solver has no such constraint | Planner gap | The friends' Relaxed day: 397 min of visits without a break; no relaxed rule changes it | friends+relaxed G2b | **Claude, with Abram's approval:** a break constraint for Relaxed days (about 2 h) |
| 4 | **Few quiet, low-cost places near the centre for a gentle traveller.** Jonas has only 4 plannable places within 20 min of the centre; the others have 8–12 | Data gap | The funnel (`report.md`, Jonas) | Jonas's G11 (with cause 1) | **The pipeline:** gap B below |
| 5 | **The travel budget, the strong-match bar, the extra-place limits and the detour rule** | Weak, noisy evidence | Each removes or adds 1–2 checks in a single run, with small utility costs | — | Re-test after causes 1–3 |

**For the pipeline's first run** (`brain/data/pipeline/london/gaps.yaml`):
- **A.** Places near the loved parks and the river, in Hyde Park and Kensington, and in Greenwich, that suit a gentle family or a quiet, low-spend day.
- **B.** Quiet, low-cost places within 1.5 km of the centre.

**The counterfactual table:** `report.md`, end. **The raw data:** `diagnosis.json`, `counterfactuals.json`.
