"""Why do the London gate's remaining days fail? (batch 16, m382)

Abram: "classify every failing day by cause … Then test each cause separately." "Do not increase the global search
time." This script never changes the planner: it plans the gate's travellers through the real API, as the gate does,
and adds two counterfactual runs that isolate a cause each:

- **a longer search** (`--time-limit 4`): a day that passes at 4 s but fails at production's 1 s is a search-budget
  failure (the solver stopped before finding the better plan that exists);
- **utility-blind** (`--mode blind`): every candidate gets the same utility, so the solver keeps the day's shape (its
  places, meals, must-do stops, opening hours, start point and rules) but chooses only by journey cost and time. If
  even that day is over the travel budget, the cause is structural (the start point, a must-do stop, meals or opening
  hours); if it fits, the person's plan trades travel for places they like more. A Balanced or Full day that ends
  early even utility-blind has no open, reachable place left; one that fills up utility-blind has places the
  person's model rates too weak to add.

`run` writes the raw trips and failures to JSON (scratch); `report` classifies every failing day.

Usage (from brain/):
  python scripts/gate_diagnose.py run --runs 3 --time-limit 1 --out S/diag-1s.json
  python scripts/gate_diagnose.py run --runs 2 --time-limit 4 --out S/diag-4s.json
  python scripts/gate_diagnose.py run --runs 1 --time-limit 4 --mode blind --out S/diag-blind.json
  python scripts/gate_diagnose.py report S/diag-1s.json S/diag-4s.json S/diag-blind.json --out ../validation/...md
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

BLIND_UTILITY = 3.0   # the same for every candidate in a utility-blind run: high enough that no place is dropped as weak
CAUSE_GATES = ("G2b", "G11", "G12")


def run(runs: int, time_limit: float, mode: str, experiments: str | None) -> dict:
    import brain.dayplan as dayplan
    import brain.ops as ops
    import london_examples as ex
    import london_gate as gate
    from fastapi.testclient import TestClient
    from brain.api import create_app
    from brain.config import Settings
    from brain.experiments import parse

    if mode == "blind":   # every candidate alike: the solver chooses by journey and time only
        real = dayplan.plan_day

        def blind(cands, *a, **kw):
            return real([replace(c, utility=BLIND_UTILITY) for c in cands], *a, **kw)
        dayplan.plan_day = blind
    ops.LIMITS["install"] = (100000, 3600)
    gate.TIME_LIMIT_S = time_limit
    out = {"time_limit": time_limit, "mode": mode, "experiments": experiments, "built_from": ex.built_from(),
           "runs": []}
    for _ in range(runs):
        tmp = tempfile.mkdtemp()
        s = Settings(today=ex.START, database_url=f"sqlite:///{tmp}/d.db", data_dir=gate.DATA_DIR, admin_token="x",
                     alert_webhook_url=None, planner_time_limit_s=time_limit,
                     planner_experiments=parse(experiments) if experiments else frozenset())
        rows = {}
        with TestClient(create_app(s)) as c:
            for p in gate.travellers():
                r = c.post("/v1/installs", json={"channel": "stranger", "src": "diag", "consent": {
                    "version": "2026-09", "research": True, "ai_processing": False}})
                h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
                c.put("/v1/me/profile", headers=h, json=p["profile"])
                c.post("/v1/me/swipes", headers=h,
                       json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                trip = c.post("/v1/me/trips/days", headers=h,
                              json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
                f = gate.check(p, trip, gate.chances(c.app, uid))
                q = f.pop("_q")
                f.pop("_free", None)
                rows[p["key"]] = {
                    "activity": p["profile"].get("activity"), "feel": p["trip"].get("day_feel") or "balanced",
                    "budget": gate.TRAVEL_BUDGET.get(p["profile"].get("activity"), 90),
                    "fails": {g: v for g, v in f.items() if g in gate.GATES and v},
                    "travel": q["travel"],
                    "days": [{"date": d["date"], "plan": d.get("plan"), "window": d.get("window"),
                              "day_feel": d.get("day_feel")} for d in trip["days"]],
                }
        out["runs"].append(rows)
    return out


def _day_fails(rows: dict, key: str, date: str) -> dict[str, list[str]]:
    return {g: [x for x in v if x.startswith(date)] for g, v in rows[key]["fails"].items()
            if any(x.startswith(date) for x in v)}


def _stops(rows: dict, key: str, date: str) -> list[dict]:
    d = next((d for d in rows[key]["days"] if d["date"] == date), None)
    return ((d or {}).get("plan") or {}).get("stops") or []


def _places(stops: list[dict]) -> int:
    return sum(1 for st in stops if st.get("rateable"))


def report(files: list[str], out: str) -> None:
    import london_gate as gate
    data = [json.loads(Path(f).read_text()) for f in files]
    base = next(d for d in data if d["mode"] == "normal" and d["time_limit"] == 1)
    longer = next((d for d in data if d["mode"] == "normal" and d["time_limit"] > 1), None)
    blind = next((d for d in data if d["mode"] == "blind"), None)
    loved = {p["key"]: {c for i, r in p["swipes"].items() if r == "loved" for c in gate.ITEMS[i].get("cards") or []}
             for p in gate.travellers()}
    # every (traveller, day, gate) that fails in any production run
    seen: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for rows in base["runs"]:
        for key, r in rows.items():
            for g, items in r["fails"].items():
                if g in CAUSE_GATES:
                    for x in items:
                        seen[(key, x[:10], g)].append(x[11:])
    L = [f"# Why the London gate's days fail (batch 16, m382)", "",
         f"Generated by `brain/scripts/gate_diagnose.py` from {base['built_from']}. Classification revised after worker C's review (m382): 'search time' needs the failure in every 1 s run; a utility-blind day with more places is inconclusive. Production's search ({base['time_limit']:g} s) "
         f"{len(base['runs'])} runs" + (f"; a longer search ({longer['time_limit']:g} s, a diagnostic only) "
                                         f"{len(longer['runs'])} runs" if longer else "") +
         (f"; utility-blind ({blind['time_limit']:g} s) {len(blind['runs'])} run(s)" if blind else "") + ".", "",
         "| Traveller | Day | Gate | Fails at 1 s | Fails at 4 s | Utility-blind | What fails | Cause |",
         "|---|---|---|---|---|---|---|---|"]
    causes = defaultdict(list)
    for (key, date, g), msgs in sorted(seen.items()):
        n1 = sum(1 for rows in base["runs"] if g in _day_fails(rows, key, date))
        n4 = sum(1 for rows in longer["runs"] if g in _day_fails(rows, key, date)) if longer else None
        b = blind["runs"][0] if blind else None
        bf = g in _day_fails(b, key, date) if b else None
        detail, cause = "", ""
        r0 = base["runs"][0][key]
        # worker C's review (G2): "passes at 4 s" says the search ran out only for a failure that happens in every 1 s
        # run; one that comes and goes at 1 s is intermittent
        steady = n1 == len(base["runs"])
        search = n4 is not None and n4 == 0 and steady
        if g == "G11":
            t1 = [rows[key]["travel"].get(date, 0) for rows in base["runs"]]
            tb = b[key]["travel"].get(date, 0) if b else None
            st = _stops(base["runs"][0], key, date)
            first = st[0].get("travel_min", 0) if st else 0
            to_loved = sum(x.get("travel_min") or 0 for x in st if x["moment_id"].split("#")[0] in loved[key])
            lov = [x["title"][:28] for x in st if x["moment_id"].split("#")[0] in loved[key]]
            detail = (f"travel {min(t1)}–{max(t1)} min (budget {r0['budget']}, +{gate.TRAVEL_SLACK} allowed); "
                      f"utility-blind {'?' if tb is None else tb} min with "
                      f"{_places(_stops(b, key, date)) if b else '?'} places against {_places(st)}; first journey "
                      f"{first} min; journeys to loved places {to_loved} min" + (f" ({', '.join(lov)})" if lov else ""))
            nb, na = (_places(_stops(b, key, date)) if b else None), _places(st)
            if not steady:
                cause = f"intermittent: fails in {n1} of {len(base['runs'])} runs at 1 s"
            elif search:
                cause = "search time: a 4 s search finds a day within budget"
            elif tb is None:
                cause = "unknown (no utility-blind run)"
            elif nb is not None and nb > na and tb > r0["budget"] + gate.TRAVEL_SLACK:
                cause = (f"inconclusive: the utility-blind day has more places ({nb} against {na}), so it isn't "
                         "the least-travel day of the same shape")
            elif tb > r0["budget"] + gate.TRAVEL_SLACK:
                share = to_loved / max(1, min(t1))
                cause = ("structural: even the least-travel day of this shape is over budget; " +
                         ("a loved place far from the rest" if share >= 0.3 else
                          "a long first journey from the start point" if first >= 25 else
                          "the day's meals, hours and places together"))
            else:
                cause = ("preference trade-off: a day within budget exists, and the person's day travels further "
                         "for places they like more")
        elif g == "G2b":
            msg = msgs[0]
            detail = msg
            if "without a scheduled break" in msg:
                cause = "recovery: no seated break on a Relaxed day"
            elif "ends" in msg and "early" in msg:
                if not steady:
                    cause = f"intermittent: fails in {n1} of {len(base['runs'])} runs at 1 s"
                elif search:
                    cause = "search time: a 4 s search fills the day"
                elif b is None:
                    cause = "unknown (no utility-blind run)"
                elif not bf:
                    cause = ("preference: open, reachable places exist, but none is a strong enough match to add "
                             "(the extra-place bar, m333)")
                else:
                    cause = "no open, reachable place left for the rest of the day (catalogue or hours)"
            else:
                cause = "day feel rule"
        else:   # G12
            detail = "; ".join(sorted(set(msgs)))
            cause = ("search time" if search else f"intermittent: fails in {n1} of {len(base['runs'])} runs at 1 s"
                     if not steady else
                     "route construction: the evening comes back to where the day was, after going far" +
                     ("; utility-blind too" if bf else "; not utility-blind (the person's choices lead there)"
                      if bf is not None else ""))
        causes[cause].append(f"{key} {date} {g}")
        L.append(f"| {key} | {date} | {g} | {n1}/{len(base['runs'])} | "
                 f"{'' if n4 is None else f'{n4}/{len(longer['runs'])}'} | "
                 f"{'' if bf is None else ('fails' if bf else 'passes')} | {detail} | {cause} |")
    L += ["", "## By cause", ""] + [f"- **{c}** ({len(v)}): {', '.join(v)}" for c, v in sorted(causes.items())]
    Path(out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--runs", type=int, default=3)
    r.add_argument("--time-limit", type=float, default=1.0)
    r.add_argument("--mode", choices=("normal", "blind"), default="normal")
    r.add_argument("--experiments", default=None)
    r.add_argument("--out", required=True)
    rp = sub.add_parser("report")
    rp.add_argument("files", nargs="+")
    rp.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "run":
        Path(a.out).write_text(json.dumps(run(a.runs, a.time_limit, a.mode, a.experiments)))
        print("written", a.out)
    else:
        report(a.files, a.out)


if __name__ == "__main__":
    main()
