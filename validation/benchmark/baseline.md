# The frozen baseline after the two planner fixes (28 Nov 2026, batch 10; Abram, m369)

Abram: "fix the two planner bugs first, then freeze the resulting baseline before starting the benchmark work". **Every later change to the engine or the planner is measured against this baseline,** on the same checks and with the same sealed travellers.

| | Value |
|---|---|
| **Baseline commit** | `dbd6b8f`. Its Brain code and data are identical to `bc02052`, where the gate, examples, engine bench and itineraries ran: `git diff bc02052 dbd6b8f -- brain/src brain/data` is empty |
| Brain tests | 718 passed, 0 failed (`dbd6b8f`) |
| London gate, 3 runs | **NOT PASSED:** G2b 7 / 7 / 6, G11 6 / 6 / 7, G12 1 / 0 / 0, everything else 0 (`validation/london-examples/gate.md`, `validation/planner-fixes/report.md`) |
| Itineraries | `validation/planner-fixes/itineraries-bc02052-run1.json` and `-run2.json` (every gate traveller's trip) |
| Engine bench | `validation/engine-bench/bc02052.json` and `.md` |
| Preference benchmark v2, sealed test travellers | `validation/benchmark/results/sealed-test.md`, raw `test-{A,B}-after.json.gz` ("after" is `bc02052`) |
| Android, iPhone | run 65, run 125 (no upload): both passed |

**The sealed test travellers** (seeds 100–104, 16 archetypes, 80 per truth source) were run once, for this report.
- **Not reused for every later change** (corrected after the independent review, `review.md`). A later decision gets a fresh test salt, and every sealed run is logged.
- Truth source A has already shaped the engine (two thresholds in batch 9), so it can't count as held out.
