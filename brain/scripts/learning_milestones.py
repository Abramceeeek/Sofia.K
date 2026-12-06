"""Abram, 12 Nov (part 3B): does ODYS learn about a real person? Read-only, from an admin export; collects nothing new.

    .venv/bin/python scripts/learning_milestones.py ../validation/raw/export-<date>.json --code FRIENDS --since <start>

Each rated stop is judged by the prediction its plan was made with (kept with the stored plan since m276), grouped by
how much the person had told us by then: after onboarding, after the first rating, after 2 days out, after 5 days
out, after 20 ratings (evaluation.milestone). Beside it, the baseline: what the model says knowing nothing about them
(the population's weights alone, for the same card, conditions and interests). Learning shows as the personal
prediction beating the baseline by more at each later milestone (`gain` above 0, growing).

What it never does: impute a rating, use simulated people in place of real ones, or claim anything from a row with
fewer than 30 rated stops (it says "exploratory"). Visitors from abroad are left out (D116). The raw export stays in
validation/raw/ (git-ignored); only this read-out's text is shared. Plans made before m276 kept no prediction, so
their ratings are counted apart (evaluate_export.py checks them by the words they showed).

m404 (after-9-Nov #106, #117): the read-out also gives the gain over all rated stops with a 95% interval from
resampling people, and the same for each configuration apart (the Brain commit, the planner experiments and the
population version each plan records). Where plans come from several configurations the line for all of them
together says so. A plan made with another population version than the one loaded here is left out and counted: its
stored predictions are utilities on that version's scale, and this read-out would turn them into chances with the
wrong one.

A dry run on the synthetic panel, to see the read-out end to end before any real rating exists:

    .venv/bin/python scripts/learning_milestones.py --panel-run ../validation/planner-experiments/data/<run>.json.gz

Each invented traveller's hidden rating of each planned place stands in for a rating. Every heading and every gain
line it prints is labelled SYNTHETIC, and it is never evidence about real travellers (m396).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
spec = importlib.util.spec_from_file_location("testb_report", HERE / "testb_report.py")
tb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tb)

from brain import evaluation  # noqa: E402
from brain.aspiration import NONE, load_aspiration  # noqa: E402
from brain.config import DATA_DIR  # noqa: E402
from brain.evaluation import (MIN_PEOPLE_FOR_INTERVAL, MIN_PER_MILESTONE, Outcome, PlanMade,  # noqa: E402
                              gain_by_configuration, gain_overall, learning_by_milestone, p_from_utility,
                              population_of, predictions_from_plans)
from brain.features import Conditions, moment_features  # noqa: E402
from brain.moments import load_moments  # noqa: E402
from brain.population import load_population  # noqa: E402


def baseline(plans: list[dict], users: dict[str, dict]) -> dict[tuple[int, str], float]:
    """The chance of Good from the population's weights alone (δ = 0), as dayplan computes `predicted`: the same card,
    the plan's own weather when it kept one, and the person's interests. A card no longer in the data has none."""
    pop = load_population(DATA_DIR / "priors.yaml")
    b0 = pop.b_person(np.zeros(len(pop.personal_names)))
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    asp = DATA_DIR / "aspiration.yaml"
    amap = load_aspiration(asp) if asp.exists() else None
    scale, cut = pop.scales["rating"], pop.cutpoints["rating"][evaluation.GOOD_CUT]
    out = {}
    for p in plans:
        w = (p.get("intent") or {}).get("weather") or {}
        cond = Conditions(w.get("temp_c"), w.get("rain_prob"))
        fields = frozenset(f for f in ((users.get(p.get("user_id")) or {}).get("profile") or {}).get("fields", [])
                           if f != NONE)
        for s in p.get("stops") or []:
            m = cards.get(str(s.get("moment_id", "")).split("#")[0])
            if m is None or s.get("predicted") is None:
                continue
            a = amap.match(m, fields) if amap else 0.0
            u = float(pop.vector(moment_features(m, cond, aspiration_match=a)) @ b0)
            out[(p["id"], s["moment_id"])] = p_from_utility(u, scale, cut)
    return out


def gain_line(name: str, g: dict) -> str:
    """One line for a gain: how many stops and people, both Brier scores, the gain and its interval when there is one."""
    few = " (exploratory)" if g["n"] < MIN_PER_MILESTONE else ""
    span = (f", 95% interval {g['interval'][0]:+.4f} to {g['interval'][1]:+.4f} (people resampled)" if g["interval"]
            else f"; no interval under {MIN_PEOPLE_FOR_INTERVAL} people")
    auc = (f"; AUC {g['auc']} against {g['auc_baseline']}" if g["auc"] is not None and g["auc_baseline"] is not None
           else "")
    who = "1 person" if g["people"] == 1 else f"{g['people']} people"
    return (f"  {name}{few}: {g['n']} rated stops from {who}; Brier {g['brier']} against "
            f"{g['brier_baseline']} for the population's weights; gain {g['gain']:+.4f}{span}{auc}.")


def export_from_panel_run(run: dict, truth: dict[str, dict[str, int]]) -> dict:
    """m404: a stored synthetic-panel run (scripts/panel_bench.py) as an admin export, for a dry run of this read-out.
    One plan a planned day, each card stop with the appeal the model gave it; each traveller's hidden rating of a
    planned card stands in for a rating made that evening. `truth`: traveller key → card → hidden rating 1-5."""
    from brain import experiments
    man = run["manifest"]
    # as a real plan's stamp holds them (versions.planner): the names expanded, bundles included
    flags = sorted(experiments.parse(str(man.get("experiments") or "").replace("none", "")))
    version = man.get("population")   # None for a run stored before the manifest kept it: the read-out says so
    users, plans, ratings, n = [], [], [], 0
    for r in run["travellers"]:
        users.append({"id": r["key"], "profile": {"fields": list((r.get("profile") or {}).get("fields") or [])}})
        for d in r.get("days") or []:
            if d.get("part") != "plan":
                continue
            n += 1
            stops = [{"moment_id": st["id"], "predicted": r["appeal"][st["id"]]} for st in d["stops"]
                     if st["id"] in (r.get("appeal") or {})]
            plans.append({"id": n, "user_id": r["key"], "kind": "personal", "date": d["date"],
                          "created_at": f"{man.get('evaluation_date') or d['date']}T00:00:00+00:00", "stops": stops,
                          "intent": {"versions": {"brain": man.get("commit"), "experiments": flags,
                                                  "population": version}}})
            ratings += [{"user_id": r["key"], "plan_id": n, "moment_id": st["moment_id"],
                         "rating": truth[r["key"]][st["moment_id"]], "created_at": f"{d['date']}T20:00:00+00:00"}
                        for st in stops if st["moment_id"] in truth.get(r["key"], {})]
    return {"users": users, "plans": plans, "ratings": ratings, "cohorts": {}}


def read_out(export: dict, synthetic: bool = False) -> list[str]:
    pop = load_population(DATA_DIR / "priors.yaml")
    visitors = {u for u, c in (export.get("cohorts") or {}).items() if c == "visitor"}
    plans = [p for p in export.get("plans", []) if p.get("user_id") not in visitors and p.get("kind") == "personal"]
    # m404: a stored prediction is a utility on its own population version's scale; another version's can't be read
    other = [p for p in plans if population_of(p) not in (None, pop.version)]
    plans = [p for p in plans if population_of(p) in (None, pop.version)]
    unrecorded = sum(population_of(p) is None for p in plans)
    users = {u["id"]: u for u in export.get("users", [])}
    preds = predictions_from_plans(plans, pop.scales["rating"], pop.cutpoints["rating"][evaluation.GOOD_CUT])
    gone = {p["id"] for p in other}   # their ratings are left out with them, never counted as "kept no prediction"
    kinds = {p["id"]: p.get("kind") for p in export.get("plans", [])}
    ratings = [r for r in export.get("ratings", []) if r.get("user_id") not in visitors]
    # a rating of a plan that is not a personal one (the generic plan of the Test B pair, a curated plan) has no
    # prediction to be scored against, and is counted on a line of its own
    not_personal = sum(kinds.get(r.get("plan_id")) not in (None, "personal") for r in ratings)
    outs = [Outcome(r["plan_id"], r["moment_id"], r["rating"]) for r in ratings
            if r.get("plan_id") is not None and r["plan_id"] not in gone
            and kinds.get(r["plan_id"]) in (None, "personal")]
    made = {p["id"]: PlanMade(p["user_id"], p["created_at"]) for p in plans if p.get("created_at")}
    # the person's whole history of rating, whichever plan each rating was of: a plan left out above still happened,
    # and the plans made after it were made by someone who had rated that much (the second review)
    rated_at: dict[str, list[str]] = {}
    for r in ratings:
        if r.get("created_at"):
            rated_at.setdefault(r["user_id"], []).append(r["created_at"])
    pop_only = baseline(plans, users)
    r = learning_by_milestone(preds, outs, made, rated_at, pop_only, synthetic=synthetic)
    lines = [f"Learning by milestone ({r['label']}): each rated stop against the prediction its plan was made with, "
             "and against the population's weights alone (the baseline). Brier score: lower is better; gain = "
             "baseline minus personal, above 0 when the person's answers helped.",
             f"Rows with fewer than {MIN_PER_MILESTONE} rated stops are exploratory: read each one, not the averages."]
    for row in r["rows"]:
        if not row["n"]:
            lines.append(f"  {row['milestone']}: no rated stops yet.")
            continue
        tag = " (exploratory)" if row["exploratory"] else ""
        base = (f"; baseline {row['brier_baseline']}, gain {row['gain']:+.4f}" if "gain" in row else "; no baseline")
        who = "1 person" if row["people"] == 1 else f"{row['people']} people"
        lines.append(f"  {row['milestone']}{tag}: {row['n']} rated stops from {who}; observed Good "
                     f"{row['observed_good']:.0%}, mean predicted {row['mean_predicted']:.0%}; Brier {row['brier']}"
                     f"{base}; AUC {row['auc'] if row['auc'] is not None else 'n/a'}.")
    if r["rated_without_prediction"]:
        lines.append(f"Rated stops whose plan kept no prediction (made before m276): {r['rated_without_prediction']}. "
                     "They can't be placed here; evaluate_export.py checks them by the words they showed.")
    if not_personal:
        lines.append(f"Ratings of plans that are not personal ones (the generic plan of the Test B pair, a curated "
                     f"plan): {not_personal}. They have no prediction and are not scored here.")
    if other:
        said = ", ".join(sorted({str(population_of(p)) for p in other}))
        lines.append(f"Left out of every row above and below: {len(other)} plan(s) made with another population "
                     f"version ({said}). Their stored predictions can't be read with version {pop.version}'s scale "
                     "and cutpoints; read them with that version's priors.yaml. Their ratings still count in each "
                     "person's history, so later plans keep their milestone.")
    if unrecorded:
        lines.append(f"{unrecorded} plan(s) record no population version (made before m404, or a panel run stored "
                     f"without it): read as version {pop.version}, which this read-out cannot check.")
    # m404: every rated stop together, with an interval, then each configuration apart
    overall = gain_overall(preds, outs, made, pop_only)
    if overall is not None:
        mark = "SYNTHETIC · " if synthetic else ""
        by_config = gain_by_configuration(plans, preds, outs, made, pop_only)
        mixed = len(by_config) > 1
        lines.append(f"Over every rated stop ({r['label']}):")
        lines.append(gain_line(mark + ("all plans together (several configurations: read the lines below, not this "
                                       "one)" if mixed else "all plans"), overall))
        if mixed or (by_config and "not recorded" in next(iter(by_config))):
            lines.append("By the planner that made the plan (its commit, the experiments it names and the population "
                         "version); never add these together when they differ:")
            lines += [gain_line(mark + label, g) for label, g in by_config.items()]
        elif by_config:
            lines.append(f"  {mark}One configuration made every plan: {next(iter(by_config))}.")
    return lines


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("export", type=Path, nargs="?")
    ap.add_argument("--code")
    ap.add_argument("--since")
    ap.add_argument("--panel-run", type=Path, help="a dry run: a stored synthetic-panel run instead of an export")
    a = ap.parse_args()
    if a.panel_run:
        import gzip
        opener = gzip.open if a.panel_run.suffix == ".gz" else open
        with opener(a.panel_run, "rt", encoding="utf-8") as f:
            run = json.load(f)
        panel = json.loads((HERE.parent / "benchmarks" / "panel" / "panel.json").read_text(encoding="utf-8"))
        truth = {t["key"]: t["truth"] for t in panel["travellers"]}
        print("\n".join([f"DRY RUN on the synthetic panel, arm `{run['manifest'].get('arm')}`: invented travellers, "
                         "their hidden ratings standing in for ratings. Not evidence about real travellers (m396). "
                         "The panel's travellers come five to a scenario, so an interval from resampling travellers "
                         "is too narrow here; with real people, people are the unit."]
                        + read_out(export_from_panel_run(run, truth), synthetic=True)))
        return 0
    if a.export is None:
        ap.error("give an export, or --panel-run for a dry run")
    export, said = tb.only(json.loads(a.export.read_text(encoding="utf-8")), a.code, a.since)
    print("\n".join(said + read_out(export)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
