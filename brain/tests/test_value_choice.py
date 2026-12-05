"""m403 (Batch 22): two experiments on how full a trip day is, both off by default.

`value_choice`: Batch 18 found a trip day was chosen by the fewest "minutes wrong", never by what the day is worth to
the person, and that this explained 73% of the value travellers lost. With the experiment on, a stretch's tries are
compared by the person's own value: each place's appeal over the bar an extra place must clear, plus their own weight
on a fuller day, less every journey in full. The day at the number of places they asked for is the starting point. The
bar is a chance of Good by day feel, never below the floor, and Abram's to set.

A first version priced free time by the hour. The independent review found it paid a place for being long (a
100-minute place below the floor got into a Balanced day), so the bar is per place; a test below pins that.

`extra_top`: an extra place must also be among the person's own best cards (written for `level_free`)."""
import math
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from brain import dayplan
from brain import experiments as xp
from brain.config import DATA_DIR, Settings, _extra_bar_p
from brain.moments import Point
from brain.personal import prior_only
from brain.population import load_population
from brain.travel import LondonEstimate

from conftest import make_moment

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

POP = load_population(DATA_DIR / "priors.yaml")
FLOOR = POP.cutpoints["rating"][1]
START = Point(lat=51.5074, lon=-0.1278)
bar_of = lambda p: FLOOR + math.log(p / (1 - p)) / POP.scales["rating"]  # noqa: E731


def _cards(long_plain: bool = False):
    """Three neutral cards close by (appeal 0, 30 min each) and two crowded, paid ones (appeal about -0.6: over the
    floor, under the 0.65 "strong match" line), an hour each or, `long_plain`, 100 minutes each."""
    near = [make_moment(f"t_near{i}", 51.5074 + 0.003 * i, -0.1278 + 0.003 * i) for i in (1, 2, 3)]
    plain = [make_moment(f"t_plain{i}", 51.5080 + 0.002 * i, -0.1300, tags=dict(crowds=2), cost=8,
                         minutes=100 if long_plain else 60) for i in (1, 2)]
    return near + plain


PLAIN = {"t_plain1", "t_plain2"}


def _extra_try(stops=5, cards=None, **kw):
    """A try with extra places, as api.trip_days asks for one: `extra`, one place asked for."""
    extra = {k: kw.pop(k) for k in ("exclude",) if k in kw}
    brief = dayplan.Brief("Start", START, "10:00", "17:00", stops, time_limit_s=0.3, pace="medium", lunch=False,
                          fast_search=True, travel_v2=True, extra=True, base_stops=1, **kw)
    plan, stops_, _, notes = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), cards or _cards(), brief,
                                                   LondonEstimate(), **extra)
    return [s.moment_id for s in plan.stops], notes


# ---- the day planner: which places may be added, and what a day is worth -----------------------------------------

def test_an_extra_place_must_clear_the_day_feels_bar():
    today, notes = _extra_try()
    assert len(PLAIN & set(today)) == 1 and len(today) == 4       # under the 0.65 line: one as the place asked for
    assert notes.choice_value is None                             # and no experiment, no worth
    at_floor, _ = _extra_try(extra_bar_p=0.5)                     # the bar at the floor: both may be extras
    assert PLAIN <= set(at_floor) and len(at_floor) == 5
    strong, _ = _extra_try(extra_bar_p=0.65)                      # today's line: as today
    assert len(PLAIN & set(strong)) == 1 and len(strong) == 4
    high, _ = _extra_try(extra_bar_p=0.8)                         # above every card here: only the place asked for
    assert len(high) == 1


def test_a_long_place_gets_no_easier_bar_than_a_short_one():
    """The review's finding against the first version: priced by the hour, a 100-minute place below the bar got in
    where an hour-long one didn't. The bar is per place."""
    for long_plain in (False, True):
        ids, _ = _extra_try(cards=_cards(long_plain), extra_bar_p=0.65)
        assert len(PLAIN & set(ids)) == 1, long_plain             # one as the place asked for, never as an extra


def test_a_days_worth_counts_each_place_over_the_bar_and_every_journey_in_full():
    ids, notes = _extra_try(extra_bar_p=0.65)
    bar = bar_of(0.65)
    near = [i for i in ids if i.startswith("t_near")]
    plain = [i for i in ids if i in PLAIN]
    assert notes.choice_places == len(ids) == 4
    # neutral cards are worth 0 - bar each, the plain one its own appeal - bar; journeys here are short walks (free)
    by = {m.id: m for m in _cards()}
    from brain.scoring import score_moment
    expected = sum(0.0 - bar for _ in near) + sum(score_moment(POP, POP.b_pop, by[i]) - bar for i in plain)
    assert notes.choice_value == pytest.approx(expected, abs=0.02)
    assert notes.value_full == pytest.approx(notes.choice_value + bar * 4, abs=0.02)   # the same day, no bar taken off


def test_a_stay_lengthened_after_the_solve_earns_nothing():
    """The review's second finding: a relaxed person's longer stays raised the first version's worth with no gain in
    what the day is predicted to be. Worth uses planned places and appeals only."""
    _, quick = _extra_try(extra_bar_p=0.65)
    _, slow = _extra_try(extra_bar_p=0.65, relaxed=True)
    assert slow.choice_value == quick.choice_value and slow.choice_places == quick.choice_places


def test_the_bar_only_changes_tries_with_extra_places():
    args = (POP, prior_only(POP.delta_prior_sd), _cards())
    brief = dict(start_name="Start", start=START, start_time="10:00", end_time="17:00", stops=3, time_limit_s=0.3,
                 pace="medium", lunch=False, fast_search=True, travel_v2=True)
    base = dayplan.personal_plan(*args, dayplan.Brief(**brief), LondonEstimate())
    with_bar = dayplan.personal_plan(*args, dayplan.Brief(**brief, extra_bar_p=0.5), LondonEstimate())
    assert [s.moment_id for s in base[0].stops] == [s.moment_id for s in with_bar[0].stops]   # the places asked for
    assert with_bar[3].choice_value is not None and base[3].choice_value is None


def test_extra_top_keeps_extras_to_the_persons_best_cards_over_all_their_cards():
    wide, _ = _extra_try(extra_ok=frozenset(m.id for m in _cards()))     # the bar at the floor: all five may come
    assert len(wide) == 5
    narrow, _ = _extra_try(extra_ok=frozenset(m.id for m in _cards()), extra_top=2)
    assert len(narrow) == 3 and len(PLAIN & set(narrow)) <= 1         # the two best as extras, one place asked for
    # the best two are ranked over every card the person could be offered: used up on an earlier day, they are not
    # replaced by the next two (the review's finding), so no extra is left
    best_two = sorted(m.id for m in _cards() if m.id.startswith("t_near"))[:2]
    later, _ = _extra_try(extra_ok=frozenset(m.id for m in _cards()), extra_top=2, exclude=set(best_two))
    assert len(later) == 1
    both, _ = _extra_try(extra_bar_p=0.5, extra_top=2)                # named together: the bar and the best-cards rule
    assert len(both) == 3


# ---- the trip planner: which day is kept, through the API ---------------------------------------------------------

BASE = "dev_candidate,det_search,fill_fix"


def _trip(tmp_path, key, flags, bar=None, spy=None, **trip):
    import london_gate as gate
    from brain.api import create_app
    p = next(x for x in gate.travellers() if x["key"] == key)
    app = create_app(Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp_path}/{key}{bar}{len(flags)}{len(trip)}.db",
                              data_dir=DATA_DIR, admin_token="x", alert_webhook_url=None, planner_time_limit_s=1.0,
                              planner_experiments=xp.parse(flags), det_solutions_per_s=60.0,
                              extra_bar_p=None if bar is None else {k: bar for k in ("relaxed", "balanced", "full")}))
    inner = dayplan.personal_plan
    if spy is not None:
        def watch(*a, **k):
            out = inner(*a, **k)
            brief = a[3]
            spy.append({"date": brief.date, "extra": brief.extra, "value": out[3].choice_value,
                        "places": out[3].choice_places, "stops": [s.moment_id for s in out[0].stops]})
            return out
        dayplan.personal_plan = watch
    try:
        with TestClient(app) as c:
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
                "version": "2026-09", "research": True, "ai_processing": False}})
            h = {"Authorization": f"Bearer {r.json()['token']}"}
            c.put("/v1/me/profile", headers=h, json=p["profile"])
            c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
            out = c.post("/v1/me/trips/days", headers=h, json={"start_date": gate.ex.START.isoformat(), **p["trip"], **trip})
            assert out.status_code == 201, out.text
            return [(d["date"], [st["key"] for st in d["plan"]["stops"]]) for d in out.json()["days"]]
    finally:
        dayplan.personal_plan = inner


def _places(day):
    return [k for k in day if not k.startswith(("lunch@", "dinner@", "coffee@", "mine")) and "#" not in k]


def test_the_day_kept_is_the_most_valuable_try_that_holds_the_places_asked_for(tmp_path):
    """The trip planner's half of the experiment (the review: no test would have failed with it switched off). Every
    try of each day is recorded; the day returned must be the try worth most to the person among those holding at
    least as many places as the day at the number asked for, and not the one with the fewest minutes wrong."""
    seen: list[dict] = []
    days = _trip(tmp_path, "sam", BASE + ",value_choice", bar=0.5, spy=seen)
    assert len({r["date"] for r in seen}) == len(days) == 2
    for date, kept in days:
        tries = [r for r in seen if r["date"] == date and r["value"] is not None and r["stops"]]
        asked = next(r for r in tries if not r["extra"])
        eligible = [r for r in tries if not r["extra"] or r["places"] >= asked["places"]]
        best = max(r["value"] for r in eligible)
        winners = [r["stops"] for r in eligible if r["value"] >= best - 1e-9]
        assert kept in winners, (date, kept, [(r["extra"], r["places"], r["value"]) for r in tries])
        assert len(tries) >= 3                                        # the tries with extra places were all looked at


def test_a_higher_bar_never_adds_places_and_the_places_asked_for_are_never_reduced(tmp_path):
    asked = _trip(tmp_path, "sam", BASE, day_feel="relaxed")          # a Relaxed day has no extra places: as asked
    counts = []
    for bar in (0.5, 0.65, 0.9):
        days = _trip(tmp_path, "sam", BASE + ",value_choice", bar=bar)
        counts.append(sum(len(_places(d)) for _, d in days))
        assert all(len(_places(d)) >= len(_places(a)) for (_, d), (_, a) in zip(days, asked))
    assert counts[0] >= counts[1] >= counts[2]
    assert _trip(tmp_path, "sam", BASE + ",value_choice", bar=0.9) == asked   # nothing clears it: the day as asked


def test_a_relaxed_day_has_no_extra_places_so_the_experiment_changes_nothing_for_it(tmp_path):
    assert _trip(tmp_path, "margaret", BASE + ",value_choice") == _trip(tmp_path, "margaret", BASE)


# ---- the names and the settings -----------------------------------------------------------------------------------

def test_both_experiments_are_known_off_by_default_and_their_sizes_are_checked():
    assert {"value_choice", "extra_top"} <= xp.KNOWN and not {"value_choice", "extra_top"} & xp.parse("dev_candidate")
    brief = dayplan.Brief("s", START, "10:00", "16:00", 3)
    assert brief.extra_bar_p is None and brief.extra_top is None
    assert all(xp.EXTRA_BAR_MIN <= v <= xp.EXTRA_BAR_MAX for v in xp.EXTRA_BAR_P.values())
    assert xp.worth_more(1.0, None) and xp.worth_more(1.1, 1.0) and not xp.worth_more(1.0, 1.0) and not xp.worth_more(None, 1.0)
    assert _extra_bar_p(None) is None and _extra_bar_p(" ") is None
    assert _extra_bar_p("0.5") == {"relaxed": 0.5, "balanced": 0.5, "full": 0.5}
    assert _extra_bar_p("balanced:0.65, full:0.5,") == {"balanced": 0.65, "full": 0.5}
    for bad in ("nan", "0.4", "1.2", "busy:0.6", "balanced=0.6", "balanced:x"):   # never under the floor, never unclear
        with pytest.raises(ValueError, match="BRAIN_EXTRA_BAR_P"):
            _extra_bar_p(bad)
