"""m399 (Abram, Batch 20): the discovery offer is computed after the plan is final. A suggestion never changes the
planned itinerary; the old in-construction logic (m386, m393, m394) is gone.

What is proved here:
- off by default; the planned stops with `discovery_offer` on are identical to the stops without it, for every gate
  traveller (the solver is time-limited, so the second run is handed the first run's answer for any search with the same
  inputs; a search with different inputs fails the test: the offer would have changed the construction);
- a suggestion is a genuine visitor experience, not in the plan, with its own figures, and never a stop;
- accepting one calculates the day again and says what changed;
- the honest early-ending line stays, the optional sentence only when a suggestion exists.
"""
import copy
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from brain import dayplan, suggestions
from brain import experiments as xp
from brain.config import DATA_DIR, Settings
from brain.moments import Point, load_moments

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

CARDS = {m.id: m for m in load_moments(DATA_DIR / "moments")}
KINDS = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")


def test_it_is_an_experiment_off_by_default():
    assert "discovery_offer" in xp.KNOWN and "discovery_offer" not in xp.parse(None)


def test_real_cards_split_into_experiences_and_the_rest():
    for mid in ("m_flat_iron_covent_garden", "m_padella_borough", "m_beigel_bake_late", "m_park_break_embankment",
                "m_rfh_foyers_rest", "m_st_martin_crypt_lunch", "m_chinatown_dim_sum"):
        assert not suggestions.is_visitor_experience(CARDS[mid], KINDS.get(mid)), mid
    for mid in ("a_kings_cross_canal", "m_leadenhall_market", "m_city_towers_walk"):
        assert suggestions.is_visitor_experience(CARDS[mid], KINDS.get(mid)), mid
    for slot in ("lunch@m_x", "dinner@m_x", "coffee@venue", "m_x#lunch", "m_x#dinner"):
        assert not suggestions.is_visitor_experience(None, None, slot), slot


# ---- the insertion, on small stops ---------------------------------------------------------------------------------
class _View:
    def minutes(self, a, b):
        return abs(a.lat - b.lat) * 1000 + abs(a.lon - b.lon) * 1000


def _st(mid, arrive, depart, travel, lat, key=None, rateable=True, cost=0.0):
    return {"moment_id": mid, "key": key or mid, "rateable": rateable, "arrive": arrive, "depart": depart,
            "travel_min": travel, "cost_gbp": cost, "title": mid, "pin": {"lat": lat, "lon": 0.0}}


class _Card:
    """A stand-in card: opening windows, a duration and a start."""
    def __init__(self, mid, lat, dur=60, wins=((540, 1200),), cost=0.0):
        self.id, self.cost_gbp, self._lat, self._dur, self._w = mid, cost, lat, dur, list(wins)

    def start(self):
        return Point(lat=self._lat, lon=0.0)

    end = start

    def duration_min(self):
        return self._dur

    def windows(self, weekday=None, date=None):
        return self._w


def _fit(stops, card, end="19:00", cards=None):
    return suggestions.best_fit(stops, card, view=_View(), start=Point(lat=0.0, lon=0.0), start_min=600,
                                end_min=suggestions._m(end), cards=cards or {}, weekday="fri", date="2026-12-04")


def test_the_best_place_is_the_one_that_adds_least_journey():
    day = [_st("a", "10:00", "11:00", 0, 0.0), _st("b", "13:30", "14:30", 50, 0.05)]
    mid = _fit(day, _Card("c", 0.025))                      # on the way from a to b: the leg a-b is 50
    assert mid.after == "a" and mid.legs == (25, 25) and mid.added_journey_min == 0
    assert mid.moved == () and mid.ends_later_min == 0      # the gap before b absorbs its hour
    end = _fit(day, _Card("c", 0.052))                      # beside b: after b is cheaper than a detour from a
    assert end.after == "b" and end.added_journey_min == 2 and end.ends_later_min == 62


def test_a_closed_card_or_one_that_cannot_open_in_time_is_no_fit():
    day = [_st("a", "10:00", "11:00", 0, 0.0), _st("b", "12:00", "13:00", 10, 0.01)]
    assert _fit(day, _Card("c", 0.005, wins=((570, 600),))) is None   # shut before the day can reach it
    assert _fit(day, _Card("c", 0.005, dur=60, wins=((540, 1200),))) is not None


def test_a_suggestion_that_pushes_a_stop_past_its_hours_or_the_day_is_refused():
    cards = {"b": _Card("b", 0.01, wins=((720, 810),))}
    day = [_st("a", "10:00", "11:00", 0, 0.0), _st("b", "12:00", "13:00", 10, 0.01)]
    f = _fit(day, _Card("c", 0.005, dur=120), cards=cards)    # c after a pushes b to 13:30+, past its 13:30 closing
    assert f is None or f.after == "b"                        # only the end of the day remains
    assert _fit(day, _Card("c", 0.005, dur=300), end="14:00") is None   # no room left in the day


def _near_canal():
    p = CARDS["a_kings_cross_canal"].start()
    mk = lambda *a, **k: {**_st(*a, **k), "pin": {"lat": p.lat + a[4], "lon": p.lon}}   # noqa: E731
    return [mk("a", "10:00", "11:00", 0, 0.0), mk("b", "12:00", "13:00", 10, 0.01)], p


def test_the_planned_stops_are_only_read():
    day, p0 = _near_canal()
    before = copy.deepcopy(day)
    out = suggestions.suggest(
        day, pool=[CARDS["a_kings_cross_canal"]], planned=set(), used=set(), exclude=set(), cards=CARDS, kinds=KINDS,
        classify=lambda m: type("R", (), {"cls": "good_discovery", "restrictions": [], "reason": "Because.",
                                          "positives": []})(),
        utility=lambda m: 0.1, p_good=lambda u: 0.6, view=_View(), start=p0, start_time="10:00",
        end_time="19:00", weekday="fri", date="2026-12-04", budget_gbp=100.0)
    assert day == before                                      # not a field touched
    for d in out:
        assert d["moment_id"] == "a_kings_cross_canal" and d["label"] == "Something to discover"
        assert {"fit", "p_good", "enjoyment", "added_journey_min", "added_cost_gbp", "effect_on_day",
                "why_suggested", "if_chosen", "fits"} <= set(d)


def test_only_good_discovery_or_better_visitor_experiences_within_budget_are_suggested():
    day, p0 = _near_canal()
    judge = lambda cls, restr=(): (lambda m: type("R", (), {"cls": cls, "restrictions": list(restr), "reason": None,  # noqa: E731
                                                              "positives": []})())
    def run(card, cls="good_discovery", budget=100.0, **k):
        return suggestions.suggest(day, pool=[card], planned=k.get("planned", set()), used=set(), exclude=set(),
                                   cards=CARDS, kinds=KINDS, classify=judge(cls, k.get("restr", ())),
                                   utility=lambda m: 0.0, p_good=lambda u: 0.5, view=_View(),
                                   start=p0, start_time="10:00", end_time="19:00",
                                   weekday="fri", date="2026-12-04", budget_gbp=budget)
    canal = CARDS["a_kings_cross_canal"]
    assert run(canal)
    assert not run(canal, cls="low_confidence") and not run(canal, cls="poor_match")
    assert not run(canal, restr=("not for children",))        # unsuitable for the party
    assert not run(canal, planned={"a_kings_cross_canal"})     # already in the plan
    assert not run(CARDS["m_padella_borough"])                 # a restaurant is no discovery
    assert not run(CARDS["m_rfh_foyers_rest"])                 # nor a rest stop
    assert not run(canal, budget=-5.0) if (canal.cost_gbp or 0) > 0 else True


# ---- the plan is the plan without the offer: every gate traveller ------------------------------------------------
@pytest.fixture(scope="module")
def runs():
    """Every gate traveller's trip, with and without the offer; the second run is handed the first one's answer for each
    search with the same inputs, and any search with different ones is recorded."""
    import london_gate as gate

    seen: dict = {}
    cache: dict = {}
    real = dayplan.personal_plan
    mode = {"on": False, "calls": [], "miss": []}

    def key(args, kw):
        pop, post, moments, brief = args[:4]
        return (repr(brief), tuple(sorted(m.id for m in moments)), kw.get("must_do", args[5] if len(args) > 5 else None),
                tuple(sorted(kw.get("keep") or ())), tuple(sorted(kw.get("exclude") or ())), kw.get("end_window"),
                repr(kw.get("loved")), repr(kw.get("disliked")), kw.get("familiar"),
                repr(sorted((kw.get("penalty") or {}).items())))

    def wrapped(*args, **kw):
        k = key(args, kw)
        mode["calls"].append(k)
        if mode["on"]:
            if k not in cache:
                mode["miss"].append(k)
                return real(*args, **kw)
            return copy.deepcopy(cache[k])
        got = real(*args, **kw)
        cache.setdefault(k, copy.deepcopy(got))
        return got

    import brain.dayplan as dp
    dp.personal_plan = wrapped
    try:
        out = {}
        for name, flags in (("off", "dev_candidate"), ("on", "dev_candidate,discovery_offer")):
            mode["on"] = name == "on"
            n0 = len(mode["calls"])
            settings = Settings(today=gate.ex.START, database_url=f"sqlite:///{Path(__import__('tempfile').mkdtemp())}/d.db",
                                data_dir=DATA_DIR, admin_token="x", alert_webhook_url=None, planner_time_limit_s=0.2,
                                planner_experiments=xp.parse(flags))
            from brain.api import create_app
            res = {}
            with TestClient(create_app(settings)) as c:
                for p in gate.travellers():
                    r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
                        "version": "2026-09", "research": True, "ai_processing": False}})
                    h = {"Authorization": f"Bearer {r.json()['token']}"}
                    c.put("/v1/me/profile", headers=h, json=p["profile"])
                    c.post("/v1/me/swipes", headers=h,
                           json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                    res[p["key"]] = c.post("/v1/me/trips/days", headers=h,
                                           json={"start_date": gate.ex.START.isoformat(), **p["trip"]}).json()
            out[name] = (res, mode["calls"][n0:])
        out["miss"] = list(mode["miss"])
    finally:
        dp.personal_plan = real
    return out


def _plans(trip):
    return [(d["date"], part, d[part]) for d in trip["days"] for part in ("before", "plan") if d.get(part)]


def test_the_planned_itinerary_is_identical_with_the_offer_on_for_every_gate_traveller(runs):
    off, on = runs["off"][0], runs["on"][0]
    assert set(off) == set(on) and len(off) == 8
    assert not runs["miss"], "the offer changed what the planner was asked"      # no search with different inputs
    assert [c for c in runs["on"][1]] == [c for c in runs["off"][1]]              # the same searches, in the same order
    total = 0
    for k in off:
        a, b = _plans(off[k]), _plans(on[k])
        assert [(x[0], x[1]) for x in a] == [(x[0], x[1]) for x in b], k
        for x, y in zip(a, b):
            sig = lambda pl: [(st["moment_id"], st["arrive"], st["depart"], st.get("travel_min")) for st in pl["stops"]]  # noqa: E731
            assert sig(x[2]) == sig(y[2]), (k, x[0])                              # the same stops, at the same times
            total += 1
    assert total >= 12


def test_no_suggestion_is_ever_a_planned_stop_and_each_carries_its_figures(runs):
    seen = 0
    for k, trip in runs["on"][0].items():
        for _, _, pl in _plans(trip):
            planned = {st["moment_id"].split("#")[0] for st in pl["stops"]}
            found = pl.get("discoveries") or []
            for d in found:
                seen += 1
                assert d["moment_id"] not in planned
                assert suggestions.is_visitor_experience(CARDS[d["moment_id"]], KINDS.get(d["moment_id"]))
                assert d["fit"] in suggestions.SUGGEST_CLASSES and 0 <= d["p_good"] <= 1
                assert d["added_journey_min"] <= suggestions.ADDED_JOURNEY_MAX
                assert {"enjoyment", "added_cost_gbp", "effect_on_day", "why_suggested", "if_chosen", "accept"} <= set(d)
                assert d["effect_on_day"]["dropped"] == []                       # the preview never drops a stop
            assert bool(found) == (suggestions.OFFER_LINE in " ".join(pl.get("summary") or []))
    off = runs["off"][0]
    for trip in off.values():
        for _, _, pl in _plans(trip):
            assert "discoveries" not in pl and suggestions.EARLY_END_LINE not in " ".join(pl.get("summary") or [])
    assert seen >= 1


def test_sams_asked_number_of_main_places_is_never_reduced(runs):
    """The plan is the plan without the offer, so the count of visitor experiences is the same as with it off."""
    def main(pl):
        return sum(1 for st in pl["stops"] if st.get("rateable") and suggestions.is_visitor_experience(
            CARDS.get(st["moment_id"].split("#")[0]), KINDS.get(st["moment_id"].split("#")[0]), st["moment_id"]))
    for k in ("sam",):
        for a, b in zip(_plans(runs["off"][0][k]), _plans(runs["on"][0][k])):
            assert main(b[2]) == main(a[2])


def test_accepting_a_suggestion_plans_the_day_again_and_says_what_changed(tmp_path):
    import london_gate as gate
    from brain.api import create_app
    settings = Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp_path}/a.db", data_dir=DATA_DIR, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.3,
                        planner_experiments=xp.parse("dev_candidate,discovery_offer"))
    p = next(x for x in gate.travellers() if x["key"] == "friends")
    with TestClient(create_app(settings)) as c:
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
            "version": "2026-09", "research": True, "ai_processing": False}})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        c.put("/v1/me/profile", headers=h, json=p["profile"])
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
        trip = {"start_date": gate.ex.START.isoformat(), **p["trip"]}
        got = c.post("/v1/me/trips/days", headers=h, json=trip).json()
        day = next(d for d in got["days"] if d.get("plan") and d["plan"].get("discoveries"))
        pick = day["plan"]["discoveries"][0]
        out = c.post("/v1/me/trips/days/accept", headers=h, json={
            "trip": trip, "day": day["index"], "moment_id": pick["moment_id"], "plan_id": day["plan"]["id"]})
        assert out.status_code == 201, out.text
        body = out.json()
        assert body["accepted"] == pick["moment_id"] and isinstance(body["included"], bool)
        assert body["day"]["index"] == day["index"] and body["day"]["plan"]["id"] != day["plan"]["id"]
        if body["included"]:
            assert pick["moment_id"] in {st["moment_id"].split("#")[0] for st in body["day"]["plan"]["stops"]}
        else:
            assert body["note"]
        assert {"dropped", "moved", "ends_later_min", "text", "finish_before", "finish_after"} <= set(body["changes"])
        # someone else's plan is "not found"; an unknown card is no suggestion but is planned or noted, never a crash
        bad = c.post("/v1/me/trips/days/accept", headers=h, json={
            "trip": trip, "day": day["index"], "moment_id": pick["moment_id"], "plan_id": 99999})
        assert bad.status_code == 404


def test_accepting_needs_the_experiment(tmp_path):
    from brain.api import create_app
    settings = Settings(database_url=f"sqlite:///{tmp_path}/b.db", data_dir=DATA_DIR, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.2, planner_experiments=xp.parse("dev_candidate"))
    with TestClient(create_app(settings)) as c:
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
            "version": "2026-09", "research": True, "ai_processing": False}})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        start = (date.today() + timedelta(days=3)).isoformat()
        out = c.post("/v1/me/trips/days/accept", headers=h, json={
            "trip": {"start_date": start, "nights": 0}, "day": 0, "moment_id": "a_kings_cross_canal"})
        assert out.status_code == 404


def test_the_summary_words():
    assert "Here is an optional nearby discovery" in suggestions.OFFER_LINE
    assert suggestions.EARLY_END_LINE.startswith("We've found no additional strong matches")
