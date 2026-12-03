"""Batch 13 planner experiments (m376): off by default, and each rule does only what it says."""
from types import SimpleNamespace as NS

import pytest

from brain import experiments as xp
from brain.config import DATA_DIR
from brain.dayplan import feel_word
from brain.moments import load_moments


def test_no_experiment_runs_unless_named():
    assert xp.parse(None) == frozenset() and xp.parse("") == frozenset()
    assert xp.parse("history, recovery") == {"history", "recovery"}
    with pytest.raises(ValueError):
        xp.parse("history,everything")


def test_the_history_cap_is_personal_and_the_default_stays_two():
    assert xp.history_cap({}) == 2 and xp.history_cap(None) == 2
    assert xp.history_cap({"fields": ["food"]}) == 2
    assert xp.history_cap({"fields": ["history_culture"]}) == 3
    assert xp.history_cap({"fields": []}, history_day=True) == 4


def test_recovery_needs_follow_the_traveller_and_keep_day_feel_apart_from_pace():
    assert xp.recovery_need({"activity": "moderate"}, "balanced", None) is None     # no rule for everyone
    assert xp.recovery_need({}, "relaxed", None) == xp.RELAXED_RUN                    # Day Feel
    assert xp.recovery_need({"activity": "gentle"}, "full", None) == xp.GENTLE_RUN    # Pace, on a Full day too
    assert xp.recovery_need({"activity": "gentle"}, "relaxed", [8]) == min(xp.RELAXED_RUN, xp.GENTLE_RUN, xp.CHILD_RUN)
    assert xp.recovery_need({}, "balanced", [15]) is None


def _st(mid, arrive, depart, travel=0, mode="walk", **kw):
    return {"moment_id": mid, "arrive": arrive, "depart": depart, "travel_min": travel, "travel_mode": mode, **kw}


def test_a_quiet_visit_is_visiting_and_a_park_walk_is_not_a_rest():
    """m378: the experiment reads breaks.py, the gate's own definition: a seated rest ends a run; a quiet visit and a
    walk in a park don't."""
    fw = lambda m: None  # noqa: E731
    day = [_st("m_national_gallery", "10:00", "11:00"), _st("m_british_library_treasures", "11:10", "12:10", 10),
           _st("m_courtauld_gallery", "12:20", "13:00", 10)]
    assert xp.activity_runs(day, {}, fw) == [60 + 10 + 60 + 10 + 40]
    walk = [_st("m_national_gallery", "10:00", "11:00"), _st("m_park_break_regents", "11:10", "11:40", 10),
            _st("m_courtauld_gallery", "11:50", "12:30", 10)]
    assert xp.activity_runs(walk, {}, fw) == [60 + 10 + 30 + 10 + 40]
    rested = [_st("m_national_gallery", "10:00", "11:00"), _st("m_rfh_foyers_rest", "11:10", "11:40", 10),
              _st("m_courtauld_gallery", "11:50", "12:30", 10)]
    assert xp.activity_runs(rested, {}, fw) == [60, 40]     # the walk out of a break starts nothing


def test_a_seated_journey_neither_adds_nor_rests_and_lunch_resets():
    cards = {"a": NS(cost_kind="ticket", meal=False, w="Awe")}
    fw = lambda m: m.w  # noqa: E731
    day = [_st("a", "10:00", "11:00"), _st("a", "11:30", "12:00", 30, mode="tube"),
           _st("lunch@a", "12:00", "12:45"), _st("a", "12:50", "13:20", 5)]
    assert xp.activity_runs(day, cards, fw) == [90, 30]


def test_breaks_are_places_to_rest_never_museum_visits():
    ready = [m for m in load_moments(DATA_DIR / "moments") if m.status == "ready"]
    ids = {m.id for m in xp.break_candidates(ready, set(), feel_word)}
    assert "m_british_library_treasures" not in ids and "m_wallace_collection" not in ids   # Quiet visits
    assert not {i for i in ids if i.startswith("m_park_break_")}       # m378: the park breaks are walks
    assert ids == {"m_rfh_foyers_rest", "m_st_martin_crypt_lunch"}     # a seated rest, a café (data/breaks.yaml)


def test_the_soft_anchor_keeps_every_place_and_caps_its_cost():
    P = lambda lat, lon: NS(lat=lat, lon=lon)  # noqa: E731
    anchor = NS(id="loved", start=lambda: P(51.48, 0.0))
    near = NS(id="near", start=lambda: P(51.481, 0.001))
    far = NS(id="far", start=lambda: P(51.60, -0.30))
    travel = NS(minutes=lambda a, b: 45.0)
    pen, info = xp.anchor_penalty([anchor, near, far], anchor, P(51.5, -0.12), travel)
    assert info["anchored"] and set(pen) == {"near", "far"} and pen["near"] == 0.0 and pen["far"] == xp.ANCHOR_MAX
    assert xp.anchor_penalty([anchor, near], anchor, P(51.5, -0.12), NS(minutes=lambda a, b: 10.0))[0] is None


def test_every_history_card_has_one_kind_of_experience():
    from brain.planner import moment_features
    groups = xp.history_groups()
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    themed = {i for i, m in cards.items() if m.status == "ready" and moment_features(m).get("history_culture", 0) >= 1}
    assert themed <= set(groups), sorted(themed - set(groups))           # none left out
    assert set(groups) <= set(cards)                                     # no card that doesn't exist
    assert groups["m_courtauld_gallery"] == groups["m_national_portrait_gallery"]   # two painting galleries: one kind
    assert groups["m_nhm_whale_hall"] != groups["m_va_south_kensington"]
    assert xp.parse("history,history_kinds") == {"history", "history_kinds"}


# ---- m378 `history_heavy`: an explicit history-heavy day ----------------------------------------------------------
def _hist_day(theme_adjacent, cands, **kw):
    from brain.planner import LegWeights, plan_day
    from brain.travel import WalkingEstimate
    from brain.moments import Point
    p = Point(lat=51.5081, lon=-0.1281)
    return plan_day(cands, p, 600, 1020, WalkingEstimate(), LegWeights(0, 0), max_stops=4, min_stops=4,
                    time_limit_s=0.5, max_theme=4, theme_adjacent=theme_adjacent, **kw)


def _c(k, u, kind=None, window=((600, 1080),), theme="history", group=None):
    from brain.planner import Candidate
    from brain.moments import Point
    p = Point(lat=51.5081, lon=-0.1281)
    return Candidate(k, p, p, 30, window, u, group=group, kind_group=kind, theme=theme)


def test_a_history_heavy_day_may_run_four_in_a_row_of_different_kinds():
    cands = [_c(f"h{i}", 2.0, kind=f"history:k{i}") for i in range(4)] + [_c("o1", 0.2, theme=None)]
    ids = [s.moment_id for s in _hist_day(True, cands).stops]
    assert sum(i.startswith("h") for i in ids) == 4                  # no other kind of stop needed between them
    usual = [s.moment_id for s in _hist_day(False, cands, ).stops]
    assert not any(a.startswith("h") and b.startswith("h") for a, b in zip(usual, usual[1:]))   # D127 otherwise


def test_a_history_heavy_day_never_repeats_a_kind():
    cands = [_c("paint1", 2.0, "history:paintings"), _c("paint2", 2.0, "history:paintings"),
             _c("books", 1.5, "history:books_archives"), _c("ships", 1.5, "history:ships_transport"),
             _c("o1", 0.2, theme=None), _c("o2", 0.2, theme=None)]
    ids = [s.moment_id for s in _hist_day(True, cands).stops]
    assert not {"paint1", "paint2"} <= set(ids)                        # two painting galleries are one kind


def test_a_history_heavy_day_keeps_the_hard_rules():
    shut = _c("closed_today", 9.0, "history:k9", window=((1200, 1260),))   # opens after the day ends
    cands = [_c(f"h{i}", 2.0, kind=f"history:k{i}") for i in range(4)] + [shut]
    ids = [s.moment_id for s in _hist_day(True, cands).stops]
    assert "closed_today" not in ids and len(ids) == 4
    assert xp.parse("history,history_heavy") == {"history", "history_heavy"}


def test_a_variant_card_is_held_to_its_kind_too():
    """m378: the Somerset House terrace is a day-and-night variant (its own group) and a street-and-landmark walk;
    a history-heavy day once planned it beside the Millennium Bridge walk, the same kind."""
    cands = [_c("bridge", 2.0, "history:streets_landmarks"),
             _c("terrace_day", 2.0, "history:streets_landmarks", group="to_the_river"),
             _c("terrace_night", 2.0, "history:streets_landmarks", group="to_the_river"),
             _c("books", 1.5, "history:books_archives"), _c("ships", 1.5, "history:ships_transport"),
             _c("o1", 0.2, theme=None), _c("o2", 0.2, theme=None)]
    ids = [s.moment_id for s in _hist_day(True, cands).stops]
    assert sum(i in ("bridge", "terrace_day", "terrace_night") for i in ids) <= 1


def test_near_copies_are_one_a_day_and_a_coherent_pair_stays_possible():
    """m380: the Painted Hall and the Queen's House (Greenwich neighbours) share no near-duplicate group; two painting
    galleries do."""
    sim = xp.history_similar_groups()
    assert sim["m_courtauld_gallery"] == sim["m_national_portrait_gallery"]
    assert "m_painted_hall" not in sim and "m_queens_house" not in sim
    assert "m_nhm_whale_hall" not in sim and "m_science_museum" not in sim
    cards = {m.id for m in load_moments(DATA_DIR / "moments")}
    assert set(sim) <= cards
    assert xp.parse("history,history_similar") == {"history", "history_similar"}


# ---- m382: the two-level history model as one flag, the earlier version kept as its rollback ------------------------
def test_history_v2_is_one_flag_and_v1_stays_as_the_rollback():
    assert xp.parse("history_v2") == {"history", "history_heavy", "history_similar"}
    assert xp.parse("history_v1") == {"history", "history_heavy", "history_kinds"}     # not deleted (Abram)
    assert xp.parse("history_v2, recovery") == {"history", "history_heavy", "history_similar", "recovery"}
    with pytest.raises(ValueError):
        xp.parse("history_v1,history_v2")          # two versions of one rule: never a silent mix
    with pytest.raises(ValueError):
        xp.parse("history_kinds,history_similar")
    assert xp.parse(None) == frozenset()           # off unless named


def test_every_history_card_has_one_broad_kind_and_the_kinds_only_describe():
    broad = xp.history_broad_kinds()
    assert set(broad) == set(xp.history_groups())                  # the same 28 cards as version 1
    assert len(set(broad.values())) == 14                           # after the two splits
    assert broad["m_nhm_whale_hall"] != broad["m_science_museum"] != broad["m_hunterian_museum"]
    assert broad["m_transport_museum"] != broad["m_cutty_sark"]
    sim = xp.history_similar_groups()
    # Abram (m382): the Millennium Bridge walk and the Somerset House terrace share a broad kind, but aren't near-copies
    assert broad["m_millennium_bridge_dome"] == broad["m_to_river_somerset"]
    assert "m_millennium_bridge_dome" not in sim and "m_to_river_somerset" not in sim
    assert broad["m_painted_hall"] == broad["m_queens_house"] and "m_painted_hall" not in sim
    # every near-copy group sits inside one broad kind: a near-copy is a stricter idea than a shared kind
    for g in set(sim.values()):
        assert len({broad[c] for c, gg in sim.items() if gg == g}) == 1, g


# ---- m384 `full_discovery`: on a Full day, only a must-go, strong match or good discovery may be an extra place ----
def test_a_place_below_good_discovery_is_never_an_extra():
    from brain.planner import LegWeights, plan_day
    from brain.travel import WalkingEstimate
    from brain.moments import Point
    p = Point(lat=51.5081, lon=-0.1281)
    cands = [_c("a", 2.0, theme=None), _c("b", 2.0, theme=None), _c("x", 3.0, theme=None)]
    kw = dict(max_stops=3, time_limit_s=0.5, weak_below=-9.0, weak_max=2)
    usual = {s.moment_id for s in plan_day(cands, p, 600, 1020, WalkingEstimate(), LegWeights(0, 0), **kw).stops}
    assert "x" in usual                                         # the highest score, when nothing marks it
    held = {s.moment_id for s in plan_day(cands, p, 600, 1020, WalkingEstimate(), LegWeights(0, 0),
                                          weak_ids=frozenset({"x"}), **{**kw, "weak_max": 0}).stops}
    assert "x" not in held and {"a", "b"} <= held               # low confidence or poor: never an extra
    assert xp.parse("full_discovery") == {"full_discovery"}


def test_the_development_candidate_is_fast_search_and_full_cost_travel_and_off_by_default():
    """m392 (Abram, Batch 19): fast_search + travel_budget_v2 together, each its own flag; never travel_steep;
    nothing on unless named."""
    from brain import experiments as xp_
    assert xp_.parse("dev_candidate") == {"fast_search", "travel_budget_v2"}
    assert "travel_steep" not in xp_.parse("dev_candidate")
    assert xp_.parse(None) == frozenset() and xp_.parse("") == frozenset()
    assert xp_.parse("dev_candidate,discovery_offer") == {"fast_search", "travel_budget_v2", "discovery_offer"}


def test_dev_candidate_is_the_development_default_and_legacy_the_rollback():
    """m396 (Abram, Batch 20): the evaluation scripts plan with dev_candidate unless told otherwise; `legacy` is the
    previous planner; the server's own setting (production) is untouched by this."""
    from brain import experiments as xp_
    assert xp_.development(None) == xp_.development("") == {"fast_search", "travel_budget_v2"}
    assert xp_.development("legacy") == frozenset() == xp_.parse("legacy")
    assert xp_.development("dev_candidate,loved_value") == {"fast_search", "travel_budget_v2", "loved_value"}
    assert xp_.parse(None) == frozenset()                 # the server's default: nothing on
    import pytest
    with pytest.raises(ValueError):
        xp_.parse("legacy,fast_search")
