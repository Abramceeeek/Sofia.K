"""Solver time against plan quality and latency, on the London gate's travellers (batch 11, m371).

Usage:
  python scripts/solver_budget_bench.py run --budget 1.0 --repeat 3 --out FILE.json   # a fixed budget, no escalation
  python scripts/solver_budget_bench.py run --adaptive --repeat 3 --out FILE.json     # the app's own setting (m372)
  python scripts/solver_budget_bench.py run --adaptive --probe --repeat 2 --out FILE.json   # escalate every stretch
                                                                                            # with excess (measurement)
  python scripts/solver_budget_bench.py report FILE.json [FILE.json ...] --out FILE.md

Every gate traveller's trip is planned through the real API (`POST /v1/me/trips/days`), in a fresh app each repeat,
with identical inputs and data. For each request it records:
- the end-to-end latency (the whole request, not just the solver);
- every solver call (`planner.plan_day`): candidates, constraints, time budget and actual runtime;
- the gate's checks for that traveller, and each day's quality (places, the person's own predicted utility, the time
  left at the end);
- with the adaptive search (m372), each stretch's record from `brain.searchtime`: its signals, steps and outcome.

Run it on a quiet machine: latency is measured, and other work skews it.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))


def predicted(app, uid: str) -> dict:
    """Each stop's predicted utility for the person, from the stored plans (kept with the plan, never sent)."""
    from brain import db
    import london_gate as gate
    with app.state.Session() as s:
        return {(r.date, gate.base(st["moment_id"])): float(st["predicted"])
                for r in s.query(db.Plan).filter(db.Plan.user_id == uid).all()
                for st in r.stops if st.get("predicted") is not None}


class _Records(logging.Handler):
    """The records a logger attaches under `attr` (search time, or the m376 experiments), as logged."""
    def __init__(self, attr: str = "searchtime") -> None:
        super().__init__(logging.INFO)
        self.attr = attr
        self.items: list[dict] = []

    def emit(self, record: logging.LogRecord) -> None:
        if hasattr(record, self.attr):
            self.items.append(getattr(record, self.attr))


REST_WORDS = ("Resting", "Calm", "Quiet")


def day_quality(stops: list[dict], cards: dict, loved: set[str]) -> dict:
    """m376: what a day is like beyond the gate's checks: diversity, history stops, the longest run of activity
    without a break (the gate's own rule: a meal, a food or restful stop, or a gap of 20 min or more ends it), and
    free time between stops."""
    def m(x):
        h, mm = x.split(":")
        return int(h) * 60 + int(mm)
    real = [s for s in stops if s.get("rateable")]
    hist = sum(1 for s in real if (c := cards.get(s["moment_id"].split("#")[0])) and (c.tag("history_culture") or 0) >= 2)   # D127 counts tag 2 (candidate_for)
    run, longest, gaps = 0, 0, []
    for i, s in enumerate(stops):
        gap = 0
        if i:
            gap = m(s["arrive"]) - m(stops[i - 1]["depart"]) - int(s.get("travel_min") or 0)
            gaps.append(max(0, gap))
        base = s["moment_id"].split("#")[0]
        food = s.get("lunch") or base.startswith(("lunch@", "dinner@")) or s.get("cost_kind") == "food"
        if gap >= 20 or food or s.get("mine") or (s.get("feel_word") in REST_WORDS):
            run = 0
            if food or s.get("mine") or s.get("feel_word") in REST_WORDS:
                continue
        run += m(s["depart"]) - m(s["arrive"]) + (int(s.get("travel_min") or 0) if run else 0)
        longest = max(longest, run)
    return {"history_stops": hist, "longest_run": longest, "free_total": sum(gaps),
            "free_longest": max(gaps, default=0), "loved": sorted({s["moment_id"].split("#")[0] for s in real} & loved)}


def run(budget: float | None, repeat: int, out: Path, probe: bool = False, experiments: str = "") -> None:
    import brain.ops as ops
    import brain.searchtime as searchtime
    import brain.planner as planner
    from fastapi.testclient import TestClient
    from brain.api import create_app
    from brain.config import Settings
    import london_gate as gate
    import london_examples as ex
    ops.LIMITS["install"] = (100000, 3600)
    searchtime.PROBE = probe
    recs = _Records()
    lg = logging.getLogger("brain.searchtime")
    lg.addHandler(recs)
    lg.setLevel(logging.INFO)
    xrecs = _Records("experiment")
    xl = logging.getLogger("brain.experiments")
    xl.addHandler(xrecs)
    xl.setLevel(logging.INFO)
    from brain.experiments import parse
    from brain.moments import load_moments
    import yaml as _yaml
    xp = parse(experiments)
    cards = {mm.id: mm for mm in load_moments(ROOT / "data" / "moments")}
    swipe_cards = {int(k): v.get("cards") or [] for k, v in _yaml.safe_load(
        (ROOT / "data" / "swipe_items.yaml").read_text())["items"].items()}
    kinds_of = {}
    try:
        from brain import dayplan as _dp
        kinds_of = _dp.load_card_kinds(ROOT / "data" / "catalogue" / "london.yaml")
    except Exception:  # noqa: BLE001
        pass
    calls: list[dict] = []
    orig = planner.plan_day

    def timed(cands, *a, **k):   # every solver call, timed, with what it was asked to solve
        t0 = time.perf_counter()
        res = orig(cands, *a, **k)
        calls.append({"candidates": len(cands), "budget_s": k.get("time_limit_s"),
                      "must": len(k.get("must_include") or ()), "min_stops": k.get("min_stops"),
                      "max_stops": k.get("max_stops"), "travel_budget": k.get("travel_budget_min"),
                      "windows": sum(len(c.windows) for c in cands),
                      "runtime_s": round(time.perf_counter() - t0, 4), "status": res.status,
                      "stops": len(res.stops)})
        return res
    planner.plan_day = timed
    import brain.dayplan as dayplan
    dayplan.plan_day = timed
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:  # noqa: BLE001
        commit = "unknown"
    rows = []
    for rep in range(repeat):
        tmp = tempfile.mkdtemp()
        # a fixed budget searches every stretch for that long, with no escalation; adaptive is the app's own setting
        kw = {"planner_adaptive": True} if budget is None else {"planner_time_limit_s": budget, "planner_adaptive": False}
        kw["planner_experiments"] = xp
        settings = Settings(database_url=f"sqlite:///{tmp}/s.db", data_dir=ROOT / "data", admin_token="x",
                            alert_webhook_url=None, **({"planner_time_limit_s": gate.TIME_LIMIT_S} | kw))
        with TestClient(create_app(settings)) as c:
            # m376: and an explicitly requested history-heavy day (only the `history` experiment reads it)
            pri = next(x for x in gate.travellers() if x["key"] == "priya")
            for p in gate.travellers() + [{**pri, "key": "priya+history_day",
                                           "trip": {**pri["trip"], "history_day": True}}]:
                r = c.post("/v1/installs", json={"channel": "stranger", "src": "solver-bench",
                                                 "consent": {"version": "2026-09", "research": True,
                                                             "ai_processing": False}})
                h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
                c.put("/v1/me/profile", headers=h, json=p["profile"])
                c.post("/v1/me/swipes", headers=h,
                       json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                calls.clear()
                recs.items.clear()
                xrecs.items.clear()
                loved = {c for i, rr in p["swipes"].items() if rr == "loved" for c in swipe_cards.get(int(i), [])}
                t0 = time.perf_counter()
                trip = c.post("/v1/me/trips/days", headers=h,
                              json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
                wall = time.perf_counter() - t0
                f = gate.check(p, trip, gate.chances(c.app, uid))
                pred = predicted(c.app, uid)
                days = []
                for d in trip["days"]:
                    pl = d.get("plan") or {}
                    stops = pl.get("stops") or []
                    end = max((gate.mins(s["depart"]) for s in stops), default=None)
                    days.append({"date": d["date"], "places": sum(1 for s in stops if s.get("rateable")),
                                 "utility": round(sum(pred.get((d["date"], gate.base(s["moment_id"])), 0.0)
                                                      for s in stops if s.get("rateable")), 3),
                                 "left_at_end_min": (gate.mins(p["trip"]["day_end"]) - end) if end else None,
                                 "stops": [gate.base(s["moment_id"]) for s in stops],
                                 "kinds": len({kinds_of.get(gate.base(s["moment_id"]), "?") for s in stops
                                               if s.get("rateable")}),
                                 **day_quality(stops, cards, loved)})
                rows.append({"repeat": rep, "key": p["key"], "wall_s": round(wall, 3), "calls": list(calls),
                             "fails": {g: len(v) for g, v in f.items() if g in gate.GATES},
                             "fail_text": {g: list(v) for g, v in f.items() if g in gate.GATES and v},
                             "stretches": list(recs.items), "experiments": list(xrecs.items), "days": days,
                             "loved_any": bool(loved), "loved_planned": sorted({x for d in days for x in d["loved"]})})
    out.write_text(json.dumps({"commit": commit, "budget_s": budget, "adaptive": budget is None, "probe": probe,
                               "experiments": sorted(xp),
                               "repeat": repeat, "rows": rows}, indent=1))
    print(f"{len(rows)} trips at {'adaptive' if budget is None else budget} s{' (probe)' if probe else ''}: {out}")


def report(files: list[Path], out: Path) -> None:
    runs = [json.loads(f.read_text()) for f in files]
    L = ["# Solver time against quality and latency (the London gate's travellers)", "",
         f"Generated by `brain/scripts/solver_budget_bench.py` at `{runs[0]['commit']}`. Each budget plans every "
         "gate traveller's trip through the real API, repeated in a fresh app each time, with identical inputs. "
         "Latency is the whole request, end to end.", "",
         "| Budget | Trips | Latency per trip: median / p95 (s) | Solver calls per trip | Solver time per trip (s) | "
         "Gate failures (all checks), mean per repeat | G2b | G11 | G12 | Mean places a day | Mean utility a day | "
         "Same stops in every repeat |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in runs:
        rows = r["rows"]
        wall = [x["wall_s"] for x in rows]
        reps = max(x["repeat"] for x in rows) + 1
        per = lambda g: sum(x["fails"].get(g, 0) for x in rows) / reps  # noqa: E731
        tot = sum(sum(x["fails"].values()) for x in rows) / reps
        places = np.mean([d["places"] for x in rows for d in x["days"]])
        util = np.mean([d["utility"] for x in rows for d in x["days"]])
        stable = _stability(rows)
        label = "adaptive" if r["adaptive"] else f"{r['budget_s']:.1f} s"
        L.append(f"| {label} | {len(rows)} | {np.median(wall):.1f} / {np.percentile(wall, 95):.1f} | "
                 f"{np.mean([len(x['calls']) for x in rows]):.1f} | "
                 f"{np.mean([sum(c['runtime_s'] for c in x['calls']) for x in rows]):.1f} | {tot:.1f} | {per('G2b'):.1f} | "
                 f"{per('G11'):.1f} | {per('G12'):.1f} | {places:.2f} | {util:.2f} | {stable} |")
    L += ["", "**By traveller** (gate failures per repeat, all checks; latency median s):", "",
          "| Traveller | " + " | ".join("adaptive" if r["adaptive"] else f"{r['budget_s']:.1f} s" for r in runs) + " |",
          "|---|" + "---|" * len(runs)]
    keys = list(dict.fromkeys(x["key"] for x in runs[0]["rows"]))
    for k in keys:
        cells = []
        for r in runs:
            xs = [x for x in r["rows"] if x["key"] == k]
            reps = len(xs)
            cells.append(f"{sum(sum(x['fails'].values()) for x in xs) / reps:.1f} fails · "
                         f"{np.median([x['wall_s'] for x in xs]):.1f} s")
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L += ["", "**Solver calls** (each `plan_day`): candidates and budget against the runtime actually used:", "",
          "| Budget | Calls | Candidates: median / max | Runtime: median / p95 / max (s) | Calls that used ≥ 90% of their budget |",
          "|---|---|---|---|---|"]
    for r in runs:
        cs = [c for x in r["rows"] for c in x["calls"]]
        rt = [c["runtime_s"] for c in cs]
        full = sum(1 for c in cs if c["budget_s"] and c["runtime_s"] >= 0.9 * c["budget_s"])
        label = "adaptive" if r["adaptive"] else f"{r['budget_s']:.1f} s"
        L.append(f"| {label} | {len(cs)} | {np.median([c['candidates'] for c in cs]):.0f} / "
                 f"{max(c['candidates'] for c in cs)} | {np.median(rt):.2f} / {np.percentile(rt, 95):.2f} / {max(rt):.2f} | "
                 f"{full} ({full / max(1, len(cs)):.0%}) |")
    out.write_text("\n".join(L) + "\n")
    print(f"written {out}")


def _load(f: Path) -> dict:
    """A run file, plain or gzipped (validation/*/data/*.json.gz), as {commit, experiments, rows}."""
    import gzip
    raw = gzip.open(f, "rt").read() if f.suffix == ".gz" else f.read_text()
    d = json.loads(raw)
    return d if isinstance(d, dict) else {"commit": "?", "rows": d}


def compare(files: list[Path], out: Path, gate_only: bool = False) -> None:
    """m376: the experiment configurations side by side (the same travellers, dates and inputs; 3 repeats each)."""
    runs = [_load(f) for f in files]
    if gate_only:   # m378: the same eight travellers in every run (Batch 13 added a ninth, the history-heavy request)
        import london_gate as gate
        keys = {t["key"] for t in gate.travellers()}
        runs = [{**r, "rows": [x for x in r["rows"] if x["key"] in keys]} for r in runs]
    from brain.config import DATA_DIR
    from brain.dayplan import feel_word
    from brain.moments import load_moments
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}

    def breaks(d):   # meals, and places to rest (Resting, Calm), from the day's stop ids
        ids = [i.split("#")[0] for i in d.get("stops", [])]
        meals = sum(1 for i in ids if i.startswith(("lunch@", "dinner@")) or (i in cards and (
            cards[i].cost_kind == "food" or cards[i].meal)))
        rest = sum(1 for i in ids if i in cards and feel_word(cards[i]) in ("Resting", "Calm"))
        return meals, rest

    def name(r):
        return f"{'+'.join(r.get('experiments') or []) or 'A: current planner'} @ {r['commit'][:7]}"
    L = [f"# Planner experiments{' on the gate’s eight travellers' if gate_only else ''} (batch 13, m376; batch 14, m378)", "",
         f"Generated by `brain/scripts/solver_budget_bench.py compare`. "
         f"{'The gate’s eight travellers only (`--gate-only`)' if gate_only else 'Every gate traveller, plus Priya and Dan asking for a history-heavy day'}, "
         "through the real API at a fixed 1 s search; 3 repeats per configuration in a fresh "
         "app each, identical inputs. The gate's own checks score each trip. Commit: "
         f"{', '.join(sorted({r['commit'] for r in runs}))}.", "",
         "| Configuration | Latency median / p95 (s) | Gate failures per repeat (the gate's 8 travellers) | G2b | G11 | "
         "G12 | Others | Predicted utility a day | Loved place planned | Kinds a day | Breaks a day (meals; rest places) | "
         "Longest run without a break (mean; days over 180 min) | Free time a day (total; longest gap) | "
         "Same stops every repeat |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in runs:
        rows = r["rows"]
        reps = max(x["repeat"] for x in rows) + 1
        per = lambda g: sum(x["fails"].get(g, 0) for x in rows) / reps  # noqa: E731
        tot = sum(sum(x["fails"].values()) for x in rows) / reps
        days = [d for x in rows for d in x["days"]]
        lov = [x for x in rows if x.get("loved_any")]
        label = name(r)
        gate8 = sum(sum(x["fails"].values()) for x in rows if x["key"] != "priya+history_day") / reps
        br = [breaks(d) for d in days]
        L.append(f"| {label} | {np.median([x['wall_s'] for x in rows]):.1f} / {np.percentile([x['wall_s'] for x in rows], 95):.1f} | "
                 f"{tot:.1f} ({gate8:.1f}) | {per('G2b'):.1f} | {per('G11'):.1f} | {per('G12'):.1f} | "
                 f"{tot - per('G2b') - per('G11') - per('G12'):.1f} | {np.mean([d['utility'] for d in days]):.2f} | "
                 f"{sum(1 for x in lov if x['loved_planned'])}/{len(lov)} | {np.mean([d.get('kinds', 0) for d in days]):.2f} | "
                 f"{np.mean([b[0] for b in br]):.2f}; {np.mean([b[1] for b in br]):.2f} | "
                 f"{np.mean([d.get('longest_run', 0) for d in days]):.0f}; {sum(1 for d in days if d.get('longest_run', 0) > 180)} | "
                 f"{np.mean([d.get('free_total', 0) for d in days]):.0f}; {np.mean([d.get('free_longest', 0) for d in days]):.0f} | "
                 f"{_stability(rows)} |")
    keys = list(dict.fromkeys(x["key"] for x in runs[0]["rows"]))
    L += ["", "**By traveller** (gate failures per repeat · predicted utility over the trip, mean):", "",
          "| Traveller | " + " | ".join(name(r) for r in runs) + " |",
          "|---|" + "---|" * len(runs)]
    for k in keys:
        cells = []
        for r in runs:
            xs = [x for x in r["rows"] if x["key"] == k]
            cells.append(f"{sum(sum(x['fails'].values()) for x in xs) / len(xs):.1f} · "
                         f"{np.mean([sum(d['utility'] for d in x['days']) for x in xs]):.2f}")
        L.append(f"| {k} | " + " | ".join(cells) + " |")
    L += ["", "**History stops a day** (Priya and Dan; the history-heavy request):", ""]
    for r in runs:
        h = {k: [d.get("history_stops", 0) for x in r["rows"] if x["key"] == k for d in x["days"]]
             for k in ("priya", "priya+history_day")}
        L.append(f"- {name(r)}: " + "; ".join(
            f"{k} {np.mean(v):.1f} (max {max(v)})" for k, v in h.items() if v))
    L += ["", "**What the experiments did** (logged, per repeat):", ""]
    for r in runs:
        ev = [e for x in r["rows"] for e in x.get("experiments", [])]
        if ev:
            from collections import Counter
            c = Counter((e["rule"], bool(e.get("anchored", e.get("kept")))) for e in ev)
            L.append(f"- {name(r)}: " + "; ".join(
                f"{rule} {'applied' if ok else 'not applied'} {n / (max(x['repeat'] for x in r['rows']) + 1):.1f}"
                for (rule, ok), n in sorted(c.items())))
    out.write_text("\n".join(L) + "\n")
    print(f"written {out}")


def _stability(rows: list[dict]) -> str:
    """How often a traveller's day had the same stops in every repeat (solver noise at that budget)."""
    by: dict = {}
    for x in rows:
        for d in x["days"]:
            by.setdefault((x["key"], d["date"]), []).append(tuple(d["stops"]))
    same = sum(1 for v in by.values() if len(set(v)) == 1)
    return f"{same} of {len(by)} days"


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--budget", type=float)
    g.add_argument("--adaptive", action="store_true", help="the app's own setting (adaptive search)")
    r.add_argument("--probe", action="store_true", help="with --adaptive: escalate every stretch with excess")
    r.add_argument("--experiments", default="", help="m376: planner experiments, e.g. anchor,history,recovery")
    r.add_argument("--repeat", type=int, default=3)
    r.add_argument("--out", required=True)
    p = sub.add_parser("report")
    p.add_argument("files", nargs="+")
    p.add_argument("--out", required=True)
    cp = sub.add_parser("compare")
    cp.add_argument("files", nargs="+")
    cp.add_argument("--out", required=True)
    cp.add_argument("--gate-only", action="store_true",
                    help="m378: the gate's own eight travellers only (leaves out the history-heavy request)")
    a = ap.parse_args()
    if a.cmd == "run":
        run(None if a.adaptive else a.budget, a.repeat, Path(a.out), probe=a.probe, experiments=a.experiments)
    elif a.cmd == "compare":
        compare([Path(f) for f in a.files], Path(a.out), gate_only=a.gate_only)
    else:
        report([Path(f) for f in a.files], Path(a.out))


if __name__ == "__main__":
    main()
