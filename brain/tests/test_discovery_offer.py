"""m386 (Abram, Batch 18): a Full day's good discovery is included only when the whole day with it is worth clearly
more to the person than ending earlier; otherwise it is offered, labelled, never added on their behalf."""
from brain import dayplan
from brain import experiments as xp


def test_only_good_discoveries_among_the_places_count():
    stops = [{"moment_id": "m_a", "rateable": True}, {"moment_id": "m_b#lunch", "rateable": True},
             {"moment_id": "lunch@m_c", "rateable": False}, {"moment_id": "m_d", "rateable": True}]
    classes = {"m_a": "strong_match", "m_b": "good_discovery", "m_c": "good_discovery", "m_d": "low_confidence"}
    assert dayplan.discoveries_in(stops, classes) == ["m_b"]


def test_included_only_when_clearly_worth_more_than_ending_earlier():
    assert dayplan.discovery_worthwhile(1.30, 1.10)                  # +0.20: worth it
    assert not dayplan.discovery_worthwhile(1.15, 1.10)              # +0.05: a near-tie, so end earlier
    assert not dayplan.discovery_worthwhile(0.80, 1.10)              # worse for them: never
    assert not dayplan.discovery_worthwhile(2.0, None)               # nothing to compare with: never
    assert dayplan.DISCOVERY_MIN_GAIN == 0.1


def test_it_is_an_experiment_off_by_default():
    assert "discovery_offer" in xp.KNOWN and "discovery_offer" not in xp.parse(None)


# ---- m393: only genuine visitor experiences, each one's own figures, an honest early ending ---------------------------
from types import SimpleNamespace  # noqa: E402

from brain.config import DATA_DIR  # noqa: E402
from brain.moments import load_moments  # noqa: E402

CARDS = {m.id: m for m in load_moments(DATA_DIR / "moments")}
KINDS = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")


def test_real_cards_split_into_experiences_and_the_rest():
    for mid in ("m_flat_iron_covent_garden", "m_padella_borough", "m_beigel_bake_late", "m_park_break_embankment",
                "m_rfh_foyers_rest", "m_st_martin_crypt_lunch", "m_chinatown_dim_sum"):
        assert not dayplan.is_visitor_experience(CARDS[mid], KINDS.get(mid)), mid
    for mid in ("a_kings_cross_canal", "m_leadenhall_market", "m_city_towers_walk"):
        assert dayplan.is_visitor_experience(CARDS[mid], KINDS.get(mid)), mid
    for slot in ("lunch@m_x", "dinner@m_x", "coffee@venue", "m_x#lunch", "m_x#dinner"):
        assert not dayplan.is_visitor_experience(None, None, slot), slot


def test_a_food_stop_is_never_a_discovery_even_when_the_class_says_so():
    stops = [{"moment_id": "m_padella_borough", "rateable": True}, {"moment_id": "m_leadenhall_market", "rateable": True},
             {"moment_id": "m_flat_iron_covent_garden#dinner", "key": "m_flat_iron_covent_garden#dinner", "rateable": True}]
    cls = {m: "good_discovery" for m in ("m_padella_borough", "m_leadenhall_market", "m_flat_iron_covent_garden")}
    assert dayplan.discoveries_in(stops, cls, CARDS, KINDS) == ["m_leadenhall_market"]


def _stop(mid, arrive, depart, travel, lat, predicted=0.5):
    return {"moment_id": mid, "rateable": True, "arrive": arrive, "depart": depart, "travel_min": travel,
            "predicted": predicted, "pin": {"lat": lat, "lon": 0.0}}


class _View:
    def minutes(self, a, b):
        return abs(a.lat - b.lat) * 1000


def test_each_discovery_has_its_own_figures_apart_from_the_try():
    start = SimpleNamespace(model_dump=lambda: {"lat": 0.0, "lon": 0.0})
    earlier = [_stop("m_a", "10:00", "11:00", 10, 0.01), _stop("m_b", "12:00", "13:00", 10, 0.02)]
    tried = [_stop("m_a", "10:00", "11:00", 10, 0.01), _stop("m_d", "11:40", "12:30", 40, 0.05, 0.2),
             _stop("m_b", "13:10", "14:00", 30, 0.02)]
    legs = lambda t, c: 0.01 * t   # noqa: E731
    f = dayplan.discovery_figures("m_d", tried, earlier, _View(), start, legs, fit="good_discovery", p_good=0.61,
                                  own=1.25, earlier_own=1.0, full=True)
    assert f["added_journey_min"] == 40 + 30 - 10 and f["journey_cost"] == round(0.01 * (40 + 30 - 10), 4)
    assert f["enjoyment"] == 0.2 and f["incremental_value"] == round(0.2 - 0.6, 3)
    assert f["try_change"] == 0.25 and f["fit"] == "good_discovery" and f["p_good"] == 0.61
    assert f["effect_on_day"] == {"dropped": [], "moved": ["m_b"], "ends_later_min": 60}


def _stops(plans):
    return [[(st["moment_id"], st["arrive"]) for st in pl["stops"]] for pl in plans]


def test_an_offer_is_never_a_stop_and_off_means_no_change(tmp_path, test_moments):
    from datetime import date, timedelta

    from test_api import install
    from test_travel_budget import _app, _planned
    runs = {}
    for name, flags in (("off", {"fast_search"}), ("on", {"fast_search", "discovery_offer"})):
        with _app(tmp_path / name, test_moments, flags) as c:
            h, _ = install(c)
            c.put("/v1/me/profile", headers=h, json={"activity": "full_on"})
            r = c.post("/v1/me/trips/days", headers=h, json={
                "start_date": (date.today() + timedelta(days=3)).isoformat(), "nights": 1, "day_feel": "full"})
            assert r.status_code == 201, r.text
            runs[name] = _planned(r.json())
    assert runs["off"] and all("discoveries" not in pl and "discovery_values" not in pl for pl in runs["off"])
    for pl in runs["on"]:
        offered = {d["moment_id"] for d in pl.get("discoveries", [])}
        assert not offered & {st["moment_id"].split("#")[0] for st in pl["stops"]}   # never a planned stop
        for d in pl.get("discoveries", []):
            assert {"fit", "enjoyment", "added_journey_min", "journey_cost", "effect_on_day", "incremental_value",
                    "try_change"} <= set(d)
        assert bool(offered) == (dayplan.OFFER_LINE in " ".join(pl["summary"]))
    # where nothing was offered or kept, the plan is the same one
    for a, b in zip(runs["off"], runs["on"]):
        if not b.get("discoveries") and not b.get("discovery_values"):
            assert _stops([a]) == _stops([b])


def test_the_summary_words():
    assert "Here is an optional nearby discovery" in dayplan.OFFER_LINE
    assert dayplan.EARLY_END_LINE.startswith("We've found no additional strong matches")


def test_a_discovery_that_only_meets_the_ask_is_not_judged_as_optional():
    """m394: Sam's Friday kept 2 visitor experiences for the 3 asked when the shorter day counted a rest stop as one;
    the try's best discovery up to that shortfall meets the ask, the rest are still discoveries."""
    from brain.moments import load_moments
    from brain.config import DATA_DIR
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    earlier = [{"moment_id": "m_wahaca_southbank", "rateable": True}, {"moment_id": "m_rfh_foyers_rest", "rateable": True},
               {"moment_id": "m_borough_market_graze", "rateable": True}, {"moment_id": "a_kings_cross_canal", "rateable": True}]
    tried = earlier + [{"moment_id": "m_wellcome_reading_room", "rateable": True, "predicted": -0.08},
                       {"moment_id": "m_british_library_treasures", "rateable": True, "predicted": -0.32}]
    kinds = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")
    main = sum(1 for st in earlier if dayplan.is_visitor_experience(cards.get(st["moment_id"]), kinds.get(st["moment_id"]),
                                                                     st["moment_id"]))
    disc = ["m_wellcome_reading_room", "m_british_library_treasures"]
    left = dayplan.beyond_the_ask(disc, earlier, tried, main + 1, cards, kinds)
    assert left == ["m_british_library_treasures"]          # the better one meets the ask; the other stays optional
    assert dayplan.beyond_the_ask(disc, earlier, tried, main, cards, kinds) == disc   # no shortfall: both judged
