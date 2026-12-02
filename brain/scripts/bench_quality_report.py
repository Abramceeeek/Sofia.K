"""m385 (batch 17): the final evaluation's tables (report-b17.md section 9) from DIR/bench-TAG-CFG-rN.json, the files
scripts/bench_quality.py writes, one per matched run. Usage: python scripts/bench_quality_report.py DIR TAG CFG [CFG ...]"""
import glob
import json
import sys

import numpy as np

S, tag, cfgs = sys.argv[1], sys.argv[2], sys.argv[3:]
names = {c: c for c in cfgs}
runs = {c: [json.load(open(f)) for f in sorted(glob.glob(f"{S}/bench-{tag}-{c}-r*.json"))] for c in cfgs}
G8 = lambda rows: [x for x in rows if x["key"] != "priya+history_day"]  # noqa: E731
RELAXED = {"friends+relaxed", "jonas", "margaret"}

print("commits:", {c: sorted({r["commit"] for r in runs[c]}) for c in cfgs})
print("\n## Per configuration (the gate's eight travellers; 3 runs each at 1 s)\n")
hdr = ["Measure"] + cfgs
print("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr))


def per_run(c, f):
    return [f(G8(r["rows"])) for r in runs[c]]


def days(rows):
    return [d for x in rows for d in x["days"] if d.get("stops")]


def fmt(v, k=2):
    return f"{np.mean(v):.{k}f} (sd {np.std(v):.{k}f})"


lines = {
    "Gate failures per run": lambda c: ", ".join(str(v) for v in per_run(c, lambda rows: sum(sum(x["fails"].values()) for x in rows))),
    "G2b per run": lambda c: ", ".join(str(v) for v in per_run(c, lambda rows: sum(x["fails"].get("G2b", 0) for x in rows))),
    "G11 per run": lambda c: ", ".join(str(v) for v in per_run(c, lambda rows: sum(x["fails"].get("G11", 0) for x in rows))),
    "G12 per run": lambda c: ", ".join(str(v) for v in per_run(c, lambda rows: sum(x["fails"].get("G12", 0) for x in rows))),
    "Other checks per run": lambda c: ", ".join(str(v) for v in per_run(c, lambda rows: sum(n for x in rows for g, n in x["fails"].items() if g not in ("G2b", "G11", "G12")))),
    "Own value, sum of 8 trips (model units)": lambda c: fmt(per_run(c, lambda rows: sum(d.get("own_value") or 0 for d in days(rows)))),
    "Predicted enjoyment of the places, sum": lambda c: fmt(per_run(c, lambda rows: sum(d["utility"] for d in days(rows)))),
    "Places, all trips": lambda c: fmt(per_run(c, lambda rows: sum(d["places"] for d in days(rows))), 1),
    "Enjoyment per place": lambda c: fmt(per_run(c, lambda rows: sum(d["utility"] for d in days(rows)) / max(1, sum(d["places"] for d in days(rows)))), 3),
    "Places labelled discoveries": lambda c: fmt(per_run(c, lambda rows: sum(len(d.get("discoveries") or []) for d in days(rows))), 1),
    "Journey minutes, all trips": lambda c: fmt(per_run(c, lambda rows: sum(d["travel_min"] for d in days(rows))), 0),
    "Money per adult, all trips (£)": lambda c: fmt(per_run(c, lambda rows: sum(d["money_gbp"] for d in days(rows))), 0),
    "Minutes left at the end, per day": lambda c: fmt(per_run(c, lambda rows: np.mean([d["left_at_end_min"] or 0 for d in days(rows)])), 0),
    "Days ending 60+ min early": lambda c: fmt(per_run(c, lambda rows: sum((d["left_at_end_min"] or 0) >= 60 for d in days(rows))), 1),
    "Scheduled breaks per day": lambda c: fmt(per_run(c, lambda rows: np.mean([sum(d["breaks"].values()) for d in days(rows)])), 2),
    "Longest run without a break, mean (min)": lambda c: fmt(per_run(c, lambda rows: np.mean([d["longest_run"] for d in days(rows)])), 0),
    "Relaxed days over 3 h without a break": lambda c: fmt(per_run(c, lambda rows: sum(d["longest_run"] > 180 for x in rows if x["key"] in RELAXED for d in x["days"] if d.get("stops"))), 1),
}
for name, f in lines.items():
    print(f"| {name} | " + " | ".join(f(c) for c in cfgs) + " |")
for c in cfgs:
    wall = [x["wall_s"] for r in runs[c] for x in r["rows"]]
    calls = [len(x["calls"]) for r in runs[c] for x in r["rows"]]
    names[c] = f"{np.median(wall):.1f} / {np.percentile(wall, 95):.1f} / {max(wall):.1f} s ({len(wall)} trips; {np.mean(calls):.1f} solves a trip)"
print("| Latency per trip, median / P95 / max | " + " | ".join(names[c] for c in cfgs) + " |")


def same(c):
    keys = {(x["key"], d["date"]) for x in G8(runs[c][0]["rows"]) for d in x["days"]}
    n = 0
    for k, dt in keys:
        seqs = {tuple(d["stops"]) for r in runs[c] for x in r["rows"] if x["key"] == k for d in x["days"] if d["date"] == dt}
        n += len(seqs) == 1
    return f"{n} of {len(keys)}"
print("| Days with the same stops in every run | " + " | ".join(same(c) for c in cfgs) + " |")

print("\n## Failing day-checks (runs failing / runs)\n")
seen = {}
for c in cfgs:
    for r in runs[c]:
        for x in G8(r["rows"]):
            for g, texts in x["fail_text"].items():
                for t in {t[:10] for t in texts}:
                    seen.setdefault((x["key"], t, g), {}).setdefault(c, 0)
                    seen[(x["key"], t, g)][c] += 1
print("| Traveller | Day | Check | " + " | ".join(cfgs) + " |\n|---|---|---|" + "---|" * len(cfgs))
for k in sorted(seen):
    print(f"| {k[0]} | {k[1]} | {k[2]} | " + " | ".join(f"{seen[k].get(c, 0)}/{len(runs[c])}" for c in cfgs) + " |")

print("\n## Per traveller (mean of runs: own value · enjoyment · places · journey min · £ an adult · min left at end)\n")
keys = [x["key"] for x in G8(runs[cfgs[0]][0]["rows"])]
print("| Traveller | " + " | ".join(cfgs) + " |\n|---|" + "---|" * len(cfgs))
for k in keys:
    cells = []
    for c in cfgs:
        xs = [next(x for x in r["rows"] if x["key"] == k) for r in runs[c]]
        ds = [[d for d in x["days"] if d.get("stops")] for x in xs]
        ov = [sum(d.get("own_value") or 0 for d in dd) for dd in ds]
        cells.append(f"{np.mean(ov):.2f}{' (sd %.2f)' % np.std(ov) if np.std(ov) > 0.005 else ''} · "
                     f"{np.mean([sum(d['utility'] for d in dd) for dd in ds]):.2f} · "
                     f"{np.mean([sum(d['places'] for d in dd) for dd in ds]):.1f} · "
                     f"{np.mean([sum(d['travel_min'] for d in dd) for dd in ds]):.0f} · "
                     f"{np.mean([sum(d['money_gbp'] for d in dd) for dd in ds]):.0f} · "
                     f"{np.mean([sum(d['left_at_end_min'] or 0 for d in dd) for dd in ds]):.0f}")
    print(f"| {k} | " + " | ".join(cells) + " |")

print("\n## Discoveries added (Full days)\n")
for c in cfgs:
    found = {}
    for r in runs[c]:
        for x in G8(r["rows"]):
            for d in x["days"]:
                for m in d.get("discoveries") or []:
                    found.setdefault((x["key"], d["date"], m), 0)
                    found[(x["key"], d["date"], m)] += 1
    if found:
        print(f"- {c}: " + "; ".join(f"{k[0]} {k[1]} {k[2]} {n}/{len(runs[c])}" for k, n in sorted(found.items())))
