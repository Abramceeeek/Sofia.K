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
    said = " ".join(t["who"] + " " + t["note"] for t in people).lower()   # never sent to the Brain; kept clean anyway
    for word in ("nationality", "boyfriend", "girlfriend", "gay", "lesbian", "muslim", "christian", "jewish", "hindu",
                 "disabled", "wheelchair", "pregnan", "diabet", "immigrant", "refugee"):
        assert word not in said, word


def test_the_named_cases_are_really_in_the_panel():
    """The review found the cast's loved places were mostly ones the Brain could not see (not asked first, or with no
    card). Each named-case traveller now has the case card on file as an earlier rating of Great or better."""
    people, segs = pb.load_panel()
    facts = pb.card_facts()
    have = {k: 0 for k in ("loved_but_dear", "loved_but_far", "loved_against_type")}
    for t in people:
        seg = segs[t["segment"]]
        if t["segment"] not in have:
            assert pb.case_card(t, seg, facts) is None
            continue
        c = pb.case_card(t, seg, facts)
        if c is None:
            continue
        have[t["segment"]] += 1
        assert t["truth"][c] >= 4 and pb.earlier_ratings(t, seg, {}, facts)[0] == (c, t["truth"][c])
        if t["segment"] == "loved_but_dear":
            assert facts[c]["gbp"] >= pb.DEAR_GBP
        if t["segment"] == "loved_but_far":
            assert facts[c]["km"] >= pb.FAR_KM
    assert all(n >= 4 for n in have.values()), have


def test_the_cards_never_answered_about_are_the_same_in_every_arm():
    """The no-answers arm sends nothing, but its "never answered about" measures are over the same cards as the
    arms that answer: the set comes from the traveller, not from what an arm sent."""
    people, segs = pb.load_panel()
    ins = json.loads((PANEL / "instrument.json").read_text(encoding="utf-8"))
    from brain import dayplan
    cards_at = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    facts = pb.card_facts()
    t = next(x for x in people if x["key"] == "big_museums-1")
    a = pb.answered_cards(t, segs["big_museums"], ins, cards_at, facts)
    assert a & set(t["truth"])                                             # (a swipe place may also hold a draft card)
    short = next(x for x in people if x["segment"] == "food_markets")
    asked = set(ins["swipe"]["asked_first"])
    sw, ch = pb.answers(short, segs["food_markets"], ins)
    assert set(sw) <= asked and len(ch) == 5                                 # short onboarding: the six places, five days
    noisy, _ = pb.answers(t, segs["big_museums"], ins, noise=1.0)             # every visited answer replaced
    plain, _ = pb.answers(t, segs["big_museums"], ins)
    assert all(noisy[i] != plain[i] for i in plain if plain[i] != "havent_been")
    assert all(noisy[i] == "havent_been" for i in plain if plain[i] == "havent_been")
    assert pb.answers(t, segs["big_museums"], ins, noise=0.3) == pb.answers(t, segs["big_museums"], ins, noise=0.3)   # seeded


def test_ranking_measures_read_as_named():
    truth = {f"c{i:02d}": r for i, r in enumerate([5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 1, 1])}
    perfect = {c: float(r) for c, r in truth.items()}
    reverse = {c: -float(r) for c, r in truth.items()}
    assert pb.ranking(perfect, truth)["ndcg10"] == pytest.approx(1.0)
    assert pb.ranking(perfect, truth)["top4"] == pb.ranking(perfect, truth)["best4"] == 4.5
    assert pb.ranking(reverse, truth)["ndcg10"] < 0.5 and pb.ranking(reverse, truth)["top4"] == 1.0
    # a card the model never scored (a place they didn't enjoy) goes to the bottom, whatever its hidden rating
    gone = {c: u for c, u in perfect.items() if c not in ("c00", "c01")}
    assert pb.ranking(gone, truth)["top4"] == pytest.approx((4 + 4 + 3 + 3) / 4)
    assert pb.ranking(perfect, truth, among={"c00", "c01"}) == {}        # too few cards to rank: no number, not a guess
    # cards the model scores the same count as their average over any order, so the alphabet never decides
    flat = {c: 0.0 for c in truth}
    r = pb.ranking(flat, truth)
    assert r["top4"] == pytest.approx(sum(truth.values()) / len(truth))
    relabelled = {f"z{c}": v for c, v in truth.items()}
    assert pb.ranking({c: 0.0 for c in relabelled}, relabelled)["ndcg10"] == pytest.approx(r["ndcg10"])


def test_paired_differences_count_better_same_worse_by_the_fixed_lines_and_cluster_by_scenario():
    a = [{"key": f"s{s}-{i}", "segment": f"s{s}", "exp_mean": 2.0} for s in range(4) for i in range(5)]
    b = [{**r, "exp_mean": 2.0 + (0.5 if r["segment"] == "s0" else 0.05 if r["segment"] == "s1" else -0.3)} for r in a]
    p = pb.paired(a, b, "exp_mean")
    assert (p["better"], p["same"], p["worse"]) == (5, 5, 10) and p["n"] == 20
    assert p["by_segment"]["s0"] == pytest.approx(0.5) and p["lo"] <= p["mean"] <= p["hi"]
    assert p["worst"] == pytest.approx(-0.3)
    assert pb.paired(a, [{"key": "zz", "segment": "s9", "exp_mean": 1.0}], "exp_mean") is None   # no pair, no number
    assert pb.MID["exp_mean"] == 0.10 and set(pb.MID) == set(pb.LABEL)


def test_scoring_one_trip_keeps_the_three_kinds_of_measure_apart():
    t = {"key": "x-1", "segment": "x", "truth": {c: 2 for c in READY} | {READY[0]: 5, READY[1]: 1}, "must_go": [READY[0]]}
    seg = {"activity": "gentle", "trip": {"stops_per_day": 2}, "travel_max_min": 60}
    rec = {"key": "x-1", "segment": "x", "status": 201, "secs": 1.0, "swipes": {}, "rated": [], "gate": {"G11": 1, "G11x": 2},
           "appeal": {c: 0.0 for c in READY},
           "days": [{"date": "2026-12-04", "part": "plan", "stops": [
               {"id": READY[0], "arrive": "10:00", "depart": "11:00", "travel_min": 50},
               {"id": f"lunch@{READY[0]}", "arrive": "12:00", "depart": "12:45", "travel_min": 5},
               {"id": f"{READY[1]}#lunch", "arrive": "13:00", "depart": "14:00", "travel_min": 40}]}]}
    assert pb.score(rec, t, seg | {"trip": seg["trip"] | {"day_start": "10:00", "day_end": "16:00"}}, {}, {"gentle": 60},
                    answered=set())["days_short"] is None                                        # a run with no stop keys
    for st, rest in zip(rec["days"][0]["stops"], (False, False, False)):
        st |= {"key": st["id"], "rest": rest}
    seg["trip"] |= {"day_start": "10:00", "day_end": "16:00"}
    s = pb.score(rec, t, seg, {}, {"gentle": 60}, answered={READY[0]})
    assert s["n_places"] == 2 and s["exp_mean"] == 3.0 and (s["great"], s["poor"]) == (1, 1)      # the meal slot isn't a place
    assert (s["great_day"], s["poor_day"], s["places_day"], s["peak"]) == (1.0, 1.0, 2.0, 5.0)    # per day, and the best
    # two places a day asked (lunch is extra on a trip day); the food card planned as the lunch is not a main place
    assert (s["asked"], s["n_main"], s["days_short"]) == (2, 1, 1)
    rec["days"][0]["stops"].append({"id": READY[2], "key": READY[2], "rest": True, "arrive": "14:10", "depart": "14:40",
                                    "travel_min": 0})
    assert pb.score(rec, t, seg, {}, {"gentle": 60}, answered=set())["n_main"] == 1                # nor is a seated rest
    rec["days"][0]["stops"][-1]["rest"] = False
    assert pb.score(rec, t, seg, {}, {"gentle": 60}, answered=set())["days_short"] == 0
    rec["days"][0]["stops"].pop()
    assert s["travel_min"] == 95 and s["days_over_target"] == 1 and s["days_over_own_limit"] == 1
    assert (s["must_go_planned"], s["must_go"]) == (1, 1) and s["gate_fails"] == 1                # G11x is listed, not counted
    assert s["new_ndcg10"] != s["ndcg10"] or s["ndcg10"] is not None                              # the answered card left out


def _rec(key, seg, days):
    """A hand-made run record: a status, the stops of each day, and a flat appeal over every ready card."""
    return {"key": key, "segment": seg, "status": 201, "secs": 1.0, "swipes": {}, "rated": [], "trip": {},
            "appeal": {c: 0.0 for c in READY}, "days": days}


def _day(date, *stops, part="plan"):
    return {"date": date, "part": part, "stops": [{"id": i, "arrive": a, "depart": d, "travel_min": 10} for i, a, d in stops]}


def test_free_end_min_counts_each_day_from_its_last_stop_to_the_days_end_and_floors_at_zero():
    """m403 (Batch 22): one day ends 30 minutes early and one runs past the day's end; the late day counts as none,
    not as a debt, so the traveller's average is 15."""
    t = {"key": "x-1", "segment": "x", "truth": {c: 3 for c in READY}, "must_go": []}
    seg = {"activity": "gentle", "trip": {"stops_per_day": 2, "day_start": "10:00", "day_end": "18:00"}}
    rec = _rec("x-1", "x", [
        _day("2026-12-04", (READY[0], "10:00", "12:00"), part="before"),
        _day("2026-12-04", (READY[1], "14:00", "17:30")),                      # the later part of the day sets the end
        _day("2026-12-05", (READY[0], "10:00", "18:20"))])                     # runs 20 minutes past the end
    s = pb.score(rec, t, seg, {}, {"gentle": 60}, answered=set())
    assert s["free_end_min"] == pytest.approx(15.0)
    assert pb.MID["free_end_min"] == 15.0 and "free_end_min" in pb.LABEL


def test_added_dropped_compares_sets_of_cards_and_leaves_the_slots_out():
    truth = {READY[0]: 5, READY[1]: 4, READY[2]: 2, READY[3]: 1}
    a = _rec("x-1", "x", [_day("2026-12-04", (READY[0], "10:00", "11:00"), (f"lunch@{READY[0]}", "12:00", "13:00"),
                               (READY[1], "14:00", "15:00"))])
    b = _rec("x-1", "x", [_day("2026-12-04", (READY[1], "10:00", "11:00"), (f"{READY[2]}#lunch", "12:00", "13:00"),
                               ("lunch@elsewhere", "13:00", "14:00"), (READY[3], "14:00", "15:00"))])
    r = pb.added_dropped(a, b, truth)
    assert r == {"added": [2, 1], "dropped": [5], "kept": [4]}       # the "#lunch" card is its card; the slot isn't
    assert pb.added_dropped(a, a, truth) == {"added": [], "dropped": [], "kept": [5, 4]}


def test_the_report_has_the_day_feel_and_added_dropped_sections_and_no_nan_in_them(tmp_path):
    people, segs = pb.load_panel()
    two = people[:2]
    man = {"experiments": "none", "no_answers": False, "answer_noise": 0.0, "commit": "x", "dirty": False,
           "panel_inputs": "test", "evaluation_date": "2026-12-04", "ortools": "0", "cpus": 1, "wall_s": 1,
           "capped_searches": 0}
    files = []
    for arm, ids in (("base", (READY[0], READY[1])), ("more", (READY[1], READY[2]))):
        recs = [_rec(t["key"], t["segment"], [_day("2026-12-04", (ids[0], "10:00", "11:00"), (ids[1], "12:00", "13:30"))])
                for t in two]
        f = tmp_path / f"{arm}.json"
        f.write_text(json.dumps({"manifest": man | {"arm": arm}, "travellers": recs}), encoding="utf-8")
        files.append(f)
    out = tmp_path / "report.md"
    pb.report(files, out)
    text = out.read_text(encoding="utf-8")
    heads = ("## By day feel", "## What each arm adds and drops, against `base`")
    for h in heads:
        assert h in text
    assert text.index(heads[0]) < text.index("## Each arm against `base`") < text.index(heads[1])
    assert "Minutes left at the end of the day" in text
    new = text[text.index(heads[0]):text.index("## Each arm against")] + text[text.index(heads[1]):text.index("## By scenario")]
    assert "nan" not in new.lower()
    assert "–" in new                                                      # a day feel with no traveller prints a dash
