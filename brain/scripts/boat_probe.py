"""m388 (Batch 18, worker B): does the eastbound boat card make the family's Greenwich Saturday better?

The family's trip (the traveller `family` of `london_gate.travellers()`) through the real API, as `greenwich_probe.py` does,
planned twice from the same data: as it is, and in a temporary copy of the data directory where the DRAFT card
`m_uber_boat_east_day` is marked ready. The real data is never edited. For each: the Saturday's stops and journeys, its
travel against the gentle pace's target (60) and the gate's allowance (80), the family's own value of the day
(`pipeline_shadow._capture_own_value`, their predicted enjoyment less each journey's cost), the places' predicted
enjoyment, and the money. "Do not add a route merely because it exists": the answer is whatever this prints.

Usage (from brain/): nice -n 5 python scripts/boat_probe.py --repeat 1 --out ../validation/transport/boat-probe-b18.md
Production's search is 1 s (gate.TIME_LIMIT_S); `--budget-s` changes it for a smoke check only.
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

CARD = "m_uber_boat_east_day"
WEST = ("m_uber_boat_west_day", "m_uber_boat_west_night")


def data_copy(ready: bool) -> Path:
    """A temporary copy of the real data directory; with `ready`, the draft boat card is read as ready there only."""
    from brain.config import DATA_DIR
    d = Path(tempfile.mkdtemp(prefix="boat_probe_")) / "data"
    shutil.copytree(DATA_DIR, d)
    if ready:
        f = d / "moments" / f"{CARD}.yaml"
        t = f.read_text(encoding="utf-8")
        assert "\nstatus: draft\n" in t, "the card is not a draft"
        f.write_text(t.replace("\nstatus: draft\n", "\nstatus: ready\n"), encoding="utf-8")
    return d


def plan_family(data_dir: Path, budget_s: float, experiments: frozenset[str], rule_out: tuple[str, ...] = ()) -> dict | None:
    import brain.ops as ops
    import london_examples as ex
    import london_gate as gate
    import pipeline_shadow as ps
    from fastapi.testclient import TestClient
    from brain import db
    from brain.api import create_app
    from brain.config import Settings
    from brain.dayplan import transport_gbp
    ops.LIMITS["install"] = (100000, 3600)
    ps._capture_own_value()
    p = next(t for t in gate.travellers() if t["key"] == "family")
    s = Settings(today=ex.START, database_url=f"sqlite:///{tempfile.mkdtemp()}/g.db", data_dir=data_dir, admin_token="x",
                 alert_webhook_url=None, planner_time_limit_s=budget_s, planner_experiments=experiments)
    with TestClient(create_app(s)) as c:
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "boat", "consent": {
            "version": "2026-09", "research": True, "ai_processing": False}})
        h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
        c.put("/v1/me/profile", headers=h, json=p["profile"])
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
        trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
        if rule_out:   # the app's own re-plan of one day: `days` names it, `exclude` the other days' places and these
            others = [st["moment_id"].split("#")[0].split("@")[-1] for d in trip.get("days", []) if d["date"] != "2026-12-05"
                      for st in (d.get("plan") or {}).get("stops") or [] if st.get("rateable")]
            trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"],
                          "days": [1], "exclude": sorted(set(others) | set(rule_out))}).json()
        day = next((d for d in trip.get("days", []) if d["date"] == "2026-12-05" and d.get("plan")), None)
        if not day:
            return None
        stops = day["plan"]["stops"]
        with c.app.state.Session() as ss:
            pl = ss.query(db.Plan).filter(db.Plan.user_id == uid, db.Plan.kind == "personal",
                                          db.Plan.date == "2026-12-05").order_by(db.Plan.id.desc()).first()
            own = ps._OWN.get((pl.date, tuple(st["moment_id"] for st in pl.stops)))
            enjoy = sum(st.get("predicted") or 0 for st in pl.stops if st.get("rateable"))
        return {"stops": [(st["arrive"], st["depart"], st.get("travel_min") or 0, st.get("travel_mode") or "",
                           st["title"][:56], st["moment_id"]) for st in stops],
                "travel": sum(int(st.get("travel_min") or 0) for st in stops), "own": own, "enjoy": round(enjoy, 2),
                "money": round(sum(float(st.get("cost_gbp") or 0) for st in stops) + transport_gbp(stops), 2),
                "end": stops[-1]["depart"] if stops else None,
                "boat": [st["moment_id"].split("#")[0].split("@")[-1] for st in stops
                         if "uber_boat" in st["moment_id"] and st.get("rateable")]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--budget-s", type=float, default=None, help="search seconds (default: the gate's, as production)")
    ap.add_argument("--experiments", default="", help="e.g. fast_search")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    import london_gate as gate
    from brain.experiments import parse as parse_xp
    xp = parse_xp(a.experiments)
    budget_s = a.budget_s or gate.TIME_LIMIT_S
    target = gate.TRAVEL_BUDGET.get("gentle", 60)
    allow = target + gate.TRAVEL_SLACK
    rows = []
    for k in range(a.repeat):
        for label, ready, out in (("as it is (the draft card is not planned)", False, ()),
                                  (f"with {CARD} treated as ready", True, ()),
                                  (f"with {CARD} ready and the westbound boat cards ruled out (can the new card work at all?)",
                                   True, WEST)):
            d = data_copy(ready)
            try:
                rows.append((k + 1, label, plan_family(d, budget_s, xp, out)))
            finally:
                shutil.rmtree(d.parent, ignore_errors=True)
    L = ["# The family's Greenwich Saturday with and without the eastbound boat card (batch 18, m388)", "",
         f"Generated by `brain/scripts/boat_probe.py`: the family's trip through the real API at a {budget_s:g} s search "
         f"({', '.join(sorted(xp)) or "today's planner"}), {a.repeat} time(s), each time with the data as it is and with the "
         f"DRAFT card `{CARD}` read as ready in a temporary copy of the data (the real files are unchanged). The gentle "
         f"pace's travel target is {target} min a day, the gate allows {allow}. Saturday 5 December 2026.", ""]
    for k, label, r in rows:
        if r is None:
            L += [f"**Run {k}, {label}:** no plan", ""]
            continue
        L += [f"**Run {k}, {label}:** travel {r['travel']} min ({r['travel'] - target:+d} on the target; "
              f"{'within' if r['travel'] <= allow else 'over'} the gate's {allow}); the family's own value of the day "
              f"{r['own'] if r['own'] is not None else '?'}; the places' predicted enjoyment {r['enjoy']}; "
              f"£{r['money']:.2f} an adult (places, meals and fares); ends {r['end']}; boat card planned: "
              f"{', '.join(r['boat']) or 'none'}", "",
              "| Arrive | Leave | Journey | How | Stop |", "|---|---|---|---|---|"]
        L += [f"| {a_} | {d_} | {t_} min | {m_} | {ti} |" for a_, d_, t_, m_, ti, _ in r["stops"]]
        L.append("")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
