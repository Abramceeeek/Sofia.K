"""Batch 22 (m403): the tables in report-b22.md that scripts/panel_bench.py's own report does not draw.

Reads the stored panel runs (validation/planner-experiments/data/b22-panel-<arm>.json.gz) and writes
validation/planner-experiments/b22/extra-tables.md:

  1. the paired differences against `base` by day feel (the same cluster bootstrap as the report, over the scenarios
     of that day feel);
  2. the model's chance of Good against the hidden ratings (every card each traveller's model scored);
  3. the main places in each arm's plans that are not in the plans at the highest bar;
  4. the seated rest: who is given it, and how they rate it;
  5. arms compared with `value_choice` at 0.65 directly, not through `base`;
  6. the days that end early by the gate's own lines (m347), counted day by day;
  7. three counts the report quotes (how a later try came to be kept, the plans `level_free` changes, planning time).

    python scripts/panel_b22_tables.py            # from brain/

`compose` (also here) builds an arm with one bar for Balanced days and another for Full days from two runs that differ
only in the bar: a traveller has one day feel and the bar is read for that day feel alone (api.trip_days), so each
traveller's record is the record of the run made at their own bar.

    python scripts/panel_b22_tables.py compose <run at the Balanced bar> <run at the Full bar> <arm name> <out.json>

SYNTHETIC PEOPLE, diagnostic only (m396)."""
import gzip
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import panel_bench as pb  # noqa: E402

DATA = HERE.parents[1] / "validation" / "planner-experiments" / "data"
OUT = HERE.parents[1] / "validation" / "planner-experiments" / "b22" / "extra-tables.md"
REST = "m_rfh_foyers_rest"
BANDS = ((0.0, 0.5), (0.5, 0.57), (0.57, 0.65), (0.65, 0.75), (0.75, 0.85), (0.85, 1.01))
MEASURES = (("exp_mean", "Mean rating of planned places"), ("great_day", "Great or better a day"),
            ("poor_day", "Fine or worse a day"), ("peak", "The day's best place"), ("places_day", "Places a day"),
            ("free_end_min", "Minutes left at the end of the day"), ("travel_min", "Minutes travelled a day"))


def load(arm: str) -> dict:
    with gzip.open(DATA / f"b22-panel-{arm}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def compose(balanced: Path, full: Path, name: str, out: Path) -> None:
    opener = lambda p: gzip.open(p, "rt", encoding="utf-8") if p.suffix == ".gz" else open(p, encoding="utf-8")  # noqa: E731
    with opener(balanced) as f:
        a = json.load(f)
    with opener(full) as f:
        b = json.load(f)
    _, segs = pb.load_panel()
    same = lambda m: {k: v for k, v in m.items() if k not in ("arm", "extra_bar_p", "commit", "wall_s", "capped_searches")}  # noqa: E731
    assert same(a["manifest"]) == same(b["manifest"]), "the two runs differ in more than the bar"
    by_b = {r["key"]: r for r in b["travellers"]}
    recs = [by_b[r["key"]] if segs[r["segment"]]["day_feel"] == "full" else r for r in a["travellers"]]
    ma, mb = a["manifest"], b["manifest"]
    man = ma | {"arm": name, "composed_of": [ma["arm"], mb["arm"]],
                "extra_bar_p": {"balanced": ma["extra_bar_p"]["balanced"], "full": mb["extra_bar_p"]["full"]},
                "commit": ma["commit"] if ma["commit"] == mb["commit"] else f"{ma['commit']}, {mb['commit']}",
                "wall_s": ma["wall_s"] + mb["wall_s"],
                "capped_searches": ma.get("capped_searches", 0) + mb.get("capped_searches", 0)}
    out.write_text(json.dumps({"manifest": man, "travellers": recs}), encoding="utf-8")
    print(f"{name}: {len(recs)} travellers, {sum(segs[r['segment']]['day_feel'] == 'full' for r in recs)} from {mb['arm']}")


def main() -> None:
    from brain import dayplan
    from brain.config import DATA_DIR
    from brain.population import load_population
    people, segs = pb.load_panel()
    by_key = {t["key"]: t for t in people}
    feel = {t["key"]: segs[t["segment"]]["day_feel"] for t in people}
    ins = json.loads((pb.PANEL / "instrument.json").read_text(encoding="utf-8"))
    key_cards = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    facts, targets = pb.card_facts(), dict(dayplan.PACE_TRAVEL_BUDGET)
    answered = {t["key"]: pb.answered_cards(t, segs[t["segment"]], ins, key_cards, facts) for t in people}
    arms = ("base", "vc_050", "vc_057", "vc_065", "vc_075", "vc_085", "vc_mixed", "rec_vc", "rec_vc_mixed", "lvl_vc",
            "lvl_vc_top13")
    raw = {a: {r["key"]: r for r in load(a)["travellers"]} for a in arms}
    rows = {a: [pb.score(r, by_key[k], segs[r["segment"]], key_cards, targets, answered[k]) for k, r in recs.items()]
            for a, recs in raw.items()}
    cell = lambda p: f"{p['mean']:+.3f} ({p['lo']:+.3f} to {p['hi']:+.3f})"  # noqa: E731
    L = ["# Batch 22: the tables behind report-b22.md that the panel report does not draw", "",
         "**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_b22_tables.py` from the stored "
         "runs (`data/b22-panel-<arm>.json.gz`). Intervals are the panel report's own cluster bootstrap (scenarios "
         "drawn with replacement), here over the scenarios of one day feel, so they are wide.", "",
         "## 1. Each bar against `base`, by day feel", ""]
    for which in ("balanced", "full"):
        a = [r for r in rows["base"] if feel[r["key"]] == which]
        L += [f"### {which.capitalize()} ({len(a)} travellers)", "",
              "| Measure | " + " | ".join(x.replace("vc_0", "0.") for x in arms[1:6]) + " |", "|---|" + "---|" * 5]
        for k, label in MEASURES:
            L.append(f"| {label} | " + " | ".join(
                cell(pb.paired(a, [r for r in rows[x] if feel[r["key"]] == which], k)) for x in arms[1:6]) + " |")
        L.append("")
    L += ["### The recommended setting as one arm (Balanced 0.65, Full 0.5), all 160 travellers", "",
          "| Measure | `vc_mixed` minus `base` | `rec_vc_mixed` (with `loved_value`) minus `base` |", "|---|---|---|"]
    for k, label in MEASURES:
        L.append(f"| {label} | {cell(pb.paired(rows['base'], rows['vc_mixed'], k))} | "
                 f"{cell(pb.paired(rows['base'], rows['rec_vc_mixed'], k))} |")
    # 2. the model's chance of Good against the hidden ratings
    pop = load_population(DATA_DIR / "priors.yaml")
    scale, floor = pop.scales["rating"], pop.cutpoints["rating"][1]
    p_good = lambda u: 1.0 / (1.0 + math.exp(-scale * (u - floor)))  # noqa: E731
    pairs = [(p_good(u), by_key[k]["truth"][c]) for k, r in raw["base"].items() for c, u in r["appeal"].items()
             if c in by_key[k]["truth"]]
    L += ["", "## 2. The model's chance of Good against the hidden ratings", "",
          "Every card each traveller's model scored (`base`; the model is the same in every `value_choice` arm). The "
          "chance is the one the bar is set in: the logistic of the rating scale times the appeal over the floor.", "",
          "| The model's chance of Good | Traveller-cards | Mean chance | Good or better by the hidden rating | "
          "Great or better | Mean rating |", "|---|---|---|---|---|---|"]
    for lo, hi in (*BANDS, (0.0, 1.01)):
        sel = [(p, t) for p, t in pairs if lo <= p < hi]
        name = "all" if (lo, hi) == (0.0, 1.01) else f"under {hi:g}" if lo == 0 else f"{lo:g} and over" if hi > 1 \
            else f"{lo:g} to {hi:g}"
        L.append(f"| {name} | {len(sel)} | {sum(p for p, _ in sel) / len(sel):.2f} | "
                 f"{sum(t >= 3 for _, t in sel) / len(sel):.0%} | {sum(t >= 4 for _, t in sel) / len(sel):.0%} | "
                 f"{sum(t for _, t in sel) / len(sel):.2f} |")
    # 3. the places a lower bar adds: main places only (not a meal, a coffee, their own time or the seated rest)
    def mains(rec: dict) -> set[str]:
        return {st["id"] for d in rec["days"] for st in d["stops"] if pb.main_place(st)}
    L += ["", "## 3. The main places in the plans that are not in the plans at 0.85", "",
          "Sets of main places over the whole trip, traveller by traveller (not a meal, a coffee, their own time or "
          "the seated rest). At 0.85 a fuller day is kept on 7 of 340 stretches, so its plans are close to the days "
          "as asked. The places counted here are the ones that differ from those plans: the extra places, and places "
          "swapped for others. No interval: a description.", "",
          "| Arm | Main places not in the plans at 0.85 | Great or better | Fine or worse | Mean rating | "
          "Of them, under the arm's own bar by the model | Main places in both | Their mean rating |",
          "|---|---|---|---|---|---|---|---|"]
    bars = {"vc_075": 0.75, "vc_065": 0.65, "vc_057": 0.57, "vc_050": 0.5, "base": 0.65}
    for a in ("vc_075", "vc_065", "vc_057", "vc_050", "base"):
        add, keep, under = [], [], 0
        for k in raw["vc_085"]:
            truth, hi, lo = by_key[k]["truth"], mains(raw["vc_085"][k]), mains(raw[a][k])
            add += [truth[c] for c in lo - hi if c in truth]
            keep += [truth[c] for c in lo & hi if c in truth]
            under += sum(p_good(raw[a][k]["appeal"][c]) < bars[a] for c in lo - hi if c in raw[a][k]["appeal"])
        L.append(f"| {a} | {len(add)} | {sum(x >= 4 for x in add) / len(add):.0%} | "
                 f"{sum(x <= 2 for x in add) / len(add):.0%} | {sum(add) / len(add):.2f} | {under / len(add):.0%} | "
                 f"{len(keep)} | {sum(keep) / len(keep):.2f} |")
    every = [by_key[k]["truth"][c] for k, r in raw["vc_085"].items() for c in mains(r) if c in by_key[k]["truth"]]
    L.append(f"| *every main place in the plans at 0.85* | *{len(every)}* | *{sum(x >= 4 for x in every) / len(every):.0%}* | "
             f"*{sum(x <= 2 for x in every) / len(every):.0%}* | *{sum(every) / len(every):.2f}* | | | |")
    L += ["", "The places under the bar are of three kinds: a place asked for that was swapped in, a place that took "
          "the seated rest's stop (both are places asked for, which may be under the bar), and an extra the count "
          "allowed. The solver's rule (m335) is a count: at most as many places under the bar as the number asked "
          "for, so a day with one place more holds at least one place over it, not necessarily the one that was "
          "added. `base` is measured against the 0.65 line it uses."]
    # 4. the seated rest
    hidden = [t["truth"][REST] for t in people]
    chance = [p_good(r["appeal"][REST]) for r in raw["base"].values() if REST in r["appeal"]]
    L += ["", "## 4. The seated rest (`m_rfh_foyers_rest`, the one card with the feeling word \"Resting\")", "",
          f"Hidden rating over all {len(hidden)} travellers: mean {sum(hidden) / len(hidden):.2f}; Great or better "
          f"{sum(x >= 4 for x in hidden)}, Good {sum(x == 3 for x in hidden)}, Fine or worse {sum(x <= 2 for x in hidden)}. "
          f"The model's chance of Good for it: mean {sum(chance) / len(chance):.2f}; "
          f"0.65 or more for {sum(p >= 0.65 for p in chance) / len(chance):.0%} of travellers.", "",
          "| Arm | Days it is planned on | Travellers given it | Their mean hidden rating of it | "
          "Days short of the places asked | of which it is in the day |", "|---|---|---|---|---|---|"]
    for a in ("base", "vc_050", "vc_065", "vc_075", "vc_085", "lvl_vc"):
        days = given = short = short_rest = 0
        rated = []
        for k, r in raw[a].items():
            ids = {(d["date"], st["id"]) for d in r["days"] for st in d["stops"]}
            n = sum(1 for _, i in ids if i == REST)
            days += n
            given += bool(n)
            rated += [by_key[k]["truth"][REST]] * bool(n)
            for date, asked in (r.get("asked_by_day") or {}).items():
                sts = [st for d in r["days"] if d["date"] == date and d["part"] == "plan" for st in d["stops"]]
                if asked is not None and sum(pb.main_place(st) for st in sts) < asked:
                    short += 1
                    short_rest += any(st["id"] == REST for st in sts)
        L.append(f"| {a} | {days} | {given} | {f'{sum(rated) / len(rated):.2f}' if rated else '–'} | {short} | "
                 f"{short_rest} |")
    # 5. arms against value_choice at 0.65
    L += ["", "## 5. Against `value_choice` at 0.65 directly", "",
          "| Measure | `rec_vc` (with `loved_value`) | `lvl_vc` (with `level_free`) | `lvl_vc_top13` |", "|---|---|---|---|"]
    for k, label in MEASURES:
        L.append(f"| {label} | " + " | ".join(cell(pb.paired(rows["vc_065"], rows[x], k))
                                               for x in ("rec_vc", "lvl_vc", "lvl_vc_top13")) + " |")
    for x in ("rec_vc", "lvl_vc"):
        p = pb.paired(rows["vc_065"], rows[x], "exp_mean")
        L.append(f"\n`{x}`: on the mean rating of their places {p['better']} travellers are higher, {p['same']} the same "
                 f"and {p['worse']} lower (line 0.10).")
    # 6. days that end early by the gate's own lines (m347's G2b)
    L += ["", "## 6. Days that end early, by the gate's own lines", "",
          "m347's G2b: a Full day ends no more than 45 minutes early and a Balanced day no more than 90, from the last "
          "stop's end to the day's end. Counted day by day (the report's \"minutes left\" is a mean).", "",
          "| Arm | Full days ending more than 45 min early | Balanced days ending more than 90 min early |", "|---|---|---|"]
    for a in ("base", "vc_050", "vc_057", "vc_065", "vc_075", "vc_085", "vc_mixed", "rec_vc", "rec_vc_mixed"):
        n = {"full": [0, 0], "balanced": [0, 0]}
        for k, r in raw[a].items():
            if feel[k] not in n:
                continue
            end = dayplan.parse_hhmm(segs[r["segment"]]["trip"]["day_end"])
            for day in sorted({d["date"] for d in r["days"] if d["stops"]}):
                last = max(dayplan.parse_hhmm(st["depart"]) for d in r["days"] if d["date"] == day for st in d["stops"])
                n[feel[k]][0] += end - last > (45 if feel[k] == "full" else 90)
                n[feel[k]][1] += 1
        L.append(f"| {a} | {n['full'][0]} of {n['full'][1]} | {n['balanced'][0]} of {n['balanced'][1]} |")
    # 7. how each stretch's later try came to be kept, the plans level_free changes, and the time planning took
    by: dict = {}
    for r in raw["vc_065"].values():
        for e in r.get("choice_log") or []:
            if e["step"] == "try":
                by.setdefault((r["key"], e["date"], e["part"]), []).append(e)
    later = [t for t in by.values() if (k := [x for x in t if x["took"]][-1])["extra"] and k["places"] == k["need"]]
    fell = sum(t[0]["places"] < t[0]["need"] for t in later)
    plan = lambda r: [(d["date"], d["part"], [(st["id"], st["arrive"], st["depart"]) for st in d["stops"]]) for d in r["days"]]  # noqa: E731
    differ = sum(plan(raw["lvl_vc"][k]) != plan(raw["vc_065"][k]) for k in raw["vc_065"])
    L += ["", "## 7. Three counts the report quotes", "",
          f"- At 0.65, {len(later)} stretches kept a later try, with more stops, that held exactly the places asked "
          f"for: in {fell} the first try had fallen short of them (a stop spent on the rest), in {len(later) - fell} "
          "the later try was worth more.",
          f"- `lvl_vc` and `vc_065` give {differ} of {len(raw['vc_065'])} travellers a different plan (any stop or time).",
          "- Planning time for the 160 travellers (three workers, 100 solutions a second; the sweep shared the machine "
          "with gate runs, so these are rough): " + ", ".join(
              f"`{a}` {load(a)['manifest']['wall_s']:.0f} s" for a in ("base", "vc_050", "vc_065", "vc_075", "vc_085")) + ".",
          "  With `value_choice` every try of a stretch is searched (without it the tries stop once no minutes are "
          "wrong), and a short stretch may be planned once more without the rest."]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "compose":
        compose(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], Path(sys.argv[5]))
    else:
        main()
