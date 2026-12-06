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
  5. the time planning took;
  6. the gate's own checks on the panel, by day feel (the review: a Relaxed day can lose its only scheduled break);
  7. the cards that come in most where the rest was, and who is given the Hunterian;
  8. the rule beside the two experiments that plan a break on purpose, `recovery` and `coffee_auto` (when those
     four runs are stored).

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
    # 6. the gate's own checks on the panel, by day feel (each record's own counts, as the panel report totals them)
    def gate_by_feel(recs: dict, check: str) -> dict[str, int]:
        out = {f: 0 for f in ("relaxed", "balanced", "full")}
        for k, r in recs.items():
            out[feel[k]] += int((r.get("gate") or {}).get(check, 0))
        return out
    days_of = {f: sum(len({d["date"] for d in r["days"] if d["part"] == "plan"}) for k, r in raw["base"].items()
                      if feel[k] == f) for f in ("relaxed", "balanced", "full")}
    L += ["", "## 6. The gate's own checks on the panel, by day feel", "",
          "Failures counted by the London gate's checks, run on every panel trip (the checks were written for the "
          "gate's own travellers, so read the change, not the level). G2a: the places asked for. G2b: the day feel "
          "(Relaxed: no place added and no more than 3 hours of visits without a scheduled break, where a seated "
          "rest, a seated meal or a café is one; Balanced and Full: the day does not end too early). G11: travel "
          "over the pace's target. G15: two substantial meals under three hours apart. Each cell is without the rule "
          f"→ with it. The panel's base run has {days_of['relaxed']} Relaxed, {days_of['balanced']} Balanced and "
          f"{days_of['full']} Full days.", "",
          "| Planner | Check | Relaxed | Balanced | Full | All |", "|---|---|---|---|---|---|"]
    for x, label in PAIRS:
        for check in ("G2a", "G2b", "G11", "G15"):
            a, b = gate_by_feel(raw[x], check), gate_by_feel(raw[x + "_rest"], check)
            L.append(f"| {label} | {check} | " + " | ".join(f"{a[f]} → {b[f]}" for f in a)
                     + f" | {sum(a.values())} → {sum(b.values())} |")
    a, b = raw["base"], raw["base_rest"]
    lost = sorted(k for k in a if feel[k] == "relaxed"
                  and int((b[k].get("gate") or {}).get("G2b", 0)) > int((a[k].get("gate") or {}).get("G2b", 0)))
    L += ["", f"On the development planner the Relaxed travellers with more G2b failures under the rule: "
          f"{', '.join(lost) or 'none'}; {sum(k in set(held['base']) for k in lost)} of {len(lost)} had the rest "
          "without it. Each of those days keeps its seated lunch and gets back the place it asked for; the rest had been a "
          "second scheduled break, and without it the visits after lunch run past three hours.",
          "", "## 7. The cards that come in where the rest was, and who is given the Hunterian", "",
          "The development planner. A card \"comes in\" for a traveller when it is a main place in their trip with "
          "the rule and was not without it; only travellers whose plan held the rest.", "",
          "| Card | Travellers it comes in for | Their mean hidden rating of it |", "|---|---|---|"]
    came: dict[str, list[int]] = {}
    for k in held["base"]:
        m1 = {st["id"] for d in a[k]["days"] for st in d["stops"] if pb.main_place(st)}
        m2 = {st["id"] for d in b[k]["days"] for st in d["stops"] if pb.main_place(st)}
        for c in m2 - m1:
            if c in by_key[k]["truth"]:
                came.setdefault(c, []).append(by_key[k]["truth"][c])
    for c, v in sorted(came.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:8]:
        L.append(f"| {c} | {len(v)} | {mean(v)} |")

    def given(recs: dict, card: str) -> tuple[int, int, int]:
        who = [k for k, r in recs.items() if any(st["id"] == card for d in r["days"] for st in d["stops"])]
        kids = [(recs[k].get("trip") or {}).get("party", {}).get("children") or [] for k in who]
        return len(who), sum(bool(c) for c in kids), sum(bool(c) and min(c) < 8 for c in kids)
    L += ["", "| Card | Planner | Travellers given it | of them families | with a child under 8 |", "|---|---|---|---|---|"]
    for card in ("m_hunterian_museum", "m_burlington_arcade"):
        for x, label in PAIRS[1:]:
            for arm, said in ((x, "without the rule"), (x + "_rest", "with it")):
                n, fam, young = given(raw[arm], card)
                L.append(f"| {card} | {label}, {said} | {n} | {fam} | {young} |")
    # 8. beside the two experiments that plan a break on purpose: only when those four runs are stored
    extra = ("base_recov", "base_rest_recov", "base_coffee", "base_rest_coffee")
    if all((DATA / f"b23-panel-{arm}.json.gz").exists() for arm in extra):
        more = {arm: {r["key"]: r for r in load(arm)["travellers"]} for arm in extra}
        sc = {arm: {k: pb.score(r, by_key[k], segs[r["segment"]], key_cards, targets, answered[k])
                    for k, r in more[arm].items()} for arm in more}
        every = {"base": raw["base"], "base_recov": more["base_recov"], "base_coffee": more["base_coffee"],
                 "base_rest": raw["base_rest"], "base_rest_recov": more["base_rest_recov"],
                 "base_rest_coffee": more["base_rest_coffee"]}
        all_rows = {"base": rows["base"], "base_rest": rows["base_rest"], **sc}
        names = {"base": "The development planner", "base_recov": "with `recovery`", "base_coffee": "with `coffee_auto`",
                 "base_rest": "with the rest rule", "base_rest_recov": "with the rest rule and `recovery`",
                 "base_rest_coffee": "with the rest rule and `coffee_auto`"}
        coffees = lambda recs: sum(st["id"].startswith("coffee@") for r in recs.values() for d in r["days"]  # noqa: E731
                                   for st in d["stops"])
        L += ["", "## 8. The rule beside the two experiments that plan a break on purpose", "",
              "Both exist already and are off. `recovery` (m376): where a day's activity runs past the traveller's own "
              "limit (120 minutes on a Relaxed day or with a child under 12, 150 at a gentle pace), a seated rest or "
              "café card is planned into the run, in the place of a stop, and kept only if the day loses no more than "
              "0.1 of predicted enjoyment (D113's tolerance, about £4). `coffee_auto` (m382; switched off by Abram, "
              "m392): on a Relaxed day that runs past three hours without a break, a sit-down coffee at a verified "
              "café near the route, as an extra stop, kept only if it adds no artificial travel or waiting and brings "
              "the run within three hours. The development planner, every combination.", "",
              "| Planner | Travellers given the rest | Sit-down coffees planned | Days short of the places asked | "
              "Relaxed G2b | Balanced G2b | Full G2b | G15 | Great-or-better a day | Fine-or-worse a day | "
              "Minutes travelled a day |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for arm, recs in every.items():
            g = gate_by_feel(recs, "G2b")
            v = list(all_rows[arm].values())
            avg = lambda key: sum(r[key] for r in v if r.get(key) is not None) / len(v)  # noqa: E731
            L.append(f"| {names[arm]} | {sum(holds_rest(r) for r in recs.values())} | {coffees(recs)} | "
                     f"{sum(len(short_days(r)) for r in recs.values())} | {g['relaxed']} | {g['balanced']} | {g['full']} | "
                     f"{sum(gate_by_feel(recs, 'G15').values())} | {avg('great_day'):.2f} | {avg('poor_day'):.2f} | "
                     f"{avg('travel_min'):.1f} |")
        L += ["", "| Each break experiment against the same planner without it | Mean rating of planned places | "
              "Great or better a day | Fine or worse a day | Places a day | Minutes left at the end of the day | "
              "Minutes travelled a day | Plans identical |", "|---|---|---|---|---|---|---|---|"]
        for off, on in (("base", "base_recov"), ("base", "base_coffee"), ("base_rest", "base_rest_recov"),
                        ("base_rest", "base_rest_coffee")):
            keys = list(every[off])
            pa = [all_rows[off][k] for k in keys]
            pbb = [all_rows[on][k] for k in keys]
            L.append(f"| {names[on]} | " + " | ".join(cell(pb.paired(pa, pbb, m)) for m in (
                "exp_mean", "great_day", "poor_day", "places_day", "free_end_min", "travel_min"))
                + f" | {sum(plan(every[off][k]) == plan(every[on][k]) for k in keys)} of {len(keys)} |")
        rel = [k for k in raw["base_rest"] if feel[k] == "relaxed"]
        fixed = lambda arm: sorted(k for k in rel if int((every[arm][k].get("gate") or {}).get("G2b", 0))  # noqa: E731
                                   < int((raw["base_rest"][k].get("gate") or {}).get("G2b", 0)))
        newly = lambda arm: sorted((k, d) for k, r in every[arm].items() for d in short_days(r)  # noqa: E731
                                   if d not in short_days(raw["base_rest"][k]))
        L += ["", f"Relaxed travellers with fewer G2b failures than under the rest rule alone: with `recovery` "
              f"{', '.join(fixed('base_rest_recov')) or 'none'}; with `coffee_auto` "
              f"{', '.join(fixed('base_rest_coffee')) or 'none'}.",
              "", "Days short of the places asked with `recovery` that are not short under the rest rule alone: "
              + ", ".join(f"{k} {d[5:]}" for k, d in newly("base_rest_recov")) + ". Where `recovery` gives a break "
              "back, it does so by putting the rest in the place of a stop again."]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
