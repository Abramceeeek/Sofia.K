"""m382 (Abram, Batch 16): "Investigate the Friends' 182-minute Relaxed Friday and report whether a suitable seated
break can improve the day. Do not insert low-scoring breaks simply to pass the gate."

Every Relaxed traveller of the gate (the friends' Relaxed trip, Jonas and Margaret), planned through the real API,
in matched pairs: without, then with the `coffee` experiment. For each day: the longest run without a confirmed
break, whether a sit-down coffee was kept and where, and what the day lost in predicted enjoyment of its places.

Two catalogues of venues:
- **verified** (`data/coffee.yaml`): only venues whose own pages state seating. This is the only one ODYS could use;
- **what-if** (`--what-if`): every café researched (`data/pipeline/london/coffee-research.yaml`) with seating
  ASSUMED. It is never usable; it answers whether a seated break near the route *would* help, so the research knows
  which venues to confirm.
Offline; nothing live changes.

Usage (from brain/): python scripts/coffee_probe.py [--what-if] [--mode request|auto] [--experiments a,b] [--repeat 3]
    --out ../validation/...md

m384 (batch 17): `--experiments` sets the planner both arms share (the coffee arm adds `coffee` or `coffee_auto`), and
each day is valued by the person's own weights (`pipeline_shadow._capture_own_value`: predicted enjoyment of the
places less each journey's cost), with the places' predicted enjoyment beside it.
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]
RESEARCH = HERE.parent / "data" / "pipeline" / "london" / "coffee-research.yaml"
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


class _Rec(logging.Handler):
    def __init__(self):
        super().__init__()
        self.rows = []

    def emit(self, record):
        e = getattr(record, "experiment", None)
        if e and e.get("rule") == "coffee":   # both modes log as "coffee"
            self.rows.append(e)


def what_if_venues() -> tuple:
    """Every researched café, seating ASSUMED: for this probe only."""
    from brain import coffee
    from brain.config import DATA_DIR
    from brain.moments import load_moments
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    out = []
    for e in yaml.safe_load(RESEARCH.read_text()) or []:
        host = cards.get(e.get("host_card") or "")
        if not host or not e.get("hours_parsed"):
            continue
        hours = {}
        text = re.sub(r"\([^)]*\)", "", e["hours_parsed"])
        text = re.sub(r"^Week commencing[^:]*:", "", text)
        for part in re.split(r"[;,]\s*", text):
            m = re.match(r"(.+?)\s+(\d\d:\d\d-\d\d:\d\d)$", part.strip())
            if not m:
                continue
            for spec in m.group(1).split(" and "):
                d = re.match(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:-(Mon|Tue|Wed|Thu|Fri|Sat|Sun))?$", spec.strip())
                if not d:
                    continue
                a, b = DAYS.index(d.group(1).lower()), DAYS.index((d.group(2) or d.group(1)).lower())
                for i in (range(a, b + 1) if a <= b else list(range(a, 7)) + list(range(0, b + 1))):
                    hours[DAYS[i]] = [m.group(2)]
        if not hours:
            continue
        p = host.start()
        v = coffee.parse({"id": e["id"], "name": e["name"], "lat": p.lat, "lon": p.lon, "hours": hours,
                          "seating": {"quote": (e.get("quotes") or {}).get("seating", {}) and
                                      e["quotes"]["seating"]["quote"] if e.get("seating") == "stated"
                                      else "(what-if: seating ASSUMED)"},
                          "price": None, "url": e.get("url") or ""})
        if v:
            out.append(v)
    return tuple(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--what-if", action="store_true")
    ap.add_argument("--mode", choices=("request", "auto"), default="request",
                    help="m384: the traveller asks for a coffee (experiment `coffee`), or automatic (`coffee_auto`)")
    ap.add_argument("--experiments", default="", help="m384: the planner both arms share, e.g. fast_search")
    a = ap.parse_args()
    import pipeline_shadow as ps
    from brain.experiments import parse as parse_xp
    shared = parse_xp(a.experiments)
    ps._capture_own_value()
    import brain.coffee as coffee
    import brain.ops as ops
    from brain import breaks
    from fastapi.testclient import TestClient
    from brain.api import create_app
    from brain.config import Settings
    import london_examples as ex
    import london_gate as gate
    if a.what_if:
        vs = what_if_venues()
        coffee.venues = lambda path=None: vs
    ops.LIMITS["install"] = (100000, 3600)
    rec = _Rec()
    lg = logging.getLogger("brain.experiments")
    lg.addHandler(rec)
    lg.setLevel(logging.INFO)
    who = [p for p in gate.travellers() if (p["trip"].get("day_feel") or "balanced") == "relaxed"]
    rows = []
    for k in range(a.repeat):
        arm = frozenset({"coffee"}) if a.mode == "request" else frozenset({"coffee_auto"})
        for exps in (shared, shared | arm):
            tmp = tempfile.mkdtemp()
            s = Settings(today=ex.START, database_url=f"sqlite:///{tmp}/p.db", data_dir=gate.DATA_DIR, admin_token="x",
                         alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S, planner_experiments=exps)
            rec.rows.clear()
            with TestClient(create_app(s)) as c:
                for p in who:
                    r = c.post("/v1/installs", json={"channel": "stranger", "src": "probe", "consent": {
                        "version": "2026-09", "research": True, "ai_processing": False}})
                    h = {"Authorization": f"Bearer {r.json()['token']}"}
                    c.put("/v1/me/profile", headers=h, json=p["profile"])
                    c.post("/v1/me/swipes", headers=h,
                           json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                    r2 = c.post("/v1/me/trips/days", headers=h,
                                json={"start_date": ex.START.isoformat(), **p["trip"],
                                      **({"coffee_break": True} if exps != shared and a.mode == "request" else {})})
                    trip = r2.json()
                    from brain import db
                    with c.app.state.Session() as ss:   # m384: each day's stored plan, for its places' predictions
                        uid = r.json()["user_id"]
                        stored = {pl.date: pl.stops for pl in ss.query(db.Plan).filter(
                            db.Plan.user_id == uid, db.Plan.kind == "personal").order_by(db.Plan.id).all()}
                    for d in trip["days"]:
                        sts = (d.get("plan") or {}).get("stops") or []
                        if not sts:
                            continue
                        own = ps._OWN.get((d["date"], tuple(st["moment_id"] for st in sts)))
                        enjoy = sum(st.get("predicted") or 0 for st in stored.get(d["date"]) or [] if st.get("rateable"))
                        cof = [f"{st['title']} {st['arrive']}-{st['depart']}" for st in sts
                               if st["moment_id"].startswith("coffee@")]
                        rows.append({"pair": k + 1, "arm": "coffee" if exps != shared else "today", "who": p["key"],
                                     "date": d["date"], "longest": breaks.longest_run(sts),
                                     "own": None if own is None else round(own, 3), "enjoy": round(enjoy, 3),
                                     "travel": sum(int(st.get("travel_min") or 0) for st in sts),
                                     "coffee": cof, "stops": [st["title"][:34] for st in sts]})
            notes = list(rec.rows)
            if exps != shared:
                rows.append({"pair": k + 1, "arm": "notes", "notes": notes})
    venues = coffee.venues()
    L = [f"# The sit-down coffee on Relaxed days ({'the traveller asks for one' if a.mode == 'request' else 'automatic'}; {'what-if: seating ASSUMED' if a.what_if else 'verified venues only'};"
         " batch 16, m382; batch 17, m384)", "",
         "Generated by `brain/scripts/coffee_probe.py`. The gate's Relaxed travellers, through the real API at "
         f"production's {gate.TIME_LIMIT_S:g} s search, in {a.repeat} matched pairs (without, then with "
         f"{'`coffee` and the traveller asking for one' if a.mode == 'request' else '`coffee_auto`'}); the planner both "
         f"arms share: {', '.join(sorted(shared)) or "today's planner"}. Own value: each day's predicted enjoyment of its places "
         "less each journey's cost, by the person's own weights (model units, never pounds). Nothing live changed.", "",
         ("**A what-if, never usable:** every researched café, with seating ASSUMED. Only a venue whose own page states "
          "seating can be used (Abram: \"It must not invent guaranteed seating\")." if a.what_if else
          "**Verified venues only** (`data/coffee.yaml`): venues whose own pages state seating."), "",
         f"Venues: {', '.join(v.name for v in venues) or 'none'}.", "",
         "| Pair | Traveller | Day | Longest run without | With | Sit-down coffee kept | Own value without → with | "
         "Places' enjoyment without → with | Travel without → with |", "|---|---|---|---|---|---|---|---|---|"]
    base = {(r["pair"], r["who"], r["date"]): r for r in rows if r.get("arm") == "today"}
    for r in rows:
        if r.get("arm") != "coffee":
            continue
        b = base.get((r["pair"], r["who"], r["date"]))
        if not b:
            continue
        f2 = lambda v: "?" if v is None else f"{v:.2f}"  # noqa: E731
        L.append(f"| {r['pair']} | {r['who']} | {r['date']} | {b['longest']} min | {r['longest']} min | "
                 f"{'; '.join(r['coffee']) or '—'} | {f2(b['own'])} → {f2(r['own'])} | {b['enjoy']:.2f} → "
                 f"{r['enjoy']:.2f} | {b['travel']} → {r['travel']} min |")
    L += ["", "**What the experiment tried** (each day whose run passed 3 h):", ""]
    for r in rows:
        if r.get("arm") == "notes":
            for n in r["notes"]:
                tried = "; ".join(f"{t['venue']}: {t['why']}" + (f" (loss {t['loss']}, run after {t.get('longest_after')})"
                                                                  if "loss" in t else "") for t in n.get("tried", []))
                L.append(f"- pair {r['pair']}, {n['date']}: run {n['longest']} min, {n['venues_near']} venue(s) within "
                         f"{coffee.NEAR_KM:g} km; {'kept ' + n['venue'] if n.get('kept') else 'none kept'}"
                         f"{': ' + tried if tried else ''}")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
