"""The preference benchmark, version 2 (batch 10, m370): does ODYS rank places better for an individual traveller
than what most people like, and does it say when it doesn't know? **Synthetic travellers, never people.**

Usage:
  python scripts/preference_bench.py run --engine-src DIR --source A|B --seeds test --out FILE.json
  python scripts/preference_bench.py report RUN.json [RUN.json ...] --out FILE.md

`run` puts every synthetic traveller (`preference_truth.py`, which imports nothing from the Brain) through the app's
own API: onboarding with noisy, contradictory answers, then `GET /v1/me/matches` (the engine) and one planned day
(`POST /v1/me/plans`, the planner). It also runs the scenario tests:
- **flip one answer:** the same traveller with one swipe reversed;
- **too little to say:** the same traveller with two swipes only;
- **a category said "Not for me":** a visitor who rules out big museums.

**Seeds:** "dev" (travellers 0-1) is for building the bench; "test" (100-104) is sealed, run once per engine for the
report, and never used to choose anything in the engine (Abram, m369: no tuning until the bench is reviewed).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import hidden_truth as v1  # noqa: E402
import preference_truth as truth  # noqa: E402

SEEDS = {"dev": range(0, 2), "test": range(100, 105)}
DATE = "2026-12-04"   # a Friday
TOP = 10
RECOMMENDED = ("must_go", "strong_match", "good_discovery")
ATTRS_B = ROOT.parent / "validation" / "benchmark" / "independent_attributes.yaml"
BRIEF = {"start": {"lat": 51.5081, "lon": -0.1281}, "start_name": "Charing Cross", "start_time": "10:00",
         "end_time": "17:00", "date": DATE, "stops": 3, "familiar": False}


def run(engine_src: Path, source: str, seeds: str, out: Path, plans: bool = True) -> None:
    sys.path.insert(0, str(engine_src))
    from fastapi.testclient import TestClient
    import brain.ops as ops
    from brain.api import create_app
    from brain.config import Settings
    ops.LIMITS["install"] = (100000, 3600)
    data_dir = engine_src.parent / "data"
    places = truth.load_places(ROOT / "data", source, ATTRS_B)
    _, items, shown = v1.load_world(ROOT / "data")
    tmp = tempfile.mkdtemp()
    settings = Settings(database_url=f"sqlite:///{tmp}/pb.db", data_dir=data_dir, admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.5)
    try:
        commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=engine_src, text=True).strip()
    except Exception:  # noqa: BLE001
        commit = "unknown"
    rows = []
    with TestClient(create_app(settings)) as c:
        def install():
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "preference-bench",
                                             "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
            return {"Authorization": f"Bearer {r.json()['token']}"}

        def judge(h, kids=()):
            q = f"date={DATE}" + (f"&children={','.join(map(str, kids))}" if kids else "")
            r = c.get(f"/v1/me/matches?{q}", headers=h)
            assert r.status_code == 200, r.text
            return [{"place": m["place"], "class": m["class"], "score": m["score"],
                     "level": (m.get("confidence") or {}).get("level"),
                     "hard": bool(m.get("restrictions")) and not any(
                         "didn't enjoy" in x or "kinds they" in x for x in m["restrictions"])} for m in r.json()["matches"]]

        def plan(h):
            if not plans:
                return []
            r = c.post("/v1/me/plans", headers=h, json=BRIEF)
            return [s["moment_id"].split("#")[0] for s in r.json().get("stops", [])] if r.status_code == 201 else []

        def onboard(hid, obs, swipes):
            h = install()
            c.put("/v1/me/profile", headers=h, json=obs["profile"])
            c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": r} for i, r in swipes.items()]})
            ob = c.get("/v1/onboarding", headers=h).json()
            rng = np.random.default_rng(obs["choice_seed"])
            c.post("/v1/me/conjoint", headers=h,
                   json={"items": [{"task": t["task"], "choice": truth.choose(hid, t, rng)} for t in ob["conjoint_tasks"]]})
            return h

        nobody = install()
        population = {"judged": judge(nobody), "plan": plan(nobody)}
        for arch in truth.ARCHETYPES:
            for n in SEEDS[seeds]:
                hid = truth.make_traveller(arch, n, places, source)
                obs = truth.observe(hid, places, items, shown)
                h = onboard(hid, obs, obs["swipes"])
                row = {"key": hid.key, "archetype": arch, "unusual": arch in truth.UNUSUAL, "taste": hid.taste,
                       "truth": {pid: round(hid.enjoy(p), 4) for pid, p in places.items()}, "swipes": obs["swipes"],
                       "fields": obs["profile"]["fields"], "judged": judge(h, obs["children"]), "plan": plan(h)}
                # flip one answer: the first swipe with a card, reversed
                flip = next((i for i, r in obs["swipes"].items() if r in ("loved", "didnt_enjoy", "fine")
                             and items.get(i)), None)
                if flip is not None:
                    sw2 = {**obs["swipes"], flip: "loved" if obs["swipes"][flip] == "didnt_enjoy" else "didnt_enjoy"}
                    row["flip"] = {"item": flip, "to": sw2[flip], "cards": items.get(flip, []),
                                   "judged": judge(onboard(hid, obs, sw2), obs["children"])}
                # too little to say: two swipes only, no interests
                few = truth.observe(hid, places, items, shown, n_swipes=2)
                few["profile"]["fields"] = []
                row["few"] = {"judged": judge(onboard(hid, few, few["swipes"]), obs["children"])}
                rows.append(row)
            # a category said "Not for me" (a visitor), once per archetype
        cat = []
        for n in SEEDS[seeds]:
            h = install()
            c.put("/v1/me/profile", headers=h, json={"based": "abroad", "home_city": "Lyon"})
            c.post("/v1/me/categories", headers=h, json={"items": [{"key": "big_museums", "reaction": "didnt_enjoy"}]})
            cat.append(judge(h))
    kinds = {k: v.get("type") for k, v in (yaml.safe_load((ROOT / "data" / "catalogue" / "london.yaml").read_text())
                                          .get("experiences") or {}).items()}
    out.write_text(json.dumps({"commit": commit, "engine_src": str(engine_src), "source": source, "seeds": seeds,
                               "population": population, "travellers": rows, "category": cat, "kinds": kinds,
                               "items": {str(k): v for k, v in items.items()},
                               "types": {str(k): v.get("types") or [] for k, v in
                                         yaml.safe_load((ROOT / "data" / "swipe_items.yaml").read_text())["items"].items()}},
                              indent=1))
    print(f"{len(rows)} travellers, source {source}, engine {commit}: {out}")


# ---- measures ------------------------------------------------------------------------------------------------------

def _rank(xs):
    o = np.argsort(xs, kind="stable")
    r = np.empty(len(xs))
    r[o] = np.arange(len(xs))
    return r


def spearman(a, b) -> float:
    return float(np.corrcoef(_rank(a), _rank(b))[0, 1]) if len(a) > 2 else float("nan")


def orderings(d: dict, t: dict) -> dict[str, list[str]]:
    """The engine's order, and the baselines', over the same held-out places for one traveller."""
    items = {int(k): v for k, v in d["items"].items()}
    seen = {c for i, r in t["swipes"].items() if r != "havent_been" for c in items.get(int(i), [])}
    held = [j for j in t["judged"] if j["place"] in t["truth"] and j["place"] not in seen and not j["hard"]]
    ids = {j["place"] for j in held}
    engine = [j["place"] for j in held]
    pop = [j["place"] for j in d["population"]["judged"] if j["place"] in ids]
    pop += [p for p in engine if p not in pop]
    rng = np.random.default_rng(truth._seed("random-baseline", t["key"]))
    rnd = list(engine)
    rng.shuffle(rnd)
    # the old kind ban, as a baseline: the population's order with every place of a disliked swipe's kind last
    bad_kinds = {d["kinds"].get(c) for i, r in t["swipes"].items() if r == "didnt_enjoy" for c in items.get(int(i), [])}
    bad_kinds |= {k for i, r in t["swipes"].items() if r == "didnt_enjoy" for k in d["types"].get(str(i), [])}
    bad_kinds.discard(None)
    kindban = [p for p in pop if d["kinds"].get(p) not in bad_kinds] + [p for p in pop if d["kinds"].get(p) in bad_kinds]
    return {"engine": engine, "population": pop, "random": rnd, "kind_ban": kindban}


def measures(d: dict) -> dict:
    out: dict = {"by": {}, "paired": {}}
    rho: dict[str, list] = {}
    p10: dict[str, list] = {}
    arch = []
    for t in d["travellers"]:
        tr = t["truth"]
        q75 = np.quantile(list(tr.values()), 0.75)
        for name, order in orderings(d, t).items():
            u = [tr[p] for p in order]
            rho.setdefault(name, []).append(spearman([-i for i in range(len(order))], u))
            p10.setdefault(name, []).append(sum(tr[p] >= q75 for p in order[:TOP]) / max(1, min(TOP, len(order))))
        arch.append((t["archetype"], t["unusual"]))
    for name in rho:
        out[name] = {"spearman": float(np.nanmean(rho[name])), "top10": float(np.mean(p10[name]))}
    # paired against the population, with a bootstrap 95% interval over travellers
    rng = np.random.default_rng(11)
    for name in ("engine", "kind_ban"):
        diff = np.array(rho[name]) - np.array(rho["population"])
        boots = [np.nanmean(rng.choice(diff, len(diff))) for _ in range(2000)]
        out["paired"][name] = {"mean": float(np.nanmean(diff)), "lo": float(np.percentile(boots, 2.5)),
                               "hi": float(np.percentile(boots, 97.5)), "better_share": float(np.mean(diff > 0))}
    for a in dict.fromkeys(x for x, _ in arch):
        idx = [i for i, (x, _) in enumerate(arch) if x == a]
        out["by"][a] = {n: float(np.nanmean([rho[n][i] for i in idx])) for n in ("engine", "population", "kind_ban")}
    for label, flag in (("unusual", True), ("usual", False)):
        idx = [i for i, (_, u) in enumerate(arch) if u == flag]
        out["by"][f"({label})"] = {n: float(np.nanmean([rho[n][i] for i in idx])) for n in ("engine", "population",
                                                                                           "kind_ban")}
    out.update(scenarios(d))
    out["planner"] = planner(d)
    return out


def scenarios(d: dict) -> dict:
    """The dislike, flip, too-little and category tests."""
    items = {int(k): v for k, v in d["items"].items()}
    places = {p for t in d["travellers"] for p in t["truth"]}
    s: dict = {}
    # a disliked place: never recommended; similar places (same catalogue kind) not made to disappear
    shown, kept, total_sim, sim_suitable = 0, 0, 0, 0
    for t in d["travellers"]:
        bad = {c for i, r in t["swipes"].items() if r == "didnt_enjoy" for c in items.get(int(i), [])}
        if not bad:
            continue
        rec = [j["place"] for j in t["judged"] if j["class"] in RECOMMENDED][:TOP]
        shown += 1
        kept += int(bool(set(rec) & bad))
        kinds = {d["kinds"].get(c) for c in bad} - {None}
        sims = [j for j in t["judged"] if d["kinds"].get(j["place"]) in kinds and j["place"] not in bad]
        total_sim += len(sims)
        sim_suitable += sum(not (j["class"] == "not_suitable" and not j["hard"]) for j in sims)   # hard rules apart
    s["dislike"] = {"travellers": shown, "disliked_in_top10": kept,
                    "similar_places": total_sim, "similar_still_eligible": sim_suitable}
    # flip one answer: where the ranks move
    loc = []
    for t in d["travellers"]:
        f = t.get("flip")
        if not f:
            continue
        a = {j["place"]: i for i, j in enumerate(t["judged"])}
        b = {j["place"]: i for i, j in enumerate(f["judged"])}
        common = [p for p in a if p in b]
        kinds = {d["kinds"].get(c) for c in f["cards"]} - {None}
        near = {p for p in common if p in f["cards"] or d["kinds"].get(p) in kinds}
        moved = {p: abs(a[p] - b[p]) for p in common}
        tot = sum(moved.values()) or 1
        loc.append({"share_near": sum(moved[p] for p in near) / tot,
                    "mean_near": float(np.mean([moved[p] for p in near])) if near else 0.0,
                    "mean_far": float(np.mean([moved[p] for p in common if p not in near]))})
    s["flip"] = {"n": len(loc), "share_of_movement_on_the_place_and_its_kind": float(np.mean([x["share_near"] for x in loc])),
                 "mean_rank_move_near": float(np.mean([x["mean_near"] for x in loc])),
                 "mean_rank_move_elsewhere": float(np.mean([x["mean_far"] for x in loc]))} if loc else {"n": 0}
    # too little to say: how often the engine says it doesn't know, with 2 swipes against the full onboarding
    def low_share(js):
        js = [j for j in js if j["class"] != "not_suitable"]
        return sum(j["class"] == "low_confidence" for j in js) / max(1, len(js))
    s["too_little"] = {"low_confidence_full": float(np.mean([low_share(t["judged"]) for t in d["travellers"]])),
                       "low_confidence_two_swipes": float(np.mean([low_share(t["few"]["judged"])
                                                                   for t in d["travellers"]]))}
    # a category said "Not for me": every museum out, nothing else
    mus = [sum(j["class"] == "not_suitable" for j in js if d["kinds"].get(j["place"]) == "museum") /
           max(1, sum(d["kinds"].get(j["place"]) == "museum" for j in js)) for js in d["category"]]
    oth = [sum(j["class"] == "not_suitable" and not j["hard"] for j in js if d["kinds"].get(j["place"]) != "museum") /
           max(1, sum(d["kinds"].get(j["place"]) != "museum" for j in js)) for js in d["category"]]
    s["category"] = {"museums_kept_out": float(np.mean(mus)) if mus else None,
                     "others_kept_out_without_a_hard_rule": float(np.mean(oth)) if oth else None}
    return s


def planner(d: dict) -> dict:
    """The planner's day for each traveller, judged by their hidden taste: the mean percentile of the planned places
    in their own ranking of every place (lunch and their own time left out), against the population's day."""
    def pct(t, ids):
        tr = t["truth"]
        vals = sorted(tr.values())
        ps = [np.searchsorted(vals, tr[i]) / len(vals) for i in ids if i in tr]
        return float(np.mean(ps)) if ps else None
    mine, pop = [], []
    for t in d["travellers"]:
        a, b = pct(t, t["plan"]), pct(t, d["population"]["plan"])
        if a is not None and b is not None:
            mine.append(a)
            pop.append(b)
    if not mine:
        return {"n": 0}
    diff = np.array(mine) - np.array(pop)
    return {"n": len(mine), "personal_day_percentile": float(np.mean(mine)), "population_day_percentile": float(np.mean(pop)),
            "better_share": float(np.mean(diff > 0))}


def report(files: list[Path], out: Path) -> None:
    runs = [json.loads(f.read_text()) for f in files]
    f2 = lambda v: "–" if v is None else f"{v:+.2f}" if isinstance(v, float) and v < 0 else f"{v:.2f}" if isinstance(v, float) else str(v)  # noqa: E731
    L = ["# The preference benchmark, version 2 (batch 10)", "",
         "**Synthetic travellers only, never evidence about people.** Generated by `scripts/preference_truth.py` (it "
         "imports nothing from the Brain), judged through the app's own API. Travellers: "
         + ", ".join(sorted({r["seeds"] for r in runs})) + " (\"test\" is the sealed set, run once per engine). Every "
         "run's raw results are the `.json.gz` files beside this one.", ""]
    for src in sorted({r["source"] for r in runs}):
        rs = [r for r in runs if r["source"] == src]
        ms = [(r["commit"], measures(r)) for r in rs]
        L += [f"## Truth source {src} ({'Claude: catalogue kinds and card words' if src == 'A' else 'an independent assessor, blind to ODYS'})",
              "", "| Measure | " + " | ".join(f"engine `{c}`" for c, _ in ms) + " |", "|---|" + "---|" * len(ms)]
        rowsd = [
            ("Travellers", lambda m, r: str(len(r["travellers"]))),
            ("Rank correlation: engine", lambda m, r: f2(m["engine"]["spearman"])),
            ("Rank correlation: population only", lambda m, r: f2(m["population"]["spearman"])),
            ("Rank correlation: the old kind ban (on the population)", lambda m, r: f2(m["kind_ban"]["spearman"])),
            ("Rank correlation: random", lambda m, r: f2(m["random"]["spearman"])),
            ("Engine − population (95% interval)", lambda m, r: f"{m['paired']['engine']['mean']:+.3f} "
             f"({m['paired']['engine']['lo']:+.3f} to {m['paired']['engine']['hi']:+.3f})"),
            ("Travellers the engine serves better than the population", lambda m, r: f"{m['paired']['engine']['better_share']:.0%}"),
            ("Kind ban − population (95% interval)", lambda m, r: f"{m['paired']['kind_ban']['mean']:+.3f} "
             f"({m['paired']['kind_ban']['lo']:+.3f} to {m['paired']['kind_ban']['hi']:+.3f})"),
            ("Top-10 precision: engine / population", lambda m, r: f"{m['engine']['top10']:.2f} / {m['population']['top10']:.2f}"),
            ("Unusual travellers: engine / population", lambda m, r: f"{m['by']['(unusual)']['engine']:.2f} / {m['by']['(unusual)']['population']:.2f}"),
            ("Usual travellers: engine / population", lambda m, r: f"{m['by']['(usual)']['engine']:.2f} / {m['by']['(usual)']['population']:.2f}"),
            ("A disliked place in the top 10 recommended", lambda m, r: f"{m['dislike']['disliked_in_top10']} of {m['dislike']['travellers']}"),
            ("Places of a disliked place's kind not kept out by the dislike", lambda m, r: f"{m['dislike']['similar_still_eligible']} of {m['dislike']['similar_places']}"),
            ("Flip one answer: share of rank movement on that place and its kind", lambda m, r: f2(m["flip"].get("share_of_movement_on_the_place_and_its_kind"))),
            ("Flip one answer: mean rank move near / elsewhere", lambda m, r: f"{m['flip'].get('mean_rank_move_near', 0):.1f} / {m['flip'].get('mean_rank_move_elsewhere', 0):.1f}"),
            ("Says it doesn't know: two swipes / full onboarding", lambda m, r: f"{m['too_little']['low_confidence_two_swipes']:.0%} / {m['too_little']['low_confidence_full']:.0%}"),
            ("\"Not for me\" big museums: museums kept out / others kept out", lambda m, r: f"{f2(m['category']['museums_kept_out'])} / {f2(m['category']['others_kept_out_without_a_hard_rule'])}"),
            ("Planned day, mean percentile in their own taste: personal / population's day", lambda m, r: f"{f2(m['planner'].get('personal_day_percentile'))} / {f2(m['planner'].get('population_day_percentile'))}"),
        ]
        for label, fn in rowsd:
            L.append(f"| {label} | " + " | ".join(fn(m, r) for (c, m), r in zip(ms, rs)) + " |")
        L += ["", "By traveller type (rank correlation, engine / population / kind ban):", "",
              "| Type | " + " | ".join(f"`{c}`" for c, _ in ms) + " |", "|---|" + "---|" * len(ms)]
        for a in list(truth.ARCHETYPES) + ["(usual)", "(unusual)"]:
            L.append(f"| {a}{' *' if a in truth.UNUSUAL else ''} | " + " | ".join(
                f"{m['by'][a]['engine']:+.2f} / {m['by'][a]['population']:+.2f} / {m['by'][a]['kind_ban']:+.2f}"
                for _, m in ms) + " |")
        L.append("")
    L += ["\\* an unusual traveller, unlike the average on purpose.", ""]
    out.write_text("\n".join(L) + "\n")
    print(f"written {out}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--engine-src", default=str(ROOT / "src"))
    r.add_argument("--source", choices=("A", "B"), required=True)
    r.add_argument("--seeds", choices=tuple(SEEDS), default="dev")
    r.add_argument("--out", required=True)
    r.add_argument("--no-plans", action="store_true")
    p = sub.add_parser("report")
    p.add_argument("files", nargs="+")
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "run":
        run(Path(a.engine_src).resolve(), a.source, a.seeds, Path(a.out), plans=not a.no_plans)
    else:
        report([Path(f) for f in a.files], Path(a.out))


if __name__ == "__main__":
    main()
