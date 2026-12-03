"""m385 (batch 17): solver_budget_bench.py with each day's own value (PlanNotes.value, the person's own weights), its money per adult
(places and meals at their stated or estimated prices plus fares, dayplan.transport_gbp), discoveries and coffee.
Same arguments as the bench's `run`. Run from brain/:

  python scripts/bench_quality.py run --budget 1.0 --repeat 1 --experiments "fast_search" --out FILE.json

Then `python scripts/bench_quality_report.py DIR TAG CFG ...` builds the tables of report-b17.md section 9 from
DIR/bench-TAG-CFG-rN.json (one file per matched run)."""
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd() / "src"), str(Path.cwd() / "scripts")]

import brain.dayplan as dp  # noqa: E402
import london_gate as gate  # noqa: E402
import solver_budget_bench as bench  # noqa: E402

OWN: dict = {}
OWN_FULL: dict = {}
real_pp = dp.personal_plan


def pp(*a, **kw):
    out = real_pp(*a, **kw)
    OWN[tuple(st["moment_id"] for st in out[1])] = out[3].value
    OWN_FULL[tuple(st["moment_id"] for st in out[1])] = getattr(out[3], "value_full", None)   # m387: every journey in full
    return out


dp.personal_plan = pp
real_dq = bench.day_quality


def dq(stops, cards, loved):
    q = real_dq(stops, cards, loved)
    q["own_value"] = OWN.get(tuple(st["moment_id"] for st in stops))
    q["own_value_full"] = OWN_FULL.get(tuple(st["moment_id"] for st in stops))
    q["pred"] = [(st["moment_id"], st.get("predicted"), st.get("rateable"), st.get("travel_min")) for st in stops]
    q["travel_min"] = sum(int(st.get("travel_min") or 0) for st in stops)
    q["money_gbp"] = round(sum(float(st.get("cost_gbp") or 0) for st in stops) + dp.transport_gbp(stops), 2)
    q["discoveries"] = [st["moment_id"] for st in stops if st.get("discovery")]
    q["coffee"] = [st["moment_id"] for st in stops if st["moment_id"].startswith("coffee@")]
    # m386: the day's own travel record (soft target, hard limit, loved and must-go minutes) and, for each place, the
    # predicted enjoyment and chance of Good the planner stored (for the per-traveller report's weak matches)
    i = STATE.get("i", 0)
    STATE["i"] = i + 1
    day = (STATE.get("days") or [])[i] if i < len(STATE.get("days") or []) else {}
    date = day.get("date")
    q["travel_budget"] = (day.get("plan") or {}).get("travel_budget")
    # m393: the discovery offer's own record: what was offered (never a stop) and each discovery's figures
    q["discovery_offers"] = [o.get("moment_id") for o in ((day.get("plan") or {}).get("discoveries") or [])]
    q["discovery_values"] = (day.get("plan") or {}).get("discovery_values")
    q["places_pred"] = [(st["moment_id"].split("#")[0], STATE.get("pred", {}).get((date, st["moment_id"].split("#")[0])),
                         STATE.get("chance", {}).get((date, st["moment_id"].split("#")[0])))
                        for st in stops if st.get("rateable")]
    # m392 (Abram, Batch 19: "Keep separate measurements for individual experience appeal, journey time and monetary
    # cost, hard constraint compliance…"): the day's experience value (its stops' predicted enjoyment, the model's
    # estimate, never real satisfaction) and its journey burden in the same units (every journey at full cost:
    # experience value less PlanNotes.value_full), apart from minutes and money
    exp = [STATE.get("pred", {}).get((date, st["moment_id"].split("#")[0])) for st in stops]
    q["experience_value"] = round(sum(v for v in exp if v is not None), 3) if stops else 0.0
    q["journey_burden"] = (round(q["experience_value"] - q["own_value_full"], 3)
                           if q.get("own_value_full") is not None else None)
    # m386: every stop for scripts/traveller_report.py (its `stops_detail` input)
    q["stops_detail"] = [{"id": st["moment_id"], "rateable": bool(st.get("rateable")),
                          "predicted": STATE.get("pred", {}).get((date, st["moment_id"].split("#")[0])) if st.get("rateable") else None,
                          "p_good": STATE.get("chance", {}).get((date, st["moment_id"].split("#")[0])) if st.get("rateable") else None,
                          "travel_min": st.get("travel_min")} for st in stops]
    return q


STATE: dict = {}
real_check = gate.check
real_predicted = bench.predicted


def check(p, trip, chance=None):
    """Keeps the trip's days, in order, and the chances, for `dq` (called once per day, in the same order)."""
    STATE.update(days=list(trip.get("days") or []), chance=dict(chance or {}), i=0)
    return real_check(p, trip, chance)


def predicted(app, uid):
    STATE["pred"] = real_predicted(app, uid)
    return STATE["pred"]


gate.check = check
bench.predicted = predicted


bench.day_quality = dq
if __name__ == "__main__":
    bench.main()
