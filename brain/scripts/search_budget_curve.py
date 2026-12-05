"""m401 (Batch 21): calibrate the deterministic search budget (`solutions_per_s`, planner.py) against the wall clock.

Every routing solve of the gate's travellers (scripts/london_gate.py) is solved again on the same model at several
solution limits, and finally once as production does (the wall-clock limit alone), whose answer is the one the trip
goes on with, so the trips are planned as in production. The objective is the solver's own cost (lower is better).

    python scripts/search_budget_curve.py [--out rows.json] [--only key,key]

An evaluation tool: it changes nothing in the planner and production's wall-clock limit is untouched."""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from fastapi.testclient import TestClient  # noqa: E402
from ortools.constraint_solver import pywrapcp  # noqa: E402

import london_gate as gate  # noqa: E402
from brain import experiments as xp  # noqa: E402
from brain.api import create_app  # noqa: E402
from brain.config import DATA_DIR, Settings  # noqa: E402

RATES = (25, 50, 100, 200, 400, 1000)
CAP_MS = 30_000
HUGE = 2 ** 62


def _secs(params) -> float:
    return params.time_limit.seconds + params.time_limit.nanos / 1e9


def _copy(params):
    q = pywrapcp.DefaultRoutingSearchParameters()
    q.CopyFrom(params)
    return q


def instrument(rows: list, who: dict):
    """Wrap both solve entry points: each call is solved at every rate, then as production does, and that is returned."""
    originals = {n: getattr(pywrapcp.RoutingModel, n) for n in ("SolveWithParameters", "SolveFromAssignmentWithParameters")}

    def make(name):
        call = originals[name]

        def wrapped(self, *args):
            *lead, params = args
            secs, k = _secs(params), len(rows)
            for rate in RATES:
                q = _copy(params)
                q.solution_limit = max(1, round(rate * secs))
                q.time_limit.FromMilliseconds(CAP_MS)
                t0 = time.perf_counter()
                a = call(self, *lead, q)
                rows.append(dict(traveller=who["key"], solve=k, rate=rate, secs_limit=secs, wall=time.perf_counter() - t0,
                                 obj=a.ObjectiveValue() if a else None))
            q = _copy(params)
            q.solution_limit = HUGE
            t0 = time.perf_counter()
            a = call(self, *lead, q)
            rows.append(dict(traveller=who["key"], solve=k, rate="wall", secs_limit=secs,
                             wall=time.perf_counter() - t0, obj=a.ObjectiveValue() if a else None))
            return a
        return wrapped

    for n in originals:
        setattr(pywrapcp.RoutingModel, n, make(n))
    return originals


def run(only: set[str] | None) -> list[dict]:
    rows: list[dict] = []
    who = {"key": ""}
    originals = instrument(rows, who)
    try:
        settings = Settings(today=gate.ex.START, database_url=f"sqlite:///{tempfile.mkdtemp()}/c.db", data_dir=DATA_DIR,
                            admin_token="x", alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S,
                            planner_experiments=xp.parse("dev_candidate"))
        with TestClient(create_app(settings)) as c:
            for p in gate.travellers():
                if only and p["key"] not in only:
                    continue
                who["key"] = p["key"]
                r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
                    "version": "2026-09", "research": True, "ai_processing": False}})
                h = {"Authorization": f"Bearer {r.json()['token']}"}
                c.put("/v1/me/profile", headers=h, json=p["profile"])
                c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                out = c.post("/v1/me/trips/days", headers=h, json={"start_date": gate.ex.START.isoformat(), **p["trip"]})
                print(f"{p['key']}: {out.status_code}, {len({x['solve'] for x in rows if x['traveller'] == p['key']})} solves",
                      flush=True)
    finally:
        for n, f in originals.items():
            setattr(pywrapcp.RoutingModel, n, f)
    return rows


def table(rows: list[dict]) -> str:
    wall = {(r["traveller"], r["solve"]): r["obj"] for r in rows if r["rate"] == "wall"}
    lines = ["| rate (solutions/s) | solves | share no worse than wall | mean gap | worst gap | median s | total s |",
             "|---|---|---|---|---|---|---|"]
    for rate in RATES:
        rs = [r for r in rows if r["rate"] == rate and wall.get((r["traveller"], r["solve"])) is not None]
        both = [r for r in rs if r["obj"] is not None]
        gaps = [(r["obj"] - wall[(r["traveller"], r["solve"])]) / max(1, abs(wall[(r["traveller"], r["solve"])]))
                for r in both]
        # a rate that finds nothing where the wall clock found a plan counts as worse, with the gap left out
        ok = sum(g <= 0 for g in gaps)
        lines.append(f"| {rate} | {len(rs)} | {ok / max(1, len(rs)):.1%} | {statistics.fmean(gaps) if gaps else float("nan"):+.6f} "
                     f"| {max(gaps, default=float("nan")):+.6f} | {statistics.median(r['wall'] for r in rs):.3f} "
                     f"| {sum(r['wall'] for r in rs):.1f} |")
    w = [r for r in rows if r["rate"] == "wall"]
    lines.append(f"| wall clock | {len(w)} | - | - | - | {statistics.median(r['wall'] for r in w):.3f} "
                 f"| {sum(r['wall'] for r in w):.1f} |")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(tempfile.gettempdir()) / "search_budget_curve.json"))
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    data = run({k for k in a.only.split(",") if k} or None)
    Path(a.out).write_text(json.dumps(data))
    print(f"rows: {len(data)} -> {a.out}\n")
    print(table(data))
