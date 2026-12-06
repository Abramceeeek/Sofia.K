"""m404 (after Batch 22): the rest rule (`rest_not_place`) measured against its own pair, arm by arm.

scripts/panel_bench.py's report compares every arm with the first one. The question here is narrower: the same
planner with and without the rule, and apart for the travellers whose plan held the seated rest and for those whose
plan never did (the rule also takes the rest out of the cards the search looks at, so a plan that never held it can
still move). Reads validation/planner-experiments/data/b23-panel-<arm>.json.gz and writes
validation/planner-experiments/b23/extra-tables.md:

  1. each planner with the rule against the same planner without it: the days short of the places asked, and the
     panel report's measures with its own interval (scenarios drawn with replacement);
  2. the same, apart for the travellers who held the rest and those who never did;
  3. what took the rest's stop, day by day, by the hidden ratings;
  4. the days that end early by the gate's own lines (m347);
  5. the time planning took.

    python scripts/panel_b23_tables.py            # from brain/

SYNTHETIC PEOPLE, diagnostic only (m396)."""
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import panel_bench as pb  # noqa: E402

DATA = HERE.parents[1] / "validation" / "planner-experiments" / "data"
OUT = HERE.parents[1] / "validation" / "planner-experiments" / "b23" / "extra-tables.md"
REST = "m_rfh_foyers_rest"
PAIRS = (("legacy", "Today's planner (`det_search` alone)"), ("base", "The development planner"),
         ("rec", "with `loved_value`"), ("rec_vc", "with `loved_value` and `value_choice`"))
MEASURES = (("exp_mean", "Mean rating of planned places"), ("great_day", "Great or better a day"),
            ("poor_day", "Fine or worse a day"), ("peak", "The day's best place"), ("places_day", "Places a day"),
            ("free_end_min", "Minutes left at the end of the day"), ("travel_min", "Minutes travelled a day"))
EARLY = {"full": 45, "balanced": 90}


def load(arm: str) -> dict:
    with gzip.open(DATA / f"b23-panel-{arm}.json.gz", "rt", encoding="utf-8") as f:
        return json.load(f)


def holds_rest(rec: dict) -> bool:
    return any(st["id"] == REST for d in rec["days"] for st in d["stops"])


def plan(rec: dict) -> list:
    return [(d["date"], d["part"], [(st["id"], st["arrive"], st["depart"]) for st in d["stops"]]) for d in rec["days"]]


def short_days(rec: dict) -> set[str]:
    """The dates whose planned day holds fewer main places than the number asked (the panel report's own count)."""
    out = set()
    for date, asked in (rec.get("asked_by_day") or {}).items():
        sts = [st for d in rec["days"] if d["date"] == date and d["part"] == "plan" for st in d["stops"]]
        if asked is not None and sum(pb.main_place(st) for st in sts) < asked:
            out.add(date)
    return out


def main() -> None:
    from brain import dayplan
    from brain.config import DATA_DIR
    people, segs = pb.load_panel()
    by_key = {t["key"]: t for t in people}
    feel = {t["key"]: segs[t["segment"]]["day_feel"] for t in people}
    ins = json.loads((pb.PANEL / "instrument.json").read_text(encoding="utf-8"))
    key_cards = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    facts, targets = pb.card_facts(), dict(dayplan.PACE_TRAVEL_BUDGET)
    answered = {t["key"]: pb.answered_cards(t, segs[t["segment"]], ins, key_cards, facts) for t in people}
    arms = [a + s for a, _ in PAIRS for s in ("", "_rest")]
    runs = {a: load(a) for a in arms}
    raw = {a: {r["key"]: r for r in runs[a]["travellers"]} for a in arms}
    rows = {a: {k: pb.score(r, by_key[k], segs[r["segment"]], key_cards, targets, answered[k]) for k, r in recs.items()}
            for a, recs in raw.items()}
    cell = lambda p: f"{p['mean']:+.3f} ({p['lo']:+.3f} to {p['hi']:+.3f})"  # noqa: E731
    mean = lambda v: f"{sum(v) / len(v):.2f}" if v else "–"  # noqa: E731
    commits = sorted({runs[a]["manifest"]["commit"] for a in arms})
    L = ["# The rest rule (`rest_not_place`, m404): each planner with the rule against the same planner without it", "",
         "**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_b23_tables.py` from the stored "
         f"runs (`data/b23-panel-<arm>.json.gz`, all on commit {', '.join(commits)}, 100 solutions a second). Intervals "
         "are the panel report's own cluster bootstrap (scenarios drawn with replacement). Every difference is the "
         "planner with the rule minus the same planner without it.", "",
         "## 1. The places asked for", "",
         "A day is short when it holds fewer main places than the traveller asked for (not a meal, a coffee, their own "
         "time or a seated rest).", "",
         "| Planner | Travellers given the rest: without the rule | with it | Days short of the places asked, of 340: "
         "without | with | Repaired | Newly short | Still short | Main places planned: without | with |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    held = {}
    for x, label in PAIRS:
        a, b = raw[x], raw[x + "_rest"]
        held[x] = [k for k in a if holds_rest(a[k])]
        sa = {(k, d) for k, r in a.items() for d in short_days(r)}
        sb = {(k, d) for k, r in b.items() for d in short_days(r)}
        mains = lambda recs: sum(pb.main_place(st) for r in recs.values() for d in r["days"] if d["part"] == "plan"  # noqa: E731
                                 for st in d["stops"])
        L.append(f"| {label} | {len(held[x])} | {sum(holds_rest(r) for r in b.values())} | {len(sa)} | {len(sb)} | "
                 f"{len(sa - sb)} | {len(sb - sa)} | {len(sa & sb)} | {mains(a)} | {mains(b)} |")
    L += ["", "No panel traveller asked for the rest by name, and none has it on file as a place they loved (two rated "
          "it Good on an earlier visit, which is not loved), so with the rule nobody is given it. Every day that was "
          "short without the rule belongs to a traveller whose plan held the rest, except under `value_choice`, whose "
          "own rest-free try had already repaired those days.", "",
          "## 2. The panel's measures, all travellers and apart by whether the plan held the rest", ""]
    for x, label in PAIRS:
        a, b = raw[x], raw[x + "_rest"]
        never = [k for k in a if k not in set(held[x])]
        same = lambda keys: sum(plan(a[k]) == plan(b[k]) for k in keys)  # noqa: E731
        L += [f"### {label}", "",
              f"Plans identical with and without the rule: {same(never)} of {len(never)} travellers whose plan never "
              f"held the rest, {same(held[x])} of {len(held[x])} whose plan did.", "",
              f"| Measure | All {len(a)} | Held the rest ({len(held[x])}) | Never held it ({len(never)}) |",
              "|---|---|---|---|"]
        for k, name in MEASURES:
            L.append(f"| {name} | " + " | ".join(
                cell(pb.paired([rows[x][i] for i in keys], [rows[x + "_rest"][i] for i in keys], k))
                for keys in (list(a), held[x], never)) + " |")
        L.append("")
    L += ["\"Places a day\" counts every planned card with a hidden rating, the rest among them, so it falls when a "
          "rest that was an extra goes; section 1 counts main places.", "",
          "## 3. What took the rest's stop", "",
          "The days that held the rest without the rule, compared with the same day with it: sets of main places.", "",
          "| Planner | Days that held the rest | Their hidden rating of it | Main places on those days: without | with | "
          "Places that came in | their mean rating | Great or better | Fine or worse | Places that went | "
          "their mean rating |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for x, label in PAIRS:
        a, b = raw[x], raw[x + "_rest"]
        n = before = after = 0
        rest, came, went = [], [], []
        for k in held[x]:
            truth = by_key[k]["truth"]
            for d in a[k]["days"]:
                if not any(st["id"] == REST for st in d["stops"]):
                    continue
                other = next((e["stops"] for e in b[k]["days"] if (e["date"], e["part"]) == (d["date"], d["part"])), [])
                m1 = {st["id"] for st in d["stops"] if pb.main_place(st)}
                m2 = {st["id"] for st in other if pb.main_place(st)}
                n, before, after = n + 1, before + len(m1), after + len(m2)
                rest.append(truth[REST])
                came += [truth[c] for c in m2 - m1 if c in truth]
                went += [truth[c] for c in m1 - m2 if c in truth]
        L.append(f"| {label} | {n} | {mean(rest)} | {before} | {after} | {len(came)} | {mean(came)} | "
                 f"{sum(v >= 4 for v in came)} | {sum(v <= 2 for v in came)} | {len(went)} | {mean(went)} |")
    L += ["", "The day is planned again without the rest, so more changes than the one stop: places come in and "
          "others go.", "",
          "## 4. Days that end early, by the gate's own lines", "",
          "m347's G2b: a Full day ends no more than 45 minutes early and a Balanced day no more than 90, from the last "
          "stop's end to the day's end.", "",
          "| Planner | Full days ending more than 45 min early: without the rule | with | "
          "Balanced days ending more than 90 min early: without | with |", "|---|---|---|---|---|"]
    for x, label in PAIRS:
        got = []
        for arm in (x, x + "_rest"):
            n = {f: [0, 0] for f in EARLY}
            for k, r in raw[arm].items():
                if feel[k] not in n:
                    continue
                end = dayplan.parse_hhmm(segs[r["segment"]]["trip"]["day_end"])
                for day in sorted({d["date"] for d in r["days"] if d["stops"]}):
                    last = max(dayplan.parse_hhmm(st["depart"]) for d in r["days"] if d["date"] == day
                               for st in d["stops"])
                    n[feel[k]][0] += end - last > EARLY[feel[k]]
                    n[feel[k]][1] += 1
            got.append(n)
        L.append(f"| {label} | {got[0]['full'][0]} of {got[0]['full'][1]} | {got[1]['full'][0]} of {got[1]['full'][1]} | "
                 f"{got[0]['balanced'][0]} of {got[0]['balanced'][1]} | {got[1]['balanced'][0]} of "
                 f"{got[1]['balanced'][1]} |")
    L += ["", "## 5. The time planning took", "",
          "The 160 travellers, three workers; the runs shared the machine with gate runs, so these are rough. Today's "
          "planner has no fast search, and its run without the rule hit the search's time cap "
          f"{runs['legacy']['manifest'].get('capped_searches', 0)} times (the others: none), so that one arm is not "
          "exactly repeatable.", "",
          "| Planner | Without the rule | With it |", "|---|---|---|"]
    for x, label in PAIRS:
        L.append(f"| {label} | {runs[x]['manifest']['wall_s']:.0f} s | {runs[x + '_rest']['manifest']['wall_s']:.0f} s |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
