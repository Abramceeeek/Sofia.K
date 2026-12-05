"""m401 (Batch 21): the deterministic search budget (m396, Abram: "fixed inputs ... controlled search limits ... runtime
measured apart from quality"). `solutions_per_s` replaces the wall-clock search limit by a solution count, so the same
day gives the same plan on a busy machine. Off by default: the usual search is exactly as it was."""
import multiprocessing
import time

import pytest
from ortools.constraint_solver import pywrapcp

from brain import planner
from brain.planner import plan_day
from brain.travel import LondonEstimate
from test_planner_fast import DAY, LEGS, START, _day

RATE = 100.0


def _plan(**kw):
    cands, _ = _day()
    base = dict(max_stops=6, time_limit_s=0.3, budget_gbp=70.0, must_include={"p11"}, buffer_walk_min=5,
                buffer_transit_min=10, lunch_bonus=5.0, lunch_not_first=True, travel_budget_min=90,
                weak_below=0.2, weak_max=2)
    return plan_day(cands, START, DAY[0], DAY[1], LondonEstimate(), LEGS, **{**base, **kw})


def _key(p):
    return [(s.moment_id, s.arrive_min, s.depart_min) for s in p.stops], p.objective


def _burn():
    while True:
        sum(i * i for i in range(10_000))


@pytest.mark.parametrize("fast,seeded", [(False, False), (True, False), (False, True), (True, True)])
def test_the_same_day_gives_the_same_plan_every_time(fast, seeded):
    runs = [_plan(solutions_per_s=RATE, fast=fast, seeded=seeded) for _ in range(3)]
    assert runs[0].stops and _key(runs[0]) == _key(runs[1]) == _key(runs[2])


def test_the_plan_is_the_same_while_the_machine_is_busy():
    quiet = _plan(solutions_per_s=RATE, seeded=True)
    ctx = multiprocessing.get_context("fork")
    busy = [ctx.Process(target=_burn, daemon=True) for _ in range(4)]
    for p in busy:
        p.start()
    try:
        time.sleep(0.2)
        loaded = [_plan(solutions_per_s=RATE, seeded=True) for _ in range(2)]
    finally:
        for p in busy:
            p.terminate()
            p.join()
    assert all(_key(p) == _key(quiet) for p in loaded)


@pytest.fixture
def seen(monkeypatch):
    """What each search was told: (solution_limit, time limit in seconds)."""
    rows = []

    def spy(name):
        orig = getattr(pywrapcp.RoutingModel, name)

        def wrapped(self, *a):
            params = a[-1]
            rows.append((params.solution_limit, params.time_limit.seconds + params.time_limit.nanos / 1e9))
            return orig(self, *a)
        monkeypatch.setattr(pywrapcp.RoutingModel, name, wrapped)
    spy("SolveWithParameters")
    spy("SolveFromAssignmentWithParameters")
    return rows


def test_by_default_the_search_parameters_are_the_wall_clock_limit_alone(seen):
    default_limit = pywrapcp.DefaultRoutingSearchParameters().solution_limit
    _plan(time_limit_s=0.4)
    assert seen and all(lim == default_limit and secs == pytest.approx(0.4, abs=1e-3) for lim, secs in seen)
    seen.clear()
    _plan(time_limit_s=0.4, seeded=True)
    assert seen and all(lim == default_limit for lim, _ in seen)
    assert sorted(secs for _, secs in seen)[:2] == pytest.approx([0.08, 0.32], abs=2e-3)   # milliseconds truncate


def test_the_solution_count_scales_with_the_time_limit(seen):
    _plan(time_limit_s=0.5, solutions_per_s=100.0)
    assert seen[0][0] == 50
    assert seen[0][1] == max(planner.DET_CAP_MIN_S, planner.DET_CAP_FACTOR * 0.5)   # the time limit is only a cap
    seen.clear()
    _plan(time_limit_s=1.0, solutions_per_s=100.0)
    assert seen[0][0] == 100


def test_a_seeded_day_splits_the_count_like_it_splits_the_time(seen):
    _plan(time_limit_s=1.0, solutions_per_s=100.0, seeded=True)
    assert sorted(lim for lim, _ in seen)[:2] == [20, 80]


def test_a_normal_small_day_is_not_capped():
    assert _plan(solutions_per_s=RATE, seeded=True).search_capped is False
    assert _plan().search_capped is False
