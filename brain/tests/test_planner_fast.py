"""m385 `fast_search` (Batch 17): the day's model handed to OR-Tools in the form its own filters check. It must be the
same model: every rule and every cost unchanged. Both encodings are built fresh (never searched) for a day that uses
every rule the planner has, and asked about the same routes: each route is accepted by both or by neither, at the same
objective."""

import random

import pytest
from ortools.constraint_solver import pywrapcp

from brain import planner
from brain.moments import Point
from brain.planner import Candidate, LegWeights, plan_day
from brain.travel import LondonEstimate

START = Point(lat=51.505, lon=-0.12)
LEGS = LegWeights(transfer_15_30=-0.3, transfer_30_plus=-0.7, packed_pace=-0.1, pace_mult=1.2, per_min=0.01)
DAY = (600, 1260)


def _day() -> tuple[list[Candidate], dict]:
    """Every rule at once: a variant group and a kind group, two area vibes (one allowed), three history stops (two
    allowed, never in a row), a rest (never first), a loved place, a ride along the river with a stop on its course,
    lunch and dinner slots (one each, lunch never first), the person's own time (one of its slots), a must-do, weak
    extra places, a money budget and a travel budget."""
    rng = random.Random(3)
    pts = [Point(lat=51.495 + rng.uniform(0, 0.025), lon=-0.15 + rng.uniform(0, 0.07)) for _ in range(12)]
    cands = []
    for k, p in enumerate(pts):
        cands.append(Candidate(
            f"p{k}", p, p, 35 + 10 * (k % 4), ((600, 1260),) if k % 3 else ((600, 840), (960, 1200)),
            round(rng.uniform(-0.6, 1.4), 3), cost_gbp=float(6 * (k % 4)),
            group="variants" if k in (0, 1) else None, kind="area" if k in (2, 3) else "moment",
            theme="history" if k in (4, 5, 6) else None, rest=k == 7, loved=k == 8,
            kind_group="kind" if k in (9, 10) else None))
    ride_from, ride_to = Point(lat=51.507, lon=-0.20), Point(lat=51.507, lon=-0.10)
    cands.append(Candidate("ride", ride_from, ride_to, 40, ((600, 1200),), 1.1, cost_gbp=8.0, ride=True,
                           route=(ride_from, Point(lat=51.507, lon=-0.15), ride_to)))
    cands.append(Candidate("on_course", Point(lat=51.5075, lon=-0.15), Point(lat=51.5075, lon=-0.15), 30,
                           ((600, 1260),), 0.9))
    for k in (0, 4, 8, 11):
        cands.append(Candidate(f"lunch@p{k}", pts[k], pts[k], 60, ((720, 900),), 0.0, cost_gbp=15.0, lunch=True))
        cands.append(Candidate(f"dinner@p{k}", pts[k], pts[k], 75, ((1110, 1260),), 0.6, cost_gbp=25.0, dinner=True))
    for k in (2, 9):
        cands.append(Candidate(f"mine@p{k}", pts[k], pts[k], 60, ((840, 900),), 0.0, mine="free"))
    args = dict(start_point=START, day_start=DAY[0], day_end=DAY[1], travel=LondonEstimate(), legs=LEGS, floor=-0.75,
                max_stops=6, forced_last=None, time_limit_s=0.3, max_wait_min=60, min_stops=None, budget_gbp=70.0,
                must_include=frozenset({"p11"}), stop_bonus=0.5, max_areas=1, buffer_walk_min=5, buffer_transit_min=10,
                lunch_bonus=5.0, lunch_not_first=True, max_theme=2, max_places=None, travel_budget_min=90,
                weak_below=0.2, weak_max=2)
    return cands, args


@pytest.fixture
def built(monkeypatch):
    """Each encoding of the same day, built but never searched (a search leaves bounds behind)."""
    models = []
    monkeypatch.setattr(pywrapcp.RoutingModel, "SolveWithParameters", lambda self, params: models.append(self))
    cands, args = _day()
    for fast in (False, True):
        assert planner._solve(cands, **args, fast=fast) is None
    return cands, models


def test_fast_search_accepts_the_same_routes_at_the_same_cost(built):
    cands, (slow, fast) = built
    n = len(cands)
    man = pywrapcp.RoutingIndexManager(n + 2, 1, [0], [n + 1])
    rng = random.Random(11)
    feasible = 0
    for _ in range(3000):
        route = [man.NodeToIndex(j) for j in rng.sample(range(1, n + 1), rng.randint(1, 7))]
        a, b = slow.ReadAssignmentFromRoutes([route], True), fast.ReadAssignmentFromRoutes([route], True)
        assert (a is None) == (b is None), [cands[man.IndexToNode(i) - 1].moment_id for i in route]
        if a is not None:
            feasible += 1
            assert a.ObjectiveValue() == b.ObjectiveValue()
    assert feasible >= 20   # enough of them are real days for the cost comparison to mean something


def test_each_rule_rejects_its_route_in_both_encodings(built):
    """Routes that break one rule each (and the same route without the break) are judged alike."""
    cands, (slow, fast) = built
    n = len(cands)
    man = pywrapcp.RoutingIndexManager(n + 2, 1, [0], [n + 1])
    at = {c.moment_id: man.NodeToIndex(j) for j, c in enumerate(cands, start=1)}
    broken = {
        "two variants": ["p0", "p1", "p11"], "two of a kind": ["p9", "p10", "p11"], "two areas": ["p2", "p3", "p11"],
        "history in a row": ["p4", "p5", "p11"], "a rest first": ["p7", "p11"], "lunch first": ["lunch@p0", "p11"],
        "two lunches": ["p0", "lunch@p0", "lunch@p4", "p11"], "ride and its course": ["ride", "on_course", "p11"],
        "own time twice": ["p2", "mine@p2", "mine@p9", "p11"], "no must-do": ["p0"],
    }
    for why, ids in broken.items():
        route = [at[i] for i in ids]
        assert slow.ReadAssignmentFromRoutes([route], True) is None, why
        assert fast.ReadAssignmentFromRoutes([route], True) is None, why


def test_a_fast_search_day_keeps_every_rule():
    cands, args = _day()
    plan = plan_day(cands, args["start_point"], DAY[0], DAY[1], args["travel"], LEGS, max_stops=6, time_limit_s=0.3,
                    budget_gbp=70.0, must_include={"p11"}, buffer_walk_min=5, buffer_transit_min=10, lunch_bonus=5.0,
                    lunch_not_first=True, travel_budget_min=90, weak_below=0.2, weak_max=2, fast=True)
    ids = [s.moment_id for s in plan.stops]
    by = {c.moment_id: c for c in cands}
    assert plan.status == "ok" and "p11" in ids
    assert ids[0] not in {"p7"} and not by[ids[0]].lunch
    assert sum(by[i].lunch for i in ids) <= 1 and sum(by[i].dinner for i in ids) <= 1
    assert sum(by[i].kind == "area" for i in ids) <= 1 and not {"p0", "p1"} <= set(ids)
    assert not ({"ride", "on_course"} <= set(ids))
    hist = [by[i].theme == "history" for i in ids]
    assert sum(hist) <= 2 and not any(a and b for a, b in zip(hist, hist[1:]))
    assert sum(by[i].cost_gbp for i in ids) <= 70.0


def test_travel_matrices_are_the_same_with_each_pair_asked_once():
    """m385: `_matrices` asks `travel` once per distinct pair of points; the values are those asked one by one."""
    import math

    cands, args = _day()
    travel = args["travel"]
    T, B = planner._matrices(cands, START, travel, 5, 10)
    n = len(cands)
    for j in range(1, n + 1):
        assert T[0][j] == math.ceil(travel.minutes(START, cands[j - 1].start))
        for i in range(1, n + 1):
            if i != j:
                assert T[i][j] == math.ceil(travel.minutes(cands[i - 1].end, cands[j - 1].start))
                walk = travel.mode(cands[i - 1].end, cands[j - 1].start) == "walk"
                mine = cands[i - 1].mine or cands[j - 1].mine
                assert B[i][j] == (0 if mine else 5 if walk else 10)
