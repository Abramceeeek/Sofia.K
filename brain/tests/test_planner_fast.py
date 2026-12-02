"""m385 `fast_search` (Batch 17): the day's model handed to OR-Tools in the form its own filters check. It must be the
same model: every rule and every cost unchanged. Both encodings are built fresh (never searched) for a day that uses
every rule the planner has, and asked about the same routes: each route is accepted by both or by neither, at the same
objective."""

import math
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


# ---- m387 (Batch 18): the traveller's own travel maximum and `travel_budget_v2`, in both encodings ----------------

def _build(monkeypatch, **over) -> tuple[list[Candidate], list]:
    """Both encodings of `_day()` with these arguments changed, built but never searched."""
    models = []
    monkeypatch.setattr(pywrapcp.RoutingModel, "SolveWithParameters", lambda self, params: models.append(self))
    cands, args = _day()
    for fast in (False, True):
        assert planner._solve(cands, **{**args, **over}, fast=fast) is None
    return cands, models


def _travel(cands: list[Candidate], ids: list[str]) -> list[int]:
    """Each leg's minutes along a route (the journey back isn't one of the day's), as the solver counts them."""
    T, _ = planner._matrices(cands, START, LondonEstimate(), 5, 10)
    at = {c.moment_id: j for j, c in enumerate(cands, start=1)}
    nodes = [0] + [at[i] for i in ids]
    return [T[a][b] for a, b in zip(nodes, nodes[1:])]


def _routes(cands: list[Candidate], rng: random.Random, n: int) -> list[list[str]]:
    """Random routes, each holding the must-do p11 (so more of them are real days)."""
    others = [c.moment_id for c in cands if c.moment_id != "p11"]
    out = []
    for _ in range(n):
        ids = rng.sample(others, rng.randint(0, 5))
        ids.insert(rng.randint(0, len(ids)), "p11")
        out.append(ids)
    return out


def test_fast_search_accepts_the_same_routes_with_the_travel_limit_and_v2(monkeypatch):
    """The hard maximum (a capacity), the must-go exception and the steeper cost: the same model in both encodings."""
    cands, (slow, fast) = _build(monkeypatch, travel_max_min=60, soft_skip=frozenset({"p11"}), steep_cost=50)
    n = len(cands)
    man = pywrapcp.RoutingIndexManager(n + 2, 1, [0], [n + 1])
    at = {c.moment_id: man.NodeToIndex(j) for j, c in enumerate(cands, start=1)}
    feasible = over_limit = 0
    for ids in _routes(cands, random.Random(5), 3000):
        a = slow.ReadAssignmentFromRoutes([[at[i] for i in ids]], True)
        b = fast.ReadAssignmentFromRoutes([[at[i] for i in ids]], True)
        assert (a is None) == (b is None), ids
        if a is not None:
            feasible += 1
            assert a.ObjectiveValue() == b.ObjectiveValue()
            assert sum(_travel(cands, ids)) <= 60   # never past the traveller's own maximum
        elif sum(_travel(cands, ids)) > 60:
            over_limit += 1
    assert feasible >= 20 and over_limit >= 20


def test_the_travel_limit_rejects_a_route_only_for_its_travel(monkeypatch):
    """A route within every other rule is accepted below the limit and rejected above it, in both encodings, and the
    limit adds no cost of its own."""
    route = ["p11", "p8"]
    total = sum(_travel(_day()[0], route))
    cands, (free_slow, free_fast) = _build(monkeypatch)
    n = len(cands)
    man = pywrapcp.RoutingIndexManager(n + 2, 1, [0], [n + 1])
    at = {c.moment_id: man.NodeToIndex(j) for j, c in enumerate(cands, start=1)}
    idx = [[at[i] for i in route]]
    base = free_slow.ReadAssignmentFromRoutes(idx, True).ObjectiveValue()
    assert free_fast.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() == base
    _, (at_slow, at_fast) = _build(monkeypatch, travel_max_min=total)
    assert at_slow.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() == base
    assert at_fast.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() == base
    _, (under_slow, under_fast) = _build(monkeypatch, travel_max_min=total - 1)
    assert under_slow.ReadAssignmentFromRoutes(idx, True) is None
    assert under_fast.ReadAssignmentFromRoutes(idx, True) is None


def test_v2_costs_the_soft_target_without_the_must_go_journey_and_steeply_past_its_allowance(monkeypatch):
    """`travel_budget_v2`: the soft target's cost counts every journey except those to the must-go (p11), at
    TRAVEL_OVER_COST a minute past the target and `steep_cost` more past the target plus STEEP_AFTER. Checked against
    the same day with no soft target at all, route by route, in both encodings."""
    target, steep = 20, 50
    cands, (none_slow, none_fast) = _build(monkeypatch, travel_budget_min=None)
    _, (v2_slow, v2_fast) = _build(monkeypatch, travel_budget_min=target, soft_skip=frozenset({"p11"}),
                                   steep_cost=steep)
    _, (old_slow, old_fast) = _build(monkeypatch, travel_budget_min=target)
    n = len(cands)
    man = pywrapcp.RoutingIndexManager(n + 2, 1, [0], [n + 1])
    at = {c.moment_id: man.NodeToIndex(j) for j, c in enumerate(cands, start=1)}
    cost = lambda x: planner.TRAVEL_OVER_COST * max(0, x - target)  # noqa: E731
    checked = 0
    for ids in _routes(cands, random.Random(9), 600):
        idx = [[at[i] for i in ids]]
        a = none_slow.ReadAssignmentFromRoutes(idx, True)
        if a is None:
            continue
        legs = _travel(cands, ids)
        total = sum(legs)
        soft = total - legs[ids.index("p11")]   # the must-go's own journey is the accepted exception
        want_v2 = cost(soft) + steep * max(0, soft - target - planner.STEEP_AFTER)
        for model in (v2_slow, v2_fast):
            assert model.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() - a.ObjectiveValue() == want_v2, ids
        for model in (old_slow, old_fast):   # today's: every journey, at TRAVEL_OVER_COST only
            assert model.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() - a.ObjectiveValue() == cost(total)
        assert none_fast.ReadAssignmentFromRoutes(idx, True).ObjectiveValue() == a.ObjectiveValue()
        checked += 1
    assert checked >= 20


def test_a_searched_day_never_passes_the_travel_limit_in_either_encoding():
    cands, args = _day()
    for fast in (False, True):
        for limit in (25, 45):
            plan = plan_day(cands, START, DAY[0], DAY[1], args["travel"], LEGS, max_stops=6, time_limit_s=0.3,
                            budget_gbp=70.0, buffer_walk_min=5, buffer_transit_min=10, lunch_bonus=5.0,
                            lunch_not_first=True, travel_budget_min=20, travel_max_min=limit, fast=fast)
            assert plan.stops and sum(s.travel_min for s in plan.stops) <= limit, (fast, limit)


def test_a_must_do_beyond_the_travel_limit_is_left_out_and_named():
    """m387: the limit is never exceeded for a must-do; the plan says the limit is why (`limit_out`)."""
    cands, args = _day()
    far = Candidate("far", Point(lat=51.60, lon=-0.30), Point(lat=51.60, lon=-0.30), 60, ((600, 1260),), 1.5)
    reach = math.ceil(LondonEstimate().minutes(START, far.start))
    for fast in (False, True):
        plan = plan_day(cands + [far], START, DAY[0], DAY[1], args["travel"], LEGS, max_stops=5, time_limit_s=0.3,
                        must_include={"far"}, buffer_walk_min=5, buffer_transit_min=10, travel_budget_min=60,
                        travel_max_min=reach - 5, fast=fast)
        assert "far" not in [s.moment_id for s in plan.stops] and plan.limit_out == ["far"]
        assert "travel limit" in plan.status and sum(s.travel_min for s in plan.stops) <= reach - 5
        kept = plan_day(cands + [far], START, DAY[0], DAY[1], args["travel"], LEGS, max_stops=5, time_limit_s=0.3,
                        must_include={"far"}, buffer_walk_min=5, buffer_transit_min=10, travel_budget_min=60,
                        travel_max_min=reach + 30, fast=fast)
        assert "far" in [s.moment_id for s in kept.stops] and not kept.limit_out and kept.status == "ok"


def test_a_loved_journey_pays_its_full_cost_only_with_v2():
    base = LegWeights(transfer_15_30=-0.3, transfer_30_plus=-0.7).penalty(52)   # the transfer cost alone
    legs = LegWeights(transfer_15_30=-0.3, transfer_30_plus=-0.7, pace_mult=2.0, per_min=0.02)
    assert base > 0 and legs.penalty(52, loved=True) == pytest.approx(base)   # today: the base transfer cost only
    full = LegWeights(transfer_15_30=-0.3, transfer_30_plus=-0.7, pace_mult=2.0, per_min=0.02, loved_free=False)
    assert full.penalty(52, loved=True) == pytest.approx(full.penalty(52)) == pytest.approx(2 * base + 0.02 * 37)
