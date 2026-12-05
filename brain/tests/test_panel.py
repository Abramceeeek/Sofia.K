"""m402 (Batch 21; m396: "ground truth from independent scenario definitions, never from ODYS's tags or scores"): the
synthetic panel's own checks. The panel is diagnostic only; these tests keep it honest: what the assessors were shown
holds no tag, weight or score, the panel covers every ready card, and the scoring does what its names say."""
import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import panel_bench as pb  # noqa: E402
import panel_inputs  # noqa: E402
import panel_validate  # noqa: E402
from brain.config import DATA_DIR  # noqa: E402
from brain.moments import load_moments  # noqa: E402
from brain.population import load_population  # noqa: E402

PANEL = Path(__file__).resolve().parents[1] / "benchmarks" / "panel"
READY = sorted(m.id for m in load_moments(DATA_DIR / "moments") if m.status == "ready" and m.plannable())


def test_what_the_assessors_saw_holds_no_tag_weight_or_score():
    """The casting was blind: the card facts are a listing's facts and nothing of the model's."""
    cards = json.loads((PANEL / "cards.json").read_text(encoding="utf-8"))
    assert [c["id"] for c in cards] == READY
    allowed = {"id", "title", "place", "what_happens", "minutes", "price_gbp", "child_price_gbp", "hours",
               "book_ahead", "kind"}
    assert all(set(c) == allowed for c in cards)
    pop = load_population(DATA_DIR / "priors.yaml")
    blob = (PANEL / "cards.json").read_text(encoding="utf-8") + (PANEL / "instrument.json").read_text(encoding="utf-8") \
        + (PANEL / "segments.json").read_text(encoding="utf-8")
    asked = set(json.loads((PANEL / "instrument.json").read_text(encoding="utf-8"))["interests"]["options"])
    coded = [n for n in pop.names if "_" in n and n not in asked]   # the model's own names ("green_nature", ...); plain
    assert len(coded) >= 15                                          # words like "food" are a listing's words too
    for name in coded:                           # no model feature is named anywhere in what they were given
        assert not re.search(rf"\b{name}\b", blob), name
    assert "why_it_works" not in blob and "feel_word" not in blob
    assert panel_inputs.cards() == cards         # and the file is what the script writes from today's cards


def test_the_panel_is_complete_and_every_traveller_rates_every_ready_card():
    people, segs = pb.load_panel()
    assert len(segs) == 32 and len(people) == 160
    assert all(not panel_validate.problems(k) for k in segs)
    for t in people:
        assert sorted(t["truth"]) == READY and t["segment"] in segs
    cases = {s.get("case") for s in segs.values()}                       # Abram's named cases each have a scenario
    assert {"loved but expensive", "loved but distant", "loved with low category preference", "must-go vs loved",
            "conflicting history"} <= cases
    text = json.dumps(people) + json.dumps(list(segs.values()))
    assert "nationality" not in text.lower()


def test_ranking_measures_read_as_named():
    truth = {f"c{i:02d}": r for i, r in enumerate([5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1])}
    perfect = {c: float(r) for c, r in truth.items()}
    reverse = {c: -float(r) for c, r in truth.items()}
    assert pb.ranking(perfect, truth)["ndcg10"] == pytest.approx(1.0)
    assert pb.ranking(perfect, truth)["top4"] == pb.ranking(perfect, truth)["best4"] == 4.5
    assert pb.ranking(reverse, truth)["ndcg10"] < 0.5 and pb.ranking(reverse, truth)["top4"] == 1.0
    # a card the model never scored (a place they didn't enjoy) goes to the bottom, whatever its hidden rating
    gone = {c: u for c, u in perfect.items() if c != "c00"}
    assert pb.ranking(gone, truth)["top4"] == pytest.approx((5 + 4 + 4 + 3) / 4)
    assert pb.ranking(perfect, truth, among={"c00", "c01"}) == {}        # too few cards to rank: no number, not a guess


def test_paired_differences_count_better_same_worse_by_the_fixed_lines_and_cluster_by_scenario():
    a = [{"key": f"s{s}-{i}", "segment": f"s{s}", "exp_mean": 2.0} for s in range(4) for i in range(5)]
    b = [{**r, "exp_mean": 2.0 + (0.5 if r["segment"] == "s0" else 0.05 if r["segment"] == "s1" else -0.3)} for r in a]
    p = pb.paired(a, b, "exp_mean")
    assert (p["better"], p["same"], p["worse"]) == (5, 5, 10) and p["n"] == 20
    assert p["by_segment"]["s0"] == pytest.approx(0.5) and p["lo"] <= p["mean"] <= p["hi"]
    assert p["worst"] == pytest.approx(-0.3)
    assert pb.paired(a, [{"key": "zz", "segment": "s9", "exp_mean": 1.0}], "exp_mean") is None   # no pair, no number
    assert pb.MID["exp_mean"] == 0.10                                    # fixed before any result was read


def test_scoring_one_trip_keeps_the_three_kinds_of_measure_apart():
    t = {"key": "x-1", "segment": "x", "truth": {c: 2 for c in READY} | {READY[0]: 5, READY[1]: 1}, "must_go": [READY[0]]}
    seg = {"activity": "gentle", "trip": {"stops_per_day": 2}, "travel_max_min": 60}
    rec = {"key": "x-1", "segment": "x", "status": 201, "secs": 1.0, "swipes": {}, "rated": [], "gate": {"G11": 1, "G11x": 2},
           "appeal": {c: 0.0 for c in READY},
           "days": [{"date": "2026-12-04", "part": "plan", "stops": [
               {"id": READY[0], "arrive": "10:00", "depart": "11:00", "travel_min": 50},
               {"id": f"lunch@{READY[0]}", "arrive": "12:00", "depart": "12:45", "travel_min": 5},
               {"id": f"{READY[1]}#lunch", "arrive": "13:00", "depart": "14:00", "travel_min": 40}]}]}
    s = pb.score(rec, t, seg, {}, {"gentle": 60})
    assert s["n_places"] == 2 and s["exp_mean"] == 3.0 and (s["great"], s["poor"]) == (1, 1)      # the meal slot isn't a place
    assert s["travel_min"] == 95 and s["days_over_target"] == 1 and s["days_over_own_limit"] == 1
    assert (s["must_go_planned"], s["must_go"]) == (1, 1) and s["gate_fails"] == 1                # G11x is listed, not counted
