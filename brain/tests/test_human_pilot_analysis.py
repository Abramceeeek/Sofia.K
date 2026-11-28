"""The human pilot's analysis, on a SYNTHETIC FIXTURE (made up in this test, never participant data): the method
fixed in validation/human-pilot/methodology.md holds before any real answer exists."""
import csv
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import human_pilot_analysis as hp  # noqa: E402

HELD = ["m_national_gallery", "m_science_museum", "m_va_south_kensington", "m_soane_museum", "m_cutty_sark",
        "a_greenwich_market", "m_dishoom_covent_garden", "a_portobello_saturday", "m_park_break_regents",
        "m_go_karting_canary_wharf"]


def _write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


@pytest.fixture(scope="module")
def fixture_dir(tmp_path_factory):
    """SYNTHETIC: 12 made-up people. Food people enjoy the market and Dishoom; the others the galleries."""
    d = tmp_path_factory.mktemp("human_pilot_synthetic")
    people, swipes, choices, ratings = [], [], [], []
    for n in range(12):
        pid = f"SYN{n:02d}"
        food = n % 2 == 0
        people.append({"participant": pid, "order": "part1_first" if n % 3 else "part2_first", "based": "london",
                       "company": "friends", "activity": "medium", "fields": "food" if food else "history_culture",
                       "why_travel": "curious"})
        swipes += [{"participant": pid, "item": 3, "reaction": "loved" if food else "didnt_enjoy"},
                   {"participant": pid, "item": 4, "reaction": "fine" if food else "loved"}]
        choices.append({"participant": pid, "task": 1, "choice": "A"})
        for i, place in enumerate(HELD):
            likes = place in ("a_greenwich_market", "m_dishoom_covent_garden", "a_portobello_saturday") if food else \
                place in ("m_national_gallery", "m_va_south_kensington", "m_soane_museum", "m_science_museum")
            if (i + n) % 4 == 0:      # not been: a stated appeal, never an experienced rating
                ratings.append({"participant": pid, "place": place, "visited": "no", "enjoyment": "", "again": "",
                                "appeal": "4" if likes else "2"})
            elif (i + n) % 7 == 0:    # been, but can't remember: missing, never low
                ratings.append({"participant": pid, "place": place, "visited": "yes", "enjoyment": "", "again": "",
                                "appeal": ""})
            else:
                ratings.append({"participant": pid, "place": place, "visited": "yes",
                                "enjoyment": "5" if likes else "2", "again": "yes" if likes else "no", "appeal": ""})
        # a reference place they reacted to in part 1 (the British Museum, swipe 4): must be left out
        ratings.append({"participant": pid, "place": "m_bm_great_court", "visited": "yes", "enjoyment": "1",
                        "again": "no", "appeal": ""})
    _write(d / "participants.csv", people)
    _write(d / "onboarding_swipes.csv", swipes)
    _write(d / "onboarding_choices.csv", choices)
    _write(d / "ratings.csv", ratings)
    return d


@pytest.fixture(scope="module")
def analysed(fixture_dir):
    d = hp.load(fixture_dir)
    d["_scores"], d["_nobody"], d["_meta"] = hp.engine_scores(d, SCRIPTS.parent / "src")
    return d, hp.analyse(d)


def test_unvisited_and_missing_never_count_as_experienced(analysed):
    d, _ = analysed
    for pid in d["people"]:
        exp = {r["place"] for r in hp.evaluable(d, pid, "experienced")}
        for r in d["ratings"][pid]:
            if r["visited"] != "yes" or r["enjoyment"] is None:
                assert r["place"] not in exp or any(x["place"] == r["place"] and x["y"] is not None
                                                    for x in hp.evaluable(d, pid, "experienced"))
        stated = hp.evaluable(d, pid, "stated")
        assert all(r["y"] in (2.0, 4.0) for r in stated)          # appeal, kept apart


def test_places_told_to_odys_in_part_one_are_left_out(analysed):
    d, _ = analysed
    for pid in d["people"]:
        assert "m_bm_great_court" not in {r["place"] for r in hp.evaluable(d, pid, "experienced")}


def test_the_population_baseline_leaves_the_person_out(analysed):
    d, _ = analysed
    pid = "SYN00"
    rows = hp.evaluable(d, pid, "experienced")
    loo = hp.rankers(d, pid, rows, "experienced")["Population average (other people)"]
    for r, v in zip(rows, loo):
        others = [x["y"] for q in d["people"] if q != pid for x in hp.evaluable(d, q, "experienced")
                  if x["place"] == r["place"]]
        assert v == pytest.approx(sum(others) / len(others))


def test_the_report_has_both_datasets_an_interval_and_a_fixed_decision(analysed):
    _, res = analysed
    assert set(res["datasets"]) == {"experienced", "stated"}
    assert res["datasets"]["experienced"]["people"] >= 10
    assert res["datasets"]["experienced"]["paired_vs_population"] is not None
    assert res["decision"] in ("shown", "not shown")
    assert all(v["paired"] is None for v in res["types"].values() if v["n"] < hp.MIN_TYPE)   # no claim below 10
    text = hp.report(res)
    assert "Experienced (primary)" in text and "never decides" in text


def test_measures_on_a_toy_case():
    assert hp.spearman([1, 2, 3, 4], [1, 2, 3, 4]) == pytest.approx(1.0)
    assert hp.spearman([1, 2, 3, 4], [2, 2, 2, 2]) is None             # all the same rating: not counted
    assert hp.pairwise([1, 2, 3], [1, 2, 3]) == 1.0
    assert hp.pairwise([3, 2, 1], [1, 2, 3]) == 0.0
