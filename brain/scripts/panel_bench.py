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
import logging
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
# The smallest difference worth calling a change for one traveller, per measure. Set before any full-panel result
# existed, but after a 10-traveller smoke run of two scenarios (food_markets, young_children) had been seen; the
# per-day lines were added with the review's fairer measures, again before a full run. With 32 scenarios the panel
# can detect a mean difference of about half the interval's width, which the report prints beside each line.
MID = {"exp_mean": 0.10, "great_day": 0.25, "poor_day": 0.25, "peak": 0.25, "places_day": 0.25,
       "ndcg10": 0.02, "top4": 0.10, "new_ndcg10": 0.02, "new_top4": 0.10, "travel_min": 5.0,
       "free_end_min": 15.0}   # m403 (Batch 22): a quarter of an hour at the end of a day is the smallest free time felt
LABEL = {"exp_mean": "Mean rating of planned places", "great_day": "Great or better (4-5), places a day",
         "poor_day": "Fine or worse (1-2), places a day", "peak": "The day's best place", "places_day": "Places a day",
         "ndcg10": "NDCG@10 of the model's order", "top4": "Mean rating of its top four",
         "new_ndcg10": "NDCG@10, places never answered about", "new_top4": "Top four, places never answered about",
         "travel_min": "Minutes travelled a day", "free_end_min": "Minutes left at the end of the day"}
FEELS = ("relaxed", "balanced", "full")   # the scenarios' "day_feel" (segments.json), in the order a person reads them
TRAVEL_SLACK = 20
SLOTS = ("lunch@", "dinner@", "coffee@", "mine")


def load_panel() -> tuple[list[dict], dict[str, dict]]:
    panel = json.loads((PANEL / "panel.json").read_text(encoding="utf-8"))
    segs = {s["key"]: s for s in json.loads((PANEL / "segments.json").read_text(encoding="utf-8"))["segments"]}
    return panel["travellers"], segs


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


CENTRE = (51.5074, -0.1246)   # Charing Cross, the gate's start: "far" is more than FAR_KM from here
FAR_KM, DEAR_GBP, CASE_MIN = 6.0, 10.0, 4


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    dlat, dlon = math.radians(b[0] - a[0]), math.radians(b[1] - a[1])
    h = math.sin(dlat / 2) ** 2 + math.cos(math.radians(a[0])) * math.cos(math.radians(b[0])) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def card_facts() -> dict[str, dict]:
    """Each ready card's price, distance from the centre and catalogue kind: geography and listing facts, used only
    to pick which earlier rating a case scenario has on file. Never a tag, a weight or a score."""
    from brain import dayplan
    from brain.config import DATA_DIR
    from brain.moments import load_moments
    kinds = dayplan.load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")
    out = {}
    for m in load_moments(DATA_DIR / "moments"):
        if m.status == "ready" and m.plannable():
            pt = m.start()
            out[m.id] = {"gbp": float(m.cost_gbp or 0.0), "kind": kinds.get(m.id),
                         "km": _km(CENTRE, (pt.lat, pt.lon)) if pt else 0.0}
    return out


def case_card(t: dict, seg: dict, facts: dict[str, dict]) -> str | None:
    """The card that makes this traveller an instance of their scenario's case, if they have one: the paid, far or
    against-type card they would rate Great or better. It goes on file as an earlier rating, the one kind of answer
    that can reach every card (only 10 of the 74 sit at an onboarding place)."""
    truth, how = t["truth"], seg.get("rated_first")
    if how == "dear":
        pool = [c for c in truth if facts[c]["gbp"] >= DEAR_GBP]
    elif how == "far":
        pool = [c for c in truth if facts[c]["km"] >= FAR_KM]
    elif how == "against_type":
        by_kind: dict[str, list[str]] = {}
        for c in truth:
            if facts[c]["kind"]:
                by_kind.setdefault(facts[c]["kind"], []).append(c)
        mean = lambda k: sum(truth[c] for c in by_kind[k]) / len(by_kind[k])  # noqa: E731
        kinds = sorted((k for k in by_kind if len(by_kind[k]) >= 3 and max(truth[c] for c in by_kind[k]) >= CASE_MIN),
                       key=lambda k: (mean(k), k))
        pool = by_kind[kinds[0]] if kinds else []
    else:
        return None
    best = sorted(pool, key=lambda c: (-truth[c], c))
    return best[0] if best and truth[best[0]] >= CASE_MIN else None


def earlier_ratings(t: dict, seg: dict, cards_at: dict[int, list[str]], facts: dict[str, dict]) -> list[tuple[str, int]]:
    """A scenario with ratings on file ("rated": n): first the card its case is about (`case_card`), or the cards at
    places they said they loved (so a changed mind shows as a conflict); then others drawn at random. Each carries
    today's hidden rating: an earlier rating is an answer the app would hold, and the one way the hidden ratings
    reach the Brain. Those cards are left out of every "never answered about" measure."""
    n = int(seg.get("rated") or 0)
    if not n:
        return []
    case = case_card(t, seg, facts)
    first = [case] if case else [] if seg.get("rated_first") in ("dear", "far", "against_type") else \
        [c for i, r in t["swipes"].items() if r == "loved" for c in cards_at.get(int(i), [])[:1] if c in t["truth"]]
    rng = random.Random(_seed("rated", t["key"]))
    rest = [c for c in sorted(t["truth"]) if c not in first]
    rng.shuffle(rest)
    return [(c, int(t["truth"][c])) for c in (first + rest)[:n]]


NEIGHBOUR = {"loved": ("fine",), "fine": ("loved", "didnt_enjoy"), "didnt_enjoy": ("fine",)}


def answers(t: dict, seg: dict, ins: dict, noise: float = 0.0) -> tuple[dict, dict]:
    """The swipes and this-or-that choices this traveller gives: all of them, or only those asked first. `noise`
    (a robustness arm): each answer about a place they've been to is replaced by a neighbouring one with that chance
    ("loved" by "fine"; "fine" by "loved" three times in four, as on the swipe page, else "didn't enjoy"), and each
    A/B choice flipped with half that chance. The cast's answers follow the hidden ratings far more closely than a
    real person's recall would; this asks how much of a result rests on that."""
    short = seg["onboarding"] == "short"
    sw = {int(i): r for i, r in t["swipes"].items() if not short or int(i) in ins["swipe"]["asked_first"]}
    ch = {int(k): v for k, v in t["choices"].items() if not short or int(k) in ins["this_or_that"]["asked_first"]}
    if noise:
        rng = random.Random(_seed("noise", t["key"]))
        for i in sorted(sw):
            if sw[i] in NEIGHBOUR and rng.random() < noise:
                opts = NEIGHBOUR[sw[i]]
                sw[i] = opts[0] if len(opts) == 1 or rng.random() < 0.75 else opts[1]
        for k in sorted(ch):
            if ch[k] in ("A", "B") and rng.random() < noise / 2:
                ch[k] = "B" if ch[k] == "A" else "A"
    return sw, ch


def answered_cards(t: dict, seg: dict, ins: dict, cards_at: dict[int, list[str]], facts: dict[str, dict]) -> set[str]:
    """The cards at a place this traveller answers about (a swipe of a place they've been to, an earlier rating), from
    the traveller, not from an arm's record: the same set in every arm, the no-answers arm included."""
    sw, _ = answers(t, seg, ins)
    out = {c for i, r in sw.items() if r not in ("havent_been", "skip") for c in cards_at.get(i, [])}
    return out | {c for c, _ in earlier_ratings(t, seg, cards_at, facts)}


def run_one(c, t: dict, seg: dict, ins: dict, start, cards_at, captured: list, no_answers: bool,
            facts: dict[str, dict], noise: float = 0.0) -> dict:
    """One traveller through the API: install, answers, trip. Returns the raw record (no scoring here)."""
    r = c.post("/v1/installs", json={"channel": "stranger", "src": "panel", "consent": {
        "version": "2026-09", "research": True, "ai_processing": False}})
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    profile = {"based": "uk", "home_city": t["home_city"][:80], "company": seg["company"],
               "budget_band": seg["budget_band"], "activity": seg["activity"]}
    sw, ch = ({}, {}) if no_answers else answers(t, seg, ins, noise)
    if not no_answers:
        profile |= {"chronotype": t["chronotype"], "fields": t["fields"], "why_travel": t["why_travel"]}
    assert c.put("/v1/me/profile", headers=h, json=profile).status_code == 204
    rated = [] if no_answers else earlier_ratings(t, seg, cards_at, facts)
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
        for cid, u in notes["appeal"].items():
            appeal.setdefault(cid, u)
    rec["capped"] = sum(n["capped"] for n in captured)   # counted searches that ran into their time cap (det_search)
    rec["appeal"] = {k: round(v, 4) for k, v in appeal.items()}
    rec["days"] = [{"date": d["date"], "part": k, "stops": [stop_record(st) for st in d[k]["stops"]]}
                   for d in body["days"] for k in ("before", "plan") if d.get(k)]
    # m403: the places asked for on each day, from the day's own window as the gate reads it (a day with nothing
    # planned is in here too, so it counts as short)
    rec["asked_by_day"] = {d["date"]: asked_places(d.get("window")) for d in body["days"]}
    rec["body"] = body                        # the gate's checks read the whole answer; dropped after scoring
    return rec


def _worker(args: tuple) -> list[dict]:
    """One process: its own database and app, a share of the travellers."""
    keys, flags, no_answers, rate, noise, bar, extra_top = args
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
        captured.append({"appeal": dict(out[3].appeal), "capped": bool(out[3].search_capped)})
        return out
    facts = card_facts()
    dayplan.personal_plan = spy
    choice: list[dict] = []                   # m403: `value_choice`'s own log: each try, and the day kept

    class Grab(logging.Handler):
        def emit(self, record):
            entry = getattr(record, "experiment", None)
            if entry and entry.get("rule") == "value_choice":
                choice.append(dict(entry))
    xp.log.addHandler(Grab())
    xp.log.setLevel(logging.INFO)
    tmp = tempfile.mkdtemp(prefix="panel-")
    app = create_app(Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp}/panel.db", data_dir=DATA_DIR,
                              admin_token="x", alert_webhook_url=None, planner_time_limit_s=TIME_LIMIT_S,
                              planner_experiments=xp.parse(flags), det_solutions_per_s=rate,
                              # m403: a sweep's bar for an extra place (every day feel) and its best-cards number
                              extra_bar_p=({k: bar for k in ("relaxed", "balanced", "full")} if bar is not None else None),
                              extra_top=extra_top))
    out = []
    with TestClient(app) as c:
        app.state.limiter.hit = lambda *a, **k: None   # one process plays many phones: the rate limits don't apply
        for t in people:
            if t["key"] not in keys:
                continue
            seg = segs[t["segment"]]
            choice.clear()
            rec = run_one(c, t, seg, ins, gate.ex.START, cards_at, captured, no_answers, facts, noise)
            rec["case_card"] = case_card(t, seg, facts)
            if choice:
                rec["choice_log"] = list(choice)
            if "body" in rec:                 # constraint compliance by the gate's own checks, on the real answer
                p = {"key": t["key"], "profile": rec["profile"], "swipes": rec["swipes"], "trip": rec["trip"]}
                # the gate looks a party up by its own six travellers' names: give it this traveller's
                party = seg.get("party") or {}
                gate.PARTY[t["key"]] = (int(party.get("adults", 1)), len(party.get("children") or []))
                if party.get("children"):
                    gate.CHILD_AGES[t["key"]] = min(party["children"])
                try:
                    fails = gate.check(p, rec.pop("body"))
                    rec["gate"] = {g: len(fails[g]) for g in (*gate.GATES, "G11x") if fails.get(g)}   # G11x: listed
                except Exception as e:        # a check that can't read a panel trip is reported, never hidden
                    rec.pop("body", None)
                    rec["gate_error"] = f"{type(e).__name__}: {e}"[:200]
            out.append(rec)
    return out


def xp_defaults() -> tuple[dict, int]:
    from brain import experiments
    return dict(experiments.EXTRA_BAR_P), experiments.EXTRA_TOP


def population_version() -> str:
    from brain.config import DATA_DIR
    from brain.population import load_population
    return load_population(DATA_DIR / "priors.yaml").version


def manifest(flags: str, arm: str, no_answers: bool, rate: float | None, noise: float = 0.0,
             bar: float | None = None, extra_top: int | None = None) -> dict:
    root = HERE.parents[1]                    # the repository: the paths below are from here
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=root).stdout.strip()  # noqa: E731
    import ortools

    import london_gate as gate
    panel = json.loads((PANEL / "panel.json").read_text(encoding="utf-8"))
    return {"arm": arm, "experiments": flags, "no_answers": no_answers, "answer_noise": noise,
            # m403: the sizes the run really used, so a later change of the defaults can't blur an old file
            "extra_bar_p": ({k: (bar if bar is not None else v) for k, v in xp_defaults()[0].items() if k != "relaxed"}
                            if "value_choice" in flags else None),
            "extra_top": (extra_top or xp_defaults()[1]) if "extra_top" in flags else None,
            "commit": git("rev-parse", "--short", "HEAD"),
            # m404: the population version the run's predictions are utilities of (the read-out's dry run reads it)
            "population": population_version(),
            "dirty": bool(git("status", "--porcelain", "--", "brain/src", "brain/data", "brain/scripts")),
            "panel_inputs": panel["inputs"], "travellers": len(panel["travellers"]),
            "evaluation_date": gate.ex.START.isoformat(), "time_limit_s": TIME_LIMIT_S,
            "solutions_per_s": (rate or 400.0) if "det_search" in flags else None,
            "ortools": ortools.__version__, "cpus": os.cpu_count()}


def run(arm: str, flags: str, out: Path, workers: int, only: str | None, no_answers: bool,
        rate: float | None = None, noise: float = 0.0, bar: float | None = None, extra_top: int | None = None) -> None:
    if bar is not None and "value_choice" not in flags:
        raise SystemExit("--bar is value_choice's: name the experiment too")
    from brain import experiments
    if bar is not None and not (experiments.EXTRA_BAR_MIN <= bar <= experiments.EXTRA_BAR_MAX):   # nan fails too
        raise SystemExit(f"--bar: a chance of Good from {experiments.EXTRA_BAR_MIN} (the floor) to "
                         f"{experiments.EXTRA_BAR_MAX}, got {bar}")
    if extra_top is not None and extra_top < 1:
        raise SystemExit(f"--extra-top: a number of cards, 1 or more, got {extra_top}")
    if extra_top is not None and "extra_top" not in flags:
        raise SystemExit("--extra-top is extra_top's: name the experiment too")
    people, _ = load_panel()
    keys = [t["key"] for t in people if not only or t["segment"] in only.split(",")]
    shares = [keys[i::workers] for i in range(workers)]
    t0 = time.perf_counter()
    if workers == 1:
        parts = [_worker((set(keys), flags, no_answers, rate, noise, bar, extra_top))]
    else:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(workers) as pool:
            parts = pool.map(_worker, [(set(s), flags, no_answers, rate, noise, bar, extra_top) for s in shares if s])
    by_key = {r["key"]: r for part in parts for r in part}
    recs = [by_key[k] for k in keys]
    out.parent.mkdir(parents=True, exist_ok=True)
    capped = sum(r.get("capped") or 0 for r in recs)
    out.write_text(json.dumps({"manifest": manifest(flags, arm, no_answers, rate, noise, bar, extra_top)
                               | {"wall_s": round(time.perf_counter() - t0, 1), "capped_searches": capped},
                               "travellers": recs}) + "\n", encoding="utf-8")
    bad = [r["key"] for r in recs if r["status"] != 201]
    print(f"{arm}: {len(recs)} travellers, {len(bad)} not planned {bad[:5]}, {capped} capped searches, "
          f"{time.perf_counter() - t0:.0f} s -> {out}")


# ---- scoring against the hidden ratings -----------------------------------------------------------------------------

def base(mid: str) -> str:
    return mid.split("#")[0]


def stop_record(st: dict) -> dict:
    """What the panel keeps of one planned stop. `key` and `rest` (m403) tell a main place from a food card planned
    as the meal ("<card>#lunch") and from a seated rest (the feeling word "Resting", as the gate reads it)."""
    return {"id": st["moment_id"], "arrive": st["arrive"], "depart": st["depart"], "travel_min": st["travel_min"],
            "key": st.get("key") or st["moment_id"], "rest": (st.get("feel_word") or "") == "Resting"}


def asked_places(window: dict | None) -> int | None:
    """m403: the places asked for on one trip day, from its window (the gate's G2a): the window's stops, less the
    lunch when the window spans it. None for a day with no window of its own (nothing was asked of it)."""
    from brain import dayplan
    if not window:
        return None
    stops = int(window["stops"])
    lunch = dayplan.spans_lunch(dayplan.parse_hhmm(window["start"]), dayplan.parse_hhmm(window["end"]))
    return stops - (1 if lunch and stops > 1 else 0)


def main_place(st: dict) -> bool:
    """m403: is a recorded stop one of the day's main places? Not a meal or coffee slot, the person's own time, a
    named food card planned as the meal ("<card>#lunch", "<card>#dinner") or a seated rest (the gate's G2a)."""
    key = st["key"]
    return not (key.startswith(SLOTS) or key.endswith(("#lunch", "#dinner")) or st.get("rest"))


def _expected_gains(order_key: dict[str, float], gain: dict[str, float], ids: list[str], k: int) -> list[float]:
    """The gain expected at each of the first k places of the model's order, when cards the model scores the same
    are in any order among themselves: each tied block's mean gain at every place the block spans. (An order by card
    id inside a tie would reward or punish a model for the alphabet; the no-answers model ties 27 cards at once.)"""
    blocks: dict[float, list[str]] = {}
    for c in ids:
        blocks.setdefault(round(order_key[c], 9), []).append(c)
    out: list[float] = []
    for key in sorted(blocks, reverse=True):
        block = blocks[key]
        mean = sum(gain[c] for c in block) / len(block)
        out.extend([mean] * min(len(block), k - len(out)))
        if len(out) >= k:
            break
    return out


def ranking(appeal: dict[str, float], truth: dict[str, int], among: set[str] | None = None) -> dict:
    """How well the model's order of the cards agrees with the hidden ratings. A card the model never scored (a place
    they didn't enjoy is removed before scoring) goes to the bottom. Ties in the model's order count as their
    average over every order of the tied cards."""
    ids = sorted(c for c in truth if among is None or c in among)
    if len(ids) < 10:
        return {}
    key = {c: appeal.get(c, -1e9) for c in ids}
    gain = {c: truth[c] - 1.0 for c in ids}
    got = _expected_gains(key, gain, ids, 10)
    ideal = sorted((gain[c] for c in ids), reverse=True)
    dcg = lambda g: sum(x / math.log2(i + 2) for i, x in enumerate(g))  # noqa: E731
    best = dcg(ideal[:10])
    return {"ndcg10": dcg(got) / best if best else None,
            "top4": sum(got[:4]) / 4.0 + 1.0, "best4": sum(ideal[:4]) / 4.0 + 1.0}


def score(rec: dict, t: dict, seg: dict, key_cards: dict[int, list[str]], targets: dict[str, int],
          answered: set[str]) -> dict:
    """One traveller's measures in one arm, by their hidden ratings. `answered`: the cards at places this traveller
    answers about (`answered_cards`), the same in every arm."""
    from brain import dayplan
    truth = t["truth"]
    out: dict = {"key": rec["key"], "segment": rec["segment"], "planned": rec["status"] == 201}
    if rec["status"] != 201:
        return out
    out |= ranking(rec["appeal"], truth)
    out |= {f"new_{k}": v for k, v in ranking(rec["appeal"], truth, set(truth) - answered).items()}
    days = sorted({d["date"] for d in rec["days"]})
    by_day = {day: [base(st["id"]) for d in rec["days"] if d["date"] == day for st in d["stops"]
                    if not st["id"].startswith(SLOTS)] for day in days}
    places = [c for day in days for c in by_day[day]]
    rated = [truth[c] for c in places if c in truth]
    n_days = max(1, len(days))
    # The places asked for: a trip day holds their places a day and lunch is extra (D122). Until Batch 22 this took
    # one off for the lunch, as a single day plan's stop count does, and so understated the number asked by one a
    # day. Each day's own number comes from its window when the run recorded it (m403), a day with nothing planned
    # included; an older run has their places a day for every planned day
    per_day = seg["trip"]["stops_per_day"]
    asked_by = {day: n for day, n in (rec.get("asked_by_day") or {}).items() if n is not None} \
        or {day: per_day for day in days}
    asked = sum(asked_by.values())
    # m403: a day's main places, as the gate's G2a counts them (not a meal, a coffee, their own time or a seated
    # rest), and the days that hold fewer than the number asked. None for a run recorded before stops carried a key
    keyed = all("key" in st for d in rec["days"] for st in d["stops"])
    # (the main stretch only, as the gate counts: a place on the way in, before check-in, isn't asked of the window)
    main = {day: sum(main_place(st) for d in rec["days"] if d["date"] == day and d["part"] == "plan" for st in d["stops"])
            for day in asked_by} if keyed else None
    peaks = [max(truth[c] for c in by_day[day] if c in truth) for day in days if any(c in truth for c in by_day[day])]
    out |= {"n_places": len(places), "asked": asked, "days": len(days),
            "n_main": sum(main.values()) if main is not None else None,
            "days_short": sum(main[day] < n for day, n in asked_by.items()) if main is not None else None,
            "days_asked": len(asked_by),
            "exp_mean": sum(rated) / len(rated) if rated else None,
            "great": sum(r >= 4 for r in rated), "poor": sum(r <= 2 for r in rated),
            # per day, so an arm that plans more places is not judged by a mean it diluted or a mean it concentrated
            "great_day": sum(r >= 4 for r in rated) / n_days, "poor_day": sum(r <= 2 for r in rated) / n_days,
            "places_day": len(places) / n_days, "peak": sum(peaks) / len(peaks) if peaks else None,
            "good_share": sum(r >= 3 for r in rated) / len(rated) if rated else None}
    # m403 (Batch 22): the free time at the end of each day, from the last stop's departure (over every part of the day)
    # to the day's end; a day that runs past its end counts as none, not as a debt that cancels another day's free time
    day_end = dayplan.parse_hhmm(seg["trip"]["day_end"])
    left = [max(0, day_end - max(dayplan.parse_hhmm(st["depart"]) for d in rec["days"] if d["date"] == day
                                 for st in d["stops"]))
            for day in days if any(d["date"] == day and d["stops"] for d in rec["days"])]
    out["free_end_min"] = sum(left) / len(left) if left else None
    travel = {day: sum(st["travel_min"] or 0 for d in rec["days"] if d["date"] == day for st in d["stops"]) for day in days}
    target = targets.get(seg["activity"], 90)
    out |= {"travel_min": sum(travel.values()) / n_days,
            "days_over_target": sum(v > target + TRAVEL_SLACK for v in travel.values()),
            "days_over_own_limit": sum(v > seg["travel_max_min"] for v in travel.values()) if seg.get("travel_max_min") else 0}
    loved = {int(i) for i, r in rec["swipes"].items() if r == "loved" and key_cards.get(int(i))}
    disliked = {c for i, r in rec["swipes"].items() if r == "didnt_enjoy" for c in key_cards.get(int(i), [])}
    case = rec.get("case_card")
    out |= {"loved_places": len(loved),
            "loved_planned": sum(any(c in places for c in key_cards[i]) for i in loved),
            "loved_truth": [max(truth[c] for c in key_cards[i] if c in truth) for i in sorted(loved)
                            if any(c in places for c in key_cards[i])],
            "disliked_planned": sum(c in disliked for c in places),
            "must_go": len(t.get("must_go") or []), "must_go_planned": sum(c in places for c in t.get("must_go") or []),
            "case_card": case, "case_planned": bool(case and case in places),
            "gate_fails": sum(n for g, n in (rec.get("gate") or {}).items() if g != "G11x"),   # the blocking checks
            "gate": rec.get("gate") or {}, "secs": rec["secs"]}
    return out


def by_minutes(tries: list[dict]) -> dict:
    """m403: of one stretch's logged tries, the one the choice without `value_choice` would keep: the fewest minutes
    wrong, the tries with extra places looked at only while some minutes are left (m331)."""
    best = tries[0]
    for t in tries[1:]:
        if best["wrong_min"] <= 0:
            break
        if t["wrong_min"] < best["wrong_min"]:
            best = t
    return best


def choice_counts(recs) -> dict:
    """m403: what `value_choice`'s log says of some travellers' stretches. `n` stretches, of which the day kept is:
    `asked` (the first try, holding the places asked for), `rest_out` (the day as asked planned again with the
    seated rests left out, because no try held the places asked for, and holding them), `one` / `more` (a try with
    one / two or more places beyond those asked), `same` (a later try holding exactly the number asked), `short`
    (fewer places than asked, whichever try). `minutes`: stretches where the fewest minutes wrong would have kept
    another of the same tries (the try with the rests left out is not one of those: that rule has no such try).
    `extra`: tries with extra stops. `refused`: tries worth more than the day kept that held fewer of the places
    asked for. `back`, `dropped`, `fell`, `change`: the crossing-back re-plans kept, those that dropped a place or
    lowered the day's worth, and the mean change in worth (None with none). Each stretch's tries are taken to have
    run once: the adaptive search (off in the panel) runs them again and would be counted as one longer stretch."""
    c = dict.fromkeys(("n", "asked", "rest_out", "one", "more", "same", "short", "minutes", "extra", "refused", "back",
                       "dropped", "fell"), 0)
    change: list[float] = []
    for rec in recs:
        by: dict = {}
        for e in rec.get("choice_log") or []:
            if e["step"] == "try":
                by.setdefault((e["date"], e["part"]), []).append(e)
            elif e["step"] == "back_replan" and e["kept"]:
                c["back"] += 1
                c["dropped"] += e.get("places_after", 0) < e.get("places_before", 0)
                c["fell"] += e["worth_after"] < e["worth_before"] - 1e-9
                change.append(e["worth_after"] - e["worth_before"])
        for tries in by.values():
            kept = [t for t in tries if t["took"]][-1]
            more = kept["places"] - kept["need"]
            c["n"] += 1
            c["short" if more < 0 else "rest_out" if kept.get("no_rest") else "asked" if not kept["extra"]
              else "more" if more > 1 else "one" if more == 1 else "same"] += 1
            c["extra"] += sum(t["extra"] for t in tries)
            c["refused"] += sum(t["worth"] > kept["worth"] + 1e-9
                                and min(t["places"], t["need"]) < min(kept["places"], kept["need"]) for t in tries)
            if "wrong_min" in kept:
                other = by_minutes([t for t in tries if not t.get("no_rest")])
                c["minutes"] += (other["places"], other["worth"]) != (kept["places"], kept["worth"])
    return c | {"change": sum(change) / len(change) if change else None}


def added_dropped(base_rec: dict, arm_rec: dict, truth: dict[str, int]) -> dict:
    """m403 (Batch 22): what an arm put into the trip and took out of it, against the baseline's plan of the same
    traveller. A place is a planned stop that is not a slot (a meal or coffee slot, or the traveller's own stop); the two
    plans are compared as sets of card ids over the whole trip, a "#lunch" card counting as its card. The lists hold the
    traveller's hidden ratings of those cards (a card with no hidden rating is left out)."""
    def places(rec: dict) -> set[str]:
        return {base(st["id"]) for d in rec.get("days") or [] for st in d["stops"] if not st["id"].startswith(SLOTS)}
    a, b = places(base_rec), places(arm_rec)
    rate = lambda ids: [truth[c] for c in sorted(ids) if c in truth]  # noqa: E731
    return {"added": rate(b - a), "dropped": rate(a - b), "kept": rate(a & b)}


def _boot(d_by_seg: dict[str, list[float]], draws: int = 4000, seed: int = 20261205) -> tuple[float, float]:
    """A 95% interval for the mean paired difference by the cluster bootstrap: scenarios are drawn with replacement
    and each keeps its five travellers, because the scenarios, not the travellers, are the independent units."""
    rng = random.Random(seed)
    segs = sorted(d_by_seg)
    means = []
    for _ in range(draws):
        vals = [d for s in rng.choices(segs, k=len(segs)) for d in d_by_seg[s]]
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
            # "better"/"worse" are kept as the names of the counts; they mean higher/lower, and the report says so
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
    ins = json.loads((PANEL / "instrument.json").read_text(encoding="utf-8"))
    key_cards = {int(i): list(v[1]) for i, v in dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml").items()}
    facts = card_facts()
    targets = dict(dayplan.PACE_TRAVEL_BUDGET)
    answered = {t["key"]: answered_cards(t, segs[t["segment"]], ins, key_cards, facts) for t in people}
    arms, raw = [], {}
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        raw[d["manifest"]["arm"]] = {r["key"]: r for r in d["travellers"]}
        arms.append((d["manifest"], [score(r, by_key[r["key"]], segs[r["segment"]], key_cards, targets, answered[r["key"]])
                                     for r in d["travellers"]]))
    mean = lambda rows, k: (lambda v: sum(v) / len(v) if v else float("nan"))(  # noqa: E731
        [r[k] for r in rows if r.get(k) is not None])
    def num(v, spec: str) -> str:   # an empty group prints an en dash, never nan
        return "–" if v is None or v != v else format(v, spec)
    tot = lambda rows, k: sum(r.get(k) or 0 for r in rows)  # noqa: E731
    base_m, base_rows = arms[0]
    n_segs = len({r["segment"] for r in base_rows})
    L = ["# The synthetic panel: results", "",
         "**SYNTHETIC PEOPLE, diagnostic only.** Never evidence that real travellers will enjoy ODYS more (m396). "
         "The hidden ratings were cast from scenarios and plain card facts by assessors who were never shown a tag, a "
         "weight or a score; they are still one model's judgement of invented people.", "",
         f"Panel: {len(base_rows)} travellers in {n_segs} scenarios (inputs {base_m['panel_inputs']}). "
         f"Evaluation date {base_m['evaluation_date']}; OR-Tools {base_m['ortools']}; {base_m['cpus']} CPUs.", "",
         "## Read these three things first", "",
         "1. **The answers are too good.** One assessor wrote each traveller's hidden ratings and their onboarding "
         "answers in one pass, so a \"loved\" place has a hidden rating of 4 or 5 nine times in ten. Real recall is "
         "noisier. Any rule that trusts an answer about a place looks better here than it would with people; the "
         "arms marked \"noise\" replace a quarter of the answers with a neighbouring one to show how much rests on that.",
         "2. **Half-independent.** The assessors never saw a tag, but they and the tags' author share an idea of each "
         "place. See \"How much the tags can reach\" below.",
         "3. **Few travellers per scenario.** A scenario's row is a mean of five; only the all-panel lines carry an "
         "interval, and it resamples scenarios (the independent units).", ""]
    reach = tag_reach(people)
    L += ["## How much the tags can reach", "",
          f"A least-squares fit of each traveller's hidden ratings on the cards' {reach['columns']} tag and price "
          f"columns explains a median {max(0.0, reach['r2_out_median']):.0%} of their variance when each card is left "
          f"out of its own fit ({reach['r2_median']:.0%} in sample, which flatters: {reach['columns']} columns on "
          f"{len(people[0]['truth'])} cards). The rest is beyond any re-weighting of today's tags: it is where a "
          "place of its own, or better tags, would have to come from.", "",
          "## Arms", "", "| Arm | Experiments | Answers | Commit | Planned | Searches that hit their time cap | Wall s |",
          "|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        how = "none" if m["no_answers"] else f"theirs, {m['answer_noise']:.0%} replaced" if m.get("answer_noise") else "theirs"
        rate = f" at {m['solutions_per_s']:g} solutions/s" if m.get("solutions_per_s") else ""
        if m.get("extra_bar_p"):
            bars = m["extra_bar_p"]
            rate += ("; an extra place needs a chance of Good of " + (f"{bars['balanced']:g}" if bars["balanced"] == bars["full"]
                     else f"{bars['balanced']:g} (balanced), {bars['full']:g} (full)"))
        if m.get("extra_top"):
            rate += f"; extras among the best {m['extra_top']}"
        L.append(f"| {m['arm']} | `{m['experiments']}`{rate} | {how} | {m['commit']}"
                 f"{' (uncommitted changes)' if m['dirty'] else ''} | {sum(r['planned'] for r in rows)}/{len(rows)} | "
                 f"{m.get('capped_searches', 'n/a')} | {m['wall_s']:.0f} |")
    L += ["", "## Experience value, by the hidden ratings (higher is better, except \"Fine or worse\")", "",
          "| Arm | Mean rating of planned places | Great or better a day | Fine or worse a day | The day's best place | "
          "Places a day | Good or better |", "|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        L.append(f"| {m['arm']} | {mean(rows, 'exp_mean'):.3f} | {mean(rows, 'great_day'):.2f} | {mean(rows, 'poor_day'):.2f} | "
                 f"{mean(rows, 'peak'):.2f} | {mean(rows, 'places_day'):.2f} | {mean(rows, 'good_share'):.0%} |")
    L += ["", "An arm that plans more places can lower its mean by adding ordinary ones, and one that plans fewer can "
          "raise it, so read the mean beside the per-day counts and the day's best place.", "",
          "## The model's order of the cards, no solver in the way (higher is better)", "",
          "| Arm | NDCG@10 | Mean rating of its top four | NDCG@10, places never answered about | Top four, never answered about |",
          "|---|---|---|---|---|"]
    for m, rows in arms:
        L.append(f"| {m['arm']} | {mean(rows, 'ndcg10'):.3f} | {mean(rows, 'top4'):.2f} | {mean(rows, 'new_ndcg10'):.3f} | "
                 f"{mean(rows, 'new_top4'):.2f} |")
    L += ["", f"The best four cards by each traveller's own hidden ratings average {mean(base_rows, 'best4'):.2f} "
          "(a ceiling no plan can reach: it ignores hours, journeys and money). \"Never answered about\" leaves out "
          "the cards at every place the traveller swiped as visited or rated before, the same cards in every arm: "
          "it is inference, not memory. Cards the model scores the same count as their average over any order.", "",
          "## Journey burden, and the time left at the end of the day", "",
          "| Arm | Minutes travelled a day | Days over the pace's target + 20 | Days over the traveller's own limit | "
          "Minutes left at the end of the day |", "|---|---|---|---|---|"]
    for m, rows in arms:
        L.append(f"| {m['arm']} | {mean(rows, 'travel_min'):.1f} | {tot(rows, 'days_over_target')} of {tot(rows, 'days')} | "
                 f"{tot(rows, 'days_over_own_limit')} | "
                 f"{num(mean(rows, 'free_end_min'), '.1f')} |")
    L += ["", "## Constraint compliance and coverage", "",
          "| Arm | Main places planned / asked | Days short of the places asked | Gate failures | Travellers with none | "
          "Disliked places planned | Must-go planned | Loved places planned | Mean hidden rating of the loved places planned |",
          "|---|---|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        lt = [x for r in rows for x in r.get("loved_truth") or []]
        keyed = all(r.get("n_main") is not None for r in rows if r.get("planned"))
        L.append(f"| {m['arm']} | {tot(rows, 'n_main') if keyed else '–'} / {tot(rows, 'asked')} | "
                 f"{str(tot(rows, 'days_short')) + ' of ' + str(tot(rows, 'days_asked')) if keyed else '–'} | "
                 f"{tot(rows, 'gate_fails')} | "
                 f"{sum(1 for r in rows if r.get('planned') and not r.get('gate_fails'))} | {tot(rows, 'disliked_planned')} | "
                 f"{tot(rows, 'must_go_planned')}/{tot(rows, 'must_go')} | {tot(rows, 'loved_planned')}/{tot(rows, 'loved_places')} | "
                 f"{(sum(lt) / len(lt) if lt else float('nan')):.2f} |")
    gates = sorted({g for _, rows in arms for r in rows for g in r.get("gate") or {}})
    if gates:
        L += ["", "| Gate failures by check | " + " | ".join(gates) + " |", "|---|" + "---|" * len(gates)]
        for m, rows in arms:
            L.append(f"| {m['arm']} | " + " | ".join(str(sum((r.get("gate") or {}).get(g, 0) for r in rows)) for g in gates) + " |")
        L += ["", "The gate's checks were written for its own six travellers. A loved place counts for the gate only "
              "when it was swiped; G11x (over the travel target for a place asked for by name) is listed, not counted.", ""]
    L += ["A main place is a planned stop that is not a meal (a slot, or a food card planned as the lunch or dinner), "
          "a coffee, the person's own time or a seated rest; the number asked is each day's own (their places a day; "
          "lunch is extra). A day is short when it holds fewer main places than that, a day with nothing planned "
          "included. The experience measures above count every card "
          "with a hidden rating, a food card planned as the meal included.", ""]
    # m403 (Batch 22): by day feel, plain means. A day's fullness is the founder's question, so the means sit by arm and
    # feel; the intervals stay in the all-panel tables, where the scenarios are the independent units.
    feel_of = {r["key"]: segs[r["segment"]].get("day_feel") for _, rows in arms for r in rows}
    L += ["", "## By day feel", "",
          "Plain means over the travellers of each day feel (the scenarios' own \"day_feel\"), a description with no "
          "interval: the groups hold a few scenarios each, so a difference between them is a pattern to look at, not a "
          "test.", "",
          "| Arm | Day feel | Travellers | Places a day | Mean rating of planned places | Great or better a day | "
          "Fine or worse a day | The day's best place | Minutes left at the end of the day | Minutes travelled a day |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for m, rows in arms:
        for fe in FEELS:
            g = [r for r in rows if feel_of.get(r["key"]) == fe]
            L.append(f"| {m['arm']} | {fe} | {len(g)} | " + " | ".join(
                num(mean(g, k) if g else None, f) for k, f in (
                    ("places_day", ".2f"), ("exp_mean", ".3f"), ("great_day", ".2f"), ("poor_day", ".2f"),
                    ("peak", ".2f"), ("free_end_min", ".0f"), ("travel_min", ".0f"))) + " |")
    L += ["", f"## Each arm against `{base_m['arm']}`, traveller by traveller", "",
          "Mean paired difference with a 95% interval from a cluster bootstrap (scenarios drawn with replacement, each "
          "keeping its travellers). \"Detectable\" is half the interval's width: a true difference smaller than that "
          "can't be told from none on this panel. Higher / same / lower count the travellers whose own difference is "
          "beyond the line for that measure; higher is not always better (more Fine-or-worse places, more minutes "
          "travelled), and whether more free time at the end of a day is good is the founder's to say.", ""]
    order = ("exp_mean", "great_day", "poor_day", "peak", "places_day", "ndcg10", "top4", "new_ndcg10", "new_top4", "travel_min")
    order = order[:5] + ("free_end_min",) + order[5:]   # after "Places a day"
    for m, rows in arms[1:]:
        L += [f"### `{m['arm']}` minus `{base_m['arm']}`", "",
              "| Measure | Mean difference | 95% interval | Detectable | Line | Higher | Same | Lower | 5th percentile | Lowest |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for k in order:
            p = paired(base_rows, rows, k)
            if p is None:
                continue
            L.append(f"| {LABEL[k]} | {p['mean']:+.3f} | {p['lo']:+.3f} to {p['hi']:+.3f} | {(p['hi'] - p['lo']) / 2:.3f} | "
                     f"{MID[k]:g} | {p['better']} | {p['same']} | {p['worse']} | {p['p05']:+.2f} | {p['worst']:+.2f} |")
        L.append("")
    if len(arms) > 1:   # m403 (Batch 22): what each arm adds to and drops from the baseline's plan, by hidden rating
        L += [f"## What each arm adds and drops, against `{base_m['arm']}`", "",
              "A place is a planned stop that is not a meal or coffee slot, compared as sets of cards over the whole "
              "trip, traveller by traveller (travellers planned in both arms). The ratings are each traveller's hidden "
              "ratings of those cards; \"Great or better\" is 4-5 and \"Fine or worse\" 1-2, as a share of the "
              "places added. The day-feel rows describe a few scenarios each; they are not tests.", "",
              "| Arm | Day feel | Travellers | Added | Mean rating added | Great or better | Fine or worse | Dropped | "
              "Mean rating dropped | Kept | Mean rating kept |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        base_raw = raw[base_m["arm"]]
        av = lambda v: sum(v) / len(v) if v else None  # noqa: E731
        for m, _ in arms[1:]:
            for fe in ("all",) + FEELS:
                add, drop, keep, n = [], [], [], 0
                for key, rec in raw[m["arm"]].items():
                    b = base_raw.get(key)
                    if b is None or rec["status"] != 201 or b["status"] != 201 or (fe != "all" and feel_of.get(key) != fe):
                        continue
                    ad = added_dropped(b, rec, by_key[key]["truth"])
                    add += ad["added"]
                    drop += ad["dropped"]
                    keep += ad["kept"]
                    n += 1
                L.append(f"| {m['arm']} | {fe} | {n} | {len(add)} | {num(av(add), '.2f')} | "
                         f"{num(sum(r >= 4 for r in add) / len(add) if add else None, '.0%')} | "
                         f"{num(sum(r <= 2 for r in add) / len(add) if add else None, '.0%')} | {len(drop)} | "
                         f"{num(av(drop), '.2f')} | {len(keep)} | {num(av(keep), '.2f')} |")
        L.append("")
    chosen = [m for m, _ in arms if any(r.get("choice_log") for r in raw[m["arm"]].values())]
    if chosen:   # m403: `value_choice`'s own log: which try each stretch kept, and what the later re-plan did
        L += ["## How each day was chosen (arms with `value_choice`)", "",
              "From the experiment's own log. A stretch is one planned part of a day; its first try has the number "
              "of stops asked for, the others up to the day feel's extra places. A place is a main place (not a "
              "meal, a coffee, their own time or a seated rest). \"Fuller\" counts the stretches where a try with "
              "more places than they asked for was worth more to the traveller and was kept. \"The places asked, "
              "from a later try\" is a try with more stops that holds exactly the number asked: kept because the "
              "first try fell short of it (a stop spent on a rest), or because it was worth more. \"As asked, the "
              "rest left out\": no try held the places asked for, so the day as asked was planned once more "
              "without the seated rests, and that day holds them. \"Short\" is a "
              "stretch where the day kept holds fewer places than they asked for: no try held them all. \"By "
              "minutes, another day\" counts the stretches "
              "where the rule without the experiment (the fewest minutes wrong) would have kept a different one of "
              "these same tries. \"Refused, fewer places\" counts tries that were worth more than the day kept but "
              "held fewer of the places asked for (the number asked for is never reduced). The last four "
              "columns are the re-plan that removes a crossing back across London, which still judges by minutes "
              "and runs after the choice, so the day delivered can differ from the try kept: how often it was kept, "
              "how often it dropped a place or lowered the day's worth, and the mean change in worth (utility "
              "units; 0.25 is about £10 at the population's cost weight).", "",
              "| Arm | Day feel | Stretches | Kept as asked | As asked, the rest left out | Fuller: +1 | "
              "Fuller: +2 or more | The places asked, from a later try | "
              "Short | By minutes, another day | Tries with extra places | Refused, fewer places | Re-plans kept | "
              "dropped a place | worth fell | Mean change in worth |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for m in chosen:
            for fe in ("all",) + FEELS:
                c = choice_counts(rec for key, rec in raw[m["arm"]].items() if fe == "all" or feel_of.get(key) == fe)
                if c["n"]:
                    L.append(f"| {m['arm']} | {fe} | {c['n']} | {c['asked']} | {c['rest_out']} | {c['one']} | {c['more']} | "
                             f"{c['same']} | "
                             f"{c['short']} | {c['minutes']} | {c['extra']} | {c['refused']} | {c['back']} | "
                             f"{c['dropped']} | {c['fell']} | {num(c['change'], '+.3f')} |")
        L.append("")
    if len(arms) > 1:   # every scenario, every arm: where a change helps and where it hurts (m396: "results by segment")
        for k, title in (("exp_mean", "mean rating of planned places"), ("great_day", "Great-or-better places a day"),
                         ("new_top4", "the model's top four among places never answered about")):
            L += ["", f"## By scenario: {title}, each arm minus `{base_m['arm']}`", "",
                  "Each cell is the mean of five travellers' paired differences: a description, with no interval.", "",
                  "| Scenario | Written to exercise | " + " | ".join(m["arm"] for m, _ in arms[1:]) + " |",
                  "|---|---|" + "---|" * (len(arms) - 1)]
            per = [paired(base_rows, rows, k) for _, rows in arms[1:]]
            for key, seg in segs.items():
                cells = [f"{p['by_segment'][key]:+.2f}" if p and key in p["by_segment"] else "–" for p in per]
                L.append(f"| {key} | {seg.get('case', '')} | " + " | ".join(cells) + " |")
    cases = [k for k, s in segs.items() if s.get("rated_first") in ("dear", "far", "against_type")]
    if cases:   # Abram's named cases (m396), each traveller's own case card
        L += ["", "## The named cases: is the loved place planned, and what does the day around it look like?", "",
              "In these scenarios each traveller has one card on file as an earlier rating of Great or better that is "
              f"dear (£{DEAR_GBP:g} or more), far (over {FAR_KM:g} km from Charing Cross) or of the kind of place they "
              "rate lowest. \"Has the case\" counts the travellers with such a card. The no-answers arm never sees it.", "",
              "| Scenario | Has the case | " + " | ".join(f"{m['arm']}: planned · mean rating of the other places" for m, _ in arms) + " |",
              "|---|---|" + "---|" * len(arms)]
        for key in cases:
            cells, n_case = [], 0
            for m, rows in arms:
                mine = [r for r in rows if r["segment"] == key and r.get("planned") and r.get("case_card")]
                n_case = max(n_case, len(mine))
                rest = []
                for r in mine:
                    t = by_key[r["key"]]
                    rec = raw[m["arm"]][r["key"]]
                    others = [t["truth"][base(st["id"])] for dd in rec["days"] for st in dd["stops"]
                              if not st["id"].startswith(SLOTS) and base(st["id"]) != r["case_card"] and base(st["id"]) in t["truth"]]
                    rest.extend(others)
                cells.append(f"{sum(r['case_planned'] for r in mine)} of {len(mine)} · "
                             f"{(sum(rest) / len(rest) if rest else float('nan')):.2f}")
            L.append(f"| {key} ({segs[key].get('case', '')}) | {n_case} of 5 | " + " | ".join(cells) + " |")
    L += ["", "## What this can and cannot show", "",
          "- It can show whether a change moves plans and rankings toward or away from an outside judgement of what each "
          "invented traveller would enjoy, by scenario, with the worst cases named.",
          "- It cannot show that real people enjoy the plans more: the travellers, their answers and their ratings are "
          "all cast by a language model, whose idea of a place overlaps with the tags' author's.",
          "- Hidden ratings leave journeys out; journey minutes are ODYS's own estimates; the gate's checks use ODYS's own cards.",
          "- Two scenarios (food_markets, young_children) were seen in a 10-traveller smoke run before the measures "
          "were final; nothing was tuned on them, but they are not a clean hold-out."]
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
    r.add_argument("--noise", type=float, default=0.0, help="a robustness arm: the chance each answer is replaced by a neighbour")
    r.add_argument("--bar", type=float, help="with value_choice: the chance of Good an extra place needs, for every day feel")
    r.add_argument("--extra-top", type=int, help="with extra_top: an extra place is among the person's best this many cards")
    q = sub.add_parser("report")
    q.add_argument("files", type=Path, nargs="+")
    q.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.arm, a.experiments, a.out, a.workers, a.only, a.no_answers, a.rate, a.noise, a.bar, a.extra_top)
    else:
        report(a.files, a.out)
