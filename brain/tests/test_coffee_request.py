"""m399 (Abram, Batch 20): a requested coffee break goes inside the day's longest stretch of activity (a defect found in
Batch 18: it could land before lunch, outside the long run). Never automatic, never a meal, and each venue's own
seating, hours and closures are kept."""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from brain import breaks, coffee
from brain import experiments as xp
from brain.config import DATA_DIR, Settings

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))


def _st(mid, arrive, depart, travel=0, **k):
    return {"moment_id": mid, "arrive": arrive, "depart": depart, "travel_min": travel, **k}


DAY = [_st("m_national_gallery", "10:00", "11:30"), _st("m_courtauld_gallery", "11:45", "13:00", 15),
       _st("lunch@m_x", "13:10", "14:00", 10), _st("m_wallace_collection", "14:15", "15:15", 15),
       _st("a_kings_cross_canal", "15:30", "16:00", 15)]


def test_the_longest_stretch_is_found_with_where_it_sits():
    s = coffee.longest_stretch(DAY, seated={})
    # the morning run (90 + 75 + 15 min of journey = 180) beats the afternoon's (60 + 30 + 15 + 15 = 120)
    assert s["keys"] == ["m_national_gallery", "m_courtauld_gallery"] and s["minutes"] == 180
    assert (s["start"], s["end"]) == ("10:00", "13:00")
    assert s["minutes"] == breaks.longest_run(DAY, {})                  # the gate's own measure, the same number
    assert coffee.longest_stretch([_st("lunch@m_x", "12:00", "13:00")], {}) is None


def test_a_coffee_between_two_stops_of_the_stretch_splits_it_and_one_before_or_after_does_not():
    s = coffee.longest_stretch(DAY, seated={})
    inside = [DAY[0], _st("coffee@c", "11:30", "12:00", 5), {**DAY[1], "arrive": "12:10", "depart": "13:25"}, DAY[2]]
    assert coffee.splits_stretch(s, inside)
    before = [_st("coffee@c", "09:30", "10:00"), *DAY[:2]]               # before the run starts: not in it
    after = [*DAY[:2], _st("coffee@c", "13:10", "13:40", 5)]               # after its last stop: not in it
    assert not coffee.splits_stretch(s, before) and not coffee.splits_stretch(s, after)
    assert not coffee.splits_stretch(s, DAY)                               # no coffee at all


def test_a_venue_closed_that_date_is_never_a_candidate():
    v = next(x for x in coffee.venues() if x.id == "cafe_british_library_terrace")
    assert coffee.windows(v, "sat", "2026-12-12") == () and coffee.windows(v, "sun", "2026-12-06") == ()
    assert coffee.windows(v, "fri", "2026-12-04") == ((570, 1020),)


# ---- through the API: the real data and the gate travellers --------------------------------------------------------
def _trip(c, key, flags_on=True, **extra):
    import london_gate as gate
    p = next(x for x in gate.travellers() if x["key"] == key)
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
        "version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    c.put("/v1/me/profile", headers=h, json=p["profile"])
    c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
    out = c.post("/v1/me/trips/days", headers=h, json={"start_date": gate.ex.START.isoformat(), **p["trip"], **extra})
    assert out.status_code == 201, out.text
    return out.json()


def _app(tmp_path, flags):
    import london_gate as gate
    from brain.api import create_app
    return TestClient(create_app(Settings(
        today=gate.ex.START, database_url=f"sqlite:///{tmp_path}/c.db", data_dir=DATA_DIR, admin_token="x", alert_webhook_url=None,
        planner_time_limit_s=0.4, planner_experiments=xp.parse(flags))))


def _plans(trip):
    return [d[k] for d in trip["days"] for k in ("before", "plan") if d.get(k)]


def _coffee(pl):
    return next((st for st in pl["stops"] if st["moment_id"].startswith("coffee@")), None)


def _without(pl):
    return [st for st in pl["stops"] if not st["moment_id"].startswith("coffee@")]


@pytest.fixture(scope="module")
def asked(tmp_path_factory):
    with _app(tmp_path_factory.mktemp("c"), "dev_candidate,coffee") as c:
        return {k: _trip(c, k, coffee_break=True) for k in ("priya", "friends+relaxed", "margaret", "jonas")}


def test_a_requested_coffee_lands_inside_the_longest_stretch_or_the_day_says_why_not(asked):
    placed = said = 0
    for key, trip in asked.items():
        for pl in _plans(trip):
            st = _coffee(pl)
            if st is None:   # a request that can't be met says so on the day, never silently
                assert any("No sit-down coffee today" in line for line in pl.get("summary") or []), (key, pl["date"])
                said += 1
                continue
            placed += 1
            day = _without(pl)
            run = coffee.longest_stretch(day)
            order = [str(x.get("key") or x["moment_id"]) for x in pl["stops"]]
            at = order.index(str(st.get("key") or st["moment_id"]))
            prev_k, next_k = order[at - 1], order[at + 1]
            # the stops either side of it belong to one run, and it is the longest the day has without the coffee
            assert prev_k in run["keys"] and next_k in run["keys"], (key, order, run)
            assert any("longest stretch" in n for n in st.get("notes") or [])      # said on the stop
            assert any("food or drink preferences" in n for n in st.get("notes") or [])   # D123: none asked
    assert placed + said >= 8                                                      # every day: a coffee, or why not


def test_a_requested_coffee_is_a_pause_never_a_meal_and_the_lunch_stays(asked):
    for trip in asked.values():
        for pl in _plans(trip):
            st = _coffee(pl)
            if st is None:
                continue
            assert breaks.classify(st) == "café" and breaks.classify(st) != "seated meal"
            assert not st.get("rateable") and not st.get("lunch")
            lunches = [x for x in pl["stops"] if str(x["moment_id"]).startswith("lunch@") or x.get("lunch")]
            assert len(lunches) <= 1                                               # no second meal from the coffee


def test_without_a_request_the_coffee_is_never_added(tmp_path):
    with _app(tmp_path, "dev_candidate,coffee") as c:
        trip = _trip(c, "friends+relaxed")                                          # the experiment on, nothing asked
    assert not any(_coffee(pl) for pl in _plans(trip))
    assert not any("No sit-down coffee" in " ".join(pl.get("summary") or []) for pl in _plans(trip))


def test_with_every_venue_closed_that_day_nothing_is_forced_and_it_is_said(tmp_path, monkeypatch):
    terrace = next(x for x in coffee.venues() if x.id == "cafe_british_library_terrace")
    monkeypatch.setattr(coffee, "venues", lambda path=None: (terrace,))
    with _app(tmp_path, "dev_candidate,coffee") as c:
        # 2026-12-12 and 2026-12-06 are days the Terrace Café is shut (the St Pancras site; a Sunday)
        trip = _trip(c, "friends+relaxed", coffee_break=True, start_date="2026-12-12", nights=0)
    assert not any(_coffee(pl) for pl in _plans(trip))
    assert any("No sit-down coffee today" in " ".join(pl.get("summary") or []) for pl in _plans(trip))
