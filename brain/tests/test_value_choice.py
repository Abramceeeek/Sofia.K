"""m403 (Batch 22): two experiments on how full a trip day is, both off by default.

`value_choice`: Batch 18 found a trip day was chosen by the fewest "minutes wrong", never by what the day is worth to
the person, and that this explained 73% of the value travellers lost. With the experiment on, a stretch's tries are
compared by the person's own value: each place's appeal, less the value of the free time it uses, less every journey
in full; and an extra place is worth adding only if it beats the free time it takes. What a free hour is worth is
Abram's to set, by day feel.

`extra_top`: an extra place must also be among the person's own best cards (written for `level_free`)."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from brain import dayplan
from brain import experiments as xp
from brain.config import DATA_DIR, Settings, _free_hour_value
from brain.moments import Point
from brain.personal import prior_only
from brain.population import load_population
from brain.travel import LondonEstimate

from conftest import make_moment

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

POP = load_population(DATA_DIR / "priors.yaml")
FLOOR = POP.cutpoints["rating"][1]
START = Point(lat=51.5074, lon=-0.1278)


def _cards():
    """Three neutral cards close by (appeal 0, 30 min each) and two crowded, paid ones (appeal about -0.6: over the
    floor, under the 0.65 "strong match" line)."""
    near = [make_moment(f"t_near{i}", 51.5074 + 0.003 * i, -0.1278 + 0.003 * i) for i in (1, 2, 3)]
    plain = [make_moment(f"t_plain{i}", 51.5080 + 0.002 * i, -0.1300, tags=dict(crowds=2), cost=8, minutes=60)
             for i in (1, 2)]
    return near + plain


PLAIN = {"t_plain1", "t_plain2"}


def _extra_try(stops=5, **brief_kw):
    """A try with extra places, as api.trip_days asks for one: `extra`, one place asked for."""
    brief = dayplan.Brief("Start", START, "10:00", "16:00", stops, time_limit_s=0.3, pace="medium", lunch=False,
                          fast_search=True, travel_v2=True, extra=True, base_stops=1, **brief_kw)
    plan, stops_, _, _ = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief, LondonEstimate())
    return [s.moment_id for s in plan.stops], stops_


# ---- the day planner: which places may be added -------------------------------------------------------------------

def test_today_an_extra_place_must_be_a_strong_match_and_with_the_experiment_it_must_beat_its_free_time():
    today, _ = _extra_try()
    # over the floor, under the 0.65 line: one may be the place asked for, the other can't be an extra
    assert len(PLAIN & set(today)) == 1 and len(today) == 4
    # a free hour worth -0.75 (the floor): an hour-long place at -0.6 beats it, so both may be added
    fuller, _ = _extra_try(free_hour_value=-0.75)
    assert PLAIN <= set(fuller) and len(fuller) == 5
    # a free hour worth -0.13 (a strong match): neither beats an hour free, so both stay out
    lighter, _ = _extra_try(free_hour_value=-0.13)
    assert not PLAIN & set(lighter) and len(lighter) == 3           # and the day still holds the places worth their time


def test_a_free_hour_worth_more_than_any_place_adds_nothing():
    """No place is worth an hour valued above every card's appeal: the try with extra places comes back empty (the
    trip planner then keeps the day at the number of places the traveller asked for)."""
    ids, _ = _extra_try(free_hour_value=5.0)
    assert ids == []


def test_the_value_rule_only_acts_on_a_try_with_extra_places_and_reports_the_persons_own_appeal():
    brief = dayplan.Brief("Start", START, "10:00", "16:00", 3, time_limit_s=0.3, pace="medium", lunch=False,
                          fast_search=True, travel_v2=True)
    base = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief, LondonEstimate())
    with_value = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(),
                                       dayplan.Brief("Start", START, "10:00", "16:00", 3, time_limit_s=0.3,
                                                     pace="medium", lunch=False, fast_search=True, travel_v2=True,
                                                     free_hour_value=-0.75), LondonEstimate())
    assert [s.moment_id for s in base[0].stops] == [s.moment_id for s in with_value[0].stops]   # the places asked for
    _, stops = _extra_try(free_hour_value=-0.75)
    assert all(s["predicted"] == pytest.approx(0.0, abs=1e-6) for s in stops if s["moment_id"].startswith("t_near"))


def test_extra_top_keeps_extras_to_the_persons_best_cards():
    """With a low enough bar every card could be an extra; `extra_top` 2 leaves only the two best as extras, beside
    the one place asked for (which may be any card over the floor)."""
    wide, _ = _extra_try(extra_ok=frozenset(m.id for m in _cards()))     # the bar at the floor: all five may come
    assert len(wide) == 5
    narrow, _ = _extra_try(extra_ok=frozenset(m.id for m in _cards()), extra_top=2)
    assert len(narrow) == 3 and len(PLAIN & set(narrow)) <= 1         # the two best as extras, one place asked for


# ---- the trip planner: which day is kept, through the API ---------------------------------------------------------

def _trip(tmp_path, key, flags, free=None, **trip):
    import london_gate as gate
    from brain.api import create_app
    p = next(x for x in gate.travellers() if x["key"] == key)
    app = create_app(Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp_path}/{key}{free}{len(flags)}.db",
                              data_dir=DATA_DIR, admin_token="x", alert_webhook_url=None, planner_time_limit_s=1.0,
                              planner_experiments=xp.parse(flags), det_solutions_per_s=60.0,
                              free_hour_value=None if free is None else {k: free for k in ("relaxed", "balanced", "full")}))
    with TestClient(app) as c:
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
            "version": "2026-09", "research": True, "ai_processing": False}})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        c.put("/v1/me/profile", headers=h, json=p["profile"])
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
        out = c.post("/v1/me/trips/days", headers=h, json={"start_date": gate.ex.START.isoformat(), **p["trip"], **trip})
        assert out.status_code == 201, out.text
        return [[st["moment_id"] for st in d["plan"]["stops"] if st["rateable"]] for d in out.json()["days"]]


BASE = "dev_candidate,det_search,fill_fix"


def test_the_more_a_free_hour_is_worth_the_fewer_places_a_full_day_holds_and_never_fewer_than_asked(tmp_path):
    """Sam asks for a Full day. As a free hour is valued more, fewer extra places earn their time; when no place
    can, the day is the one at the number of places Sam asked for, which is what a Relaxed day feel plans today."""
    asked = _trip(tmp_path, "sam", BASE, day_feel="relaxed")                         # no extra places: the asked number
    counts = []
    for free in (-1.75, -0.75, -0.13, 5.0):
        days = _trip(tmp_path, "sam", BASE + ",value_choice", free=free)
        counts.append(sum(len(d) for d in days))
        assert all(len(d) >= len(a) for d, a in zip(days, asked))                     # never fewer than asked
    assert counts[0] >= counts[1] >= counts[2] >= counts[3]
    assert counts[0] > counts[3]
    assert _trip(tmp_path, "sam", BASE + ",value_choice", free=5.0) == asked          # nothing earns its time: as asked


def test_a_relaxed_day_has_no_extra_places_so_the_experiment_changes_nothing_for_it(tmp_path):
    assert _trip(tmp_path, "margaret", BASE + ",value_choice") == _trip(tmp_path, "margaret", BASE)


# ---- the names and the settings -----------------------------------------------------------------------------------

def test_both_experiments_are_known_off_by_default_and_their_sizes_are_read_from_the_environment():
    assert {"value_choice", "extra_top"} <= xp.KNOWN and not {"value_choice", "extra_top"} & xp.parse("dev_candidate")
    brief = dayplan.Brief("s", START, "10:00", "16:00", 3)
    assert brief.free_hour_value is None and brief.extra_top is None
    assert xp.FREE_HOUR_VALUE["relaxed"] > xp.FREE_HOUR_VALUE["balanced"] > xp.FREE_HOUR_VALUE["full"]
    assert _free_hour_value(None) is None and _free_hour_value(" ") is None
    assert _free_hour_value("-0.5") == {"relaxed": -0.5, "balanced": -0.5, "full": -0.5}
    assert _free_hour_value("balanced:-0.75, full:-1.25") == {"balanced": -0.75, "full": -1.25}
    with pytest.raises(ValueError):
        _free_hour_value("busy:-1")
