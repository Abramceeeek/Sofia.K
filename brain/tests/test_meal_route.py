"""m384 (Abram, Batch 17: "Fix the route validation so that the complete sequence includes … lunch, dinner"):
the friends' Friday that comes back from the City to the South Bank for dinner, and the rule that catches it."""
from brain import dayplan
from brain import experiments as xp


def _st(mid, lat, lon, key=None):
    return {"moment_id": mid, "key": key or mid, "pin": {"lat": lat, "lon": lon}}


# the friends' Friday, Batch 16 diagnosis run 1 (validation/planner-experiments/gate-diagnosis.md): lunch on the South
# Bank, the afternoon in the City, then dinner back near Waterloo Bridge, within 600 m of lunch
FRIDAY = [_st("m_park_bike_loop_hyde", 51.5028, -0.1512),
          _st("m_wahaca_southbank", 51.5070, -0.1161, "m_wahaca_southbank#lunch"),
          _st("m_st_dunstan_garden", 51.5097, -0.0827),
          _st("m_alderman_stairs_sunset", 51.5053, -0.0701),
          _st("m_sky_garden", 51.5112, -0.0839),
          _st("dinner@m_waterloo_bridge_sunset", 51.5086, -0.1169),
          _st("m_to_river_villiers", 51.5080, -0.1250)]
# run 3: a named dinner, then the Royal Festival Hall rest, back near lunch
FRIDAY_3 = FRIDAY[:5] + [_st("m_flat_iron_covent_garden", 51.5108, -0.1241, "m_flat_iron_covent_garden#dinner"),
                         _st("m_to_river_villiers", 51.5080, -0.1250), _st("m_rfh_foyers_rest", 51.5058, -0.1168)]


def test_todays_check_misses_the_dinner_that_comes_back():
    assert dayplan.backtracks(FRIDAY) == []                       # the defect the gate's G12 counts


def test_the_whole_sequence_catches_it_and_names_the_slot():
    assert dayplan.backtracks(FRIDAY, meals=True) == ["dinner@m_waterloo_bridge_sunset"]
    # a place comes back as its card, so the re-plan can leave it out; a slot as its own id, so only the slot goes
    assert dayplan.backtracks(FRIDAY_3, meals=True) == ["m_rfh_foyers_rest"]


def test_a_meal_the_traveller_chose_is_respected():
    # a generic "dinner near X" slot isn't a restaurant anyone chose, even beside a place they love: still flagged
    assert dayplan.backtracks(FRIDAY, {"m_waterloo_bridge_sunset"}, meals=True) == ["dinner@m_waterloo_bridge_sunset"]
    lunch_back = FRIDAY[:5] + [_st("m_wahaca_southbank", 51.5071, -0.1162, "m_wahaca_southbank#dinner")]
    assert dayplan.backtracks(lunch_back, meals=True) == ["m_wahaca_southbank#dinner"]
    assert dayplan.backtracks(lunch_back, {"m_wahaca_southbank"}, meals=True) == []


def test_own_time_and_a_day_that_never_leaves_are_never_flagged():
    mine = FRIDAY[:5] + [_st("mine0@m_wahaca_southbank", 51.5071, -0.1162)]
    assert dayplan.backtracks(mine, meals=True) == []
    near = [_st("m_a", 51.507, -0.116), _st("m_b", 51.508, -0.118), _st("dinner@m_a", 51.507, -0.1165)]
    assert dayplan.backtracks(near, meals=True) == []             # never went over 3 km away


def test_a_ruled_out_slot_leaves_its_card_plannable():
    from brain.dayplan import Brief
    from brain.moments import Point
    b = Brief(start_name="x", start=Point(lat=51.5, lon=-0.12), start_time="11:00", end_time="21:00", stops=4,
              avoid_slots=("dinner@m_waterloo_bridge_sunset",))
    assert b.avoid_slots == ("dinner@m_waterloo_bridge_sunset",)
    assert xp.parse("meal_route") == {"meal_route"} and "meal_route" not in xp.parse(None)
