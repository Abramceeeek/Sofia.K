# The two planner fixes (m369): verification report (28 Nov 2026)

**Commit tested:** `bc02052`, with the fixes. Every result below ran there, in a clean checkout of that commit.
- **The commit before the fixes:** `f61c91f`.
- **The final commit `dbd6b8f`:** identical in the Brain's code and data. It only updates one old test (`git diff bc02052 dbd6b8f -- brain/src brain/data` is empty), and its full suite is reported below.

## Tests

| Run | Passed | Failed |
|---|---|---|
| Targeted: `test_planner_fixes.py` (12), `test_kept_out.py` (8), `test_match.py` (12), `test_preferences.py` (28) | all | 0 |
| Full Brain suite on `bc02052` | 713 | **1**: `test_kept_out.py::test_a_place_they_didnt_enjoy_keeps_out_places_of_the_same_kind`, which asserted the old kind ban Abram has now replaced. Rewritten to the approved rule in `dbd6b8f` |
| Full Brain suite on `dbd6b8f` | see `suite-final.txt` (reported in the batch summary) | |

## The London gate (3 runs on `bc02052`): NOT PASSED

| Check | Before the fixes (`f61c91f`) | After (`bc02052`), runs 1 / 2 / 3 |
|---|---|---|
| G2b: the day matches its Day Feel | 5 | **7 / 7 / 6** |
| G11: travel within the pace's budget | 5 | **6 / 6 / 7** |
| G12: no serious route defect | 0 | **1 / 0 / 0** |
| G4: no place they didn't enjoy, no kind they said isn't for them (the new rule) | – | 0 / 0 / 0 |
| G4 old kind rule (no longer blocking) | 0 | 4 (the places the fix lets back in) |
| Every other check | 0 | 0 |

**The new failures are all the friends traveller,** who didn't enjoy the British Museum:
- **Before:** they passed every check, with all 15 museums kept out.
- **After:** museums are allowed back, and their Full days end 46–60 min early (G2b). One day has 152 min of travel against a 120-min budget (G11), and run 1 has a route back to dinner after going 3 km away (G12).
- **Every other traveller's result is the same as before.**

**Why: the solver's time, not the dislike rule.** `solverdiag.py`, on a quiet machine, the friends only:

| Commit | Solver limit per search | G2b | G11 | G12 | Places a day |
|---|---|---|---|---|---|
| `f61c91f` (before) | 1.0 s (production's) | 0 | 0 | 0 | 8, 7 |
| `f61c91f` | 3.0 s | 0 | 0 | 0 | 8, 7 |
| `bc02052` (after) | 1.0 s | **2** | 0 | 0 | 6, 6 |
| `bc02052` | 3.0 s | 0 | 0 | 0 | 8, 7 |

With 15 more candidate places, one second isn't enough for the solver to find the full day. At three seconds the fixed planner plans the same full days as before. **Production uses 1.0 s** (`BRAIN_PLANNER_TIME_LIMIT_S`), so a real traveller who disliked one museum can now get a shorter day. **Decision for Abram** (§5).

## Did the actual itinerary change? Yes, as intended, for three of the six travellers

Every gate traveller's trip was planned through the real API, on both commits, twice each (`itinerary-*.json`, `itins.py`):
- **Noise:** the old commit planned identically both times (0 of 16 days differ). The fixed commit differed from itself on 2 days.
- **Changes from the fix:** **5 of 16 days changed in both runs of the fixed commit.**

| Traveller | Didn't enjoy | Kept out by the old rule | Days changed | Now planned (examples) |
|---|---|---|---|---|
| Sam | the British Museum | all 15 museums | 2 of 2 | the Hunterian Museum, the Wellcome Collection's Reading Room, the National Portrait Gallery |
| Jonas | Big Ben, the Sky Garden | 9 historic sites, towers and roof gardens | 1 of 1 | St Dunstan-in-the-East, the Garden at 120 (a roof garden like the Sky Garden: planned with a small penalty) |
| The friends | the British Museum | all 15 museums | 2 of 2 | (their days change; see the gate above) |
| Priya, the family, Margaret | Camden Market, Hampstead Heath ponds | 1–5 places | 0 | unchanged |

No disliked place itself was planned for anyone (G4 0 in every run).

## The closures

- **The planner reads them.** `open_on` excludes:
  - the Natural History Museum on 24–26 Dec;
  - St Dunstan-in-the-East on 25–26 Dec and 1 Jan;
  - the Bank of England Museum and the Garden at 120 on 25 and 28 Dec and 1 Jan.

  The days either side stay open.
- **Through the real planner:** the Natural History Museum, asked for on 25 Dec, isn't planned; asked for on 23 Dec, it is (`test_the_real_planner_never_plans_the_museum_when_its_closed`).
- **A test now checks every ready card:** each festive closure its text states is one the planner reads. 0 missing.

## The apps

Android run 65 and iPhone run 125 (simulator build, upload off) both succeeded on `bc02052`. No app code changed.

## 5. Decision for Abram

**The fixed rule costs the friends traveller a shorter day at production's one-second solver limit.** The options, Claude's recommendation first:

1. **Keep the fix and give the planner more search time only when the candidate list is long**, for example 2 s above 60 candidates (about 1 h, GUESS). This costs some response time on the free server; measured on the gate before and after.
2. **Keep the fix as it is,** and treat the shorter days under the Day Feel workstream (`decisions/workstreams.md`, #1).
3. **Not recommended: restore the kind ban.** It goes against your m369 decision, and it only hid the problem by giving the solver fewer places.

Nothing has been changed for this; the gate isn't weakened.
