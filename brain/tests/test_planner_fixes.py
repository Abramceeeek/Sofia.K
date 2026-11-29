"""m369 (Abram, 28 Nov): two planner defects fixed in the real planner, not only the shadow engine.

A. Structured closures: the Natural History Museum (24-26 Dec) and St Dunstan-in-the-East (25-26 Dec, and 1 Jan from
   the same source) are never planned when closed; the days either side stay open. The same scan found two cards that
   close on bank holidays with no dates (the Bank of England Museum, the Garden at 120).
B. Dislikes never ban a whole kind: a place they didn't enjoy keeps out that place; similar places lose a little, by
   the engine's own rule; a whole kind only when they said so of the kind.
"""
import re
import tempfile
from datetime import date

import pytest
import yaml
from fastapi.testclient import TestClient

from brain import dayplan
from brain import match as engine
from brain.api import create_app
from brain.config import DATA_DIR, Settings
from brain.experiences import load_places
from brain.moments import load_moments

CARDS = {m.id: m for m in load_moments(DATA_DIR / "moments")}
READY = [m for m in CARDS.values() if m.status == "ready"]
KINDS = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")
SWIPE_CARDS = dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml")
SWIPE_TYPES = dayplan.load_swipe_types(DATA_DIR / "swipe_items.yaml")


def _open(cid: str, iso: str) -> bool:
    return CARDS[cid].open_on(date.fromisoformat(iso).strftime("%a").lower(), iso)


# ---- A: closures ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("cid,closed,open_", [
    ("m_nhm_whale_hall", ["2026-12-24", "2026-12-25", "2026-12-26"], ["2026-12-23", "2026-12-27"]),
    ("m_st_dunstan_garden", ["2026-12-25", "2026-12-26", "2027-01-01"], ["2026-12-24", "2026-12-27", "2027-01-02"]),
    ("m_bank_of_england_gold", ["2026-12-25", "2026-12-28", "2027-01-01"], ["2026-12-24", "2026-12-29"]),
    ("m_garden_at_120", ["2026-12-25", "2026-12-28", "2027-01-01"], ["2026-12-24", "2026-12-26", "2026-12-29"]),
    # m373: the checked layer's official festive hours, and 2027's bank holidays
    ("m_national_gallery", ["2026-12-24", "2026-12-25", "2026-12-26", "2027-01-01"], ["2026-12-23", "2026-12-27"]),
    ("m_courtauld_gallery", ["2026-12-25", "2026-12-26"], ["2026-12-24", "2026-12-27", "2027-01-01"]),
    ("m_bank_of_england_gold", ["2027-03-26", "2027-03-29", "2027-05-31"], ["2027-03-25", "2027-03-30"]),
])
def test_closed_dates_are_structured_and_neighbours_stay_open(cid, closed, open_):
    assert not any(_open(cid, d) for d in closed), cid
    assert all(_open(cid, d) for d in open_), cid


def _stated_closures(text: str) -> set[str]:
    """The 2026-27 festive dates a card's own hours text says it's closed: "closed 24-26 Dec", "closed 25 Dec",
    "Christmas Day", "1 Jan", "bank holidays" (GOV.UK's England and Wales dates, read 28 Nov 2026)."""
    out: set[str] = set()
    for a, b in re.findall(r"closed[^.;]*?\b(\d{1,2})(?:\s*[–-]\s*(\d{1,2}))?\s*Dec\b", text, re.I):
        out |= {f"2026-12-{d:02d}" for d in range(int(a), int(b or a) + 1) if 20 <= d <= 31}
    if re.search(r"closed[^.;]*Christmas Day", text, re.I):
        out.add("2026-12-25")
    if re.search(r"closed[^.;]*\b1 Jan\b", text, re.I):
        out.add("2027-01-01")
    if re.search(r"closed[^.;]*bank holidays", text, re.I) and not re.search(r"except", text, re.I):
        out |= set(BANK_HOLIDAYS_2027)   # m373: the whole year a trip can be planned for, not only Christmas
    return out


# m373 (scripts/catalogue_qc.py): GOV.UK's England and Wales bank holidays from 25 Dec 2026 to Nov 2027
# (data/calendar/bank_holidays.json)
BANK_HOLIDAYS_2027 = ("2026-12-25", "2026-12-28", "2027-01-01", "2027-03-26", "2027-03-29", "2027-05-03", "2027-05-31",
                      "2027-08-30")
CHECKED = yaml.safe_load((DATA_DIR / "catalogue" / "london_checked.yaml").read_text())["cards"]


def test_every_closure_a_card_states_is_one_the_planner_reads():
    """The planner reads structured dates, never the text. So every festive closure the text states must be
    structured (the scan that found the four cards above). m373: the official page's hours in the checked layer too
    (the National Gallery and the Courtauld were missed by reading the card alone), and every bank holiday."""
    missing = {}
    for m in READY:
        text = " ".join(x for x in (m.best_time.opening_hours or "", m.best_time.hours or "",
                                    ((CHECKED.get(m.id) or {}).get("hours") or {}).get("text", "")) if x)
        bad = sorted(d for d in _stated_closures(text) if _open(m.id, d))
        if bad:
            missing[m.id] = bad
    assert missing == {}


@pytest.fixture(scope="module")
def client():
    tmp = tempfile.mkdtemp()
    settings = Settings(database_url=f"sqlite:///{tmp}/p.db", data_dir=DATA_DIR, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.5)
    with TestClient(create_app(settings)) as c:
        yield c


def _person(c, swipes=None, profile=None):
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "test",
                                     "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    if profile:
        assert c.put("/v1/me/profile", headers=h, json=profile).status_code == 204
    if swipes:
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in swipes.items()]})
    return h


SOUTH_KEN = {"start": {"lat": 51.4941, "lon": -0.1738}, "start_name": "South Kensington", "start_time": "10:00",
             "end_time": "15:00", "stops": 2, "familiar": False}


def test_the_real_planner_never_plans_the_museum_when_its_closed(client):
    h = _person(client, {6: "loved"})
    asked = {**SOUTH_KEN, "intent": {"must_do": "m_nhm_whale_hall"}}
    xmas = client.post("/v1/me/plans", headers=h, json={**asked, "date": "2026-12-25"})
    assert xmas.status_code == 201
    assert "m_nhm_whale_hall" not in {s["moment_id"].split("#")[0] for s in xmas.json()["stops"]}
    before = client.post("/v1/me/plans", headers=h, json={**asked, "date": "2026-12-23"}).json()
    assert "m_nhm_whale_hall" in {s["moment_id"].split("#")[0] for s in before["stops"]}


# ---- B: dislikes ---------------------------------------------------------------------------------------------------

def _know():
    kinds = {**KINDS, **{f"swipe:{i}": t[0] for i, t in SWIPE_TYPES.items() if t}}
    return engine.Knowledge.build(load_places(DATA_DIR / "places"), kinds, "2026-12-04")


def test_one_disliked_museum_no_longer_keeps_every_museum_out():
    """Before m369, swiping "didn't enjoy" on the British Museum (a museum) kept all 15 museums out."""
    out = dayplan.kept_out(READY, [(4, "didnt_enjoy")], SWIPE_TYPES, KINDS, company=None)
    kept = {cid for _, ids in out for cid in ids}
    museums = {c for c, k in KINDS.items() if k == "museum" and c in CARDS and CARDS[c].status == "ready"}
    assert len(museums) >= 10 and not (museums & kept)


def test_similar_places_lose_a_little_by_the_engines_rule():
    pen = dayplan.similar_penalties(READY, [(4, "didnt_enjoy")], SWIPE_CARDS, _know())
    assert pen["m_science_museum"] == pytest.approx(engine.DISLIKE_SIMILAR * 0.5)   # another museum, card only
    assert "m_nhm_whale_hall" not in pen          # records: science, not the British Museum's history or art
    assert "m_park_break_hyde" not in pen         # not alike at all
    assert "m_bm_great_court" not in pen          # the place itself is kept out elsewhere (D100), not penalised
    # the planner's old caveat, kept: a similar place they loved or found fine halves it
    pen2 = dayplan.similar_penalties(READY, [(4, "didnt_enjoy"), (12, "loved")], SWIPE_CARDS, _know())
    assert pen2["m_science_museum"] == pytest.approx(engine.DISLIKE_SIMILAR * 0.5 * 0.5)


def test_a_place_with_no_card_counts_by_its_kind():
    """Camden Market has no card: before, its kind was banned; now markets lose a little."""
    pen = dayplan.similar_penalties(READY, [(7, "didnt_enjoy")], SWIPE_CARDS, _know())
    assert pen["m_borough_market_graze"] == pytest.approx(engine.DISLIKE_SIMILAR * 0.5)


def test_an_explicit_category_dislike_keeps_the_whole_kind_out():
    out = dayplan.kept_out(READY, [], SWIPE_TYPES, KINDS, company=None, explicit_kinds=["museum"])
    kept = {cid for _, ids in out for cid in ids}
    museums = {m.id for m in READY if KINDS.get(m.id) == "museum"}
    assert museums and museums <= kept
    assert any(why.startswith("kinds you said aren't for you") for why, _ in out)


def test_a_visitors_not_for_me_is_the_category_restriction(client):
    """A visitor's "Not for me" on "Big museums" keeps museums out of their plans; a "didn't enjoy" swipe of one
    museum doesn't."""
    h = _person(client, profile={"based": "abroad", "home_city": "Lyon"})
    assert client.post("/v1/me/categories", headers=h,
                       json={"items": [{"key": "big_museums", "reaction": "didnt_enjoy"}]}).status_code in (200, 201, 204)
    plan = client.post("/v1/me/plans", headers=h, json={**SOUTH_KEN, "date": "2026-12-04", "stops": 3}).json()
    assert not any(KINDS.get(s["moment_id"].split("#")[0]) == "museum" for s in plan["stops"])


def test_someone_who_disliked_one_museum_can_still_be_planned_a_museum(client):
    """Through the real planner: a history lover who didn't enjoy the British Museum, starting in South Kensington,
    gets a museum (before m369 every museum was banned), and never the British Museum."""
    h = _person(client, {4: "didnt_enjoy", 6: "fine"}, profile={"fields": ["history_culture"]})
    plan = client.post("/v1/me/plans", headers=h, json={**SOUTH_KEN, "date": "2026-12-04", "stops": 3}).json()
    ids = [s["moment_id"].split("#")[0] for s in plan["stops"]]
    assert "m_bm_great_court" not in ids
    assert any(KINDS.get(i) == "museum" for i in ids), ids
