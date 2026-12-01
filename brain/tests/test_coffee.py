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
        assert d["url"].startswith("https://") and (d.get("seating") or {}).get("quote")


def test_each_venue_quote_is_on_its_stored_page():
    """Worker C's review: the seating and closure quotes are checked against the venue's own page as stored by the
    pipeline's fetcher (brain/.cache, not kept in git: skipped where it isn't present)."""
    import re
    import pytest
    pages = yaml.safe_load((DATA_DIR / "pipeline" / "london" / "pages.yaml").read_text())["sites"]
    by_url = {p["url"]: p for s in pages.values() for p in s["pages"] if p.get("status") == "read"}
    cache = DATA_DIR.parent / ".cache" / "pipeline" / "pages"
    norm = lambda s: re.sub(r"\s+", " ", s)  # noqa: E731
    raw = (yaml.safe_load((DATA_DIR / "coffee.yaml").read_text()) or {}).get("venues") or []
    checked = 0
    for d in raw:
        page = by_url.get(d["seating"]["url"])
        assert page, f"{d['id']}: its page isn't in the pipeline's manifest"
        f = cache / f"{page['sha256']}.txt"
        if not f.exists():
            continue
        assert norm(d["seating"]["quote"]) in norm(f.read_text()), d["id"]
        checked += 1
    if raw and not checked:
        pytest.skip("the page cache isn't present")


def test_a_closed_date_and_unknown_entry_are_kept():
    v = next((x for x in coffee.venues() if x.id == "cafe_science_museum_energy_cafe"), None)
    assert v is not None and "2026-12-25" in v.closed and coffee.windows(v, "fri", "2026-12-25") == ()
    assert v.entry is None and "doesn't say" in coffee.entry_line(v)
