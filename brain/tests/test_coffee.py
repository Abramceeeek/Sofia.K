"""m382: the sit-down coffee slot (experiment `coffee`): a real venue, its own seating, hours and price; a pause."""
import yaml

from brain import breaks, coffee
from brain import experiments as xp
from brain.config import DATA_DIR
from brain.dayplan import Brief, _cost_line, coffee_candidates
from brain.moments import Point

VENUE = {"id": "cafe_test", "name": "The Test Café", "lat": 51.51, "lon": -0.12,
         "hours": {"fri": ["10:00-17:00"], "sat": ["10:00-18:00"]}, "closed": ["2026-12-25"],
         "seating": {"quote": "Seating for 80 inside", "url": "https://example.org/cafe"},
         "price": None, "url": "https://example.org/cafe"}


def test_a_venue_without_a_seating_quote_is_never_used():
    assert coffee.parse({**VENUE, "seating": None}) is None
    assert coffee.parse({**VENUE, "seating": {"quote": "  "}}) is None
    assert coffee.parse({**VENUE, "lat": None}) is None
    v = coffee.parse(VENUE)
    assert v.seating == "Seating for 80 inside" and v.hours["fri"] == ((600, 1020),)


def test_its_own_hours_and_closures_set_when_it_can_be_planned():
    v = coffee.parse(VENUE)
    assert coffee.windows(v, "fri", "2026-12-04") == ((600, 1020),)
    assert coffee.windows(v, "sun", "2026-12-06") == ()            # not open that day: no slot
    assert coffee.windows(v, "fri", "2026-12-25") == ()            # its pages say closed


def test_a_price_is_the_venues_own_or_said_as_an_estimate():
    v = coffee.parse(VENUE)
    assert coffee.cost(v) == coffee.COFFEE_GBP_GUESS and "estimate" in coffee.price_line(v)
    stated = coffee.parse({**VENUE, "price": {"amount": 3.5, "item": "filter coffee", "quote": "Filter coffee £3.50"}})
    assert coffee.cost(stated) == 3.5 and "estimate" not in coffee.price_line(stated)
    assert _cost_line({"moment_id": "coffee@cafe_test", "cost_gbp": 4.0, "coffee_estimate": True}) == \
        "Drink: about £4, ODYS's estimate"
    assert _cost_line({"moment_id": "coffee@cafe_test", "cost_gbp": 3.5, "coffee_estimate": False}).startswith("Drink:")


def test_the_slot_is_a_neutral_pause_at_the_venue_one_a_day(monkeypatch):
    monkeypatch.setattr(coffee, "venues", lambda path=None: (coffee.parse(VENUE),))
    b = Brief(start_name="x", start=Point(lat=51.5, lon=-0.12), start_time="10:00", end_time="18:00", stops=3,
              weekday="fri", date="2026-12-04", coffee=("cafe_test",))
    (c,) = coffee_candidates(b)
    assert c.moment_id == "coffee@cafe_test" and c.utility == 0.0 and c.group == "coffee" and c.rest
    assert c.duration_min == coffee.COFFEE_MIN and 20 <= c.duration_min <= 40
    assert (c.start.lat, c.start.lon) == (51.51, -0.12) and c.windows == ((600, 1020),)
    assert not c.lunch and not c.dinner                          # never a meal
    assert coffee_candidates(Brief(start_name="x", start=b.start, start_time="10:00", end_time="18:00", stops=3)) == []


def test_a_sit_down_coffee_is_a_seated_break_and_never_a_meal():
    st = {"moment_id": "coffee@cafe_test", "arrive": "13:00", "depart": "13:30"}
    assert breaks.classify(st) == "café" and breaks.is_break("café")
    assert breaks.classify(st) != "seated meal"
    day = [{"moment_id": "m_national_gallery", "arrive": "10:00", "depart": "12:00", "travel_min": 0},
           {**st, "travel_min": 10},
           {"moment_id": "m_courtauld_gallery", "arrive": "13:40", "depart": "15:40", "travel_min": 10}]
    assert breaks.longest_run(day) == 120                        # the coffee ends the run; the walk out starts nothing


def test_coffee_is_an_experiment_and_every_listed_venue_is_usable():
    assert xp.parse("coffee") == {"coffee"} and "coffee" not in xp.parse(None)
    raw = (yaml.safe_load((DATA_DIR / "coffee.yaml").read_text()) or {}).get("venues") or []
    assert len(coffee.venues()) == len(raw)                       # none silently dropped
    for d in raw:
        seat = d.get("seating") or {}
        assert d["url"].startswith("https://") and (seat.get("quote") or (seat.get("checked") and seat.get("verified_by")))


def test_each_venue_quote_is_on_its_stored_page():
    """m384 (Abram: a deterministic test with a small mocked source-page fixture, never a skip): each café's seating
    quote is found in the excerpt of its official page (tests/fixtures/coffee_pages.yaml), and that excerpt belongs to
    the page the pipeline stored (the same hash as pages.yaml). A seat ODYS couldn't read must name who checked it."""
    import re
    norm = lambda s: re.sub(r"\s+", " ", s)  # noqa: E731
    fixture = yaml.safe_load((DATA_DIR.parent / "tests" / "fixtures" / "coffee_pages.yaml").read_text())["pages"]
    pages = yaml.safe_load((DATA_DIR / "pipeline" / "london" / "pages.yaml").read_text())["sites"]
    by_url = {p["url"]: p for s in pages.values() for p in s["pages"] if p.get("status") == "read"}
    raw = (yaml.safe_load((DATA_DIR / "coffee.yaml").read_text()) or {}).get("venues") or []
    assert raw
    for d in raw:
        seat = d["seating"]
        if seat.get("quote"):
            page = fixture[seat["url"]]
            assert page["sha256"] == by_url[seat["url"]]["sha256"], d["id"]      # the page the pipeline stored
            assert norm(seat["quote"]) in norm(page["excerpt"]), d["id"]
        else:
            assert seat.get("checked") and seat.get("verified_by"), d["id"]      # a named human check, never a guess


def test_a_closed_date_and_unknown_entry_are_kept():
    v = next((x for x in coffee.venues() if x.id == "cafe_science_museum_energy_cafe"), None)
    assert v is not None and "2026-12-25" in v.closed and coffee.windows(v, "fri", "2026-12-25") == ()
    assert v.entry is None and "doesn't say" in coffee.entry_line(v)


def test_a_dated_closure_wins_over_the_day_of_the_week():
    """m384: the Royal Festival Hall closed from 7pm on 1 Dec until 10am on 3 Dec 2026 (Abram's check)."""
    v = next(x for x in coffee.venues() if x.id == "cafe_southbank_ballroom")
    assert coffee.windows(v, "tue", "2026-12-01") == ((600, 1140),)       # closes at 19:00 that day
    assert coffee.windows(v, "wed", "2026-12-02") == ()                   # closed all day
    assert coffee.windows(v, "fri", "2026-12-04") == ((600, 1200),)       # the gate's Friday: 10:00-20:00
    assert coffee.windows(v, "mon", "2026-12-07") == ()                   # closed on Mondays
    assert v.seating_by and "checked by" in coffee.seating_line(v) and "checked by" in coffee.price_line(v)


def test_the_british_library_terrace_cafe_keeps_its_own_hours_and_closures():
    """m392 (Abram, Batch 19): the Terrace Café, an evidence-backed candidate; standard hours, Sundays and bank holidays
    closed, the Library's dated closures kept, and the seat reported as a check, never promised."""
    v = next(x for x in coffee.venues() if x.id == "cafe_british_library_terrace")
    assert coffee.windows(v, "fri", "2026-12-04") == ((570, 1020),)       # 09:30-17:00
    assert coffee.windows(v, "sat", "2026-12-05") == ((570, 990),)        # 09:30-16:30
    assert coffee.windows(v, "sun", "2026-12-06") == ()                   # closed on Sundays
    assert coffee.windows(v, "sat", "2026-12-12") == ()                   # the St Pancras site closed
    assert coffee.windows(v, "fri", "2026-12-25") == () and coffee.windows(v, "mon", "2026-12-28") == ()
    assert coffee.windows(v, "thu", "2026-12-03") == ((570, 960),)        # first-floor walkway closes at 16:00
    assert v.seating_by and "checked by" in coffee.seating_line(v)
    assert v.price_gbp is None and "estimate" in coffee.price_line(v)
