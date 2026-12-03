"""m389 (Batch 18): the per-traveller benchmark report (brain/scripts/traveller_report.py) on made-up run files."""

import gzip
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("traveller_report",
                                              Path(__file__).parents[1] / "scripts" / "traveller_report.py")
tr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tr)


def _day(stops, own, places, **kw):
    d = {"date": kw.pop("date", "2026-12-04"), "stops": stops, "own_value": own, "places": places,
         "utility": kw.pop("utility", 0.5), "travel_min": kw.pop("travel", 60), "left_at_end_min": kw.pop("left", 30),
         "discoveries": kw.pop("disc", [])}
    if "money" in kw:
        d["money_gbp"] = kw.pop("money")
    d.update(kw)
    return d


def _row(key, rep, days, fails=None):
    return {"key": key, "repeat": rep, "days": days, "fails": fails or {}}


def _baseline(rep):
    own_cat = (0.50, 0.52)[rep]
    return [
        _row("ann", rep, [_day(["m_a1", "lunch@m_a1", "m_a2"], 0.0, 2, money=10.0)], {"G11": 1}),
        _row("bob", rep, [_day(["m_b1", "m_b2"], 1.0, 2, money=10.0)]),
        _row("cat", rep, [_day(["m_c1"], own_cat, 1, money=5.0)]),
        _row("dan", rep, [_day(["m_d1", "m_d2"], 0.0, 2, money=5.0)]),
        _row("eve", rep, [_day(["m_e1"], 0.0, 1, money=5.0)]),
        _row("priya+history_day", rep, [_day(["m_p1"], 9.0, 1, money=5.0)]),   # not a gate traveller
    ]


def _config_b(rep):
    tb = {"minutes": 95, "target": 60, "hard_max": 80, "over_target_min": 35, "to_loved_min": 0,
          "to_must_go_min": 0, "exception": False, "hard_violation": True}
    bob = _day([], 0.6, 4, stops_detail=[
        {"id": "m_b1", "rateable": True, "predicted": 0.2, "travel_min": 10},
        {"id": "m_b3", "rateable": True, "predicted": -0.5, "travel_min": 12},      # chance of Good 0.56: weak
        {"id": "m_b4", "rateable": True, "match_class": "poor_match"},             # weak by its class
        {"id": "m_b5", "rateable": True},                                           # nothing known
        {"id": "dinner@m_b5", "rateable": False}])
    bob["stops"] = [s["id"] for s in bob["stops_detail"]]
    return [
        _row("ann", rep, [_day(["m_a1", "lunch@m_a1", "m_a2"], 0.5, 2, money=12.0, travel_budget=tb)], {"G11": 1}),
        _row("bob", rep, [bob]),                                                    # no money field: n/a
        _row("cat", rep, [_day(["m_c1"], (0.45, 0.60)[rep], 1, money=5.0)]),
        _row("dan", rep, [_day(["m_d1", "m_d2", "m_d3", "m_d4"], -0.2, 4, money=9.0,
                               pred=[["m_d1", 0.3, True, 5], ["m_d2", 0.1, True, 5], ["m_d3", 0.9, True, 5],
                                     ["m_d4", -0.4, True, 5]])], {"G12": 1}),
        _row("eve", rep, [_day(["m_e1"], (0.2, 1.4)[rep], 1, money=5.0)]),         # a big change, a big spread
        _row("priya+history_day", rep, [_day(["m_p1"], -9.0, 1, money=5.0)]),
    ]


def _files(tmp_path):
    a = tmp_path / "bundle-a.json.gz"
    with gzip.open(a, "wt") as f:   # a bundle: two runs in one file, told apart by `repeat`
        json.dump({"commit": ["abc1234"], "experiments": [], "rows": _baseline(0) + _baseline(1)}, f)
    for rep in (0, 1):              # per-run files, as bench_quality.py writes them (each repeat 0)
        rows = [{**r, "repeat": 0} for r in _config_b(rep)]
        (tmp_path / f"bench-t-b-r{rep + 1}.json").write_text(json.dumps(
            {"commit": "def5678", "experiments": ["x"], "repeat": 1, "rows": rows}))
    return a


def test_runs_load_from_bundles_and_per_run_files(tmp_path):
    a = _files(tmp_path)
    assert len(tr.load_runs([str(a)])) == 2
    runs = tr.load_runs([str(tmp_path / "bench-t-b-r*.json")])
    assert len(runs) == 2 and {r["file"] for r in runs} == {"bench-t-b-r1.json", "bench-t-b-r2.json"}


def test_each_traveller_gets_a_verdict_and_the_total_is_not_enough(tmp_path):
    a = _files(tmp_path)
    configs = [("A", tr.load_runs([str(a)])), ("B", tr.load_runs([str(tmp_path / "bench-t-b-r*.json")]))]
    rep = tr.build(configs, "A", targets={})
    t = rep["configs"]["B"]["trav"]
    assert "priya+history_day" not in t                       # only the gate's travellers
    assert t["ann"]["vs"]["verdict"] == "improved" and t["ann"]["vs"]["agree"]
    assert t["bob"]["vs"]["verdict"] == "worse"
    assert t["cat"]["vs"]["verdict"] == "unchanged"            # +0.015, inside 0.10 a day
    # +0.80 on average, but the two runs disagree by 1.2: inside two standard errors, so not called a change
    assert t["eve"]["vs"]["verdict"] == "unchanged" and t["eve"]["vs"]["thr"] > 0.8
    # worse by own value, better once free time is valued at the floor: the verdict depends on that value
    assert t["dan"]["vs"]["verdict"] == "worse" and t["dan"]["vs"]["zero_dependent"]
    assert abs(t["dan"]["vs"]["delta_floor"] - (-0.2 - rep["floor"] * 2)) < 1e-9
    assert t["bob"]["vs"]["zero_dependent"]                    # −0.40 with two more places: +1.10 at the floor


def test_added_places_weak_matches_budgets_and_missing_fields(tmp_path):
    a = _files(tmp_path)
    configs = [("A", tr.load_runs([str(a)])), ("B", tr.load_runs([str(tmp_path / "bench-t-b-r*.json")]))]
    rep = tr.build(configs, "A", targets={})
    t = rep["configs"]["B"]["trav"]
    added = {x["id"]: x for x in t["bob"]["added"]}
    assert set(added) == {"m_b3", "m_b4", "m_b5"}              # m_b1 was already there; dinner isn't a place
    assert added["m_b3"]["weak"] and 0.5 < added["m_b3"]["p_good"] < tr.STRONG_P
    assert added["m_b4"]["weak"] and added["m_b4"]["cls"] == "poor_match"
    assert added["m_b5"]["weak"] is None                       # unknown, never guessed
    assert {x["id"] for x in t["dan"]["added"]} == {"m_d3", "m_d4"}
    assert [x["weak"] for x in sorted(t["dan"]["added"], key=lambda x: x["id"])] == [False, True]
    assert t["ann"]["hard"][0] == 1 and t["ann"]["over_min"][0] == 35      # the day's travel_budget record
    assert t["bob"]["d"]["money"] is None                      # B's file has no money for bob
    assert t["ann"]["d"]["money"] == 2.0
    text = tr.markdown(rep)
    assert "| Improved / unchanged / worse | — | 1 / 2 / 2 (2 zero-dependent) |" in text
    assert "Worst individual change | — | bob -0.40 (runs agree)" in text
    assert "3 weak of 5 added (1 unknown: no per-stop prediction)" in text
    assert "G12 (route defects) per run | 0, 0 | 1, 1" in text


def test_utilities_fill_chances_of_good_where_the_files_have_none(tmp_path):
    a = _files(tmp_path)
    configs = [("A", tr.load_runs([str(a)])), ("B", tr.load_runs([str(tmp_path / "bench-t-b-r*.json")]))]
    util = {"floor": -0.75, "scale": 1.0, "u": {"bob": {"2026-12-04": {"m_b5": 0.5}}}}
    rep = tr.build(configs, "A", util=util, targets={})
    added = {x["id"]: x for x in rep["configs"]["B"]["trav"]["bob"]["added"]}
    assert added["m_b5"]["weak"] is False and abs(added["m_b5"]["p_good"] - 1 / (1 + 2.718281828 ** -1.25)) < 1e-6
