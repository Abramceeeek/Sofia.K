# Batch 17: one-second reliability and better day construction (m384, m385)

**The London gate: GATESUMMARY**

**Summary:** SUMMARY

## 1. Commit and baseline

COMMITS

## 2. The one-second solver (worker A, `validation/planner-experiments/solver-b17.md`)

SOLVER

## 3. Dinner routing (experiment `meal_route`)

**The defect** (Batch 16): the planner's back-and-forth check (m353) skipped meal stops, so the friends' Friday
could go from lunch on the South Bank to the City and come back to the South Bank or the Strand for dinner. The gate's
G12 counts that; the planner never saw it.

**The fix** (`dayplan.backtracks(..., meals=True)`; `api.py`, the m353 step):
- **What is checked:** the whole sequence (places, lunch, dinner, a sit-down coffee), so a meal or coffee that comes
  back within 600 m of an earlier stop after going more than 3 km away is caught.
- **What happens then:** a slot that comes back ("dinner near Waterloo Bridge") is ruled out for that day and the
  **whole day is planned again** around that. The restaurant isn't just moved, and meals stay in the route
  calculation. A place that comes back is left out, as before.
- **What is respected:**
  - a meal at a place the traveller chose (a card they loved);
  - their own time.

  A generic "dinner near X" slot isn't a choice they made, so it is checked.
- **Tests** (`tests/test_meal_route.py`): the friends' exact Friday route.
  - Today's check misses the dinner; the whole-sequence check names it.
  - A chosen restaurant isn't flagged.
  - Own time, and a day that never leaves its area, never are.

**Result:** MEALROUTE

## 4. Full days: Good Discovery as the lowest eligible class (experiment `full_discovery`)

**The rule** (your decision; Full days only; Balanced and Relaxed unchanged):
- On a Full day, the match engine's class decides which places may be **extra** places beyond those asked for.
  - **Eligible:** a must-go, a strong match or a good discovery.
  - **Never eligible:** low confidence, poor match or not suitable.
  - The bar for an extra place drops from the strong-match bar (a 65% chance of Good) to the floor, but only for
    eligible places (`planner._weak`, `weak_ids`).
- The hard rules (hours, age, budget, exclusions) are unchanged.
- **A Full day may still end early;** the plan's free-time line says so.
- **An added discovery says it is one** on its stop: "Something to discover: added because you chose a Full day. It
  fits your answers less closely than your other stops."
- **What the engine sees on the friends' Friday:** 39 good discoveries, 1 strong match, 15 low confidence, 17 poor
  matches and 2 not suitable.

**Result:** FULLDISC

## 5. Loved places and the travel budget

**What was already true:**
- Every journey, to a loved place or not, counts in full towards the day's travel target. The solver's travel
  dimension sums every leg, and the gate's G11 counts every minute.
- The person's money budget counts fares and is a hard limit in the solver.
- v0 has no user-set hard travel limit: the pace's travel budget is a soft target.

**What a loved place changes:** only the preference side. Its journey isn't penalised for the person's pace
(`LegWeights.penalty(..., loved=True)`), because they said it's worth going to. That is preference value, kept apart
from travel burden as you asked.

**What was missing, now built** (experiment `travel_said`):
- A day over its pace's target says so on its summary, with the minutes.
- It names the journeys to the places the person loved, and how much of the travel they are. Example from the
  family's Friday: "More travel than your usual today: about 102 min of journeys, against about 60 for your pace. 42
  min of it is getting to A park break: the Serpentine, kept because it's a place you said you loved."
- The diagnostic (`gate-diagnosis.md`) lists each failing day's journeys to loved places beside its travel.

**Result:** TRAVELSAID

## 6. The cafés and the sit-down coffee

CAFES

**What the "£11" in Batch 16 meant:**
- It was the model's money-equivalent of 0.275 of predicted enjoyment, at the population's average cost weight
  (D113's "0.1 ≈ £4").
- It is not money anyone would spend or lose. The person's own cost weight is uncertain: its 95% range spans about 20
  times (D127).
- From this batch, enjoyment losses are given in the model's own units only.

## 7. The family's Greenwich Saturday

GREENWICH

## 8. History v1 and v2 after the changes

HISTORY

## 9. Tests and the London gate

GATES

## 10. Remaining release blockers and Batch 18

NEXT
