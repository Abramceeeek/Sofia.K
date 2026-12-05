"""m374 (batch 12): the solver's ride-course rule and the London gate agree. A stop is on a ride's course if its start
(the gate's map pin) or its end is; measured in batch 11, the Millennium Bridge's start lies on the Uber Boat's course
from Greenwich while its end doesn't, so a longer search planned both on one day (G12)."""
from brain import planner
from brain.config import DATA_DIR
from brain.moments import load_moments

CARDS = {m.id: m for m in load_moments(DATA_DIR / "moments")}


def _c(cid):
    return planner.candidate_for(CARDS[cid], 0.0)


def test_the_bridge_is_on_the_boats_course_by_its_start():
    boat = _c("m_uber_boat_west_day")
    bridge = _c("m_millennium_bridge_dome")
    assert planner.along_ride(bridge.start, boat)          # the gate's pin: on the course
    assert planner.on_course(bridge, boat)                  # so the solver now sees it too


def test_places_off_the_course_stay_allowed():
    boat = _c("m_uber_boat_west_day")
    assert not planner.on_course(_c("m_greenwich_wolfe_view"), boat)   # at the course's own end: fine


def test_the_solver_never_plans_the_bridge_and_the_boat_the_same_day():
    from brain.travel import LondonEstimate
    boat = _c("m_uber_boat_west_day")
    bridge = _c("m_millennium_bridge_dome")
    view = _c("m_greenwich_wolfe_view")
    from dataclasses import replace
    cands = [replace(boat, utility=3.0, ride=True), replace(bridge, utility=3.0), replace(view, utility=1.0)]
    res = planner.plan_day(cands, view.start, 9 * 60, 19 * 60, LondonEstimate(),
                           planner.LegWeights(0.0, 0.0), floor=-5.0, max_stops=3, time_limit_s=0.5)
    ids = {s.moment_id for s in res.stops}
    assert not {"m_uber_boat_west_day", "m_millennium_bridge_dome"} <= ids, ids
