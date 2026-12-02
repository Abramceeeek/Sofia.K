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
import solver_budget_bench as bench  # noqa: E402

OWN: dict = {}
real_pp = dp.personal_plan


def pp(*a, **kw):
    out = real_pp(*a, **kw)
    OWN[tuple(st["moment_id"] for st in out[1])] = out[3].value
    return out


dp.personal_plan = pp
real_dq = bench.day_quality


def dq(stops, cards, loved):
    q = real_dq(stops, cards, loved)
    q["own_value"] = OWN.get(tuple(st["moment_id"] for st in stops))
    q["pred"] = [(st["moment_id"], st.get("predicted"), st.get("rateable"), st.get("travel_min")) for st in stops]
    q["travel_min"] = sum(int(st.get("travel_min") or 0) for st in stops)
    q["money_gbp"] = round(sum(float(st.get("cost_gbp") or 0) for st in stops) + dp.transport_gbp(stops), 2)
    q["discoveries"] = [st["moment_id"] for st in stops if st.get("discovery")]
    q["coffee"] = [st["moment_id"] for st in stops if st["moment_id"].startswith("coffee@")]
    return q


bench.day_quality = dq
if __name__ == "__main__":
    bench.main()
