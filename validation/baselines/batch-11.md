# Frozen baseline: batch 11 (29 Nov 2026; m374)

**The baseline Batch 12 is measured against.** Nothing here is re-run or edited later.

- **Commit:** `818cc90` (Brain code identical to `ae94d33`), branch `claude/pensive-euler-fftd63`.
- **Tests:** 760 passed, 0 failed.
- **London gate, 3 runs at `ae94d33`** (adaptive search on, as it was then):
  - G2b 4 / 4 / 4;
  - G11 6 / 6 / 6;
  - every other check 0 in every run;
  - **NOT PASSED** (`validation/london-examples/gate.md` of that commit).
- **Apps:** Android run 66 and iPhone run 126 (simulator build, upload off) passed at `ae94d33`.

**Solver bench at the same code** (`validation/solver-time/report.md`, 3 repeats each):

| | Fixed 1 s (`7d39fb8`) | Adaptive (`ae94d33`) |
|---|---|---|
| Latency per trip: median / p95 | 10.1 / 17.6 s | 10.2 / 33.1 s |
| Gate failures per repeat | 13.3 | 10.0 |
| Predicted utility a day (mean) | 1.31 | 1.25 |

**Known defect at this baseline:** the solver read a stop's end point for the ride-course rule and the gate its pin (start). Fixed in batch 12.
