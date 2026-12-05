"""m326 (the London gate, G4 and G5; Abram's acceptance tests, 24 Nov): kinds a person didn't enjoy, and a card's
minimum age, keep cards out of every plan."""
from brain import dayplan
from brain.config import DATA_DIR
from brain.moments import load_moments

READY = [m for m in load_moments(DATA_DIR / "moments") if m.status == "ready"]
TYPES = dayplan.load_swipe_types(DATA_DIR / "swipe_items.yaml")
KINDS = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")
out_ids = lambda entries: {cid for _, ids in entries for cid in ids}


def test_a_place_they_didnt_enjoy_no_longer_keeps_out_its_whole_kind():
    """m369 (Abram, 28 Nov: "One disliked museum must not automatically exclude every museum"), replacing m326's
    kind rule. Jonas (the examples) didn't enjoy the Sky Garden, a garden at the top of a tower: the other towers and
    roof gardens stay plannable (they lose a little instead: `tests/test_planner_fixes.py`). Only a kind they said
    isn't for them is kept out."""
    gone = out_ids(dayplan.kept_out(READY, [(9, "didnt_enjoy")], TYPES, KINDS, "solo"))
    assert not ({"m_garden_at_120", "m_horizon_22"} & gone)
    said = out_ids(dayplan.kept_out(READY, [(9, "didnt_enjoy")], TYPES, KINDS, "solo",
                                    explicit_kinds=["tower", "roof_garden"]))
    assert {"m_garden_at_120", "m_horizon_22"} <= said
    assert "m_greenwich_wolfe_view" not in said            # a hilltop view is another kind
    assert [e for e in dayplan.kept_out(READY, [(9, "loved")], TYPES, KINDS, "solo") if e[0] != "only with children"] == []


def test_a_minimum_age_keeps_a_card_out_of_family_plans():
    assert "m_park_bike_loop_hyde" in out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "family"))
    assert "m_park_bike_loop_hyde" not in out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "friends"))
    bike = next(m for m in READY if m.id == "m_park_bike_loop_hyde")
    assert bike.rules == {"min_age": 14}


def test_every_swipe_place_has_a_kind_from_the_taxonomy():
    from brain.catalogue import TAXONOMY
    known = {t for ts in TAXONOMY.values() for t in ts}
    assert set(TYPES) == set(range(1, 17)) and all(TYPES[i] and set(TYPES[i]) <= known for i in TYPES)


def test_a_gentle_pace_keeps_strenuous_cards_out():
    """m329 (Abram): never compromise the stated pace: a gentle day gets no bike ride, swim or karting."""
    gone = out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "solo", "gentle"))
    assert {"m_park_bike_loop_hyde", "m_london_fields_lido"} <= gone
    assert "m_british_library_treasures" not in gone
    assert out_ids([e for e in dayplan.kept_out(READY, [], TYPES, KINDS, "solo", "full_on")
                    if e[0] != "only with children"]) == set()


def test_dated_closures_and_early_closings_come_from_the_card():
    lib = next(m for m in READY if m.id == "m_british_library_treasures")
    assert lib.windows("fri", "2026-12-04") == [(570, 1080)]           # a Friday: to 18:00
    assert lib.windows("thu", "2026-11-26") == [(570, 1020)]           # closes at 17:00 that day
    assert lib.windows("fri", "2026-12-11") == [] and not lib.open_on("fri", "2026-12-11")   # the gallery closed
    assert lib.open_on("fri", "2026-12-04") and lib.windows("mon") == [(570, 1200)]


def test_a_journey_longer_than_its_visit_is_disproportionate():
    stop = lambda t, a, d, mid="m_x": {"moment_id": mid, "travel_min": t, "arrive": a, "depart": d}
    assert dayplan.disproportionate([stop(57, "17:06", "17:56")])        # 57 min to a 50-min visit
    assert not dayplan.disproportionate([stop(30, "17:00", "17:20")])    # 30 min is always fine
    assert not dayplan.disproportionate([stop(45, "14:00", "15:30")])    # 45 min to a 90-min visit
    # m331 (Abram): a place they said they loved is worth a longer journey
    assert not dayplan.disproportionate([stop(57, "17:06", "17:56", "m_uber_boat_west_day")], {"m_uber_boat_west_day"})


def test_journeys_cost_more_at_a_gentle_pace_but_never_to_a_loved_place():
    """m331 (Abram, 24 Nov): pace-sensitive journeys; a strong preference overrides the distance cost."""
    from brain.planner import PACE_TRAVEL, LegWeights
    gentle, full = LegWeights(-0.3, -0.7, 0.0, *PACE_TRAVEL["gentle"]), LegWeights(-0.3, -0.7, 0.0, *PACE_TRAVEL["full_on"])
    plain = LegWeights(-0.3, -0.7)
    assert gentle.penalty(45) > plain.penalty(45) > full.penalty(45) > 0
    assert gentle.penalty(10) == plain.penalty(10) == 0               # a short walk costs nothing at any pace
    assert gentle.penalty(45, loved=True) == plain.penalty(45)          # to a loved place: the usual cost only


def test_a_place_only_for_children_is_for_families_only():
    """m340: the Diana Memorial Playground admits only adults supervising children up to 12 (royalparks.org.uk)."""
    assert "m_diana_playground" in out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "solo"))
    assert "m_diana_playground" in out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "friends"))
    assert "m_diana_playground" not in out_ids(dayplan.kept_out(READY, [], TYPES, KINDS, "family"))
