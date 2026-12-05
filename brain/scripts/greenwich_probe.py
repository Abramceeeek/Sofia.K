"""m384 (Abram, Batch 17): "Investigate the family's structural travel-budget failure … Produce an alternative
itinerary and show the actual saving or remaining excess." "Do not remove hard constraints or hide the overspend."

The family's trip through the real API, then their Saturday (the Greenwich day) planned again with the afternoon's far
places ruled out (`exclude`, the API's own "not this place" field), so the planner must build the rest of the day
nearer the river. Each version: its stops, every journey (minutes and mode), the day's travel against the gentle
pace's target, the family's own value of the day (their predicted enjoyment of each stop less each journey's cost,
`PlanNotes.value`) and the places' predicted enjoyment. Offline; nothing live changes.

Usage (from brain/): python scripts/greenwich_probe.py [--experiments a,b] --repeat 3 --out ../validation/...md
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

FAR = ["m_burlington_arcade", "m_liberty_timber_galleries", "m_wallace_collection"]   # the afternoons it chose


def far_from_greenwich(km: float = 2.0) -> list[str]:
    """m384: every ready place whose start is more than `km` from General Wolfe's hill, so the planner itself builds
    the Greenwich-only day (its hours, lunch, order and journeys), not a hand-made one."""
    from brain.config import DATA_DIR
    from brain.destination import distance_km as dist
    from brain.moments import load_moments
    cards = [m for m in load_moments(DATA_DIR / "moments") if m.status == "ready"]
    hill = next(m for m in cards if m.id == "m_greenwich_wolfe_view").start()
    return sorted(m.id for m in cards if dist(m.start(), hill) > km)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--experiments", default="", help="the planner to use, e.g. fast_search (default: today's)")
    a = ap.parse_args()
    from brain.experiments import parse as parse_xp
    xp = parse_xp(a.experiments)
    import brain.ops as ops
    import london_examples as ex
    import london_gate as gate
    import pipeline_shadow as ps
    from fastapi.testclient import TestClient
    from brain import db
    from brain.api import create_app
    from brain.config import Settings
    ops.LIMITS["install"] = (100000, 3600)
    ps._capture_own_value()
    p = next(t for t in gate.travellers() if t["key"] == "family")
    budget = gate.TRAVEL_BUDGET.get(p["profile"].get("activity"), 90)
    rows = []
    for k in range(a.repeat):
        s = Settings(today=ex.START, database_url=f"sqlite:///{tempfile.mkdtemp()}/g.db", data_dir=gate.DATA_DIR, admin_token="x",
                     alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S, planner_experiments=xp)
        with TestClient(create_app(s)) as c:
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "greenwich", "consent": {
                "version": "2026-09", "research": True, "ai_processing": False}})
            h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
            c.put("/v1/me/profile", headers=h, json=p["profile"])
            c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
            others: list[str] = []
            for label, extra in (("as planned today", None),
                                 ("the far afternoon ruled out", FAR),
                                 ("Greenwich only (every place more than 2 km from the hill ruled out)", far_from_greenwich())):
                # the app's own way to re-plan one day: `days` names it, `exclude` holds the trip's other days' places
                # (so Saturday never repeats Friday) and here also the far afternoon's places
                body = {} if extra is None else {"days": [1], "exclude": sorted(set(others) | set(extra))}
                trip = c.post("/v1/me/trips/days", headers=h,
                              json={"start_date": ex.START.isoformat(), **p["trip"], **body}).json()
                if extra is None:
                    others = [st["moment_id"].split("#")[0].split("@")[-1] for d in trip.get("days", [])
                              if d["date"] != "2026-12-05" for st in (d.get("plan") or {}).get("stops") or []
                              if st.get("rateable")]
                day = next((d for d in trip.get("days", []) if d["date"] == "2026-12-05" and d.get("plan")), None)
                if not day:
                    rows.append((k + 1, label, None))
                    continue
                stops = day["plan"]["stops"]
                with c.app.state.Session() as ss:
                    pl = ss.query(db.Plan).filter(db.Plan.user_id == uid, db.Plan.kind == "personal",
                                                  db.Plan.date == "2026-12-05").order_by(db.Plan.id.desc()).first()
                    own = ps._OWN.get((pl.date, tuple(st["moment_id"] for st in pl.stops)))
                travel = sum(int(st.get("travel_min") or 0) for st in stops)
                enjoy = sum(st.get("predicted") or 0 for st in pl.stops if st.get("rateable"))
                from brain.dayplan import transport_gbp
                money = round(sum(float(st.get("cost_gbp") or 0) for st in stops) + transport_gbp(stops), 2)
                rows.append((k + 1, label, {"stops": [(st["arrive"], st["depart"], st.get("travel_min") or 0,
                                                       st.get("travel_mode") or "", st["title"][:48]) for st in stops],
                                            "travel": travel, "own": own, "enjoy": round(enjoy, 2), "money": money,
                                            "end": stops[-1]["depart"] if stops else None}))
    L = ["# The family's Greenwich Saturday: why it is over the travel budget, and an alternative (batch 17, m384)", "",
         f"Generated by `brain/scripts/greenwich_probe.py`: the family's trip through the real API at production's "
         f"{gate.TIME_LIMIT_S:g} s search ({', '.join(sorted(xp)) or "today's planner"}), {a.repeat} times; then their Saturday planned again with the afternoon's far "
         f"places ruled out ({', '.join(FAR)}). The gentle pace's travel target is {budget} min a day; the London "
         f"gate allows {budget + gate.TRAVEL_SLACK}. Nothing live changed.", ""]
    for k, label, r in rows:
        if r is None:
            L += [f"**Run {k}, {label}:** no plan", ""]
            continue
        over = r["travel"] - budget
        L += [f"**Run {k}, {label}:** travel {r['travel']} min ({'+' if over > 0 else ''}{over} against the target; "
              f"{'within' if r['travel'] <= budget + gate.TRAVEL_SLACK else 'over'} the gate's {budget + gate.TRAVEL_SLACK}); "
              f"the family's own value of the day {r['own'] if r['own'] is not None else '?'}; the places' predicted "
              f"enjoyment {r['enjoy']}; £{r['money']:.2f} an adult (places, meals and fares); ends {r['end']}", "",
              "| Arrive | Leave | Journey | How | Stop |", "|---|---|---|---|---|"]
        L += [f"| {a_} | {d_} | {t_} min | {m_} | {ti} |" for a_, d_, t_, m_, ti in r["stops"]]
        L.append("")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
