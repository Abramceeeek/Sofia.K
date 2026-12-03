"""m378 (Abram, batch 14): a scheduled recovery break, not a quiet attraction, ends a run of activity.

  museum visit: no · walking through a park: not automatically · sitting in a park or garden: yes, when scheduled ·
  seated café break: yes · substantial seated meal: yes, when it gives enough rest · unplanned waiting: no
"""
import sys
from pathlib import Path

from brain import breaks
from brain.config import DATA_DIR
from brain.moments import load_moments

ROOT = Path(__file__).resolve().parents[1]


def _st(mid, arrive, depart, travel=0):
    return {"moment_id": mid, "arrive": arrive, "depart": depart, "travel_min": travel}


def test_a_quiet_museum_visit_is_not_a_break():
    day = [_st("m_national_gallery", "10:00", "11:30"), _st("m_british_library_treasures", "11:45", "12:45", 15),
           _st("m_wallace_collection", "13:00", "14:30", 15)]
    assert breaks.classify(day[1]) == "activity"                     # a Quiet gallery is still a visit
    assert breaks.longest_run(day) == 90 + 15 + 60 + 15 + 90


def test_a_scheduled_seated_cafe_break_or_rest_counts():
    cafe = _st("m_st_martin_crypt_lunch", "11:40", "12:30", 10)
    rest = _st("m_rfh_foyers_rest", "11:40", "12:20", 10)
    assert breaks.classify(cafe) == "café" and breaks.classify(rest) == "seated rest"
    for brk in (cafe, rest):
        day = [_st("m_national_gallery", "10:00", "11:30"), brk, _st("m_courtauld_gallery", "12:45", "14:15", 15)]
        assert breaks.longest_run(day) == 90


def test_a_park_counts_only_when_a_rest_is_scheduled():
    walk = _st("m_park_break_regents", "11:40", "12:25", 10)           # "Wander the gardens and the lake paths"
    assert breaks.classify(walk) == "activity"
    day = [_st("m_national_gallery", "10:00", "11:30"), walk, _st("m_courtauld_gallery", "12:45", "14:15", 15)]
    assert breaks.longest_run(day) == 90 + 10 + 45 + 15 + 90
    # the same park with a sit scheduled on its card (a card listed in breaks.yaml as a seated rest) does count
    assert breaks.classify(walk, {"m_park_break_regents": "seated rest"}) == "seated rest"
    assert breaks.longest_run(day, {"m_park_break_regents": "seated rest"}) == 90


def test_unplanned_waiting_is_not_a_break():
    day = [_st("m_national_gallery", "10:00", "11:30"), _st("m_courtauld_gallery", "12:30", "14:00", 15)]   # 45 min idle
    assert breaks.longest_run(day) == 90 + 15 + 90                   # the wait neither adds nor ends the run


def test_a_substantial_seated_meal_counts_and_a_snatched_one_does_not():
    lunch = _st("lunch@a_covent_garden_soho", "12:00", "12:50", 10)
    snack = _st("lunch@a_covent_garden_soho", "12:00", "12:15", 10)
    assert breaks.classify(lunch) == "seated meal" and breaks.classify(snack) == "activity"
    assert breaks.classify(_st("m_flat_iron_covent_garden#lunch", "12:00", "13:05")) == "seated meal"
    assert breaks.classify(_st("m_borough_market_graze#lunch", "12:00", "13:00")) == "activity"   # grazing a market


def test_the_persons_own_time_ends_a_run():
    day = [_st("m_national_gallery", "10:00", "12:00"), _st("mine:0", "12:00", "13:00"),
           _st("m_courtauld_gallery", "13:15", "15:00", 15)]
    assert breaks.longest_run(day) == 120


def test_every_listed_break_is_a_ready_card_whose_text_says_so():
    import yaml
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    listed = yaml.safe_load((DATA_DIR / "breaks.yaml").read_text())["seated"]
    for cid, v in listed.items():
        assert cid in cards and cards[cid].status == "ready", cid
        said = (cards[cid].experience.what_happens if cards[cid].experience else "") or ""
        quoted = v["text"].split("…")[0].strip()
        assert quoted and quoted in said, (cid, quoted)               # the reason is the card's own words
    assert not {c for c in listed if c.startswith("m_park_break_")}  # the park breaks are walks


def test_the_gate_reads_the_same_definition():
    sys.path.insert(0, str(ROOT / "scripts"))
    import london_gate as gate
    t = {"day_start": "10:00", "day_end": "18:00", "stops_per_day": 3, "day_feel": "relaxed"}
    d = {"date": "2026-12-04", "day_feel": "relaxed", "window": {"start": "10:00", "end": "18:00", "stops": 3},
         "plan": {"free_after": None}}
    quiet = [{**_st("m_national_gallery", "10:00", "11:30"), "rateable": True, "title": "x"},
             {**_st("m_british_library_treasures", "11:45", "12:45", 15), "rateable": True, "feel_word": "Quiet",
              "title": "y"},
             {**_st("m_wallace_collection", "13:00", "14:30", 15), "rateable": True, "title": "z"}]
    fails = {g: [] for g in gate.GATES}
    gate.feel_day(d, t, quiet, ["visit", "rest", "visit"], [0, 0, 0], 0, fails, {"free": [], "feel": []})
    assert any("without a scheduled break" in f for f in fails["G2b"])   # the quiet gallery no longer hides the run


# ---- m380 (Abram, batch 15): own time is not a confirmed break; near-limit runs are recorded ----------------------
def test_own_time_interrupts_the_run_but_is_never_recovery():
    st = _st("mine:0", "12:00", "13:00")
    assert breaks.classify(st) == "own time" and not breaks.is_break("own time")
    day = [_st("m_national_gallery", "10:00", "12:00"), st, _st("m_courtauld_gallery", "13:15", "15:00", 15)]
    assert breaks.longest_run(day) == 120                                   # the planned run is interrupted
    b = breaks.breakdown(day)
    assert b["own time"] == 60 and b["seated rest"] == 0 and b["seated meal or café"] == 0


def test_a_days_time_is_sorted_into_abrams_categories():
    day = [_st("m_national_gallery", "10:00", "11:00"),
           {**_st("m_park_break_regents", "11:30", "12:15", 20), "feel_word": "Calm"},
           _st("m_rfh_foyers_rest", "12:40", "13:20", 15),
           _st("lunch@a_covent_garden_soho", "13:30", "14:20", 10),
           _st("m_evensong_st_pauls", "17:00", "17:45", 20)]
    b = breaks.breakdown(day)
    assert b == {"seated rest": 40, "seated meal or café": 50, "own time": 0, "walking or outdoors": 45,
                 "visiting": 60 + 45, "waiting": 10 + 10 + 0 + 140, "travel": 20 + 15 + 10 + 20}
    assert breaks.classify(day[-1]) == "activity"                          # evensong: seated, but an experience


def test_near_limit_runs_are_flagged_either_side():
    assert breaks.near_limit(182, 180) and breaks.near_limit(170, 180) and not breaks.near_limit(150, 180)
