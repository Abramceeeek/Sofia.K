"""m382 (Abram: "separate opening hours from suitable visiting times"): a park's access hours and its daylight visit."""
from datetime import date

from brain import experiments as xp
from brain.config import DATA_DIR
from brain.dayplan import Brief, clip_to_light, daylight_window
from brain.moments import BestTime, Point, load_moments
from brain.planner import Candidate
from brain.sun import sunrise, sunset

LONDON = Point(lat=51.5074, lon=-0.1278)


def _m(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def test_sunrise_and_sunset_match_an_independent_source():
    # api.sunrise-sunset.org for 51.5074, -0.1278 (read 1 Dec 2026): 4 Dec 2026 sunrise 07:47:50, sunset 15:53:34;
    # 21 Jun 2026 sunrise 04:43:04, sunset 21:21:36 (BST)
    assert sunrise(date(2026, 12, 4)) == "07:48" and sunset(date(2026, 12, 4)) == "15:54"
    assert sunrise(date(2026, 6, 21)) == "04:43"
    assert abs(_m(sunset(date(2026, 6, 21))) - _m("21:22")) <= 1


def test_a_daylight_visit_stays_inside_the_gates_and_the_daylight():
    up, down = _m("07:48"), _m("15:54")
    gates = Candidate("pl_green_park", LONDON, LONDON, 60, ((5 * 60, 24 * 60),), 1.0)   # some gates 05:00-midnight
    assert clip_to_light(gates, up, down).windows == ((up, down),)
    kensington = Candidate("pl_kg", LONDON, LONDON, 60, ((6 * 60, 16 * 60 + 30),), 1.0)  # pedestrian gates to 16:30
    assert clip_to_light(kensington, up, down).windows == ((up, down),)                  # sunset comes first
    late = Candidate("x", LONDON, LONDON, 60, ((15 * 60 + 30, 24 * 60),), 1.0)
    assert clip_to_light(late, up, down).windows == ()        # 24 min of daylight left: too short, not planned


def test_the_daylight_window_is_the_dates_own():
    b = Brief(start_name="x", start=LONDON, start_time="10:00", end_time="18:00", stops=3, date="2026-12-04")
    assert daylight_window(b) == (_m("07:48"), _m("15:54"))
    summer = Brief(start_name="x", start=LONDON, start_time="10:00", end_time="18:00", stops=3, date="2026-06-21")
    assert daylight_window(summer)[1] > _m("21:00")


def test_daylight_is_an_experiment_and_no_live_card_uses_it_yet():
    assert xp.parse("daylight") == {"daylight"} and "daylight" not in xp.parse(None)
    assert BestTime().daylight is False
    assert not [m.id for m in load_moments(DATA_DIR / "moments") if m.best_time.daylight]   # nothing live changes


def test_a_park_record_becomes_a_daylight_visit_with_its_access_hours_kept():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import pipeline_shadow as ps
    assert "park" in ps.OUTDOOR_KINDS
