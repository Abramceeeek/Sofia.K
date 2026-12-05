"""m402 (Batch 21; m396, Abram: "A 100-200-traveller synthetic panel ... ground truth from independent scenario
definitions, never from ODYS's tags or scores; results by segment"): the panel's harness.

Each of the panel's synthetic travellers (benchmarks/panel/panel.json: 32 scenarios x 5 people, cast blind to the
Brain's tags, weights and scores) carries a hidden 1-5 rating of every ready card. This script gives each traveller's
onboarding answers to the REAL Brain through its API, asks for their trip, and scores what comes back against the
hidden ratings. Nothing here reads a tag or a weight; the Brain never sees a hidden rating (a traveller's earlier
ratings on file, where a scenario has them, are answers the app would hold).

    python scripts/panel_bench.py run --arm today --experiments dev_candidate,det_search --out FILE [--workers 3]
    python scripts/panel_bench.py run --arm none  --experiments dev_candidate,det_search --no-answers --out FILE
    python scripts/panel_bench.py report BASE.json ARM.json [ARM.json ...] --out REPORT.md

Three kinds of measure, kept apart as m392 asks, never added into one score:
- experience value, by the hidden ratings: the mean rating of the places planned, how many are Great or better (4-5)
  and how many are Fine or worse (1-2); and, with no solver in the way, how well the model's own order of the cards
  agrees with the hidden ratings (NDCG@10, the mean hidden rating of its top four, the same over places the traveller
  never answered about);
- journey burden: minutes travelled a day, and days over the pace's target plus 20 (the gate's G11 line);
- constraint compliance: the London gate's own checks on each trip, the places asked for against the places planned,
  a place they didn't enjoy never planned, a must-go kept.

SYNTHETIC PEOPLE, diagnostic only: never evidence that real travellers will enjoy ODYS more (m396). The assessors
that cast the panel and the people who wrote the tags share a great deal, so "independent" here means independent in
access (no tag or score was shown), not in mind: the report says how much of the hidden ratings the tags can reach.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

PANEL = HERE.parent / "benchmarks" / "panel"
TIME_LIMIT_S = 1.0
# Fixed before any result was read (m402): the smallest difference worth calling a change.
MID = {"exp_mean": 0.10, "ndcg10": 0.02, "top4": 0.10, "new_ndcg10": 0.02, "new_top4": 0.10, "travel_min": 5.0}
TRAVEL_SLACK = 20
SLOTS = ("lunch@", "dinner@", "coffee@", "mine")


def load_panel() -> tuple[list[dict], dict[str, dict]]:
    panel = json.loads((PANEL / "panel.json").read_text(encoding="utf-8"))
    segs = {s["key"]: s for s in json.loads((PANEL / "segments.json").read_text(encoding="utf-8"))["segments"]}
    return panel["travellers"], segs


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def earlier_ratings(t: dict, seg: dict, cards_at: dict[int, list[str]]) -> list[tuple[str, int]]:
    """A scenario with ratings on file ("rated": n): the cards at places they said they loved (so a changed mind
    shows as a conflict), then others drawn at random, each with today's hidden rating."""
    n = int(seg.get("rated") or 0)
    if not n:
        return []
    loved = [c for i, r in t["swipes"].items() if r == "loved" for c in cards_at.get(int(i), [])[:1] if c in t["truth"]]
    rng = random.Random(_seed("rated", t["key"]))
    rest = [c for c in sorted(t["truth"]) if c not in loved]
    rng.shuffle(rest)
    return [(c, int(t["truth"][c])) for c in (loved + rest)[:n]]


def answers(t: dict, seg: dict, ins: dict) -> tuple[dict, dict]:
    """The swipes and this-or-that choices this traveller gives: all of them, or only those asked first."""
    short = seg["onboarding"] == "short"
    sw = {int(i): r for i, r in t["swipes"].items() if not short or int(i) in ins["swipe"]["asked_first"]}
    ch = {int(k): v for k, v in t["choices"].items() if not short or int(k) in ins["this_or_that"]["asked_first"]}
    return sw, ch


def run_one(c, t: dict, seg: dict, ins: dict, start, cards_at, captured: list, no_answers: bool) -> dict:
    """One traveller through the API: install, answers, trip. Returns the raw record (no scoring here)."""
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "panel", "consent": {
        "version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    profile = {"based": "uk", "home_city": t["home_city"][:80], "company": seg["company"],
               "budget_band": seg["budget_band"], "activity": seg["activity"]}
    sw, ch = ({}, {}) if no_answers else answers(t, seg, ins)
    if not no_answers:
        profile |= {"chronotype": t["chronotype"], "fields": t["fields"], "why_travel": t["why_travel"]}
    assert c.put("/v1/me/profile", headers=h, json=profile).status_code == 204
    rated = [] if no_answers else earlier_ratings(t, seg, cards_at)
    if sw:
        assert c.post("/v1/me/swipes", headers=h, json={
            "items": [{"item": i, "reaction": x} for i, x in sw.items()]}).status_code == 204
    if ch:
        assert c.post("/v1/me/conjoint", headers=h, json={
            "items": [{"task": k, "choice": v} for k, v in ch.items()]}).status_code == 204
    for cid, stars in rated:
        assert c.post("/v1/me/ratings", headers=h, json={"moment_id": cid, "rating": stars}).status_code == 201
    trip = {**seg["trip"], "day_feel": seg["day_feel"], "party": seg["party"],
            "feelings": [] if no_answers else t["why_travel"]}
    if seg.get("travel_max_min"):
        trip["travel_max_min"] = seg["travel_max_min"]      # their own limit is a rule they set, kept in every arm
    if t.get("must_go"):
        trip["must_go"] = t["must_go"]                       # and so is a place asked for by name
    captured.clear()
    t0 = time.perf_counter()
    out = c.post("/v1/me/trips/days", headers=h, json={"start_date": start.isoformat(), **trip})
    secs = time.perf_counter() - t0
    rec = {"key": t["key"], "segment": t["segment"], "status": out.status_code, "secs": round(secs, 2),
           "swipes": sw, "rated": rated, "trip": trip, "profile": profile}
    if out.status_code != 201:
        return rec | {"error": out.text[:300]}
    body = out.json()
    appeal: dict[str, float] = {}
    for notes in captured:                    # the first time each card is scored in this trip (its first open day)
        for cid, u in notes.items():
            appeal.setdefault(cid, u)
    rec["appeal"] = {k: round(v, 4) for k, v in appeal.items()}
    rec["days"] = [{"date": d["date"], "part": k,
                    "stops": [{"id": st["moment_id"], "arrive": st["arrive"], "depart": st["depart"],
                               "travel_min": st["travel_min"]} for st in d[k]["stops"]]}
                   for d in body["days"] for k in ("before", "plan") if d.get(k)]
    rec["body"] = body                        # the gate's checks read the whole answer; dropped after scoring
    return rec


def _worker(args: tuple) -> list[dict]:
    """One process: its own database and app, a share of the travellers."""
    keys, flags, no_answers, rate = args
    from fastapi.testclient import TestClient

    import london_gate as gate
    from brain import dayplan
    from brain import experiments as xp
    from brain.api import create_app
    from brain.config import DATA_DIR, Settings

    people, segs = load_panel()
    ins = json.loads((PANEL / "instrument.json").read_text(encoding="utf-8"))
    cards_at = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    captured: list[dict] = []
    inner = dayplan.personal_plan

    def spy(*a, **k):                         # the day planner's own notes hold each candidate's appeal (m402)
        out = inner(*a, **k)
        captured.append(dict(out[3].appeal))
        return out
    dayplan.personal_plan = spy
    tmp = tempfile.mkdtemp(prefix="panel-")
    app = create_app(Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp}/panel.db", data_dir=DATA_DIR,
                              admin_token="x", alert_webhook_url=None, planner_time_limit_s=TIME_LIMIT_S,
                              planner_experiments=xp.parse(flags), det_solutions_per_s=rate))
    out = []
    with TestClient(app) as c:
        app.state.limiter.hit = lambda *a, **k: None   # one process plays many phones: the rate limits don't apply
        for t in people:
            if t["key"] not in keys:
                continue
            rec = run_one(c, t, segs[t["segment"]], ins, gate.ex.START, cards_at, captured, no_answers)
            if "body" in rec:                 # constraint compliance by the gate's own checks, on the real answer
                p = {"key": t["key"], "profile": rec["profile"], "swipes": rec["swipes"],
                     "trip": {k: v for k, v in rec["trip"].items() if k not in ("feelings",)}}
                try:
                    fails = gate.check(p, rec.pop("body"))
                    rec["gate"] = {g: len(fails[g]) for g in (*gate.GATES, "G11x") if fails.get(g)}   # G11x: listed
                except Exception as e:        # a check that can't read a panel trip is reported, never hidden
                    rec.pop("body", None)
                    rec["gate_error"] = f"{type(e).__name__}: {e}"[:200]
            out.append(rec)
    return out


def manifest(flags: str, arm: str, no_answers: bool, rate: float | None) -> dict:
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=HERE).stdout.strip()  # noqa: E731
    import ortools

    import london_gate as gate
    panel = json.loads((PANEL / "panel.json").read_text(encoding="utf-8"))
    return {"arm": arm, "experiments": flags, "no_answers": no_answers, "commit": git("rev-parse", "--short", "HEAD"),
            "dirty": bool(git("status", "--porcelain", "--", "brain/src", "brain/data", "brain/scripts")),
            "panel_inputs": panel["inputs"], "travellers": len(panel["travellers"]),
            "evaluation_date": gate.ex.START.isoformat(), "time_limit_s": TIME_LIMIT_S,
            "solutions_per_s": (rate or 400.0) if "det_search" in flags else None,
            "ortools": ortools.__version__, "cpus": os.cpu_count()}


def run(arm: str, flags: str, out: Path, workers: int, only: str | None, no_answers: bool,
        rate: float | None = None) -> None:
    people, _ = load_panel()
    keys = [t["key"] for t in people if not only or t["segment"] in only.split(",")]
    shares = [keys[i::workers] for i in range(workers)]
    t0 = time.perf_counter()
    if workers == 1:
        parts = [_worker((set(keys), flags, no_answers, rate))]
    else:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(workers) as pool:
            parts = pool.map(_worker, [(set(s), flags, no_answers, rate) for s in shares if s])
    by_key = {r["key"]: r for part in parts for r in part}
    recs = [by_key[k] for k in keys]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"manifest": manifest(flags, arm, no_answers, rate) | {"wall_s": round(time.perf_counter() - t0, 1)},
                               "travellers": recs}) + "\n", encoding="utf-8")
    bad = [r["key"] for r in recs if r["status"] != 201]
    print(f"{arm}: {len(recs)} travellers, {len(bad)} not planned {bad[:5]}, {time.perf_counter() - t0:.0f} s -> {out}")


# ---- scoring against the hidden ratings -----------------------------------------------------------------------------

def base(mid: str) -> str:
    return mid.split("#")[0]


def _dcg(gains: list[float]) -> float:
    return sum(g / math.log2(i + 2) for i, g in enumerate(gains))


def ranking(appeal: dict[str, float], truth: dict[str, int], among: set[str] | None = None) -> dict:
    """How well the model's order of the cards agrees with the hidden ratings. A card the model never scored (a place
    they didn't enjoy is removed before scoring) goes to the bottom. Ties in the model's order are broken by card id."""
    ids = sorted(c for c in truth if among is None or c in among)
    if len(ids) < 10:
        return {}
    order = sorted(ids, key=lambda c: (-appeal.get(c, -1e9), c))
    gain = lambda c: truth[c] - 1.0  # noqa: E731
    ideal = sorted(ids, key=lambda c: (-truth[c], c))
    best = _dcg([gain(c) for c in ideal[:10]])
    return {"ndcg10": _dcg([gain(c) for c in order[:10]]) / best if best else None,
            "top4": sum(truth[c] for c in order[:4]) / 4.0,
            "best4": sum(truth[c] for c in ideal[:4]) / 4.0}


def score(rec: dict, t: dict, seg: dict, key_cards: dict[int, list[str]], targets: dict[str, int]) -> dict:
    """One traveller's measures in one arm, by their hidden ratings."""
    truth = t["truth"]
    out: dict = {"key": rec["key"], "segment": rec["segment"], "planned": rec["status"] == 201}
    if rec["status"] != 201:
        return out
    answered = {c for i in rec["swipes"] if rec["swipes"][i] not in ("havent_been", "skip") for c in key_cards.get(int(i), [])}
    answered |= {c for c, _ in rec["rated"]}
    out |= ranking(rec["appeal"], truth)
    new = ranking(rec["appeal"], truth, set(truth) - answered)
    out |= {f"new_{k}": v for k, v in new.items()}
    places = [base(st["id"]) for d in rec["days"] for st in d["stops"] if not st["id"].startswith(SLOTS)]
    rated = [truth[c] for c in places if c in truth]
    days = sorted({d["date"] for d in rec["days"]})
    asked = seg["trip"]["stops_per_day"] * len(days)
    out |= {"n_places": len(places), "asked": asked,
            "exp_mean": sum(rated) / len(rated) if rated else None,
            "great": sum(r >= 4 for r in rated), "poor": sum(r <= 2 for r in rated),
            "good_share": sum(r >= 3 for r in rated) / len(rated) if rated else None}
    travel = {day: sum(st["travel_min"] or 0 for d in rec["days"] if d["date"] == day for st in d["stops"]) for day in days}
    target = targets.get(seg["activity"], 90)
    out |= {"travel_min": sum(travel.values()) / max(1, len(days)),
            "days_over_target": sum(v > target + TRAVEL_SLACK for v in travel.values()),
            "days_over_own_limit": sum(v > seg["travel_max_min"] for v in travel.values()) if seg.get("travel_max_min") else 0,
            "days": len(days)}
    loved = {int(i) for i, r in rec["swipes"].items() if r == "loved" and key_cards.get(int(i))}
    disliked = {c for i, r in rec["swipes"].items() if r == "didnt_enjoy" for c in key_cards.get(int(i), [])}
    out |= {"loved_places": len(loved),
            "loved_planned": sum(any(c in places for c in key_cards[i]) for i in loved),
            "loved_truth": [max(truth[c] for c in key_cards[i] if c in truth) for i in sorted(loved)
                            if any(c in places for c in key_cards[i])],
            "disliked_planned": sum(c in disliked for c in places),
            "must_go": len(t.get("must_go") or []), "must_go_planned": sum(c in places for c in t.get("must_go") or []),
            "gate_fails": sum(n for g, n in (rec.get("gate") or {}).items() if g != "G11x"),   # the blocking checks
            "gate": rec.get("gate") or {}, "secs": rec["secs"]}
    return out


def _boot(d_by_seg: dict[str, list[float]], draws: int = 4000, seed: int = 20261205) -> tuple[float, float]:
    """A 95% interval for the mean paired difference, resampling scenarios and then travellers within each: the
    scenarios, not the travellers, are the independent units (five travellers share each scenario)."""
    rng = random.Random(seed)
    segs = sorted(d_by_seg)
    means = []
    for _ in range(draws):
        vals = []
        for s in rng.choices(segs, k=len(segs)):
            vals.extend(rng.choices(d_by_seg[s], k=len(d_by_seg[s])))
        means.append(sum(vals) / len(vals))
    means.sort()
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def paired(a: list[dict], b: list[dict], measure: str) -> dict | None:
    """Arm b minus arm a on one measure, traveller by traveller."""
    ka = {r["key"]: r for r in a}
    d_by_seg: dict[str, list[float]] = {}
    for r in b:
        x, y = ka.get(r["key"], {}).get(measure), r.get(measure)
        if x is None or y is None:
            continue
        d_by_seg.setdefault(r["segment"], []).append(y - x)
    ds = [d for v in d_by_seg.values() for d in v]
    if not ds:
        return None
    mid = MID.get(measure, 0.0)
    lo, hi = _boot(d_by_seg)
    srt = sorted(ds)
    return {"n": len(ds), "mean": sum(ds) / len(ds), "lo": lo, "hi": hi,
            "better": sum(d > mid for d in ds), "same": sum(abs(d) <= mid for d in ds), "worse": sum(d < -mid for d in ds),
            "p05": srt[int(0.05 * (len(srt) - 1))], "worst": srt[0],
            "by_segment": {s: sum(v) / len(v) for s, v in d_by_seg.items()}}


def tag_reach(people: list[dict]) -> dict:
    """How much of the hidden ratings ODYS's own tags could reach at best: for each traveller, the R² of a least-squares
    fit of their hidden ratings on the cards' tag columns (and price), with a leave-one-card-out version. Read-only on
    the tags, and only here, to describe the panel: the hidden ratings were cast without them."""
    import numpy as np

    from brain.config import DATA_DIR
    from brain.features import moment_features
    from brain.moments import load_moments
    from brain.population import load_population
    pop = load_population(DATA_DIR / "priors.yaml")
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments") if m.status == "ready" and m.plannable()}
    cols = [i for i, f in enumerate(pop.features) if f.group in ("place", "moment", "cost")]
    ids = sorted(cards)
    X = np.array([[pop.vector(moment_features(cards[c]))[i] for i in cols] for c in ids])
    X1 = np.column_stack([np.ones(len(ids)), X])
    H = X1 @ np.linalg.pinv(X1.T @ X1) @ X1.T
    r2, r2_out = [], []
    for t in people:
        y = np.array([t["truth"][c] for c in ids], dtype=float)
        fit = H @ y
        ss = float(((y - y.mean()) ** 2).sum())
        if ss <= 0:
            continue
        r2.append(1 - float(((y - fit) ** 2).sum()) / ss)
        loo = (y - fit) / np.clip(1 - np.diag(H), 1e-9, None)      # the leave-one-out residuals of least squares
        r2_out.append(1 - float((loo ** 2).sum()) / ss)
    med = lambda v: float(sorted(v)[len(v) // 2])  # noqa: E731
    return {"r2_median": med(r2), "r2_out_median": med(r2_out), "n": len(r2), "columns": len(cols)}


def report(files: list[Path], out: Path) -> None:
    from brain import dayplan
    from brain.config import DATA_DIR
    people, segs = load_panel()
    by_key = {t["key"]: t for t in people}
    key_cards = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    targets = dict(dayplan.PACE_TRAVEL_BUDGET)
    arms = []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        arms.append((d["manifest"], [score(r, by_key[r["key"]], segs[r["segment"]], key_cards, targets)
                                     for r in d["travellers"]]))
    mean = lambda rows, k: (lambda v: sum(v) / len(v) if v else float("nan"))(  # noqa: E731
        [r[k] for r in rows if r.get(k) is not None])
    tot = lambda rows, k: sum(r.get(k) or 0 for r in rows)  # noqa: E731
    base_m, base_rows = arms[0]
    L = ["# The synthetic panel: results", "",
         "**SYNTHETIC PEOPLE, diagnostic only.** Never evidence that real travellers will enjoy ODYS more (m396). "
         "The hidden ratings were cast from scenarios and plain card facts by assessors who were never shown a tag, a "
         "weight or a score; they are still one model's judgement of invented people.", "",
         f"Panel: {len(people)} travellers in {len(segs)} scenarios (inputs {base_m['panel_inputs']}). "
         f"Evaluation date {base_m['evaluation_date']}; OR-Tools {base_m['ortools']}; {base_m['cpus']} CPUs.", ""]
    reach = tag_reach(people)
    L += [f"How much of the hidden ratings the tags can reach: a least-squares fit of each traveller's hidden ratings "
          f"on the cards' {reach['columns']} tag and price columns explains a median {reach['r2_median']:.0%} of their "
          f"variance in sample and {max(0.0, reach['r2_out_median']):.0%} leaving each card out. The rest is beyond any "
          f"weighting of today's tags.", "",
          "## Arms", "", "| Arm | Experiments | Answers | Commit | Planned | Wall s |", "|---|---|---|---|---|---|"]
    for m, rows in arms:
        L.append(f"| {m['arm']} | `{m['experiments']}`{' at ' + format(m['solutions_per_s'], 'g') + ' solutions/s' if m.get('solutions_per_s') else ''} | {'none' if m['no_answers'] else 'theirs'} | {m['commit']}"
                 f"{' (uncommitted changes)' if m['dirty'] else ''} | {sum(r['planned'] for r in rows)}/{len(rows)} | {m['wall_s']:.0f} |")
    L += ["", "## Experience value, by the hidden ratings (higher is better)", "",
          "| Arm | Mean rating of planned places | Great or better (4-5) | Fine or worse (1-2) | Good or better | "
          "NDCG@10 of the model's order | Its top four | NDCG@10, places never answered about | Top four, never answered about |",
          "|---|---|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        n = tot(rows, "n_places")
        L.append(f"| {m['arm']} | {mean(rows, 'exp_mean'):.3f} | {tot(rows, 'great')} of {n} ({tot(rows, 'great') / max(1, n):.0%}) | "
                 f"{tot(rows, 'poor')} ({tot(rows, 'poor') / max(1, n):.0%}) | {mean(rows, 'good_share'):.0%} | "
                 f"{mean(rows, 'ndcg10'):.3f} | {mean(rows, 'top4'):.2f} | {mean(rows, 'new_ndcg10'):.3f} | {mean(rows, 'new_top4'):.2f} |")
    L += ["", f"The best four cards by each traveller's own hidden ratings average {mean(base_rows, 'best4'):.2f} "
          "(a ceiling no plan can reach: it ignores hours, journeys and money).", "",
          "## Journey burden (lower is lighter)", "",
          "| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit |",
          "|---|---|---|---|"]
    for m, rows in arms:
        L.append(f"| {m['arm']} | {mean(rows, 'travel_min'):.1f} | {tot(rows, 'days_over_target')} of {tot(rows, 'days')} | "
                 f"{tot(rows, 'days_over_own_limit')} |")
    L += ["", "## Constraint compliance and coverage", "",
          "| Arm | Places planned / asked | Gate failures (all travellers) | Travellers with none | Disliked places planned | "
          "Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |", "|---|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        lt = [x for r in rows for x in r.get("loved_truth") or []]
        L.append(f"| {m['arm']} | {tot(rows, 'n_places')} / {tot(rows, 'asked')} | {tot(rows, 'gate_fails')} | "
                 f"{sum(1 for r in rows if r.get('planned') and not r.get('gate_fails'))} | {tot(rows, 'disliked_planned')} | "
                 f"{tot(rows, 'must_go_planned')}/{tot(rows, 'must_go')} | {tot(rows, 'loved_planned')}/{tot(rows, 'loved_places')} | "
                 f"{(sum(lt) / len(lt) if lt else float('nan')):.2f} |")
    gates = sorted({g for _, rows in arms for r in rows for g in r.get("gate") or {}})
    if gates:
        L += ["", "Gate failures by check: " + "; ".join(
            f"{m['arm']}: " + ", ".join(f"{g} {sum((r.get('gate') or {}).get(g, 0) for r in rows)}" for g in gates)
            for m, rows in arms) + ".", ""]
    L += ["", f"## Each arm against `{base_m['arm']}`, traveller by traveller", "",
          "Mean paired difference with a 95% interval that resamples scenarios, then travellers (scenarios are the "
          f"independent units). Better / same / worse use these lines, fixed before any result was read: "
          + ", ".join(f"{k} {v}" for k, v in MID.items()) + ".", ""]
    for m, rows in arms[1:]:
        L += [f"### `{m['arm']}` minus `{base_m['arm']}`", "",
              "| Measure | Mean difference | 95% interval | Better | Same | Worse | 5th percentile | Worst |", "|---|---|---|---|---|---|---|---|"]
        keep = None
        for k in ("exp_mean", "ndcg10", "top4", "new_ndcg10", "new_top4", "travel_min"):
            p = paired(base_rows, rows, k)
            if p is None:
                continue
            keep = p if k == "exp_mean" else keep
            L.append(f"| {k} | {p['mean']:+.3f} | {p['lo']:+.3f} to {p['hi']:+.3f} | {p['better']} | {p['same']} | "
                     f"{p['worse']} | {p['p05']:+.2f} | {p['worst']:+.2f} |")
        if keep:
            seg_rows = sorted(keep["by_segment"].items(), key=lambda kv: kv[1])
            L += ["", "Mean rating of planned places, by scenario (mean paired difference): worst five "
                  + ", ".join(f"{s} {v:+.2f}" for s, v in seg_rows[:5]) + "; best five "
                  + ", ".join(f"{s} {v:+.2f}" for s, v in seg_rows[-5:][::-1]) + ".", ""]
    if len(arms) > 1:   # every scenario, every arm: where a change helps and where it hurts (m396: "results by segment")
        L += ["", f"## By scenario: mean rating of planned places, each arm minus `{base_m['arm']}`", "",
              "| Scenario | Written to exercise | " + " | ".join(m["arm"] for m, _ in arms[1:]) + " |",
              "|---|---|" + "---|" * (len(arms) - 1)]
        per = [paired(base_rows, rows, "exp_mean") for _, rows in arms[1:]]
        for key, seg in segs.items():
            cells = [f"{p['by_segment'][key]:+.2f}" if p and key in p["by_segment"] else "–" for p in per]
            L.append(f"| {key} | {seg.get('case', '')} | " + " | ".join(cells) + " |")
        L += ["", f"## By scenario: the model's top four among places never answered about, each arm minus `{base_m['arm']}`",
              "", "| Scenario | " + " | ".join(m["arm"] for m, _ in arms[1:]) + " |", "|---|" + "---|" * (len(arms) - 1)]
        per = [paired(base_rows, rows, "new_top4") for _, rows in arms[1:]]
        for key in segs:
            cells = [f"{p['by_segment'][key]:+.2f}" if p and key in p["by_segment"] else "–" for p in per]
            L.append(f"| {key} | " + " | ".join(cells) + " |")
    L += ["", "## What this can and cannot show", "",
          "- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each "
          "invented traveller would enjoy, by scenario, with the worst cases named.",
          "- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are "
          "all cast by a language model, whose idea of a place overlaps with the tags' author's.",
          "- Journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards."]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arm", required=True)
    r.add_argument("--experiments", default="dev_candidate,det_search")
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--workers", type=int, default=1)
    r.add_argument("--only", help="segment keys, comma-separated")
    r.add_argument("--no-answers", action="store_true", help="the traveller answers nothing: the population's plan")
    r.add_argument("--rate", type=float, help="with det_search: solutions for each second of the usual limit")
    q = sub.add_parser("report")
    q.add_argument("files", type=Path, nargs="+")
    q.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.arm, a.experiments, a.out, a.workers, a.only, a.no_answers, a.rate)
    else:
        report(a.files, a.out)
