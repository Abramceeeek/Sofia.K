"""m372 (batch 11): the adaptive search time. More time only for a stretch with something measurably wrong and a
complex problem, at 2× then 3× the usual time, never above MAX_SEARCH_S, kept only where it lowers what's wrong."""
import logging
import tempfile
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from brain import searchtime
from brain.api import create_app
from brain.config import DATA_DIR, Settings


def _sig(**kw) -> searchtime.Signals:
    base = dict(excess=60, early=0, wait=0, travel_over=60, stops=4, tries_max=8, candidates=150, timed=0,
                must_do=False, own_blocks=0, travel_budget=True, minutes=600)
    return searchtime.Signals(**{**base, **kw})


def test_the_step_is_twice_the_usual_time_never_above_the_maximum():
    assert searchtime.steps(1.0) == (2.0,)          # production: 1 s, then 2 s where it helps
    assert searchtime.steps(0.2) == (0.4,)
    assert searchtime.steps(1.5) == (2.0,)          # 3 s is capped at the maximum
    assert searchtime.steps(2.0) == ()              # already at the maximum: never more
    assert all(b <= searchtime.MAX_SEARCH_S for x in (0.5, 1.0, 1.5, 2.5) for b in searchtime.steps(x))


def test_three_seconds_is_not_a_step():
    """Measured: 3 s never improved on 2 s (validation/solver-time/report.md)."""
    assert 3.0 not in searchtime.steps(1.0) and searchtime.MAX_SEARCH_S < 3.0


def test_nothing_measurably_wrong_is_never_searched_again():
    ok, why = searchtime.complex_enough(_sig(excess=searchtime.MIN_EXCESS - 1))
    assert not ok and "excess" in why


def test_a_short_stretch_is_not_a_search_problem():
    assert not searchtime.complex_enough(_sig(minutes=90))[0]


def test_a_day_ending_far_too_early_is_the_day_not_the_search():
    ok, why = searchtime.complex_enough(_sig(excess=70, early=70))
    assert not ok and "too early" in why
    assert searchtime.complex_enough(_sig(excess=50, early=18, travel_over=32))[0]   # mostly the route: yes


def test_complexity_is_not_the_candidate_count_alone():
    # a huge candidate list with one place to place and no constraints isn't complex
    one_place = _sig(stops=1, tries_max=1, candidates=100_000, travel_budget=False)
    assert not searchtime.complex_enough(one_place)[0]
    # few candidates, but several places to sequence under a travel budget and a must-do, is
    assert searchtime.complex_enough(_sig(candidates=12, must_do=True))[0]


def test_a_large_search_with_something_wrong_is_searched_again():
    ok, why = searchtime.complex_enough(_sig())
    assert ok and why


class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _tries(excesses, clock, took=1.0):
    """A fake stretch search: each call returns the next excess, after `took` seconds."""
    it = iter(excesses)

    def tries(budget):
        clock.t += took * budget
        x = next(it)
        return (("plan", budget), [], {}, x, None, None), f"want@{budget}"
    return tries


def _rec(escalate=True):
    r = searchtime.Record(part="main", base_s=1.0, signals=_sig())
    r.escalate = escalate
    return r


def test_a_step_is_kept_only_if_it_lowers_what_is_wrong_and_no_gain_ends_it(monkeypatch):
    monkeypatch.setattr(searchtime, "MULTIPLIERS", (2.0, 3.0))
    monkeypatch.setattr(searchtime, "MAX_SEARCH_S", 3.0)
    clock = _Clock()
    best = (("plan", 1.0), [], {}, 60, None, None)
    rec = _rec()
    got, want = searchtime.escalate(rec, best, "w", _tries([60, 0], clock), 0.0, clock)
    assert got is best and want == "w"                           # 2 s found nothing better: the usual plan stays
    assert [s["budget_s"] for s in rec.steps] == [2.0]           # and 3 s was never tried
    assert rec.stopped == "no gain" and not rec.steps[0]["kept"]


def test_with_two_steps_a_gain_tries_the_next_and_keeps_the_best(monkeypatch):
    monkeypatch.setattr(searchtime, "MULTIPLIERS", (2.0, 3.0))   # the mechanism, with a second step
    monkeypatch.setattr(searchtime, "MAX_SEARCH_S", 3.0)
    clock = _Clock()
    best = (("plan", 1.0), [], {}, 60, None, None)
    rec = _rec()
    got, want = searchtime.escalate(rec, best, "w", _tries([30, 5], clock), 0.0, clock)
    assert got[3] == 5 and want == "want@3.0" and rec.kept_s == 3.0
    assert [s["kept"] for s in rec.steps] == [True, True]


def test_a_gain_that_fixes_it_stops_there(monkeypatch):
    monkeypatch.setattr(searchtime, "MULTIPLIERS", (2.0, 3.0))
    monkeypatch.setattr(searchtime, "MAX_SEARCH_S", 3.0)
    clock = _Clock()
    rec = _rec()
    got, _ = searchtime.escalate(rec, (None, [], {}, 60, None, None), None, _tries([0, 0], clock), 0.0, clock)
    assert got[3] == 0 and [s["budget_s"] for s in rec.steps] == [2.0]


def test_a_lower_excess_with_a_new_route_defect_is_not_kept():
    """Measured (the family): a longer search cut the excess but brought a route back across London."""
    clock = _Clock()
    best = (("plan", 1.0), ["clean"], {}, 54, None, None)
    rec = _rec()
    got, _ = searchtime.escalate(rec, best, None, _tries([29], clock), 0.0, clock,
                                 worse=lambda c, b: True)
    assert got is best and rec.steps[0]["defect"] and not rec.steps[0]["kept"] and rec.stopped == "no gain"


def test_the_request_stops_escalating_after_its_time():
    clock = _Clock()
    clock.t = searchtime.REQUEST_MAX_S + 1
    rec = _rec()
    best = (None, [], {}, 60, None, None)
    got, _ = searchtime.escalate(rec, best, None, _tries([0], clock), 0.0, clock)
    assert got is best and rec.steps == [] and rec.stopped == "the request's time"


def test_no_escalation_without_the_decision():
    clock = _Clock()
    rec = _rec(escalate=False)
    best = (None, [], {}, 60, None, None)
    assert searchtime.escalate(rec, best, None, _tries([], clock), 0.0, clock)[0] is best and rec.steps == []


# ---- through the real trip planner ---------------------------------------------------------------------------------

def _client(adaptive: bool):
    tmp = tempfile.mkdtemp()
    return TestClient(create_app(Settings(database_url=f"sqlite:///{tmp}/s.db", data_dir=DATA_DIR, admin_token="x",
                                          alert_webhook_url=None, planner_time_limit_s=0.2,
                                          planner_adaptive=adaptive)))


def _trip(c):
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "test",
                                     "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    c.put("/v1/me/profile", headers=h, json={"activity": "gentle"})
    start = date.today() + timedelta(days=14)
    r = c.post("/v1/me/trips/days", headers=h, json={"start_date": start.isoformat(), "nights": 1, "day_start": "09:00",
                                                     "day_end": "21:00", "stops_per_day": 3, "day_feel": "full"})
    assert r.status_code == 201
    return r.json()


def _records(caplog):
    return [r.searchtime for r in caplog.records if r.name == "brain.searchtime" and hasattr(r, "searchtime")]


def test_off_means_every_search_keeps_the_usual_time(caplog):
    caplog.set_level(logging.INFO, logger="brain.searchtime")
    with _client(False) as c:
        _trip(c)
    assert _records(caplog) == []


def test_through_the_planner_steps_follow_the_rules_and_carry_no_personal_data(caplog, monkeypatch):
    monkeypatch.setattr(searchtime, "PROBE", True)       # escalate every stretch with excess, to see the steps
    caplog.set_level(logging.INFO, logger="brain.searchtime")
    with _client(True) as c:
        _trip(c)
    recs = _records(caplog)
    assert recs, "each planned stretch is logged"
    for r in recs:
        assert set(r) >= {"part", "base_s", "excess", "candidates", "stops", "escalate", "steps", "kept_s"}
        assert not {"user_id", "token", "stay", "stay_name"} & set(r)        # counts only
        if not r["escalate"]:
            assert r["steps"] == []
        best = r["excess"]
        for k, s in enumerate(r["steps"]):
            assert s["budget_s"] in searchtime.steps(0.2) and s["budget_s"] <= searchtime.MAX_SEARCH_S
            # m374's rule: a step is kept if it lowers what's wrong, unless it adds a route defect or lowers
            # predicted enjoyment (`defect`); a step flagged that way is never kept
            assert s["kept"] == (s["excess"] is not None and s["excess"] < best and not s["defect"])
            assert not (s["defect"] and s["kept"])
            if s["kept"]:
                best = s["excess"]
            else:
                assert k == len(r["steps"]) - 1                         # no gain: nothing after it


def test_the_request_cap_holds_through_the_planner(caplog, monkeypatch):
    monkeypatch.setattr(searchtime, "PROBE", True)
    monkeypatch.setattr(searchtime, "REQUEST_MAX_S", 0.0)
    caplog.set_level(logging.INFO, logger="brain.searchtime")
    with _client(True) as c:
        _trip(c)
    for r in _records(caplog):
        assert r["steps"] == []
        if r["escalate"]:
            assert r["stopped"] == "the request's time"


@pytest.mark.parametrize("raw,expected", [(None, False), ("1", True), ("0", False), ("yes", False)])
def test_the_setting(monkeypatch, raw, expected):
    from brain.config import get_settings
    if raw is None:
        monkeypatch.delenv("BRAIN_PLANNER_ADAPTIVE", raising=False)
    else:
        monkeypatch.setenv("BRAIN_PLANNER_ADAPTIVE", raw)
    assert get_settings().planner_adaptive is expected


def test_a_stop_on_the_boats_own_course_is_a_defect_the_gate_would_flag():
    """Measured (the family, 5 Dec): the Millennium Bridge, then the Uber Boat up the river past it the same day."""
    from brain import dayplan
    from brain.moments import load_moments
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}

    def stop(cid):
        p = cards[cid].start()
        return {"moment_id": cid, "pin": {"lat": p.lat, "lon": p.lon}}
    day = [stop("m_millennium_bridge_dome"), stop("m_greenwich_wolfe_view"), stop("m_uber_boat_west_day")]
    assert dayplan.on_ride_course(day, cards, set())
    assert not dayplan.on_ride_course(day[1:], cards, set())                       # the boat alone: fine
    assert not dayplan.on_ride_course(day, cards, {"m_millennium_bridge_dome"})    # a place they loved: allowed
