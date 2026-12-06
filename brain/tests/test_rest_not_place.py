"""m404 (after Batch 22) `rest_not_place`: a seated rest is not one of the cards a day is planned from.

Abram's m384: "A rest stop is optional, never an attraction, never compared with one as a weak attraction." The one
seated-rest card (the Royal Festival Hall's foyers, the feeling word "Resting") is scored like any card, and with
nothing against it (free, calm, indoors) today's planner planned it for 87 of 160 panel travellers, who rated it 2.6
of 5; on 34 days it took one of the places they had asked for (Batch 22). With the experiment it is not a place, not an
extra, not a rain backup or a "left out" suggestion, and no meal is planned "near" it. It stays when asked for by
name, when it is a place they loved, and when a plan being changed already holds it. Off by default; never for the
blind Test B pair."""
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from brain import dayplan
from brain import experiments as xp
from brain.api import create_app
from brain.config import DATA_DIR, Settings
from brain.moments import Point
from brain.personal import prior_only
from brain.population import load_population
from brain.travel import LondonEstimate

from conftest import database_url, make_moment
from test_api import install

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

POP = load_population(DATA_DIR / "priors.yaml")
START = Point(lat=51.5074, lon=-0.1278)
REST = "t_rest"


def _cards():
    """Three places a few hundred metres apart, each a little crowded (still over the floor), and a free seated rest
    on the way between the first two with nothing against it: today's planner takes it as one of the places asked
    for (a rest is never a day's first stop, m331, so it sits on the way)."""
    places = [make_moment(f"t_place{i}", 51.5074 + 0.006 * i, -0.1278 + 0.006 * i, tags=dict(crowds=1))
              for i in (1, 2, 3)]
    rest = make_moment(REST, 51.5074 + 0.009, -0.1278 + 0.009).model_copy(update={"feel_word": "Resting"})
    return places + [rest]


def _plan(flag: bool, lunch: bool = False, seen: list | None = None, stops: int = 3, **kw):
    brief = dayplan.Brief("Start", START, "10:00", "16:00", stops, time_limit_s=0.3, pace="medium", lunch=lunch,
                          fast_search=True, travel_v2=True, rest_not_place=flag, must_go=kw.pop("must_go", ()))
    inner = dayplan.plan_day
    if seen is not None:
        def watch(cands, *a, **k):
            seen.extend(c.moment_id for c in cands)
            return inner(cands, *a, **k)
        dayplan.plan_day = watch
    try:
        plan, _, left_out, _ = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief,
                                                     LondonEstimate(), **kw)
    finally:
        dayplan.plan_day = inner
    return [s.moment_id for s in plan.stops], left_out


def test_a_seated_rest_is_not_planned_as_one_of_the_places():
    today, _ = _plan(False)
    assert REST in today and len(today) == 3                         # today: the rest is one of the three asked for
    ids, _ = _plan(True)
    assert REST not in ids and sorted(ids) == ["t_place1", "t_place2", "t_place3"]   # the three places they asked for


def test_it_is_not_an_extra_a_suggestion_or_a_place_to_eat_near():
    seen: list = []
    ids, left_out = _plan(True, lunch=True, seen=seen, stops=3)
    assert REST not in ids and not [c for c in seen if REST in c]    # not a card of the day, and no "lunch near" it
    assert REST not in {x["moment_id"] for x in left_out}            # nor one of the places "left out"
    before: list = []
    _, left = _plan(False, lunch=True, seen=before, stops=3)
    assert REST in before and f"lunch@{REST}" in before              # today it is both
    # with one stop fewer asked for, today's planner names the rest as left out or plans it; the experiment neither
    two, left2 = _plan(False, stops=2)
    assert REST in two or REST in {x["moment_id"] for x in left2}
    two, left2 = _plan(True, stops=2)
    assert REST not in two and REST not in {x["moment_id"] for x in left2}


def test_asked_for_by_name_loved_or_already_in_the_plan_it_stays():
    today, _ = _plan(False)
    assert REST in _plan(True, must_do=REST)[0]                      # the day's must-do
    assert _plan(True, must_go=(REST,))[0] == today                  # asked for by name on the trip: planned as today
    assert REST in _plan(True, keep={REST})[0]                       # a swap keeps it; a recovery break is planned so
    assert _plan(True, loved=[("The foyers", [REST])])[0] == _plan(False, loved=[("The foyers", [REST])])[0]
    # a plan made before the experiment may hold a lunch near the rest: kept, the slot is still there to keep
    seen: list = []
    _plan(True, keep={f"lunch@{REST}"}, lunch=True, seen=seen)
    assert f"lunch@{REST}" in seen


def test_it_is_not_offered_as_the_rain_backup():
    """The fourth claim of the rule, true by how the backups are built and now pinned (the review): two outdoor
    places and the rest indoors nearby, a little crowded so it is not planned. Today it is the place to go if it
    rains; with the experiment no stop names it."""
    out = [make_moment(f"t_out{i}", 51.5074 + 0.004 * i, -0.1278 + 0.004 * i, tags=dict(outdoor_exposure=2))
           for i in (1, 2)]
    rest = make_moment(REST, 51.5080, -0.1270, tags=dict(crowds=1)).model_copy(update={"feel_word": "Resting"})

    def backups(flag):
        brief = dayplan.Brief("Start", START, "10:00", "16:00", 2, time_limit_s=0.3, pace="medium", lunch=False,
                              fast_search=True, travel_v2=True, rest_not_place=flag)
        plan, stops, _, _ = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), out + [rest], brief,
                                                  LondonEstimate())
        assert REST not in [s.moment_id for s in plan.stops] and len(plan.stops) == 2
        return {st.get("rain_swap_id") for st in stops}
    assert REST in backups(False) and REST not in backups(True)


def test_with_extra_top_a_rest_that_cannot_be_planned_takes_none_of_the_best_places():
    """The review: `extra_top` ranked every plannable card, the rest among them (8th of 76 at the population's
    weights), so beside this rule only twelve cards could be extras, not thirteen."""
    seen: list = []
    inner = dayplan.plan_day

    def tops(flag):
        got = {}

        def watch(cands, *a, **k):
            got["weak"] = set(k.get("weak_ids") or ())
            return inner(cands, *a, **k)
        dayplan.plan_day = watch
        try:
            brief = dayplan.Brief("Start", START, "10:00", "16:00", 3, time_limit_s=0.3, pace="medium", lunch=False,
                                  fast_search=True, travel_v2=True, rest_not_place=flag, extra=True, base_stops=2,
                                  extra_top=2)
            dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief, LondonEstimate())
        finally:
            dayplan.plan_day = inner
        return got["weak"]
    # the best two of the four cards are the rest (nothing against it) and one place; the other two places are weak
    assert REST not in tops(False) and len(tops(False)) == 2
    # with the experiment the rest is no card of the day, and the best two are two places: one place is weak
    assert len(tops(True)) == 1 and REST not in tops(True)
    assert not seen


def _app(tmp_path, experiments):
    data = tmp_path / "data"
    (data / "moments").mkdir(parents=True)
    for f in ("priors.yaml", "onboarding.yaml", "conjoint_design.csv", "swipe_items.yaml", "aspiration.yaml",
              "privacy_app.html", "categories.yaml", "destinations.yaml"):
        shutil.copy(DATA_DIR / f, data / f)
    for m in _cards():
        (data / "moments" / f"{m.id}.yaml").write_text(yaml.safe_dump(m.model_dump(by_alias=True)))
    settings = Settings(database_url=database_url(tmp_path, "rest.db"), data_dir=data, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.3, planner_experiments=frozenset(experiments))
    return TestClient(create_app(settings))


DAY = {"start": {"lat": START.lat, "lon": START.lon}, "start_name": "Start", "start_time": "10:00",
       "end_time": "16:00", "stops": 3}


def _ids(plan):
    return [st["moment_id"].split("#")[0] for st in plan["stops"]]


def test_a_single_day_and_a_trip_day_take_the_rule_and_the_blind_pair_does_not(tmp_path):
    with _app(tmp_path / "off", ()) as c:
        h, _ = install(c)
        plain = c.post("/v1/me/plans", headers=h, json=DAY).json()
        blind_plain = c.post("/v1/me/plans", headers=h, json={**DAY, "blind": True}).json()
        assert REST in _ids(plain) and REST in _ids(blind_plain)     # the case is here without the experiment
    with _app(tmp_path / "on", {"rest_not_place"}) as c:
        h, _ = install(c)
        day = c.post("/v1/me/plans", headers=h, json=DAY)
        assert day.status_code == 201 and REST not in _ids(day.json())
        blind = c.post("/v1/me/plans", headers=h, json={**DAY, "blind": True}).json()
        assert _ids(blind) == _ids(blind_plain)                      # the Test B pair never sees an experiment
        start = (date.today() + timedelta(days=3)).isoformat()
        trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": start, "nights": 0, "stops_per_day": 2})
        assert trip.status_code == 201, trip.text
        got = [i for d in trip.json()["days"] for p in (d["plan"], d["before"]) if p for i in _ids(p)]
        assert got and REST not in got
        named = c.post("/v1/me/trips/days", headers=h, json={"start_date": start, "nights": 0, "stops_per_day": 2,
                                                             "must_go": [REST]})
        assert REST in [i for d in named.json()["days"] for p in (d["plan"], d["before"]) if p for i in _ids(p)]


def test_on_a_gate_traveller_the_rest_gives_way_to_a_place_they_asked_for(tmp_path):
    """Sam, Relaxed, asked for three places: today's planner gives two and the foyer rest. With the experiment the day
    holds three places and no rest, with or without `value_choice`, whose own rest-free try then has nothing to do."""
    import test_value_choice as t
    plain = dict(t._trip(tmp_path, "sam", t.BASE, day_feel="relaxed"))["2026-12-04"]
    assert t.RESTS & set(plain) and len(t._places(plain)) == 2
    day = dict(t._trip(tmp_path, "sam", t.BASE + ",rest_not_place", day_feel="relaxed"))["2026-12-04"]
    assert not t.RESTS & set(day) and len(t._places(day)) == 3
    log: list[dict] = []
    both = t._trip(tmp_path, "sam", t.BASE + ",value_choice,rest_not_place", log=log, day_feel="relaxed")
    assert not any(t.RESTS & set(d) for _, d in both) and all(len(t._places(d)) >= 3 for _, d in both)
    assert not [e for e in log if e["step"] == "try" and e["no_rest"]]


def test_the_experiment_is_known_and_off_unless_named():
    assert "rest_not_place" in xp.KNOWN and "rest_not_place" not in xp.parse("dev_candidate")
    assert xp.parse("rest_not_place") == frozenset({"rest_not_place"})
    assert dayplan.Brief("s", START, "10:00", "16:00", 3).rest_not_place is False
