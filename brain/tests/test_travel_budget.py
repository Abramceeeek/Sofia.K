"""m387 (Abram, Batch 18: "Count every minute, but distinguish a soft recommended travel target from a hard
user-defined maximum"): the day's travel record, what the plan says about it, the traveller's own maximum through the
API, the places they ask for, and the two approved behaviours (`meal_route`, `travel_said`) now always on."""
import shutil
from datetime import date, timedelta

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from brain import dayplan
from brain import experiments as xp
from brain.api import create_app
from brain.config import DATA_DIR, Settings
from brain.schemas import PlanRequest, TripDaysIn

from conftest import database_url, make_moment
from test_api import client, install  # noqa: F401  (the client fixture)

KEYS = {"minutes", "target", "hard_max", "over_target_min", "to_loved_min", "to_must_go_min", "exception",
        "hard_violation"}


def _st(mid, travel, title=None):
    return {"moment_id": mid, "travel_min": travel, "title": title or f"Place {mid}"}


# ---- the record --------------------------------------------------------------------------------------------------

def test_the_record_counts_every_minute_and_keeps_loved_and_asked_for_apart():
    day = [_st("hill", 52, "General Wolfe's hill"), _st("museum", 7), _st("lunch@museum", 0), _st("boat", 10)]
    rec = dayplan.travel_record(day, 60, None, loved={"hill", "boat"})
    assert set(rec) == KEYS and rec["minutes"] == 69 == sum(s["travel_min"] for s in day)
    assert rec["over_target_min"] == 9 and rec["to_loved_min"] == 62 and rec["to_must_go_min"] == 0
    assert rec["exception"] is None and rec["hard_violation"] is False and rec["hard_max"] is None
    # the hill asked for explicitly: its journey is the must-go's, not the loved places'; without it the day is
    # within its target, so the overrun is the accepted exception
    asked = dayplan.travel_record(day, 60, 80, loved={"hill", "boat"}, must_go={"hill"})
    assert asked["to_must_go_min"] == 52 and asked["to_loved_min"] == 10 and asked["exception"] == "must_go"
    assert asked["hard_max"] == 80 and asked["hard_violation"] is False


def test_an_overrun_the_place_asked_for_doesnt_explain_is_no_exception_and_a_limit_passed_is_a_violation():
    day = [_st("near", 10), _st("a", 40), _st("b", 35)]
    rec = dayplan.travel_record(day, 60, 80, must_go={"near"})
    assert rec["over_target_min"] == 25 and rec["to_must_go_min"] == 10 and rec["exception"] is None
    assert rec["hard_violation"] is True                                   # 85 > 80
    within = dayplan.travel_record(day[:2], 60, 80, must_go={"near"})
    assert within["over_target_min"] == 0 and within["exception"] is None and not within["hard_violation"]
    # an earlier stretch of the same day counts against their maximum too
    assert dayplan.travel_record(day[:2], 60, 80, earlier_min=31)["hard_violation"] is True
    assert dayplan.travel_record([], 60, None)["minutes"] == 0


def test_the_travel_over_target_leaves_out_only_the_journeys_asked_for():
    day = [_st("hill", 52), _st("museum", 7), _st("boat#lunch", 20)]
    assert dayplan.travel_over(day, "gentle") == 19
    assert dayplan.travel_over(day, "gentle", skip=("hill",)) == 0
    assert dayplan.travel_over(day, "gentle", skip=("boat",)) == 0      # a card as lunch is still that card
    assert dayplan.travel_over(day, None) == 0
    # `travel_steep`: past the allowance (20 min), each minute counts as the solver counts it (10 times more)
    far = [_st("a", 50), _st("b", 40)]
    assert dayplan.travel_over(far, "gentle") == 30
    assert dayplan.travel_over(far, "gentle", steep=True) == 30 + 10 * 10
    assert dayplan.travel_over(day, "gentle", steep=True) == 19


# ---- what the plan says ------------------------------------------------------------------------------------------

def test_a_day_within_its_target_says_nothing():
    day = [_st("a", 10), _st("b", 20)]
    assert dayplan.travel_lines(dayplan.travel_record(day, 60, 90), day) == []


def test_an_overrun_says_why_loved_places_as_the_trade_off():
    day = [_st("hill", 52, "General Wolfe's hill"), _st("museum", 7), _st("boat", 30, "The Uber Boat")]
    rec = dayplan.travel_record(day, 60, None, loved={"hill"})
    (line,) = dayplan.travel_lines(rec, day, loved={"hill"})
    assert line.startswith("More travel than your usual today: about 89 min of journeys, against about 60")
    assert "52 min of it is getting to General Wolfe's hill, kept because it's a place you said you loved." in line
    assert "limit" not in line
    plain = dayplan.travel_record(day, 60, None)
    assert "The longest journey is about 52 min, to General Wolfe's hill." in dayplan.travel_lines(plain, day)[0]


def test_the_journey_out_to_a_loved_places_neighbour_is_said_by_where_it_ends():
    """The family's Saturday as v2 planned it (Batch 18): the long journey ends at the museum beside the loved hill."""
    pin = lambda lat, lon: {"lat": lat, "lon": lon}  # noqa: E731
    day = [{**_st("m_national_maritime_museum", 54, "Explore the National Maritime Museum"), "pin": pin(51.4810, -0.0054)},
           {**_st("lunch@m_national_maritime_museum", 0, "Lunch near the museum"), "pin": pin(51.4810, -0.0054)},
           {**_st("m_greenwich_wolfe_view", 9, "General Wolfe's hill"), "pin": pin(51.4769, -0.0005)},
           {**_st("m_uber_boat_west_day", 9, "The Uber Boat"), "pin": pin(51.4827, -0.0097)}]
    loved = {"m_greenwich_wolfe_view", "m_uber_boat_west_day"}
    (line,) = dayplan.travel_lines(dayplan.travel_record(day, 60, None, loved=loved), day, loved=loved)
    assert "18 min of it is getting to General Wolfe's hill and The Uber Boat, kept because they're places you said " \
        "you loved." in line
    assert line.endswith("The longest journey, about 54 min, is out to Explore the National Maritime Museum, close to "
                         "General Wolfe's hill, a place you said you loved.")
    # far from anything they chose, the longest journey is named as itself, beside the loved places' share
    away = [{**day[0], "pin": pin(51.5000, 0.0100)}] + day[1:]
    (line,) = dayplan.travel_lines(dayplan.travel_record(away, 60, None, loved=loved), away, loved=loved)
    assert line.endswith("The longest journey is about 54 min, to Explore the National Maritime Museum.")


def test_the_must_go_exception_is_said_as_such_and_apart_from_an_ordinary_overrun():
    day = [_st("hill", 52, "General Wolfe's hill"), _st("museum", 7), _st("boat", 10, "The Uber Boat")]
    rec = dayplan.travel_record(day, 60, 90, loved={"boat"}, must_go={"hill"})
    (line,) = dayplan.travel_lines(rec, day, loved={"boat"}, must_go={"hill"})
    assert "52 min of it is getting to General Wolfe's hill, which you asked for, so we've allowed the extra travel." \
        in line
    assert "10 min of it is getting to The Uber Boat, kept because it's a place you said you loved." in line
    assert line.endswith("It stays within the 90-min limit you set.")
    busy = [_st("hill", 10, "General Wolfe's hill"), _st("a", 40), _st("b", 35)]
    (line,) = dayplan.travel_lines(dayplan.travel_record(busy, 60, None, must_go={"hill"}), busy, must_go={"hill"})
    assert "which you asked for." in line and "allowed" not in line


def test_the_hard_limit_is_never_said_to_be_kept_when_it_wasnt_and_a_place_it_kept_out_is_named():
    day = [_st("a", 50), _st("b", 45)]
    rec = dayplan.travel_record(day, 60, 80)
    lines = dayplan.travel_lines(rec, day)
    assert not any("stays within" in x for x in lines)
    assert any("more than the 80-min limit you set" in x for x in lines)
    near = [_st("a", 10)]
    out = dayplan.travel_lines(dayplan.travel_record(near, 60, 30), near, left_out=["General Wolfe's hill"])
    assert out == ["General Wolfe's hill isn't in today's plan: getting there would take the day past the 30-min "
                   "travel limit you set. Raise the limit to include it."]
    assert "30-min travel limit you set" in dayplan.nothing_fits_line(30)


# ---- flags and inputs --------------------------------------------------------------------------------------------

def test_the_approved_names_still_parse_and_the_new_budget_is_off_unless_named():
    assert xp.parse("meal_route,travel_said") == {"meal_route", "travel_said"}   # harmless no-ops now
    assert xp.APPROVED == {"meal_route", "travel_said"}
    assert "travel_budget_v2" not in xp.parse(None)
    assert xp.parse("travel_budget_v2,fast_search") == {"travel_budget_v2", "fast_search"}
    assert xp.parse("travel_budget_v2,travel_steep") == {"travel_budget_v2", "travel_steep"}
    with pytest.raises(ValueError):
        xp.parse("travel_steep")                                    # a part of v2, never on its own


def test_the_travel_limit_and_must_go_are_checked():
    base = {"start_date": "2026-12-04", "nights": 1}
    assert TripDaysIn(**base).travel_max_min is None and TripDaysIn(**base).must_go == []
    assert TripDaysIn(**base, travel_max_min=60, must_go=["m_x"]).travel_max_min == 60
    for bad in (0, 9, 721, -5):
        with pytest.raises(ValidationError):
            TripDaysIn(**base, travel_max_min=bad)
    with pytest.raises(ValidationError):
        TripDaysIn(**base, must_go=[f"m_{k}" for k in range(11)])
    start = {"start": {"lat": 51.5, "lon": -0.12}}
    assert PlanRequest(**start, travel_max_min=45).travel_max_min == 45
    with pytest.raises(ValidationError):
        PlanRequest(**start, travel_max_min=5)


# ---- through the API ---------------------------------------------------------------------------------------------

def _trip(c, h, **kw):
    start = date.today() + timedelta(days=3)
    r = c.post("/v1/me/trips/days", headers=h, json={"start_date": start.isoformat(), "nights": 1, **kw})
    assert r.status_code == 201, r.text
    return r.json()


def _planned(trip):
    return [p for d in trip["days"] for p in (d["plan"], d["before"]) if p]


def test_every_planned_day_keeps_its_travel_record(client):  # noqa: F811
    h, _ = install(client)
    client.put("/v1/me/profile", headers=h, json={"activity": "gentle"})
    plans = _planned(_trip(client, h))
    assert plans
    for pl in plans:
        rec = pl["travel_budget"]
        assert set(rec) == KEYS and rec["minutes"] == sum(st["travel_min"] for st in pl["stops"])
        assert rec["target"] == 60 and rec["hard_max"] is None and rec["hard_violation"] is False
        over = [x for x in pl["summary"] if x.startswith("More travel than your usual today")]
        assert bool(over) == (rec["over_target_min"] > 0)   # `travel_said`: always on, said only when over


def test_the_travel_limit_is_never_passed_and_a_place_asked_for_beyond_it_is_named(client):  # noqa: F811
    h, _ = install(client)
    trip = _trip(client, h, travel_max_min=10, must_go=["t_museum"])
    plans = _planned(trip)
    assert plans
    for pl in plans:
        rec = pl["travel_budget"]
        assert rec["hard_max"] == 10 and rec["minutes"] <= 10 and not rec["hard_violation"]
        assert "t_museum" not in {st["moment_id"].split("#")[0] for st in pl["stops"]}
    said = [x for pl in plans for x in pl["summary"] if "10-min travel limit you set" in x and "t_museum" in x]
    assert len(said) == 1 and said[0].endswith("Raise the limit to include it.")
    # a day left short by the limit says so (the same day without it holds more, further away)
    short = [pl for pl in plans if dayplan.counted_stops(pl["stops"]) < 4]
    assert short and all(dayplan.fewer_line(10) in pl["summary"] for pl in short)
    # set high enough, the place they asked for is planned, and its journey is counted as theirs
    wide = _planned(_trip(client, h, travel_max_min=240, must_go=["t_museum"]))
    with_it = [pl for pl in wide if "t_museum" in {st["moment_id"].split("#")[0] for st in pl["stops"]}]
    assert with_it and all(pl["travel_budget"]["minutes"] <= 240 for pl in wide)
    leg = next(st["travel_min"] for st in with_it[0]["stops"] if st["moment_id"].split("#")[0] == "t_museum")
    assert with_it[0]["travel_budget"]["to_must_go_min"] == leg


def test_plan_a_day_keeps_the_record_and_the_limit_and_the_blind_plan_is_unchanged(client):  # noqa: F811
    h, _ = install(client)
    body = {"start": {"lat": 51.5080, "lon": -0.1247}, "start_name": "Charing Cross", "start_time": "10:00",
            "end_time": "16:00", "stops": 3}
    r = client.post("/v1/me/plans", headers=h, json={**body, "travel_max_min": 10,
                                                     "intent": {"must_do": "t_museum"}})
    assert r.status_code == 201, r.text
    pl = r.json()
    rec = pl["travel_budget"]
    assert set(rec) == KEYS and rec["hard_max"] == 10 and rec["minutes"] <= 10
    assert rec["minutes"] == sum(st["travel_min"] for st in pl["stops"])
    assert "t_museum" not in {st["moment_id"] for st in pl["stops"]}
    assert any("10-min travel limit you set" in x for x in pl["summary"])
    blind = client.post("/v1/me/plans", headers=h, json={**body, "blind": True}).json()
    assert "travel_budget" not in blind and not any("travel" in x.lower() for x in blind["summary"])


def _app(tmp_path, moments, experiments=frozenset()):
    """The API fixture's data with these moments and planner experiments."""
    data = tmp_path / "data"
    (data / "moments").mkdir(parents=True)
    for f in ("priors.yaml", "onboarding.yaml", "conjoint_design.csv", "swipe_items.yaml", "aspiration.yaml",
              "privacy_app.html", "categories.yaml", "destinations.yaml"):
        shutil.copy(DATA_DIR / f, data / f)
    for m in moments:
        (data / "moments" / f"{m.id}.yaml").write_text(yaml.safe_dump(m.model_dump(by_alias=True)))
    settings = Settings(database_url=database_url(tmp_path, "b18.db"), data_dir=data, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.3, planner_experiments=frozenset(experiments))
    return TestClient(create_app(settings))


BOAT = make_moment("m_uber_boat_west_day", 51.5071, -0.1218, tags=dict(movement_views=2, outdoor_exposure=1), cost=12)


@pytest.fixture
def client_v2(tmp_path, test_moments):
    """The API fixture's data, with `travel_budget_v2` on."""
    with _app(tmp_path, test_moments + [BOAT], {"travel_budget_v2", "fast_search"}) as c:
        yield c


def test_a_loved_card_whose_variant_the_trip_holds_is_never_the_days_must_do(tmp_path, test_moments):
    """Found by the must-go probe (Batch 18): the park breaks are one variant group, so once the trip held one, the
    loved Serpentine was still made a day's must-do, couldn't be planned, and dropped without a word. Now the next
    loved place is asked for instead."""
    moments = [m.model_copy(update={"variant_of": "boats"}) if m.id == "t_boat" else m for m in test_moments]
    with _app(tmp_path, moments + [BOAT.model_copy(update={"variant_of": "boats"})]) as c:
        h, _ = install(c)
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": 2, "reaction": "loved"}]})   # the Uber Boat
        trip = _trip(c, h, exclude=["t_boat"])   # its variant, already in the trip's other days
        assert all("must-do not available" not in (pl.get("solver_status") or "") for pl in _planned(trip))
        assert "m_uber_boat_west_day" not in {st["moment_id"].split("#")[0] for pl in _planned(trip)
                                              for st in pl["stops"]}


def test_with_v2_a_place_asked_for_is_planned_and_its_journey_is_the_accepted_exception(client_v2):
    h, _ = install(client_v2)
    client_v2.put("/v1/me/profile", headers=h, json={"activity": "gentle"})
    plans = _planned(_trip(client_v2, h, must_go=["t_museum"]))
    with_it = [pl for pl in plans if "t_museum" in {st["moment_id"].split("#")[0] for st in pl["stops"]}]
    assert with_it
    for pl in plans:
        rec = pl["travel_budget"]
        assert set(rec) == KEYS and rec["minutes"] == sum(st["travel_min"] for st in pl["stops"])
        if rec["exception"] == "must_go":
            assert rec["minutes"] - rec["to_must_go_min"] <= rec["target"] < rec["minutes"]
            assert any("which you asked for, so we've allowed the extra travel" in x for x in pl["summary"])


def test_meal_route_is_the_planners_normal_behaviour(client, monkeypatch):  # noqa: F811
    """Approved in Batch 18: the after-search route check takes in lunch, dinner and coffee with no experiment on."""
    seen = []
    real = dayplan.backtracks

    def spy(stops, loved=frozenset(), meals=False):
        seen.append(meals)
        return real(stops, loved, meals)
    monkeypatch.setattr(dayplan, "backtracks", spy)
    h, _ = install(client)
    _trip(client, h)
    assert True in seen
