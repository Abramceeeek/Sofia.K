"""m403 (Batch 22): two experiments on how full a trip day is, both off by default.

`value_choice`: Batch 18 found a trip day was chosen by the fewest "minutes wrong", never by what the day is worth to
the person, and that this explained 73% of the value travellers lost. With the experiment on, a stretch's tries are
compared by the person's own value: each place's appeal over the bar an extra place must clear, plus their own weight
on a fuller day, less every journey in full. The day at the number of places they asked for is the starting point. The
bar is a chance of Good by day feel, never below the floor, and Abram's to set.

A first version priced free time by the hour. The independent review found it paid a place for being long (a
100-minute place below the floor got into a Balanced day), so the bar is per place; a test below pins that.

`extra_top`: an extra place must also be among the person's own best cards (written for `level_free`)."""
import logging
import math
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from brain import dayplan
from brain import experiments as xp
from brain.config import DATA_DIR, Settings, _extra_bar_p
from brain.moments import Point, load_moments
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


def test_a_meal_counts_for_what_the_solver_was_offered_for_it():
    """The second review: meals counted for nothing but their journeys, so a try with a dinner looked worse than one
    without, and a named food place worse than a "dinner near X" slot. A "lunch near X" slot is worth nothing, a
    dinner its bonus plus the person's own liking for food, a food card served as dinner their liking for it too."""
    import numpy as np
    from brain.personal import DeltaPosterior
    from brain.scoring import score_moment
    names = list(POP.personal_names)
    mean = np.zeros(len(names))
    mean[names.index("food")] = mean[names.index("local_novel")] = 0.5   # someone who likes food and local places
    eater = DeltaPosterior(mean, np.eye(len(names)) * 100.0, 0, 30)
    b = POP.b_person(eater.mean)
    grill = make_moment("t_grill", 51.5078, -0.1290, tags=dict(food=2, local_novel=2), cost=18,
                        window="18:00-22:00", minutes=60)
    by = {m.id: m for m in _cards() + [grill]}

    def day(start, end, cards=None):
        brief = dayplan.Brief("Start", START, start, end, 5, time_limit_s=0.3, pace="medium", lunch=True,
                              fast_search=True, travel_v2=True, extra=True, base_stops=1, extra_bar_p=0.65)
        plan, _, _, notes = dayplan.personal_plan(POP, eater, cards or _cards(), brief, LondonEstimate())
        return [s.moment_id for s in plan.stops], notes

    food_pull = max(0.0, float(b[POP.names.index("food")]))
    pp = float(b[POP.names.index("packed_pace")])
    u = lambda i: score_moment(POP, b, by[i.split("#")[0]])           # noqa: E731
    places = lambda ids: [i for i in ids if i in by]                  # noqa: E731
    worth = lambda ids: sum(u(i) - bar_of(0.65) + pp / 2 for i in places(ids))   # noqa: E731
    # the day's journeys, from the planner's own full-cost value (every card's appeal less every journey)
    legs = lambda ids, notes: sum(u(i) for i in ids if i.split("#")[0] in by) - notes.value_full   # noqa: E731

    ids, notes = day("10:00", "17:00")                                # lunch, no evening: the lunch slot adds nothing
    assert any(i.startswith("lunch@") for i in ids) and not any("dinner" in i for i in ids)
    assert notes.choice_value == pytest.approx(worth(ids) - legs(ids, notes), abs=0.01)
    ids, notes = day("10:00", "21:30")                                # the same cards into the evening: a dinner slot
    assert any(i.startswith("dinner@") for i in ids)
    assert notes.choice_value == pytest.approx(worth(ids) + dayplan.DINNER_BONUS + food_pull - legs(ids, notes),
                                               abs=0.01)
    assert notes.choice_places == len(places(ids))                    # a meal is never one of the places
    # a food place they like, open only in the evening, on a day with room for one hour there: it is served as the
    # dinner, and counts for their liking for it (the ordinary dinner's money given back) and the dinner's bonus
    ids, notes = day("15:30", "19:30", _cards() + [grill])
    assert "t_grill#dinner" in ids and "t_grill" not in ids
    credit = -float(b[POP.names.index("cost_per_10gbp")]) / 10.0 * min(18.0, round(15.0 * dayplan.DINNER_OF_LUNCH))
    assert notes.choice_value == pytest.approx(
        worth(ids) + u("t_grill") + credit + dayplan.DINNER_BONUS - legs(ids, notes), abs=0.01)
    assert notes.choice_places == len(places(ids))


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


class _Grab(logging.Handler):
    """The experiment's own log (api.xp_note): what each try held, what it was worth, and whether it was taken."""

    def __init__(self, rows: list):
        super().__init__()
        self.rows = rows

    def emit(self, record):
        entry = getattr(record, "experiment", None)
        if entry and entry.get("rule") == "value_choice":
            self.rows.append(entry)


def _trip(tmp_path, key, flags, bar=None, spy=None, log=None, **trip):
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
    grab = _Grab(log) if log is not None else None
    level = xp.log.level
    if grab:
        xp.log.addHandler(grab)
        xp.log.setLevel(logging.INFO)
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
        if grab:
            xp.log.removeHandler(grab)
            xp.log.setLevel(level)


RESTS = {m.id for m in load_moments(DATA_DIR / "moments") if (m.feel_word or "") == "Resting"}


def _places(day):
    """A day's main places, as the gate's G2a counts them: not a meal, their own time, a coffee or a seated rest."""
    return [k for k in day if not k.startswith(("lunch@", "dinner@", "coffee@", "mine")) and "#" not in k
            and k not in RESTS]


def _stretches(log):
    """The log by stretch: {(date, part): its tries in order}."""
    out: dict = {}
    for e in log:
        if e["step"] == "try":
            out.setdefault((e["date"], e["part"]), []).append(e)
    return out


def test_the_day_kept_is_the_most_valuable_try_that_holds_the_places_asked_for(tmp_path):
    """The trip planner's half of the experiment (the first review: no test would have failed with it switched off;
    the third: nor with the day still chosen by minutes behind an honest log). Every try of each stretch is logged
    with what it held and what it was worth, and every plan the day planner returned is recorded. The try taken
    last must hold as many of the places asked for as any try and be worth most among those, whatever order the
    tries with extra places came in; the day the traveller gets must be that try's own stops; and on at least one
    day it is not the try the fewest minutes wrong would have kept."""
    import panel_bench
    log: list[dict] = []
    seen: list[dict] = []
    days = _trip(tmp_path, "sam", BASE + ",value_choice", bar=0.5, log=log, spy=seen)
    by = _stretches(log)
    assert len(by) == len(days) == 2 and not [e for e in log if e["step"] == "back_replan" and e["kept"]]
    differs = 0
    for (date, _), tries in by.items():
        assert len(tries) >= 3 and not tries[0]["extra"]              # the tries with extra places were all looked at
        kept = [t for t in tries if t["took"]][-1]
        key = lambda t: (min(t["places"], t["need"]), t["worth"])     # noqa: E731
        assert key(kept) == max(key(t) for t in tries)
        for order in (tries, [tries[0], *reversed(tries[1:])]):
            best = order[0]
            for t in order[1:]:
                if xp.better_day(t["places"], t["worth"], best["places"], best["worth"], t["need"]):
                    best = t
            assert key(best) == key(kept)
        # the day they get is that try's own plan, not another try's
        day = next(d for when, d in days if when == date)
        plans = [r["stops"] for r in seen if r["date"] == date and r["value"] is not None]
        assert day in [r["stops"] for r in seen if r["date"] == date and r["value"] == kept["worth"]
                       and r["places"] == kept["places"]], (date, day, kept)
        other = [r["stops"] for r in seen if r["date"] == date and r["value"] is not None
                 and r["value"] != kept["worth"]]
        assert day not in other and plans
        differs += key(panel_bench.by_minutes(tries)) != key(kept)
    assert differs >= 1                                               # by minutes, another day would have been kept
    assert any(t["took"] and t["extra"] for tries in by.values() for t in tries)   # a fuller day did win somewhere


def test_a_day_worth_more_with_fewer_places_than_asked_is_never_taken(tmp_path):
    """The standing rule (the places a traveller asked for are never reduced), on the case the second review found
    untested: the family's second day as asked holds three places, one of them a weak fill; every try with extra
    places holds two and is worth more. The three-place day is kept. Both halves are asserted, so this fails if the
    case stops arising as well as if the guard goes."""
    log: list[dict] = []
    days = _trip(tmp_path, "family", BASE + ",value_choice", log=log)
    tries = _stretches(log)[("2026-12-05", "main")]
    asked = tries[0]
    assert not asked["extra"] and asked["took"] and asked["places"] == asked["need"] == 3
    short = [t for t in tries[1:] if t["places"] < asked["places"] and t["worth"] > asked["worth"]]
    assert short and not any(t["took"] for t in short)
    assert len(_places(dict(days)["2026-12-05"])) == 3


def test_a_seated_rest_is_not_one_of_the_places_asked_for(tmp_path):
    """Found on the gate (5 Dec, after three reviews): sam asked for three places; the day as asked held two and a
    seated rest in the Royal Festival Hall foyers, passed for three, and was kept over a day of four places. A rest
    is part of the day and of its worth, but not one of the places asked for (the gate's G2a): the try that holds
    them is kept, though it is worth less."""
    log: list[dict] = []
    seen: list[dict] = []
    days = _trip(tmp_path, "sam", BASE + ",value_choice", log=log, spy=seen)
    assert RESTS == {"m_rfh_foyers_rest"}
    tries = _stretches(log)[("2026-12-04", "main")]
    asked = tries[0]
    assert not asked["extra"] and (asked["places"], asked["need"]) == (2, 3)
    assert [r for r in seen if r["date"] == "2026-12-04" and not r["extra"] and r["value"] == asked["worth"]
            and RESTS & set(r["stops"])]                              # that try is the one with the rest in it
    kept = [t for t in tries if t["took"]][-1]
    assert kept["extra"] and kept["places"] >= 3 and kept["worth"] < asked["worth"]
    assert len(_places(dict(days)["2026-12-04"])) >= 3


def test_a_travel_limit_probe_is_not_logged_as_one_of_the_days_tries(tmp_path):
    """The fourth review: a day shorter than asked under the traveller's own travel limit is planned once more
    without the limit, only to say whether the limit is why. That probe was logged as a try that was taken, so the
    log's last "kept" entry was a day nobody got (three places logged, one delivered)."""
    log: list[dict] = []
    days = _trip(tmp_path, "priya", BASE + ",value_choice", log=log, travel_max_min=35)
    by = _stretches(log)
    replanned = {e["date"] for e in log if e["step"] == "back_replan" and e["kept"]}
    short = 0
    for (date, _), tries in by.items():
        assert sum(not t["extra"] and not t["no_rest"] and t["n"] == t["asked"] for t in tries) == 1   # as asked, once
        kept = [t for t in tries if t["took"]][-1]
        if date not in replanned:
            assert len(_places(dict(days)[date])) == kept["places"], (date, tries)
        short += kept["places"] < kept["need"]
    assert short >= 1                                                 # the case is here: their limit left a day short


def test_better_day_puts_the_places_asked_for_before_what_the_day_is_worth():
    # the day as asked holds 3: a try with 2 never replaces it, however much it is worth
    assert not xp.better_day(2, 9.0, 3, -1.0, need=3)
    # at least as many: the one worth more wins, and a tie keeps the earlier (shorter) day
    assert xp.better_day(4, 1.1, 3, 1.0, need=3) and not xp.better_day(4, 1.0, 3, 1.0, need=3)
    assert not xp.better_day(5, 0.9, 4, 1.0, need=3)                  # places beyond those asked count only by worth
    # the day as asked fell short of the number asked (a stop spent on a rest, or nothing else fitted): the try
    # that holds more of it wins, whatever each is worth
    assert xp.better_day(3, 0.1, 2, 5.0, need=3) and not xp.better_day(2, 9.0, 4, 2.0, need=3)
    assert xp.better_day(2, 1.0, 1, 5.0, need=3)
    # and a day re-planned after the choice holds as many of them as the day chosen, or it isn't kept
    assert xp.holds_the_places(3, 3, need=3) and xp.holds_the_places(3, 5, need=3)
    assert not xp.holds_the_places(2, 3, need=3) and not xp.holds_the_places(2, 4, need=3)


def test_the_back_across_london_replan_is_logged_with_what_it_did_to_the_days_worth(tmp_path):
    """Steps after the choice still judge by minutes; the day's places and worth before and after are logged so the
    evaluation can count what the re-plan did (the second review)."""
    log: list[dict] = []
    days = _trip(tmp_path, "friends+relaxed", BASE + ",value_choice", log=log)
    back = [e for e in log if e["step"] == "back_replan"]
    assert back and all({"kept", "fewer_places", "places_before", "places_after", "worth_before", "worth_after"}
                        <= set(e) for e in back)
    for e in back:
        need = _stretches(log)[(e["date"], e["part"])][0]["need"]
        assert len(_places(dict(days)[e["date"]])) >= need


def test_a_replan_after_the_choice_never_leaves_fewer_places_than_asked(tmp_path, monkeypatch):
    """The re-plan's own guard, on a forced case (the third review: no test failed without it). Priya's first day
    is told that it crosses back to its first place, the re-plan is given two cards to choose from, and its minutes
    are never the reason to refuse it: only the places guard can keep the day that was chosen."""
    import brain.api as api
    monkeypatch.setattr(api, "BACK_EXCESS_MAX", 10 ** 6)
    state = {"back": 0, "left": ()}

    def back(stops, *a, **k):                                         # the first day checked "crosses back"; no other
        state["back"] += 1
        if state["back"] > 1:
            return []
        first, *rest = [st["moment_id"] for st in stops if st.get("rateable")]
        state["left"] = tuple(rest[:2])                               # all the re-plan will have to plan with
        return [first]

    real = dayplan.personal_plan

    def thin(pop, post, moments, brief, *a, **k):
        if state["back"] == 1:
            moments = [m for m in moments if m.id in state["left"]]
        return real(pop, post, moments, brief, *a, **k)
    monkeypatch.setattr(dayplan, "backtracks", back)
    monkeypatch.setattr(dayplan, "personal_plan", thin)
    log: list[dict] = []
    days = _trip(tmp_path, "priya", BASE + ",value_choice", log=log, nights=0)
    (e,) = [e for e in log if e["step"] == "back_replan"]
    need = _stretches(log)[(e["date"], e["part"])][0]["need"]
    assert e["places_after"] < need <= e["places_before"] and e["fewer_places"] and not e["kept"]
    assert len(_places(days[0][1])) == e["places_before"]             # the day chosen is the day they get


def test_a_higher_bar_never_adds_places_and_the_places_asked_for_are_never_reduced(tmp_path):
    counts = []
    for bar in (0.5, 0.65, 0.9):
        log: list[dict] = []
        days = _trip(tmp_path, "sam", BASE + ",value_choice", bar=bar, log=log)
        counts.append(sum(len(_places(d)) for _, d in days))
        need = {date: tries[0]["need"] for (date, _), tries in _stretches(log).items()}
        assert all(len(_places(d)) >= need[date] == 3 for date, d in days)
    assert counts[0] >= counts[1] >= counts[2] == 6                   # at 0.9 nothing clears it: the places asked for


def test_where_a_rest_took_a_place_asked_for_the_day_is_planned_again_without_it(tmp_path):
    """A Relaxed day has no tries with more stops, so the day as asked is all there is: sam's holds two places and
    the seated rest for the three asked, with or without the experiment's choice. With the experiment the day is
    planned once more with the rests left out, and that day, three places, is kept though it is worth less: a rest
    never takes one of the places asked for. (On the panel this is most of the days that come out a place short.)"""
    plain = dict(_trip(tmp_path, "sam", BASE, day_feel="relaxed"))["2026-12-04"]
    assert RESTS & set(plain) and len(_places(plain)) == 2
    log: list[dict] = []
    day = dict(_trip(tmp_path, "sam", BASE + ",value_choice", log=log, day_feel="relaxed"))["2026-12-04"]
    first, again = _stretches(log)[("2026-12-04", "main")]
    assert (first["places"], first["need"], first["no_rest"]) == (2, 3, False)
    assert again["no_rest"] and again["took"] and again["places"] == 3 and again["worth"] < first["worth"]
    assert not again["extra"] and again["n"] == first["n"]            # the same number of stops: nothing is added
    assert len(_places(day)) == 3 and not RESTS & set(day)


def test_a_rest_they_asked_for_by_name_is_never_left_out(tmp_path):
    """The rest-free try protects a must-go: asked for by name, the seated rest stays in the day, and the day is
    not planned again without it (its place in the day is the traveller's own choice)."""
    log: list[dict] = []
    day = dict(_trip(tmp_path, "sam", BASE + ",value_choice", log=log, day_feel="relaxed",
                     must_go=sorted(RESTS)))["2026-12-04"]
    tries = _stretches(log)[("2026-12-04", "main")]
    assert RESTS & set(day) and not any(t["no_rest"] for t in tries)
    assert tries[-1]["places"] < tries[-1]["need"]                    # short, and still not planned without it


def test_a_short_day_with_no_rest_in_it_is_not_planned_again(tmp_path):
    """The fifth review: the rest-free try ran on every short stretch, a full search that could not help where no
    rest was in the day (their own travel limit is why these days are short)."""
    log: list[dict] = []
    seen: list[dict] = []
    _trip(tmp_path, "friends", BASE + ",value_choice", log=log, spy=seen, day_feel="relaxed", travel_max_min=35)
    by = _stretches(log)
    assert by and all(t["places"] < t["need"] and not t["no_rest"] for tries in by.values() for t in tries)
    assert not any(RESTS & set(r["stops"]) for r in seen)


def test_a_rest_free_try_that_is_not_kept_leaves_the_loved_place_asked_for_alone(tmp_path, monkeypatch):
    """The fifth review: a try that isn't kept says nothing about the day they get. Sam's first day (Relaxed) asks
    for the loved Borough Market; the rest-free try is made to come back with one place and without it, so it is
    not kept. The day is then told it crosses back to the canal, and the re-plan must still be asked for the
    loved place (it was dropped from the asking: the re-plan was free to leave it out)."""
    state = {"rest_free": 0, "asked_of_replan": [], "back": 0}
    real = dayplan.personal_plan

    def plan(pop, post, moments, brief, *a, **k):
        if brief.date == "2026-12-04" and RESTS & set(k.get("exclude") or ()):
            state["rest_free"] += 1
            moments = [m for m in moments if m.id == "m_hunterian_museum"]
            k = k | {"must_do": None}
        elif brief.date == "2026-12-04" and state["back"]:
            state["asked_of_replan"].append(k.get("must_do"))
        return real(pop, post, moments, brief, *a, **k)

    def back(stops, *a, **k):                                         # the day chosen "crosses back" to the canal
        ids = [st["moment_id"] for st in stops]
        if state["rest_free"] and not state["back"] and "a_kings_cross_canal" in ids:
            state["back"] = 1
            return ["a_kings_cross_canal"]
        return []
    monkeypatch.setattr(dayplan, "personal_plan", plan)
    monkeypatch.setattr(dayplan, "backtracks", back)
    log: list[dict] = []
    _trip(tmp_path, "sam", BASE + ",value_choice", log=log, day_feel="relaxed")
    first, again = _stretches(log)[("2026-12-04", "main")]
    assert again["no_rest"] and not again["took"] and again["places"] < first["places"]
    assert state["back"] == 1 and state["asked_of_replan"]
    assert set(state["asked_of_replan"]) == {"m_borough_market_graze"}


def test_a_relaxed_day_that_holds_its_places_is_unchanged_by_the_experiment(tmp_path):
    """A Relaxed day has no extra places, so where the day as asked holds the places asked for there is nothing to
    choose between."""
    log: list[dict] = []
    assert _trip(tmp_path, "margaret", BASE + ",value_choice", log=log) == _trip(tmp_path, "margaret", BASE)
    assert all(len(tries) == 1 and not tries[0]["no_rest"] for tries in _stretches(log).values())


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
