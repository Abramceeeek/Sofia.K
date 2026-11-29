"""Why the London gate's remaining days fail (batch 12, m374, workstream 2).

For every gate traveller, the trip is planned through the real API while the planner is observed (never changed):
each search's candidates, floor, budget and time window are recorded. For every day that fails G2b (Day Feel) or
G11 (travel within the pace's budget), the report gives the funnel from London's ready cards to the places that could
actually be planned:
- the hard rules, each counted: closed that date, already used by the trip, kept out (a place they didn't enjoy, a
  kind they said isn't for them, age, a gentle pace's strenuous places), not plannable;
- then the planner's own filters: below the person's floor (a weak match), over the day's budget, no time window in
  the stretch;
- then what's left: how far from the day's start, which could fill the end of the day, which are strong enough to
  be an extra place (`weak_below`).
Then a verdict: a lack of suitable places (a data gap, and what kind), or the planner's logic (suitable places exist
and weren't used).

Usage:
  python scripts/gate_diagnose.py [--out ../validation/gate-diagnosis]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

NEAR_MIN = 20        # a place this many minutes or less from the day's start counts as near it
LATE_MIN = 90        # the end of the day: its last 90 minutes


def observe():
    """Wrap the planner so each usual search's inputs are recorded. Returns the record list."""
    import brain.dayplan as dayplan
    import brain.planner as planner
    rec: list[dict] = []
    orig_pp, orig_pd = dayplan._personal_plan, planner.plan_day

    def pp(*a, **k):
        if k.get("offset") is None:   # the usual search, not the popularity nudge's second one
            rec.append({"brief": a[3], "moments": list(a[2]), "loved": list(a[9]), "disliked": list(a[10]),
                        "exclude": set(a[13]), "must": a[5], "calls": []})
        return orig_pp(*a, **k)

    def pd(*a, **k):
        if rec:
            rec[-1]["calls"].append({"cands": list(a[0]), "start": a[1], "day_start": a[2], "day_end": a[3],
                                     "travel": a[4], **{x: k.get(x) for x in ("floor", "budget_gbp",
                                                                               "travel_budget_min", "weak_below",
                                                                               "max_stops", "must_include")}})
        return orig_pd(*a, **k)
    dayplan._personal_plan = pp
    planner.plan_day = pd
    dayplan.plan_day = pd
    return rec


def funnel(r: dict, plan_stops: list[dict], day_end_hhmm: str, kinds: dict) -> dict:
    """The day's funnel from the stretch's pool to the places that could be planned, with what's left."""
    from brain import planner
    from brain.tripdays import mins
    b = r["brief"]
    wd, ds = b.weekday, b.date
    pool = r["moments"]
    out = Counter()
    out["ready in the pool"] = len(pool)
    gone_variants = {m.variant_of for m in pool if m.id in r["exclude"] and m.variant_of}
    label_of: dict[str, str] = {}
    for label, ids in r["disliked"]:
        for cid in ids:
            label_of.setdefault(cid, label)
    after_hard = []
    for m in pool:
        if not m.plannable():
            out["not plannable (missing fields)"] += 1
        elif not m.open_on(wd, ds):
            out["closed that date or weekday"] += 1
        elif m.id in r["exclude"] or (m.variant_of and m.variant_of in gone_variants):
            out["already used by the trip"] += 1
        elif m.id in label_of and m.id != r["must"]:
            out[f"kept out: {label_of[m.id]}"] += 1
        else:
            after_hard.append(m.id)
    call = r["calls"][0] if r["calls"] else None
    if call is None:
        return {"stages": dict(out), "left": [], "note": "no search was run"}
    real = [c for c in call["cands"] if not (c.lunch or c.dinner or c.mine) and "@" not in c.moment_id]
    floor, budget = call["floor"], call["budget_gbp"]
    left = []
    for c in real:
        if c.utility < floor and c.moment_id not in (call["must_include"] or ()) and not c.loved:
            out["a weak match for them (below their floor)"] += 1
        elif budget is not None and c.cost_gbp > budget:
            out["over the day's budget"] += 1
        elif not planner.fits_day(c, call["day_start"], call["day_end"]):
            out["no time window in the stretch"] += 1
        else:
            left.append(c)
    out["could be planned"] = len(left)
    planned = {st["moment_id"].split("#")[0] for st in plan_stops}
    end = max((mins(st["depart"]) for st in plan_stops), default=call["day_start"])
    day_end = mins(day_end_hhmm)

    def tmin(c):
        try:
            return round(call["travel"].minutes(call["start"], c.start))
        except Exception:  # noqa: BLE001
            return None
    weak = None
    for rr in [x for x in [r] if x["calls"]]:
        weak = rr["calls"][0]["weak_below"]
    rows = []
    for c in left:
        rows.append({"card": c.moment_id, "kind": kinds.get(c.moment_id, "?"), "utility": round(c.utility, 2),
                     "from_start_min": tmin(c), "planned": c.moment_id in planned,
                     "fits_the_end": planner.fits_day(c, max(end, day_end - LATE_MIN), day_end)})
    unplanned = [x for x in rows if not x["planned"]]
    return {"stages": dict(out), "floor": round(floor, 2), "budget_gbp": budget,
            "extra_bar": round(weak, 2) if weak is not None else None, "plan_end": end, "day_end": day_end,
            "near_start": sum(1 for x in rows if x["from_start_min"] is not None and x["from_start_min"] <= NEAR_MIN),
            "fit_end_unplanned": sum(1 for x in unplanned if x["fits_the_end"]),
            "fit_end_strong": sum(1 for x in unplanned if x["fits_the_end"] and
                                  (weak is None or x["utility"] >= weak)),
            "left": sorted(rows, key=lambda x: -x["utility"])}


def verdict(check: str, msg: str, f: dict, places_needed: int) -> tuple[str, str]:
    """(data gap | planner logic | rule, the reason in a line)."""
    if check == "G2b" and ("early" in msg):
        if f["fit_end_unplanned"] == 0:
            return "data gap", "no place they could still do fits the end of the day"
        if f["fit_end_strong"] == 0:
            return "data gap", (f"{f['fit_end_unplanned']} place(s) fit the end, none a strong enough match for an extra "
                                "place")
        return "planner logic", f"{f['fit_end_strong']} strong place(s) fit the end and weren't added"
    if check == "G2b":
        return "planner logic", "the day's shape (a meal, a break, a change of pace), not the places"
    if check == "G11":
        if f["near_start"] < places_needed:
            return "data gap", (f"only {f['near_start']} plannable place(s) within {NEAR_MIN} min of the day's start, "
                                f"for {places_needed} places")
        return "planner logic", f"{f['near_start']} plannable places within {NEAR_MIN} min of the start, but a longer route"
    return "unclassified", msg


def run(out_dir: Path) -> None:
    import brain.ops as ops
    from fastapi.testclient import TestClient
    from brain.api import create_app
    from brain.config import Settings
    import london_gate as gate
    import london_examples as ex
    from brain import dayplan
    ops.LIMITS["install"] = (100000, 3600)
    rec = observe()
    kinds = dayplan.load_card_kinds(ROOT / "data" / "catalogue" / "london.yaml")
    tmp = tempfile.mkdtemp()
    settings = Settings(database_url=f"sqlite:///{tmp}/d.db", data_dir=ROOT / "data", admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S)
    days_out = []
    with TestClient(create_app(settings)) as c:
        for p in gate.travellers():
            r0 = len(rec)
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "diagnose",
                                             "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
            h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
            c.put("/v1/me/profile", headers=h, json=p["profile"])
            c.post("/v1/me/swipes", headers=h,
                   json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
            trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
            fails = gate.check(p, trip, gate.chances(c.app, uid))
            mine = rec[r0:]
            for d in trip["days"]:
                stops = (d.get("plan") or {}).get("stops") or []
                for check in ("G2b", "G11"):
                    for msg in fails.get(check, []):
                        if not msg.startswith(d["date"]):
                            continue
                        rs = [x for x in mine if x["brief"].date == d["date"] and not x["brief"].extra and x["calls"]]
                        if not rs:
                            continue
                        f = funnel(rs[0], stops, p["trip"]["day_end"], kinds)
                        need = int(p["trip"].get("stops_per_day", 3))
                        v, why = verdict(check, msg, f, need)
                        days_out.append({"traveller": p["key"], "who": p.get("who", ""), "date": d["date"],
                                         "check": check, "message": msg, "verdict": v, "why": why,
                                         "profile": p["profile"], "day_feel": p["trip"].get("day_feel"),
                                         "planned": [st["moment_id"].split("#")[0] for st in stops if st.get("rateable")],
                                         **f})
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "diagnosis.json").write_text(json.dumps(days_out, indent=1, default=str))
    (out_dir / "report.md").write_text(report(days_out))
    print(f"written {out_dir}: {len(days_out)} failing checks diagnosed")


def report(days: list[dict]) -> str:
    L = ["# Why the London gate's remaining days fail (batch 12, workstream 2)", "",
         "Generated by `brain/scripts/gate_diagnose.py`: each gate traveller's trip through the real API, with the "
         "planner observed, never changed. For each failing G2b (Day Feel) or G11 (travel budget) check, the funnel "
         "from the stretch's ready cards to the places that could be planned, then a verdict.", "",
         "| Traveller | Day | Check | Verdict | Why |", "|---|---|---|---|---|"]
    for d in days:
        L.append(f"| {d['traveller']} | {d['date']} | {d['check']} | **{d['verdict']}** | {d['why']} |")
    for d in days:
        L += ["", f"## {d['traveller']}, {d['date']}: {d['check']}", "", f"*{d['message']}*", "",
              f"{d['who']}. Day feel {d['day_feel'] or 'balanced'}; profile {d['profile']}. Planned: "
              f"{', '.join(d['planned']) or 'nothing'}.", "",
              "| Stage | Cards |", "|---|---|"]
        L += [f"| {k} | {v} |" for k, v in d["stages"].items()]
        L += ["", f"Their floor {d.get('floor')}; the bar for an extra place {d.get('extra_bar')}; budget "
              f"{d.get('budget_gbp')}. Plannable within {NEAR_MIN} min of the start: {d.get('near_start')}. Unplanned "
              f"places that fit the day's last {LATE_MIN} min: {d.get('fit_end_unplanned')} (strong enough for an extra: "
              f"{d.get('fit_end_strong')}).", "",
              "Best of what could be planned (utility; minutes from the start; kind; planned?):", ""]
        L += [f"- `{x['card']}` {x['utility']:+.2f}; {x['from_start_min']} min; {x['kind']}"
              f"{'; planned' if x['planned'] else ''}{'; fits the end' if x['fits_the_end'] and not x['planned'] else ''}"
              for x in d.get("left", [])[:12]]
    return "\n".join(L) + "\n"


# ---- which rule binds: each failing traveller's real trip again, one rule relaxed at a time (diagnostic only) ------

COUNTERFACTUALS = {
    "as built": {},
    "no history cap (D127's two a day)": {"max_theme": 99},
    "no travel budget in the solver (m333)": {"travel_budget_min": None},
    "no strong-match bar for extra places (m333)": {"weak_below": None},
    "more extra places allowed (m346: +2 balanced, +2 full)": {"extra": True},
    "no detour rule for extra places (m329)": {"disproportionate": True},
    "no pull from places they loved (m331)": {"no_loved": True},
}


def run_counterfactuals(out_dir: Path) -> None:
    """Every gate traveller's trip under each counterfactual; which failing checks each removes, and what it costs
    in the person's own predicted utility. One run each (a time-limited search varies a little between runs)."""
    import brain.api as api
    import brain.dayplan as dayplan
    import brain.ops as ops
    import brain.planner as planner
    from dataclasses import replace
    from fastapi.testclient import TestClient
    from brain.api import create_app
    from brain.config import Settings
    import london_gate as gate
    import london_examples as ex
    ops.LIMITS["install"] = (100000, 3600)
    orig_pd, orig_disp, orig_extra = planner.plan_day, dayplan.disproportionate, dict(api.EXTRA_BY_FEEL)
    results = {}
    for name, cf in COUNTERFACTUALS.items():
        def pd(*a, _cf=cf, **k):
            for key in ("max_theme", "travel_budget_min", "weak_below"):
                if key in _cf:
                    k[key] = _cf[key]
            if _cf.get("no_loved"):
                a = (tuple(replace(c, loved=False) for c in a[0]),) + a[1:]
                a = (list(a[0]),) + a[1:]
                k["must_include"] = frozenset()
            return orig_pd(*a, **k)
        planner.plan_day = pd
        dayplan.plan_day = pd
        dayplan.disproportionate = (lambda *a, **k: []) if cf.get("disproportionate") else orig_disp
        api.EXTRA_BY_FEEL.clear()
        api.EXTRA_BY_FEEL.update({"relaxed": 0, "balanced": 4, "full": 6} if cf.get("extra") else orig_extra)
        tmp = tempfile.mkdtemp()
        settings = Settings(database_url=f"sqlite:///{tmp}/c.db", data_dir=ROOT / "data", admin_token="x",
                            alert_webhook_url=None, planner_time_limit_s=gate.TIME_LIMIT_S)
        rows = {}
        with TestClient(create_app(settings)) as c:
            for p in gate.travellers():
                r = c.post("/v1/installs", json={"channel": "stranger", "src": "diagnose", "consent": {
                    "version": "2026-09", "research": True, "ai_processing": False}})
                h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
                c.put("/v1/me/profile", headers=h, json=p["profile"])
                c.post("/v1/me/swipes", headers=h,
                       json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                trip = c.post("/v1/me/trips/days", headers=h,
                              json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
                f = gate.check(p, trip, gate.chances(c.app, uid))
                from brain import db
                with c.app.state.Session() as s:
                    util = sum(float(st["predicted"]) for pl in s.query(db.Plan).filter(db.Plan.user_id == uid)
                               for st in pl.stops if st.get("predicted") is not None and st.get("rateable"))
                rows[p["key"]] = {"fails": sorted(m for g in ("G2b", "G11", "G12") for m in
                                                  (f"{g} {x[:10]}" for x in f.get(g, []))),
                                  "all": sum(len(v) for g, v in f.items() if g in gate.GATES),
                                  "utility": round(util, 2)}
        results[name] = rows
        print(name, {k: v["fails"] for k, v in rows.items() if v["fails"]})
    planner.plan_day, dayplan.plan_day, dayplan.disproportionate = orig_pd, orig_pd, orig_disp
    api.EXTRA_BY_FEEL.clear()
    api.EXTRA_BY_FEEL.update(orig_extra)
    (out_dir / "counterfactuals.json").write_text(json.dumps(results, indent=1))
    base = results["as built"]
    L = ["", "## Which rule binds (each failing traveller's trip again, one rule relaxed at a time)", "",
         "Diagnostic only: nothing here changes the planner. One run each; a time-limited search varies a little "
         "between runs, so a single check appearing or going is weak evidence.", "",
         "| Relaxed | Failing checks (G2b, G11, G12) | Gate failures, all checks | Removed | Added | Predicted utility, all trips |",
         "|---|---|---|---|---|---|"]
    bset = {(k, x) for k, v in base.items() for x in v["fails"]}
    for name, rows in results.items():
        sset = {(k, x) for k, v in rows.items() for x in v["fails"]}
        L.append(f"| {name} | {len(sset)} | {sum(v['all'] for v in rows.values())} | "
                 f"{'; '.join(f'{k} {x}' for k, x in sorted(bset - sset)) or '—'} | "
                 f"{'; '.join(f'{k} {x}' for k, x in sorted(sset - bset)) or '—'} | "
                 f"{sum(v['utility'] for v in rows.values()):.2f} |")
    with open(out_dir / "report.md", "a", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "validation" / "gate-diagnosis"))
    ap.add_argument("--counterfactuals", action="store_true", help="also re-plan with one rule relaxed at a time")
    a = ap.parse_args()
    run(Path(a.out))
    if a.counterfactuals:
        run_counterfactuals(Path(a.out))


if __name__ == "__main__":
    main()
