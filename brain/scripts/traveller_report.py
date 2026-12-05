"""m389 (Batch 18): each traveller's outcome, not only the total, for every planner benchmark.

Abram (Batch 18): "ODYS cannot optimise only the total score across everyone... Personalisation means improving the
experience of each person, not maximising a combined number." This report is the standard every benchmark shows
(validation/planner-experiments/personalisation-b18.md, section 3, defines each measure).

Usage (from brain/):

  python scripts/traveller_report.py report \
      --config today ../validation/planner-experiments/data/b17-final-eval-base.json.gz \
      --config strongest "../validation/planner-experiments/data/b17-final-eval-daylight+fast_search+*.json.gz" \
      [--config ...] [--baseline today] [--utilities FILE.json] [--per-day 0.10] [--k 2] [--out FILE.md]

  python scripts/traveller_report.py utilities --out FILE.json [--experiments "fast_search,..."]

`report`: each --config is a name and one or more run files (globs allowed): the gzipped bundles in
validation/planner-experiments/data/ or the per-run files `bench-TAG-CFG-rN.json` that scripts/bench_quality.py
writes. A run is one `repeat` of one file. The first --config is the baseline unless --baseline names another. Fields
the files may lack are reported as "n/a", never guessed: per-stop predicted enjoyment and chance of Good (from `pred`
or a `stops_detail` list), a match class per stop, money, and each day's `travel_budget` record ({minutes, target,
hard_max, over_target_min, to_loved_min, to_must_go_min, exception, hard_violation}).

`utilities`: each gate traveller's predicted enjoyment of every card on each trip day, by their own weights, captured
from the real planning code with the solver replaced by a stub (nothing is searched; a few seconds). Pass the file to
`report --utilities` so files without per-stop predictions still get chances of Good for the places a change adds.

Own value is PlanNotes.value: the places' predicted enjoyment less each journey's cost, by the person's own weights,
in model units (never pounds). Its zero is the utility scale's zero (a chance of Good of about 0.68), so a change that
adds or removes places is also shown with free time valued at the planner's floor (`Δ at floor zero`): when the two
disagree, the verdict depends on what an hour of free time is worth to that person, which the model doesn't know.
"""
from __future__ import annotations

import argparse
import glob
import gzip
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

OWN_FIELD = "own_value"   # m387: or "own_value_full" (every journey at its full cost), with --value full
STRONG_P = 0.65          # dayplan.EXTRA_MIN_P: the strong-match bar (an extra place's chance of Good, at least)
WEAK_CLASSES = {"low_confidence", "poor_match", "not_suitable"}   # match engine classes below good discovery
GATE_TRAVEL_SLACK = 20   # london_gate.TRAVEL_SLACK: G11 lets a day run this many minutes over its pace's target
PER_DAY = 0.10           # dayplan.NUDGE_CAP: the own value the planner already gives up per day as a near tie (D113)
EXTRA_KEYS = ("priya+history_day",)   # not one of the gate's eight travellers (left out unless --all-rows)
SLOT_PREFIXES = ("lunch@", "dinner@", "coffee@", "mine")


# ---- loading -----------------------------------------------------------------------------------------------------

def load_runs(paths: list[str]) -> list[dict]:
    """Every run in these files: [{file, commit, experiments, repeat, rows}], one per (file, repeat)."""
    files: list[str] = []
    for p in paths:
        hits = sorted(glob.glob(p))
        files += hits if hits else [p]
    runs = []
    for f in files:
        raw = gzip.open(f, "rt").read() if f.endswith(".gz") else Path(f).read_text()
        d = json.loads(raw)
        d = d if isinstance(d, dict) else {"rows": d}
        commit = d.get("commit")
        commit = ",".join(commit) if isinstance(commit, list) else str(commit or "?")
        by_rep: dict = {}
        for r in d.get("rows") or []:
            by_rep.setdefault(r.get("repeat", 0), []).append(r)
        for rep in sorted(by_rep):
            runs.append({"file": Path(f).name, "commit": commit, "experiments": d.get("experiments") or [],
                         "repeat": rep, "rows": by_rep[rep]})
    if not runs:
        raise SystemExit(f"no runs in {paths}")
    return runs


def population() -> tuple[float, float]:
    """(floor, scale): the planner's floor (the rating model's Good cutpoint) and the rating scale, from priors.yaml."""
    try:
        sys.path.insert(0, str(ROOT / "src"))
        from brain.population import load_population
        pop = load_population(ROOT / "data" / "priors.yaml")
        return float(pop.cutpoints["rating"][1]), float(pop.scales["rating"])
    except Exception:  # noqa: BLE001
        return -0.75, 1.0


def p_good(u: float | None, floor: float, scale: float) -> float | None:
    """The rating model's chance of Good or better (explain.p_good)."""
    return None if u is None else 1.0 / (1.0 + math.exp(-(scale * u - floor)))


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def stops_of(day: dict) -> list[dict]:
    """A day's stops as dicts {id, place, predicted, p_good, travel_min, cls}, from whatever the file carries:
    `stops_detail` (a list of dicts), else `pred` ([id, predicted, rateable, travel_min, (p_good)]), else `stops`."""
    out = []
    if isinstance(day.get("stops_detail"), list):
        for s in day["stops_detail"]:
            sid = s.get("id") or s.get("moment_id") or s.get("card")
            out.append({"id": sid, "place": bool(s.get("rateable", not str(sid).startswith(SLOT_PREFIXES))),
                        "predicted": _num(s.get("predicted", s.get("enjoyment"))),
                        "p_good": _num(s.get("p_good", s.get("chance_good"))),
                        "travel_min": _num(s.get("travel_min")), "cls": s.get("match_class", s.get("class"))})
        return out
    if isinstance(day.get("pred"), list) and day["pred"]:
        for e in day["pred"]:
            e = list(e) + [None] * 5
            out.append({"id": e[0], "place": bool(e[2]) if e[2] is not None else not str(e[0]).startswith(SLOT_PREFIXES),
                        "predicted": _num(e[1]), "p_good": _num(e[4]), "travel_min": _num(e[3]), "cls": None})
        return out
    return [{"id": s, "place": not str(s).startswith(SLOT_PREFIXES), "predicted": None, "p_good": None,
             "travel_min": None, "cls": None} for s in day.get("stops") or []]


def base_id(sid: str) -> str:
    return str(sid).split("#")[0]


# ---- one traveller in one run -------------------------------------------------------------------------------------

def trip(row: dict, util: dict | None, floor: float, scale: float, targets: dict) -> dict:
    """A traveller's trip in one run: totals over its planned days, and each place's chance of Good where known."""
    days = [d for d in row.get("days") or [] if d.get("stops")]
    own = [d.get(OWN_FIELD) for d in days]
    money = [d.get("money_gbp") for d in days]
    places: dict[str, dict] = {}
    travel, over, hard, over_days, derived = 0, 0, 0, 0, False
    for d in days:
        sts = stops_of(d)
        u_day = ((util or {}).get(row["key"]) or {}).get(d.get("date")) or {}
        disc = set(d.get("discoveries") or [])
        for s in sts:
            if not s["place"]:
                continue
            b = base_id(s["id"])
            pred = s["predicted"] if s["predicted"] is not None else u_day.get(b)
            pg = s["p_good"] if s["p_good"] is not None else p_good(pred, floor, scale)
            places[b] = {"date": d.get("date"), "predicted": pred, "p_good": pg, "cls": s["cls"],
                         "discovery": b in disc}
        tm = d.get("travel_min")
        if tm is None:
            tm = sum(s["travel_min"] or 0 for s in sts) if any(s["travel_min"] is not None for s in sts) else None
        travel += tm or 0
        tb = d.get("travel_budget")
        if isinstance(tb, dict):   # the lead's record (Batch 18): the gate's own hard/soft split
            o = tb.get("over_target_min")
            if o is None and tb.get("minutes") is not None and tb.get("target") is not None:
                o = max(0, tb["minutes"] - tb["target"])
            over += o or 0
            over_days += bool(o)
            hard += bool(tb.get("hard_violation"))
        elif tm is not None and targets.get(row["key"]):   # derived: the pace's target, G11's slack as the limit
            derived = True
            o = max(0, tm - targets[row["key"]])
            over += o
            over_days += bool(o)
            hard += tm > targets[row["key"]] + GATE_TRAVEL_SLACK
    n_places = sum(d.get("places") or 0 for d in days)
    fails = row.get("fails") or {}
    return {"days": len(days), "own": sum(own) if own and all(v is not None for v in own) else None,
            "enjoyment": sum(d.get("utility") or 0 for d in days), "places": n_places,
            # m392: the journey burden in model units (every journey at full cost), and days that are a must-go's
            # accepted exception to the soft target
            "burden": (sum(d["journey_burden"] for d in days) if days and all(d.get("journey_burden") is not None
                                                                              for d in days) else None),
            "exceptions": sum(((d.get("travel_budget") or {}).get("exception") == "must_go") for d in days),
            "places_set": places, "travel": travel,
            "money": sum(money) if money and all(v is not None for v in money) else None,
            "left": sum(d.get("left_at_end_min") or 0 for d in days),
            "discoveries": sum(len(d.get("discoveries") or []) for d in days),
            "over_min": over, "over_days": over_days, "hard": hard, "derived_budget": derived,
            "fails": sum(fails.values()), "G11": fails.get("G11", 0), "G12": fails.get("G12", 0),
            "stops": tuple(tuple(d.get("stops") or []) for d in days)}


def travel_targets() -> dict:
    """Each gate traveller's daily travel target by their stated pace (planner.PACE_TRAVEL_BUDGET), for files without
    a `travel_budget` record. Empty if the gate's travellers can't be loaded."""
    try:
        sys.path[:0] = [str(ROOT / "src"), str(HERE)]
        from brain.planner import PACE_TRAVEL_BUDGET
        import london_examples as ex
        people = {p["key"]: p for p in ex.PEOPLE}
        keys = list(people) + ["jonas+full", "friends+relaxed"]   # london_gate.VARIANTS: the same profiles
        return {k: PACE_TRAVEL_BUDGET.get(people[k.split("+")[0]]["profile"].get("activity") or "unstated")
                for k in keys}
    except Exception:  # noqa: BLE001
        return {}


# ---- statistics -------------------------------------------------------------------------------------------------

def mean(v: list[float]) -> float:
    return sum(v) / len(v)


def sd(v: list[float]) -> float:
    return statistics.stdev(v) if len(v) > 1 else 0.0


def verdict(a: list[float], b: list[float], days: int, per_day: float, k: float) -> dict:
    """B against baseline A for one traveller: the change in mean own value, the threshold for "unchanged"
    (the larger of per_day × days and k standard errors of the difference), the verdict, and whether every run agrees
    (every B run above every A run, or every one below)."""
    d = mean(b) - mean(a)
    se = math.sqrt(sd(a) ** 2 / len(a) + sd(b) ** 2 / len(b))
    thr = max(per_day * max(1, days), k * se)
    v = "improved" if d > thr else "worse" if d < -thr else "unchanged"
    agree = min(b) > max(a) or max(b) < min(a)
    return {"delta": d, "se": se, "thr": thr, "verdict": v, "agree": agree}


# ---- the report -------------------------------------------------------------------------------------------------

def build(configs: list[tuple[str, list[dict]]], baseline: str, util: dict | None = None, per_day: float = PER_DAY,
          k: float = 2.0, all_rows: bool = False, targets: dict | None = None) -> dict:
    """Every measure, per traveller and per configuration (the data behind `markdown`)."""
    floor, scale = (util.get("floor"), util.get("scale")) if util and util.get("floor") is not None else population()
    u = (util or {}).get("u") if util else None
    targets = travel_targets() if targets is None else targets
    data: dict = {}
    for name, runs in configs:
        per: dict = {}
        for r in runs:
            for row in r["rows"]:
                if not all_rows and row["key"] in EXTRA_KEYS:
                    continue
                per.setdefault(row["key"], []).append(trip(row, u, floor, scale, targets))
        data[name] = {"runs": runs, "trav": per}
    keys = list(dict.fromkeys(k_ for _, runs in configs for r in runs for row in r["rows"]
                              if all_rows or row["key"] not in EXTRA_KEYS for k_ in [row["key"]]))
    out = {"floor": floor, "scale": scale, "keys": keys, "baseline": baseline, "configs": {}, "per_day": per_day,
           "k": k}
    A = data[baseline]["trav"]
    for name, _ in configs:
        T = data[name]["trav"]
        runs = data[name]["runs"]
        cfg = {"files": sorted({r["file"] for r in runs}), "commits": sorted({r["commit"] for r in runs}),
               "experiments": sorted({x for r in runs for x in r["experiments"]}), "n_runs": len(runs),
               "per_run": per_run_totals(runs, all_rows, u, floor, scale, targets), "trav": {}}
        for key in keys:
            if key not in T:
                continue
            ts = T[key]
            row = {"n": len(ts), **{m: _mean_sd([t[m] for t in ts]) for m in
                                     ("own", "enjoyment", "burden", "places", "travel", "money", "left", "discoveries",
                                      "over_min", "over_days", "hard", "exceptions", "G11", "G12", "fails")},
                   "days": max(t["days"] for t in ts), "same_trip": len({t["stops"] for t in ts}) == 1,
                   "derived_budget": any(t["derived_budget"] for t in ts)}
            if name != baseline and key in A:
                a, b = A[key], ts
                ao, bo = [t["own"] for t in a], [t["own"] for t in b]
                if all(v is not None for v in ao + bo):
                    row["vs"] = verdict(ao, bo, max(t["days"] for t in a), per_day, k)
                    # the same change with free time valued at the planner's floor (each place counts u − floor)
                    af = [t["own"] - floor * t["places"] for t in a]
                    bf = [t["own"] - floor * t["places"] for t in b]
                    row["vs"]["delta_floor"] = mean(bf) - mean(af)
                    row["vs"]["zero_dependent"] = (row["vs"]["verdict"] != "unchanged" and
                                                   (row["vs"]["delta_floor"] > 0) != (row["vs"]["delta"] > 0))
                for m in ("enjoyment", "burden", "places", "travel", "money", "left", "over_min", "hard", "exceptions",
                          "G11", "G12"):
                    av, bv = [t[m] for t in a], [t[m] for t in b]
                    row.setdefault("d", {})[m] = (mean(bv) - mean(av)) if all(
                        v is not None for v in av + bv) else None
                row["added"] = added_places(a, b)
            cfg["trav"][key] = row
        out["configs"][name] = cfg
    return out


def _mean_sd(v: list) -> tuple | None:
    v = [x for x in v if x is not None]
    return (mean(v), sd(v), min(v), max(v)) if v else None


def modal_places(ts: list[dict]) -> dict:
    """The places of the trip seen most often across runs (with each place's details)."""
    c = Counter(tuple(sorted(t["places_set"])) for t in ts)
    top = c.most_common(1)[0][0]
    pick = next(t for t in ts if tuple(sorted(t["places_set"])) == top)
    return pick["places_set"]


def added_places(a: list[dict], b: list[dict]) -> list[dict]:
    """Places in B's usual trip that A's usual trip doesn't have (a place moved to another day isn't added). Weak:
    a chance of Good below the strong-match bar, or a match class below good discovery. `weak` is None when neither
    is known."""
    pa, pb = modal_places(a), modal_places(b)
    out = []
    for pid in sorted(set(pb) - set(pa)):
        x = pb[pid]
        pg, cls = x["p_good"], x["cls"]
        weak = None
        if pg is not None:
            weak = pg < STRONG_P
        if cls is not None:
            weak = bool(weak) or cls in WEAK_CLASSES
        out.append({"id": pid, "date": x["date"], "p_good": pg, "cls": cls, "discovery": x["discovery"],
                    "weak": weak})
    return out


def per_run_totals(runs: list[dict], all_rows: bool, u, floor, scale, targets) -> list[dict]:
    out = []
    for r in runs:
        ts = [trip(row, u, floor, scale, targets) for row in r["rows"] if all_rows or row["key"] not in EXTRA_KEYS]
        own = [t["own"] for t in ts]
        out.append({"own": sum(own) if all(v is not None for v in own) else None,
                    "fails": sum(t["fails"] for t in ts), "G11": sum(t["G11"] for t in ts),
                    "G12": sum(t["G12"] for t in ts), "over_min": sum(t["over_min"] for t in ts),
                    "over_days": sum(t["over_days"] for t in ts), "hard": sum(t["hard"] for t in ts)})
    return out


def _f(x, nd=2, sign=False) -> str:
    if x is None:
        return "n/a"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def _ms(t, nd=2) -> str:
    """mean (sd) when the runs differ, else the value."""
    if t is None:
        return "n/a"
    m, s = t[0], t[1]
    return f"{m:.{nd}f}" + (f" (sd {s:.{nd}f})" if s > 0.5 * 10 ** -nd else "")


def markdown(rep: dict) -> str:
    base = rep["baseline"]
    L = ["# Each traveller's outcome (scripts/traveller_report.py)", "",
         f"Baseline: **{base}**. Own value: each day's predicted enjoyment of its places less each journey's cost, by "
         "the person's own weights, summed over the trip (model units, never pounds). A traveller's change is "
         f"**unchanged** when it is within the larger of {rep['per_day']:.2f} a planned day (D113's near tie) and "
         f"{rep['k']:g} standard errors of the run-to-run spread. **Runs agree**: every run of the configuration is on "
         "the same side of every baseline run. **Δ at floor zero**: the same change with free time valued at the "
         f"planner's floor ({rep['floor']:+.2f}), so each place counts its enjoyment above the floor; where the sign "
         "differs, the verdict depends on the value of free time. **Weak addition**: a place the configuration's usual "
         f"trip has and the baseline's doesn't, with a chance of Good below {STRONG_P:.2f} (the strong-match bar) or a "
         "match class below good discovery.", ""]
    for name, c in rep["configs"].items():
        L.append(f"- **{name}**: {c['n_runs']} runs; files {', '.join(c['files'])}; commit {', '.join(c['commits'])}; "
                 f"experiments {', '.join(c['experiments']) or 'none'}")
    L += ["", "## Overall", ""]
    names = list(rep["configs"])
    L += ["| Measure | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]

    def per_run(c, m):
        v = [r[m] for r in rep["configs"][c]["per_run"]]
        return ", ".join(str(x) if x is not None else "n/a" for x in v)

    def own_total(c):
        v = [r["own"] for r in rep["configs"][c]["per_run"] if r["own"] is not None]
        return f"{mean(v):.2f} (sd {sd(v):.2f})" if v else "n/a"

    rows = [("Gate failures per run", lambda c: per_run(c, "fails")),
            ("G11 (travel) per run", lambda c: per_run(c, "G11")),
            ("Days over the travel target per run", lambda c: per_run(c, "over_days")),
            ("Minutes over the travel target per run", lambda c: per_run(c, "over_min")),
            ("Days over the hard travel limit per run", lambda c: per_run(c, "hard")),
            ("G12 (route defects) per run", lambda c: per_run(c, "G12")),
            ("Own value, sum of the travellers (sd over runs)", own_total)]
    for label, f in rows:
        L.append(f"| {label} | " + " | ".join(f(c) for c in names) + " |")
    for label, f in (("Mean change per traveller", lambda vs: _f(mean(vs), sign=True) if vs else "n/a"),
                     ("Median change per traveller", lambda vs: _f(statistics.median(vs), sign=True) if vs else "n/a")):
        L.append(f"| {label} | " + " | ".join(
            "—" if c == base else f([t["vs"]["delta"] for t in rep["configs"][c]["trav"].values() if "vs" in t])
            for c in names) + " |")

    def counts(c):
        vs = [t["vs"] for t in rep["configs"][c]["trav"].values() if "vs" in t]
        if c == base:
            return "—"
        n = Counter(v["verdict"] for v in vs)
        dep = sum(v["zero_dependent"] for v in vs)
        return f"{n['improved']} / {n['unchanged']} / {n['worse']}" + (f" ({dep} zero-dependent)" if dep else "")

    def worst(c):
        tr = [(k, t["vs"]) for k, t in rep["configs"][c]["trav"].items() if "vs" in t]
        if c == base or not tr:
            return "—"
        k, v = min(tr, key=lambda kv: kv[1]["delta"])
        return f"{k} {v['delta']:+.2f}" + (" (runs agree)" if v["agree"] else "")

    def without_top(c):
        tr = [t["vs"]["delta"] for t in rep["configs"][c]["trav"].values() if "vs" in t]
        if c == base or len(tr) < 2:
            return "—"
        return f"{sum(tr):+.2f}; {sum(tr) - max(tr):+.2f} without the largest gain"

    def summed(c, m, nd):
        if c == base:
            return "—"
        v = [t["d"][m] for t in rep["configs"][c]["trav"].values() if "d" in t]
        return "n/a" if not v or any(x is None for x in v) else _f(sum(v), nd, sign=True)

    def weak(c):
        if c == base:
            return "—"
        ad = [a for t in rep["configs"][c]["trav"].values() for a in t.get("added", [])]
        w = sum(a["weak"] is True for a in ad)
        unk = sum(a["weak"] is None for a in ad)
        return f"{w} weak of {len(ad)} added" + (f" ({unk} unknown: no per-stop prediction)" if unk else "")

    for label, f in (("Improved / unchanged / worse", counts), ("Worst individual change", worst),
                     ("Sum of changes", without_top), ("Extra money per adult, all trips (£)", lambda c: summed(c, "money", 0)),
                     ("Extra journey minutes, all trips", lambda c: summed(c, "travel", 0)),
                     ("Extra places, all trips", lambda c: summed(c, "places", 1)),
                     ("Places added to the trips", weak)):
        L.append(f"| {label} | " + " | ".join(f(c) for c in names) + " |")
    if any(t.get("derived_budget") for c in rep["configs"].values() for t in c["trav"].values()):
        L += ["", "_Travel target and hard limit derived from each traveller's pace (target + "
                  f"{GATE_TRAVEL_SLACK} min, G11's allowance): the files carry no `travel_budget` record._"]
    for name, c in rep["configs"].items():
        if name == base:
            continue
        L += ["", f"## {name} against {base}, by traveller", "",
              "| Traveller | Runs | Own value, baseline | Own value | Change | Unchanged within | Verdict | Runs agree | "
              "Δ at floor zero | Δ experience value | Δ journey burden | Δ places | Δ journey min | Δ £ an adult | "
              "Δ min left at end | Over target: days (min) | Hard limit days | Must-go exception days | G11 | G12 | "
              "Added places (weak) |",
              "|---|" + "---|" * 20]
        for key, t in c["trav"].items():
            b0 = rep["configs"][base]["trav"].get(key)
            v, d = t.get("vs"), t.get("d", {})
            ad = t.get("added", [])
            L.append(f"| {key} | {t['n']} | {_ms(b0['own']) if b0 else 'n/a'} | {_ms(t['own'])} | "
                     f"{_f(v['delta'], sign=True) if v else 'n/a'} | {_f(v['thr']) if v else 'n/a'} | "
                     f"{('**' + v['verdict'] + '**') if v and v['verdict'] == 'worse' else (v['verdict'] if v else 'n/a')}"
                     f"{' (zero-dependent)' if v and v['zero_dependent'] else ''} | "
                     f"{('yes' if v['agree'] else 'no') if v else 'n/a'} | {_f(v['delta_floor'], sign=True) if v else 'n/a'} | "
                     f"{_f(d.get('enjoyment'), sign=True)} | {_f(d.get('burden'), sign=True)} | "
                     f"{_f(d.get('places'), 1, sign=True)} | "
                     f"{_f(d.get('travel'), 0, sign=True)} | {_f(d.get('money'), 0, sign=True)} | "
                     f"{_f(d.get('left'), 0, sign=True)} | {_ms(t['over_days'], 1)} ({_ms(t['over_min'], 0)}) | "
                     f"{_ms(t['hard'], 1)} | {_ms(t['exceptions'], 1)} | {_ms(t['G11'], 1)} | {_ms(t['G12'], 1)} | "
                     f"{len(ad)} ({sum(a['weak'] is True for a in ad)})" + " |")
        lines = []
        for key, t in c["trav"].items():
            for a in t.get("added", []):
                lines.append(f"- {key}, {a['date']}: {a['id']} · chance of Good "
                             f"{_f(a['p_good']) if a['p_good'] is not None else 'n/a'}"
                             f"{' · class ' + a['cls'] if a['cls'] else ''}{' · labelled a discovery' if a['discovery'] else ''}"
                             f"{' · **weak**' if a['weak'] else ''}")
        if lines:
            L += ["", f"**Places {name}'s usual trips add** (against {base}'s usual trips):", ""] + lines
    return "\n".join(L) + "\n"


# ---- utilities capture (no search) --------------------------------------------------------------------------------

def capture_utilities(experiments: str = "") -> dict:
    """Each gate traveller's predicted enjoyment of every card on each trip day (their own weights; the D113 offset
    left out), from the real trip-days request with the solver replaced by a stub that records its candidates and
    plans nothing. Changes no data; a few seconds."""
    import tempfile
    sys.path[:0] = [str(ROOT / "src"), str(HERE)]
    import brain.dayplan as dp
    import brain.ops as ops
    from brain.api import create_app
    from brain.config import Settings
    from brain.experiments import parse
    from brain.planner import DayPlan
    from fastapi.testclient import TestClient
    import london_examples as ex
    import london_gate as gate
    ops.LIMITS["install"] = (100000, 3600)
    ctx: dict = {}
    u: dict = {}
    real = dp._personal_plan

    def wrapped(*a, **kw):
        ctx["date"], ctx["offset"] = a[3].date, kw.get("offset") is not None
        return real(*a, **kw)

    def stub(cands, *a, **kw):
        if not ctx.get("offset") and ctx.get("key") and ctx.get("date"):
            day = u.setdefault(ctx["key"], {}).setdefault(ctx["date"], {})
            for c in cands:
                if not (c.lunch or c.dinner or c.mine or c.moment_id.startswith("coffee@")):
                    day[c.moment_id] = round(c.utility, 6)
        return DayPlan([], 0.0, None, False, dropped=[c.moment_id for c in cands], status="no solution")

    saved = dp._personal_plan, dp.plan_day
    dp._personal_plan, dp.plan_day = wrapped, stub
    try:
        tmp = tempfile.mkdtemp()
        settings = Settings(today=ex.START, database_url=f"sqlite:///{tmp}/u.db", data_dir=ROOT / "data", admin_token="x",
                            alert_webhook_url=None, planner_time_limit_s=1.0, planner_adaptive=False,
                            planner_experiments=parse(experiments))
        with TestClient(create_app(settings)) as c:
            pop = c.app.state.pop
            for p in gate.travellers():
                r = c.post("/v1/installs", json={"channel": "stranger", "src": "traveller-report",
                                                 "consent": {"version": "2026-09", "research": True,
                                                             "ai_processing": False}})
                h = {"Authorization": f"Bearer {r.json()['token']}"}
                c.put("/v1/me/profile", headers=h, json=p["profile"])
                c.post("/v1/me/swipes", headers=h,
                       json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
                ctx["key"] = p["key"]
                c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]})
    finally:
        dp._personal_plan, dp.plan_day = saved
    return {"floor": float(pop.cutpoints["rating"][1]), "scale": float(pop.scales["rating"]), "u": u}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("report")
    r.add_argument("--config", nargs="+", action="append", required=True, metavar=("NAME", "FILE"),
                   help="a configuration's name, then its run files (globs allowed)")
    r.add_argument("--baseline", help="the configuration the others are compared with (default: the first)")
    r.add_argument("--utilities", help="a file from `utilities`, for files without per-stop predictions")
    r.add_argument("--per-day", type=float, default=PER_DAY, help="'unchanged' within this much own value a day")
    r.add_argument("--k", type=float, default=2.0, help="'unchanged' within this many standard errors")
    r.add_argument("--all-rows", action="store_true", help="include requests that aren't gate travellers")
    r.add_argument("--value", choices=("usual", "full"), default="usual",
                   help="m387: own value as before (`own_value`), or with every journey at its full cost "
                        "(`own_value_full`, the fair measure under travel_budget_v2)")
    r.add_argument("--out")
    u = sub.add_parser("utilities")
    u.add_argument("--experiments", default="")
    u.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "utilities":
        Path(a.out).write_text(json.dumps(capture_utilities(a.experiments)))
        print(f"written {a.out}")
        return
    global OWN_FIELD
    OWN_FIELD = "own_value_full" if a.value == "full" else "own_value"
    configs = []
    for spec in a.config:
        if len(spec) < 2:
            raise SystemExit("--config needs a name and at least one file")
        configs.append((spec[0], load_runs(spec[1:])))
    base = a.baseline or configs[0][0]
    if base not in dict(configs):
        raise SystemExit(f"--baseline {base} isn't one of the configurations")
    util = json.loads(Path(a.utilities).read_text()) if a.utilities else None
    text = markdown(build(configs, base, util, a.per_day, a.k, a.all_rows))
    if a.out:
        Path(a.out).write_text(text)
        print(f"written {a.out}")
    else:
        print(text)


if __name__ == "__main__":
    main()
