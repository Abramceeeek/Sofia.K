"""The London data pipeline (batch 12, m374): offline, quotes checked against stored pages, duplicates linked never
merged, and nothing in a plan reads it."""
import hashlib
import subprocess
import sys
from pathlib import Path

from brain.pipeline import dedup, discover
from brain.pipeline.evidence import check_claims, norm, page_for, summary
from brain.pipeline.fetch import page_text

ROOT = Path(__file__).resolve().parents[1]


def _cand(key, name, lat, lon, conf=0.95, cat="museum", web="https://example.org"):
    return {"key": key, "name": name, "lat": lat, "lon": lon, "category": cat, "hierarchy": [cat], "basic": cat,
            "confidence": conf, "website": web, "operating_status": "open",
            "provenance": {"source": "overture_places", "id": key.split(":")[1], "licence": discover.OVERTURE_LICENCE}}


def test_the_app_never_imports_the_pipeline():
    code = ("import sys, tempfile; from brain.api import create_app; from brain.config import Settings, DATA_DIR; "
            "t=tempfile.mkdtemp(); create_app(Settings(database_url=f'sqlite:///{t}/a.db', data_dir=DATA_DIR, "
            "admin_token=None, alert_webhook_url=None, planner_time_limit_s=0.2)); "
            "print(any(m.startswith('brain.pipeline') for m in sys.modules))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT,
                         env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"})
    assert out.stdout.strip().endswith("False"), out.stderr[-500:]


def test_select_keeps_only_the_gaps_categories_near_points_and_open_places():
    cs = [_cand("ovt:1", "Quiet Garden", 51.5, -0.1, cat="garden"),
          _cand("ovt:2", "Far Garden", 51.6, 0.2, cat="garden"),
          _cand("ovt:3", "Busy Bar", 51.5, -0.1, cat="bar"),
          {**_cand("ovt:4", "Closed Garden", 51.5, -0.1, cat="garden"), "operating_status": "permanently_closed"},
          _cand("ovt:5", "Low Garden", 51.5, -0.1, conf=0.3, cat="garden")]
    got = discover.select(cs, {"categories": ["garden"], "near": [{"lat": 51.5, "lon": -0.1, "km": 2}]})
    assert [c["key"] for c in got] == ["ovt:1"]


def test_duplicates_are_linked_and_ambiguous_pairs_queued():
    cs = [_cand("ovt:1", "St Dunstan in the East Garden", 51.5097, -0.0833),
          _cand("ovt:2", "St. Dunstan-in-the-East", 51.5098, -0.0834, conf=0.8),
          _cand("ovt:3", "Leadenhall Market", 51.5128, -0.0834)]
    res = dedup.run(cs, cards=[])
    st = {e["key"]: e["status"] for e in res["entities"]}
    assert st["ovt:1"] == "new" and st["ovt:2"] in ("duplicate", "ambiguous") and st["ovt:3"] == "new"
    assert all("of" in e or "with" in e or e["status"] == "new" for e in res["entities"])   # linked, never merged


def test_a_place_odys_already_has_is_matched_to_its_card():
    from brain.config import DATA_DIR
    from brain.moments import load_moments
    cards = load_moments(DATA_DIR / "moments")
    sky = next(m for m in cards if m.id == "m_sky_garden")
    p = sky.start()
    card, how = dedup.against_cards(_cand("ovt:9", "Sky Garden", p.lat, p.lon), cards)
    assert card == "m_sky_garden" and how


def test_page_text_drops_scripts_and_keeps_links():
    text, links = page_text("<html><head><style>x{}</style><script>var a=1</script></head><body><p>Open daily "
                            "10:00&ndash;18:00</p><a href='/visit'>Plan your visit</a></body></html>")
    assert "var a" not in text and "Open daily 10:00–18:00" in text and ("/visit", "Plan your visit") in links


def _place(quote, status="researched"):
    from brain.experiences import parse_place
    return parse_place({
        "id": "p_test", "name": "Test Garden", "kind": "garden", "area": None, "official_url": "https://example.org",
        "location": {"lat": 51.5, "lon": -0.1},
        "facts": [{"id": "t_hours", "claim": "Open daily 08:00 to dusk", "fact_type": "hours", "status": status,
                   "source": "https://example.org/visit", "source_type": "official", "checked": "2026-11-29",
                   "confidence": "high", "quote": quote}],
        "experiences": []})


def test_a_quote_in_the_stored_page_stands_and_one_not_in_it_is_downgraded(tmp_path):
    text = "Welcome. The garden is open daily from 8am until dusk. Free entry."
    sha = hashlib.sha256(text.encode()).hexdigest()
    (tmp_path / f"{sha}.txt").write_text(text)
    man = {"https://example.org/visit": {"url": "https://example.org/visit", "status": "read", "sha256": sha}}
    ok, res = check_claims(_place("open daily from 8am until dusk"), man, tmp_path)
    assert res[0]["quote_found"] and ok.facts[0].status == "researched"
    bad, res2 = check_claims(_place("open 24 hours"), man, tmp_path)
    assert not res2[0]["quote_found"] and res2[0]["downgraded"] and bad.facts[0].status == "inferred"
    assert summary(res + res2)["downgraded"] == 1


def test_a_page_never_read_supports_nothing(tmp_path):
    man = {"https://example.org/visit": {"url": "https://example.org/visit", "status": "not read: HTTP 403"}}
    assert page_for("https://example.org/visit", man) is None
    _, res = check_claims(_place("open daily from 8am until dusk"), man, tmp_path)
    assert not res[0]["page_stored"] and res[0]["downgraded"]


def test_normalising_quotes_dashes_and_spacing():
    assert norm("Open  10:00–18:00, ‘daily’") == norm("open 10:00-18:00, 'daily'")


def test_a_venue_on_a_shared_site_reads_only_its_own_pages():
    from brain.pipeline.fetch import visit_links
    links = [("/visit/places/wellington-arch/prices-and-opening-times", "Prices and opening times"),
             ("/visit/places/stonehenge/", "Visit Stonehenge"), ("/visit/", "Plan your visit")]
    got = visit_links("http://www.english-heritage.org.uk/visit/places/wellington-arch",
                      "https://www.english-heritage.org.uk/visit/places/wellington-arch", links)
    assert got == ["https://www.english-heritage.org.uk/visit/places/wellington-arch/prices-and-opening-times"]
    home = visit_links("https://www.thefanmuseum.org.uk/", "https://www.thefanmuseum.org.uk/",
                       [("/visiting", "Visiting"), ("https://other.org/visit", "Visit")])
    assert home == ["https://www.thefanmuseum.org.uk/visiting"]


# ---- m376 (batch 13): Batch 12's reviewed records as permanent regression examples ---------------------------------
import yaml as _yaml  # noqa: E402

from brain.pipeline.discover import doubtful, non_visitor  # noqa: E402
from brain.pipeline.evidence import missed_facts, planner_safe, semantic_problems, _claims  # noqa: E402

PLACES = ROOT / "data" / "pipeline" / "london" / "places"
QC = _yaml.safe_load((ROOT / "data" / "pipeline" / "london" / "qc.yaml").read_text())
LABELS = _yaml.safe_load((ROOT / "tests" / "fixtures" / "pipeline_batch12_labels.yaml").read_text())["candidates"]


def _rec(rid):
    return _yaml.safe_load((PLACES / f"{rid}.yaml").read_text())


def _content(c):   # the record-only checks, leaving aside the fields batch 12 didn't have yet
    return [p for p in semantic_problems(c) if "missing (" not in p]


def test_the_filter_never_drops_a_place_worker_a_said_fits():
    assert [r["name"] for r in LABELS if r["label"] == "fits" and non_visitor(r)] == []


def test_the_filter_drops_or_defers_most_non_visitor_places():
    nv = [r for r in LABELS if r["label"] == "not_visitor"]
    handled = [r for r in nv if non_visitor(r) or doubtful(r)]
    assert len(handled) >= 0.8 * len(nv)          # 19 of 21 at batch 13: 2 dropped, 17 researched last


def test_the_family_bundle_price_is_caught():
    fr = next(c for c in _claims(_rec("p_frameless")) if c["id"] == "fr_price")
    assert any("'from' price" in p for p in _content(fr))


def test_uncertain_dates_are_not_a_closure():
    rh = next(c for c in _claims(_rec("p_rangers_house")) if c["id"] == "rh_closed")
    assert any("uncertain dates" in p for p in _content(rh))


def test_hours_listing_closed_weekdays_are_not_a_closure_and_shorthand_hours_read():
    for rid in ("p_fan_museum", "p_wellington_arch", "p_frith_street_gallery"):
        for c in _claims(_rec(rid)):
            if c.get("fact_type") == "hours":
                assert _content(c) == [], (rid, c["id"], _content(c))


def test_the_keep_records_pass_the_content_checks():
    for rid, v in QC.items():
        if v == "keep":
            assert all(_content(c) == [] for c in _claims(_rec(rid))), rid


def test_facts_left_out_are_found_on_the_page():
    """The Fan Museum's family ticket and the Hamiltons hours (short fact excerpts, not the stored pages)."""
    fan = missed_facts(_rec("p_fan_museum"), ["Adults: £5.00 Children (age 7-16): £3.00 Family ticket: £10.00"])
    assert any("£10.00" in m for m in fan) and not any("£5.00" in m for m in fan)
    ham = missed_facts(_rec("p_hamiltons_gallery"), ["Monday - Friday: 10am - 6pm (September - May only)"])
    assert any("10am - 6pm" in m for m in ham)


def test_marketing_words_never_support_an_interpretation():
    fpp = next(c for c in _claims(_rec("p_floating_pocket_park")) if c["id"] == "fpp_calm")
    assert any("marketing" in p for p in _content(fpp))


def _safe(rec):
    return planner_safe(rec, {c["id"]: True for c in _claims(rec)})


def test_an_unknown_price_is_never_free():
    base = {"location": {"lat": 51.5, "lon": -0.1},
            "facts": [{"id": "h", "fact_type": "hours", "claim": "Daily 10:00-17:00", "quote": "open daily 10am-5pm"}]}
    ok, why = _safe(base)
    assert not ok and any("unknown is never free" in w for w in why)
    free = {**base, "facts": base["facts"] + [{"id": "p", "fact_type": "price", "claim": "Free", "price_kind": "free",
                                              "quote": "Entry is free for everyone"}]}
    assert _safe(free)[0]                     # a free garden needs no ticket price, only a quoted "free"
    says_free = {**base, "facts": base["facts"] + [{"id": "p", "fact_type": "price", "claim": "Free",
                                                   "price_kind": "free", "quote": "Tickets £12"}]}
    assert not _safe(says_free)[0]


def test_a_family_price_is_not_an_adult_ticket():
    rec = {"location": {"lat": 51.5, "lon": -0.1},
           "facts": [{"id": "h", "fact_type": "hours", "claim": "Daily 10:00-17:00", "quote": "open daily 10am-5pm"},
                     {"id": "p", "fact_type": "price", "claim": "£21.50", "price_kind": "ticketed",
                      "applies_to": "family", "quote": "Family bundle £21.50 per person"}]}
    ok, why = _safe(rec)
    assert not ok and any("unknown is never free" in w for w in why)


# ---- m376, run 2 (Jonas's gap): what the first selection got wrong, kept as examples --------------------------------
RUN2 = _yaml.safe_load((ROOT / "tests" / "fixtures" / "pipeline_run2_first_selection.yaml").read_text())["candidates"]


def _named(name):
    return next(c for c in RUN2 if c["name"] == name)


def test_stations_and_clinics_are_not_visitor_places():
    assert non_visitor(_named("St. James's Park London Underground Station"))
    assert non_visitor(_named("Berkeley Square Medical"))
    assert not non_visitor(_named("Green Park"))


def test_directory_pages_and_other_language_copies_are_researched_last():
    assert any("directory" in w for w in doubtful(_named("Whitehall Gardens")))
    foreign = next(c for c in RUN2 if not c["name"].isascii() and "wikipedia" in (c["website"] or ""))
    why = doubtful(foreign)
    assert any("another language" in w for w in why) and any("encyclopaedia" in w for w in why)
    assert doubtful(_named("Green Park")) == []


def test_a_gaps_categories_take_turns():
    parks = [_cand(f"ovt:p{i}", f"Park {i}", 51.5, -0.1, cat="park") for i in range(5)]
    church = _cand("ovt:c", "Quiet Church", 51.5, -0.1, cat="christian_place_of_worship")
    got = discover.select(parks + [church], {"categories": ["park", "christian_place_of_worship"], "limit": 3})
    assert [c["key"] for c in got] == ["ovt:p0", "ovt:c", "ovt:p1"]   # not five parks before the church


def test_one_official_page_is_one_place_and_a_park_matches_its_card_from_its_edge():
    a = _cand("ovt:1", "Victoria Tower Gardens", 51.4960, -0.1250, cat="garden",
              web="https://www.royalparks.org.uk/parks/victoria-tower-gardens")
    b = _cand("ovt:2", "Victoria Tower Gardens South", 51.4950, -0.1252, conf=0.8, cat="garden",
              web="http://royalparks.org.uk/parks/victoria-tower-gardens/")
    st = {e["key"]: e for e in dedup.run([a, b], cards=[])["entities"]}
    assert st["ovt:2"]["status"] == "duplicate" and "official page" in st["ovt:2"]["how"]
    assert dedup.site_key("https://www.royalparks.org.uk/") is None     # a bare home page names no one place
    from brain.config import DATA_DIR
    from brain.moments import load_moments
    sj = {**_named("Londra St James's Park"), "provenance": {"id": "x"}}
    assert dedup.against_cards(sj, load_moments(DATA_DIR / "moments"))[0] == "m_park_break_st_james"


# ---- m376, run 2: what makes a record safe to plan ------------------------------------------------------------------
def _garden(hours_claim, hours_quote, extra=()):
    return {"location": {"lat": 51.5, "lon": -0.1},
            "facts": [{"id": "h", "fact_type": "hours", "claim": hours_claim, "quote": hours_quote},
                      {"id": "p", "fact_type": "price", "claim": "Free", "price_kind": "free",
                       "quote": "Entry is free"}, *extra]}


def test_a_free_always_open_garden_is_planner_safe_and_a_dusk_one_needs_a_person():
    assert _safe(_garden("Open 24 hours", "The garden is open 24 hours"))[0]   # not over-restrictive
    ok, why = _safe(_garden("Daily 08:00 to dusk", "open daily from 8am until dusk"))
    assert not ok and any("machine-readable" in w for w in why)


def test_official_pages_that_disagree_on_hours_wait_for_a_person():
    ok, why = _safe(_rec("p_benjamin_franklin_house"))
    assert not ok and any("disagree on hours" in w for w in why)


def test_a_closure_needs_its_dates_and_ranges_are_read_inclusive():
    from brain.pipeline.evidence import closure_dates
    shut = {"id": "c", "fact_type": "closure", "claim": "Closed 24 to 26 December", "quote": "Closed 24-26 December"}
    ok, why = _safe(_garden("Open 24 hours", "open 24 hours", [shut]))
    assert not ok and any("without machine-readable dates" in w for w in why)
    assert closure_dates({**shut, "dates": ["2026-12-24..2026-12-26", "2027-01-01"]}) == [
        "2026-12-24", "2026-12-25", "2026-12-26", "2027-01-01"]
    assert closure_dates({**shut, "dates": ["24 Dec"]}) == []


def test_run2s_planner_safe_records_stay_safe():
    for rid in ("p_household_cavalry_museum", "p_boa_museum"):
        ok, why = _safe(_rec(rid))
        assert ok, (rid, why)


# ---- m378, run 3: a claim that says more than its quote is shown to the reviewer ----------------------------------
def test_a_claim_saying_more_than_its_quote_is_flagged():
    from brain.pipeline.evidence import unquoted_words
    stretched = {"claim": "The park holds memorials, including the Pankhurst statue and the Buxton Memorial",
                 "quote": "Nearby, you'll discover a famous sculpture: The Burghers of Calais by Auguste Rodin."}
    assert {"pankhurst", "buxton"} <= set(unquoted_words(stretched))
    exact = {"claim": "There are no stairs within the museum", "quote": "There are no stairs within the Museum"}
    assert unquoted_words(exact) == []


def test_run3s_gardens_are_not_planner_safe_without_a_stated_price_or_hours():
    for rid in ("p_victoria_tower_gardens", "p_mount_street_gardens", "p_bazalgette_embankment"):
        ok, why = _safe(_rec(rid))
        assert not ok, rid
    # m380: Green Park became safe only by its quoted, verified free admission; without that claim it isn't
    rec = _rec("p_green_park")
    rec = {**rec, "facts": [c for c in rec["facts"] if c["id"] != "gp_price"]}
    ok, why = _safe(rec)
    assert not ok and why == ["no known price (free, donation, or an adult ticket): unknown is never free"]


def test_no_record_has_duplicate_keys_and_ranges_read_in_full():
    from brain.pipeline.evidence import closure_dates, load_record
    for path in sorted(PLACES.glob("*.yaml")):
        load_record(path)                                           # raises on a duplicate key
    xmas = next(c for c in _claims(_rec("p_boa_museum")) if c["id"] == "boa_closed_xmas")
    assert len(closure_dates(xmas)) == 12                           # 24 Dec to 4 Jan inclusive


def test_a_duplicate_key_is_refused(tmp_path):
    import pytest
    from brain.pipeline.evidence import load_record
    bad = tmp_path / "p_bad.yaml"
    bad.write_text("id: p_bad\nfacts:\n- id: c\n  dates: ['2026-12-24..2027-01-04']\n  dates:\n  - '2026-12-24'\n")
    with pytest.raises(ValueError, match="duplicate keys"):
        load_record(bad)


# ---- m380 (Abram, batch 15): Green Park from the Royal Parks' own evidence -----------------------------------------
def test_green_park_is_free_by_its_official_source_and_its_hours_stay_some_gates():
    rec = _rec("p_green_park")
    price = next(c for c in _claims(rec) if c["id"] == "gp_price")
    assert price["price_kind"] == "free" and "for free" in price["quote"] and price["status"] == "verified"
    hours = next(c for c in _claims(rec) if c["id"] == "gp_hours_plan")
    assert "Some gates" in hours["claim"] and hours.get("scope") == "some gates"   # never every entrance
    assert _safe(rec)[0]


def test_times_run_into_the_next_word_are_read():
    """m380: Westminster's stored page reads "… open spaces - 8amClosing times … 15 February - 4:30pm16 February"."""
    from brain.pipeline.evidence import _times
    assert _times("All other parks, gardens and open spaces - 8amClosing times") == {"08:00"}
    assert "16:30" in _times("end of British Summer Time to 15 February - 4:30pm16 February")
    assert _times("10 amendments in 2026") == set()
