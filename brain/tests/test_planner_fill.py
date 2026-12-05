"""m401 (Batch 21) `fill_fix`: two fallbacks of `plan_day` that left a day short. Off by default, and then exactly as
before.

B1  the floor relaxation counted dinner and coffee slots as places, so on a day that carried them it never fired;
B2  the bonus ladder returned its last rung, which could be empty or the one with the largest per-stop bonus, instead
    of the fullest plan any rung found."""
from dataclasses import replace

import pytest

from brain import planner
from brain.moments import Point
from brain.planner import Candidate, DayPlan, LegWeights, PlannedStop, plan_day
from brain.travel import LondonEstimate

START = Point(lat=51.505, lon=-0.12)
LEGS = LegWeights(transfer_15_30=-0.3, transfer_30_plus=-0.7)
DAY = (720, 1260)   # 12:00 to 21:00


def _evening(extra_slots=("dinner",)):
    """Six real places all below the floor, and dinner (and coffee) slots that are above it."""
    cands = []
    for k in range(6):
        p = Point(lat=51.505 + 0.002 * k, lon=-0.12 + 0.002 * k)
        cands.append(Candidate(f"p{k}", p, p, 40, ((720, 1260),), -1.0 - 0.1 * k))
    for k in range(4):
        p = Point(lat=51.505 + 0.002 * k, lon=-0.12 + 0.002 * k)
        if "dinner" in extra_slots:
            cands.append(Candidate(f"dinner@p{k}", p, p, 75, ((1110, 1260),), 0.6, dinner=True))
        if "coffee" in extra_slots and k < 3:   # three coffee venues to choose from
            cands.append(Candidate(f"coffee@c{k}", p, p, 30, ((720, 1260),), 0.4))
    return cands


def _places(plan):
    return [s.moment_id for s in plan.stops if s.moment_id.startswith("p")]


def _run(cands, **kw):
    return plan_day(cands, START, DAY[0], DAY[1], LondonEstimate(), LEGS, min_stops=3, max_stops=6, time_limit_s=0.4,
                    **kw)


@pytest.mark.parametrize("slots", [("dinner",), ("coffee",), ("dinner", "coffee")])
def test_b1_slots_are_not_places_when_the_floor_is_relaxed(slots):
    cands = _evening(slots)
    today = _run(cands)
    assert len(_places(today)) < 3                      # the defect: the relaxation never fired
    fixed = _run(cands, fill_fix=True)
    assert len(_places(fixed)) >= 3


def test_b1_a_day_without_slots_is_the_same_either_way():
    cands = _evening(())
    a, b = _run(cands), _run(cands, fill_fix=True)
    assert [s.moment_id for s in a.stops] == [s.moment_id for s in b.stops] and len(_places(a)) >= 3


def test_b1_off_by_default_reproduces_today():
    cands = _evening()
    a, b = _run(cands), _run(cands, fill_fix=False)
    assert [(s.moment_id, s.arrive_min) for s in a.stops] == [(s.moment_id, s.arrive_min) for s in b.stops]
    assert a.status == b.status


# ---- B2: the ladder ------------------------------------------------------------------------------------------------
def _plan_of(*ids):
    stops = [PlannedStop(i, 600 + 60 * k, 640 + 60 * k, 5, 1.0, 0.0) for k, i in enumerate(ids)]
    return DayPlan(stops, 1.0, ids[0] if ids else None, False, objective=1)


def _ladder(monkeypatch, rungs, **kw):
    """plan_day with the searches scripted: the first (the hard minimum) finds nothing, then one result per rung.
    Returns the plan and the bonus each search was asked for."""
    answers = iter([None, *rungs])
    seen = []
    monkeypatch.setattr(planner, "_solve_best", lambda usable, args: (seen.append(args.get("stop_bonus")), next(answers))[1])
    cands = [Candidate(f"p{k}", START, START, 30, ((600, 1200),), 1.0) for k in range(6)]
    return plan_day(cands, START, 600, 1200, LondonEstimate(), LEGS, min_stops=4, max_stops=6, **kw), seen


def test_b2_the_fullest_rung_wins_and_the_earliest_on_a_tie(monkeypatch):
    a, b, c = _plan_of("p0", "p1"), _plan_of("p0", "p1", "p2"), _plan_of("p3", "p4", "p5")
    rungs = [a, b, c, None, None]
    plan, seen = _ladder(monkeypatch, rungs)
    assert seen == [None, 0.0, 0.5, 1.0, 2.0, 4.0]
    assert plan.stops == [] and plan.status == "no solution"        # today: the last rung's answer, here nothing
    plan, _ = _ladder(monkeypatch, rungs, fill_fix=True)           # fixed: rung two's plan (3 stops; rung three ties)
    assert [s.moment_id for s in plan.stops] == ["p0", "p1", "p2"]
    assert plan.status == "could not fit 4 stops"


def test_b2_a_successful_rung_is_unchanged(monkeypatch):
    full = _plan_of("p0", "p1", "p2", "p3")
    answers = iter([None, _plan_of("p0"), full])
    monkeypatch.setattr(planner, "_solve_best", lambda usable, args: next(answers))
    cands = [Candidate(f"p{k}", START, START, 30, ((600, 1200),), 1.0) for k in range(6)]
    plan = plan_day(cands, START, 600, 1200, LondonEstimate(), LEGS, min_stops=4, max_stops=6, fill_fix=True)
    assert plan is full and plan.status == "ok"


def test_b2_with_the_real_solver_a_day_that_cannot_reach_the_number_still_has_its_best_plan():
    # two places only: four can never be met. Today and fixed both say so; the fixed day is never empty.
    cands = [replace(c, windows=((720, 1260),)) for c in _evening(())[:2]]
    fixed = plan_day(cands, START, DAY[0], DAY[1], LondonEstimate(), LEGS, min_stops=4, max_stops=6,
                     time_limit_s=0.4, floor=-5.0, fill_fix=True)
    assert fixed.stops and fixed.status == "could not fit 4 stops"
