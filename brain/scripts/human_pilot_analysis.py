"""The human pilot's analysis (batch 11, m371; revised after the independent review, m372), fixed before any data:
`validation/human-pilot/methodology.md`.

Usage:
  python scripts/human_pilot_analysis.py DATA_DIR --out REPORT.md [--engine-src DIR]

DATA_DIR holds four CSV files (participant data never lives in this repository; pass a path outside it):
  participants.csv        participant, based (london | uk | abroad), company (solo | friends | partner | family or
                          blank), activity (gentle | medium | full_on or blank), fields, why_travel (";"-separated),
                          gap_days (days between part 1 and part 2)
  onboarding_swipes.csv   participant, item (1-16), reaction (loved | fine | didnt_enjoy | havent_been)
  onboarding_choices.csv  participant, task, choice (A | B | N)
  ratings.csv             participant, place, done (yes | passed_through | no | unsure), when (last_3_years |
                          earlier | dont_remember or blank), enjoyment (1-5 or blank), again (yes | maybe | no or
                          blank), appeal (1-5 or blank)

Every value is checked, and anything unexpected stops the analysis with the rows named (the review: a bad value must
never silently score someone as a person with no answers). Every engine call is checked too.

Blank means missing ("can't remember", "don't know", skipped): never a low rating. An unvisited place's appeal is
stated, kept apart from experienced enjoyment. "Not sure" and "only passed through" count in neither. The engine
(shadow mode) sees only part 1, and runs in a temporary directory deleted afterwards.
"""

from __future__ import annotations

import argparse
import csv
import functools
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PLACES = ROOT.parent / "validation" / "human-pilot" / "places.yaml"
MIN_PLACES = 4      # evaluable places a person needs for a correlation
MIN_PEOPLE = 20     # analysable people (UK-based) needed before the decision rule is read at all
MIN_TYPE = 10       # people a type needs before any claim is made about it
NEAR_TAGS = 0.9     # cosine of card tags above which two places can't be told apart by the tags
NOISE_FLOOR = 2     # near-tag pairs count as "rated differently" only 2 or more points apart
PRIMARY = ("london", "uk")   # the primary analysis: UK-based people (visitors from abroad: reported apart, D116)

ALLOWED = {
    "based": {"london", "uk", "abroad"},
    "company": {"", "solo", "friends", "partner", "family"},
    "activity": {"", "gentle", "medium", "full_on"},
    "reaction": {"loved", "fine", "didnt_enjoy", "havent_been"},
    "choice": {"A", "B", "N"},
    "done": {"yes", "passed_through", "no", "unsure"},
    "when": {"", "last_3_years", "earlier", "dont_remember"},
    "again": {"", "yes", "maybe", "no"},
}
AGAIN = {"yes": 1.0, "maybe": 0.5, "no": 0.0}
BASE = "Population average (other people)"
MINE = "ODYS personalised"
POP_ONLY = "ODYS population-only"
SIMPLE = "Simple preference baseline"
CO_PRIMARY = (BASE, POP_ONLY, SIMPLE)


class DataError(ValueError):
    """An unexpected value in the pilot's data: the analysis stops rather than guess."""


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _score(v: str | None, what: str, where: str) -> float | None:
    v = (v or "").strip()
    if not v:
        return None
    try:
        x = float(v)
    except ValueError:
        raise DataError(f"{where}: {what} {v!r} isn't a number") from None
    if x not in (1, 2, 3, 4, 5):
        raise DataError(f"{where}: {what} {v!r} isn't 1 to 5")
    return x


def _check(field: str, v: str, where: str) -> str:
    v = (v or "").strip()
    v = v if field == "choice" else v.lower()
    if v not in ALLOWED[field]:
        raise DataError(f"{where}: {field} {v!r} isn't one of {sorted(ALLOWED[field])}")
    return v


@functools.lru_cache(maxsize=1)
def _places() -> tuple[str, ...]:
    return tuple(yaml.safe_load(PLACES.read_text())["held_out"])


def places() -> list[str]:
    return list(_places())


def _cards(d: dict) -> dict:
    """The Brain's cards, loaded once."""
    if "_cards" not in d:
        from brain.moments import load_moments
        d["_cards"] = {m.id: m for m in load_moments(ROOT / "data" / "moments")}
    return d["_cards"]


def load(data: Path, fields_ok: set[str] | None = None, feelings_ok: set[str] | None = None,
         items_ok: set[int] | None = None) -> dict:
    """Read and check the four files. Unknown participants, places, items or values stop the analysis."""
    held = set(places())
    people: dict[str, dict] = {}
    for n, r in enumerate(_read(data / "participants.csv"), 2):
        where = f"participants.csv line {n}"
        pid = (r.get("participant") or "").strip()
        if not pid or pid in people:
            raise DataError(f"{where}: participant {pid!r} is blank or repeated")
        p = {"participant": pid, "based": _check("based", r.get("based"), where),
             "company": _check("company", r.get("company"), where),
             "activity": _check("activity", r.get("activity"), where)}
        for key, ok in (("fields", fields_ok), ("why_travel", feelings_ok)):
            vals = [x.strip() for x in (r.get(key) or "").split(";") if x.strip()]
            bad = [x for x in vals if ok is not None and x not in ok]
            if bad:
                raise DataError(f"{where}: {key} {bad} not among {sorted(ok)}")
            p[key] = vals
        gap = (r.get("gap_days") or "").strip()
        p["gap_days"] = int(gap) if gap.isdigit() else None
        people[pid] = p
    swipes: dict[str, dict[int, str]] = {}
    for n, r in enumerate(_read(data / "onboarding_swipes.csv"), 2):
        where = f"onboarding_swipes.csv line {n}"
        pid = r["participant"].strip()
        if pid not in people:
            raise DataError(f"{where}: unknown participant {pid!r}")
        item = int(r["item"])
        if items_ok is not None and item not in items_ok:
            raise DataError(f"{where}: item {item} isn't an onboarding swipe place")
        swipes.setdefault(pid, {})[item] = _check("reaction", r["reaction"], where)
    choices: dict[str, list[dict]] = {}
    for n, r in enumerate(_read(data / "onboarding_choices.csv"), 2):
        where = f"onboarding_choices.csv line {n}"
        pid = r["participant"].strip()
        if pid not in people:
            raise DataError(f"{where}: unknown participant {pid!r}")
        choices.setdefault(pid, []).append({"task": int(r["task"]), "choice": _check("choice", r["choice"], where)})
    ratings: dict[str, list[dict]] = {}
    for n, r in enumerate(_read(data / "ratings.csv"), 2):
        where = f"ratings.csv line {n}"
        pid, place = r["participant"].strip(), r["place"].strip()
        if pid not in people:
            raise DataError(f"{where}: unknown participant {pid!r}")
        if place not in held:
            raise DataError(f"{where}: {place!r} isn't one of the pilot's places")
        ratings.setdefault(pid, []).append(
            {"place": place, "done": _check("done", r.get("done"), where), "when": _check("when", r.get("when"), where),
             "enjoyment": _score(r.get("enjoyment"), "enjoyment", where),
             "again": _check("again", r.get("again"), where) or None,
             "appeal": _score(r.get("appeal"), "appeal", where)})
    return {"people": people, "swipes": swipes, "choices": choices, "ratings": ratings}


def engine_scores(d: dict, engine_src: Path) -> tuple[dict[str, dict[str, dict]], dict[str, dict], dict]:
    """The engine's judgement of every pilot place, for each person from their part-1 answers, and for nobody: the
    score, its price part, and the product's order. Every call is checked; the database is deleted afterwards."""
    sys.path.insert(0, str(engine_src))
    from fastapi.testclient import TestClient
    import brain.ops as ops
    from brain.api import create_app
    from brain.config import Settings
    ops.LIMITS["install"] = (100000, 3600)
    out: dict[str, dict[str, dict]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(database_url=f"sqlite:///{tmp}/hp.db", data_dir=engine_src.parent / "data",
                            admin_token="x", alert_webhook_url=None, planner_time_limit_s=0.5)
        with TestClient(create_app(settings)) as c:
            def ok(r, code: int, what: str):
                if r.status_code != code:
                    raise DataError(f"the engine refused {what}: {r.status_code} {r.text[:300]}")
                return r

            def install():
                r = ok(c.post("/v1/installs", json={"channel": "stranger", "src": "human-pilot",
                                                    "consent": {"version": "2026-09", "research": True,
                                                                "ai_processing": False}}), 201, "an install")
                return {"Authorization": f"Bearer {r.json()['token']}"}

            def scores(h):
                r = ok(c.get("/v1/me/matches", headers=h), 200, "the matches")
                return {m["place"]: {"score": float(m["score"]), "cost": float(m.get("cost_term") or 0.0),
                                     "order": k, "cls": m["class"]}
                        for k, m in enumerate(r.json()["matches"])}
            nobody = scores(install())
            for pid, p in d["people"].items():
                h = install()
                prof = {k: p[k] for k in ("based", "company", "activity") if p.get(k)}
                prof["fields"] = list(p.get("fields") or [])
                prof["why_travel"] = list(p.get("why_travel") or [])[:2]
                ok(c.put("/v1/me/profile", headers=h, json=prof), 204, f"{pid}'s profile")
                sw = d["swipes"].get(pid, {})
                if sw:
                    ok(c.post("/v1/me/swipes", headers=h,
                              json={"items": [{"item": i, "reaction": r} for i, r in sw.items()]}), 204,
                       f"{pid}'s swipes")
                ch = d["choices"].get(pid, [])
                if ch:
                    ok(c.post("/v1/me/conjoint", headers=h, json={"items": ch}), 204, f"{pid}'s choices")
                out[pid] = scores(h)
            app = c.app
            meta = {"amap": app.state.amap, "cards_at": app.state.swipe_cards}
    return out, nobody, meta


def allowed_values(engine_src: Path) -> dict:
    """The interests, feelings and swipe items the engine accepts, to check the data against."""
    sys.path.insert(0, str(engine_src))
    from brain.reasons import FEELINGS
    asp = yaml.safe_load((engine_src.parent / "data" / "aspiration.yaml").read_text())
    sw = yaml.safe_load((engine_src.parent / "data" / "swipe_items.yaml").read_text())
    # part 1 asks the app's own 10: the 6 before the first plan and the 4 in "Improve future plans" (D112)
    return {"fields_ok": set(asp["fields"]) | {"none"}, "feelings_ok": set(FEELINGS),
            "items_ok": {int(k) for k in sw["app_items"] + sw["app_items_later"]}}


def _rank(xs):
    xs = np.asarray(xs, dtype=float)
    o = np.argsort(xs, kind="stable")
    r = np.empty(len(xs))
    r[o] = np.arange(len(xs), dtype=float)
    for v in np.unique(xs):            # average ties
        m = xs == v
        r[m] = r[m].mean()
    return r


def spearman(a, b) -> float | None:
    """Spearman's ρ (ties averaged). None when the outcomes are all the same (the person can't be scored); 0 when a
    ranking gives every place the same score (it orders nothing), so every ranking covers the same people."""
    if len(a) < 2 or len(set(b)) < 2:
        return None
    if len(set(a)) < 2:
        return 0.0
    return float(np.corrcoef(_rank(a), _rank(b))[0, 1])


def pairwise(a, b, floor: float = 0.0) -> float | None:
    """The share of pairs with outcomes more than `floor` apart that the scores order the right way (ties in the
    scores count half)."""
    good = tot = 0.0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            if b[i] == b[j] or abs(b[i] - b[j]) < floor:
                continue
            tot += 1
            s = (a[i] - a[j]) * (b[i] - b[j])
            good += 1.0 if s > 0 else 0.5 if s == 0 else 0.0
    return good / tot if tot else None


def evaluable(d: dict, pid: str, kind: str, recent_only: bool = False) -> list[dict]:
    """The rows of one dataset that count for a person: never a place they reacted to in part 1, never a missing
    answer, never "not sure" or "only passed through"."""
    cards_at = d["_meta"]["cards_at"]
    reacted = {c for i, r in d["swipes"].get(pid, {}).items() if r != "havent_been" for c in cards_at.get(i, ("", []))[1]}
    rows = []
    for r in d["ratings"].get(pid, []):
        if r["place"] in reacted:
            continue
        if kind == "experienced" and r["done"] == "yes" and r["enjoyment"] is not None:
            if recent_only and r["when"] != "last_3_years":
                continue
            rows.append({"place": r["place"], "y": r["enjoyment"], "again": r["again"]})
        elif kind == "stated" and r["done"] == "no" and r["appeal"] is not None:
            rows.append({"place": r["place"], "y": r["appeal"]})
    return rows


def rankers(d: dict, pid: str, rows: list[dict], kind: str, sensitivity: bool = False) -> dict[str, list[float]]:
    """Each ranking's scores for this person's evaluable places. ODYS's are without the price (the outcome is
    enjoyment, not value for money); with `sensitivity`, also its full score and the product's order."""
    mine = d["_scores"][pid]
    nobody = d["_nobody"]
    others: dict[str, list[float]] = {}
    for q in d["people"]:
        if q == pid:
            continue
        for r in evaluable(d, q, kind):
            others.setdefault(r["place"], []).append(r["y"])
    allv = [v for vs in others.values() for v in vs]
    gmean = float(np.mean(allv)) if allv else 3.0
    loo = {r["place"]: float(np.mean(others[r["place"]])) if others.get(r["place"]) else gmean for r in rows}
    amap = d["_meta"]["amap"]
    fields = set(d["people"][pid].get("fields") or [])
    cards = _cards(d)
    pref = {r["place"]: (1.0 if amap and r["place"] in cards and amap.fields_of(cards[r["place"]]) & fields else 0.0)
            + loo[r["place"]] / 10.0 for r in rows}
    no_cost = lambda s, p: (s[p]["score"] - s[p]["cost"]) if p in s else 0.0  # noqa: E731
    out = {MINE: [no_cost(mine, r["place"]) for r in rows],
           POP_ONLY: [no_cost(nobody, r["place"]) for r in rows],
           BASE: [loo[r["place"]] for r in rows],
           SIMPLE: [pref[r["place"]] for r in rows]}
    if sensitivity:
        out["ODYS personalised, with the price"] = [mine[r["place"]]["score"] if r["place"] in mine else 0.0
                                                    for r in rows]
        out["ODYS personalised, the product's order"] = [-mine[r["place"]]["order"] if r["place"] in mine
                                                         else -1e9 for r in rows]
    return out


def boot(diffs: list[float], n: int = 2000, seed: int = 7) -> tuple[float, float, float] | None:
    """The mean and a percentile bootstrap 95% interval over people."""
    if len(diffs) < 2:
        return None
    rng = np.random.default_rng(seed)
    a = np.array(diffs)
    bs = [float(np.mean(rng.choice(a, len(a)))) for _ in range(n)]
    return float(a.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def t975(df: int) -> float:
    """The t distribution's 97.5% point (Cornish-Fisher expansion: 0.02 below the table at 3 degrees of freedom,
    within 0.003 from 5; there is no SciPy in the Brain's stack)."""
    z = 1.959964
    v = float(df)
    return (z + (z ** 3 + z) / (4 * v) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * v ** 2)
            + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * v ** 3))


def t_interval(diffs: list[float]) -> tuple[float, float, float] | None:
    """The mean and a t 95% interval (wider than the bootstrap's at about 20 people)."""
    if len(diffs) < 2:
        return None
    a = np.array(diffs, dtype=float)
    se = float(a.std(ddof=1) / math.sqrt(len(a)))
    q = t975(len(a) - 1)
    return float(a.mean()), float(a.mean() - q * se), float(a.mean() + q * se)


def _per_person(d: dict, cohort: list[str], kind: str, recent_only: bool = False, sensitivity: bool = False,
                drop_place: str | None = None) -> tuple[dict, dict]:
    per: dict[str, dict[str, float]] = {}
    pw: dict[str, dict[str, float]] = {}
    for pid in cohort:
        rows = [r for r in evaluable(d, pid, kind, recent_only) if r["place"] != drop_place]
        ys = [r["y"] for r in rows]
        if len(rows) < MIN_PLACES or len(set(ys)) < 2:
            continue
        for name, xs in rankers(d, pid, rows, kind, sensitivity).items():
            per.setdefault(name, {})[pid] = spearman(xs, ys)
            acc = pairwise(xs, ys)
            if acc is not None:
                pw.setdefault(name, {})[pid] = acc
    return per, pw


def compare(per: dict, other: str) -> dict | None:
    """ODYS personalised − another ranking, paired over the same people: t and bootstrap intervals."""
    a, b = per.get(MINE, {}), per.get(other, {})
    common = sorted(set(a) & set(b))
    diffs = [a[p] - b[p] for p in common]
    if len(diffs) < 2:
        return None
    t, bs = t_interval(diffs), boot(diffs)
    return {"n": len(diffs), "mean": t[0], "t": t[1:], "boot": bs[1:], "sd": float(np.std(diffs, ddof=1)),
            "lower": min(t[1], bs[1])}


def leave_one_place_out(d: dict, cohort: list[str], other: str) -> tuple[float, float] | None:
    """The range of the mean paired difference with each place left out in turn: no one place may carry it."""
    means = []
    for place in places():
        per, _ = _per_person(d, cohort, "experienced", drop_place=place)
        c = compare(per, other)
        if c:
            means.append(c["mean"])
    return (min(means), max(means)) if means else None


def primary_cohort(d: dict) -> list[str]:
    return [pid for pid, p in d["people"].items() if p["based"] in PRIMARY]


def analyse(d: dict) -> dict:
    res: dict = {"datasets": {}}
    cohort = primary_cohort(d)
    res["cohort"] = {"primary": len(cohort), "abroad": len(d["people"]) - len(cohort)}
    for kind in ("experienced", "stated"):
        per, pw = _per_person(d, cohort, kind)
        res["datasets"][kind] = {
            "people": len(per.get(MINE, {})),
            "spearman": {k: float(np.mean(list(v.values()))) for k, v in per.items()},
            "pairwise": {k: float(np.mean(list(v.values()))) for k, v in pw.items()},
            "vs": {k: compare(per, k) for k in CO_PRIMARY}, "per_person": per}
    exp = res["datasets"]["experienced"]
    res["leave_one_place_out"] = {k: leave_one_place_out(d, cohort, k) for k in (BASE, POP_ONLY)}
    # sensitivities (never decide): recent visits only, ODYS with the price, the product's order, "again"
    per_r, _ = _per_person(d, cohort, "experienced", recent_only=True)
    per_s, _ = _per_person(d, cohort, "experienced", sensitivity=True)
    res["sensitivity"] = {
        "recent visits only (last 3 years)": {"people": len(per_r.get(MINE, {})), "vs population": compare(per_r, BASE)},
        "ODYS with the price": {"mean": _mean(per_s, "ODYS personalised, with the price")},
        "ODYS in the product's order": {"mean": _mean(per_s, "ODYS personalised, the product's order")},
        "would go again (secondary outcome)": again(d, cohort)}
    res["near_swipe"] = near_swipe(d, cohort)
    res["coverage"] = coverage(d)
    res["near_tags"] = near_tag_pairs(d, cohort)
    res["types"] = by_type(d, exp["per_person"])
    res["gap_days"] = sorted(p["gap_days"] for p in d["people"].values() if p["gap_days"] is not None)
    res["go_no_go"] = go_no_go(d, exp)
    v1, v2 = exp["vs"][BASE], exp["vs"][POP_ONLY]
    lopo = res["leave_one_place_out"]

    def passes(v, k):
        return v is not None and v["lower"] > 0 and lopo[k] is not None and lopo[k][0] > 0
    if exp["people"] < MIN_PEOPLE:
        res["decision"] = f"not read: {exp['people']} analysable people, fewer than {MIN_PEOPLE}"
    else:
        res["decision"] = "shown" if passes(v1, BASE) and passes(v2, POP_ONLY) else "not shown"
    v3 = exp["vs"][SIMPLE]
    res["beyond_interests"] = "shown" if v3 is not None and v3["lower"] > 0 else "not shown"
    return res


def _mean(per: dict, k: str) -> float | None:
    v = per.get(k, {})
    return float(np.mean(list(v.values()))) if v else None


def again(d: dict, cohort: list[str]) -> dict:
    """ "Would you go again" as the outcome (yes 1, maybe 0.5, no 0), on the experienced rows."""
    rho: dict[str, list[float]] = {}
    for pid in cohort:
        rows = [r for r in evaluable(d, pid, "experienced") if r["again"]]
        ys = [AGAIN[r["again"]] for r in rows]
        if len(rows) < MIN_PLACES or len(set(ys)) < 2:
            continue
        for name, xs in rankers(d, pid, rows, "experienced").items():
            rho.setdefault(name, []).append(spearman(xs, ys))
    return {k: {"people": len(v), "mean": float(np.mean(v))} for k, v in rho.items()}


def _tag_vec(cards, c):
    from brain.moments import MOMENT_TAGS, PLACE_TAGS
    return np.array([float(cards[c].tag(t) or 0) for t in PLACE_TAGS + MOMENT_TAGS])


def _cos(a, b) -> float:
    n = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / n) if n else 0.0


def near_swipe(d: dict, cohort: list[str]) -> dict:
    """Pairwise accuracy, ODYS against the population average, on pairs of places that are both near a place the
    person reacted to in part 1 (tags nearly the same, cosine ≥ NEAR_TAGS) and on pairs that are both far from one."""
    cards = _cards(d)
    cards_at = d["_meta"]["cards_at"]
    out: dict = {}
    for side in ("near", "far"):
        diffs = []
        for pid in cohort:
            reacted = [c for i, r in d["swipes"].get(pid, {}).items() if r != "havent_been"
                       for c in cards_at.get(i, ("", []))[1] if c in cards]
            rows = [r for r in evaluable(d, pid, "experienced") if r["place"] in cards]
            near = lambda p: any(_cos(_tag_vec(cards, p), _tag_vec(cards, c)) >= NEAR_TAGS for c in reacted)  # noqa: E731
            sub = [r for r in rows if near(r["place"]) == (side == "near")]
            if len(sub) < 2:
                continue
            rk = rankers(d, pid, sub, "experienced")
            ys = [r["y"] for r in sub]
            a, b = pairwise(rk[MINE], ys), pairwise(rk[BASE], ys)
            if a is not None and b is not None:
                diffs.append(a - b)
        out[side] = {"people": len(diffs), "odys_minus_population": t_interval(diffs)}
    return out


def coverage(d: dict) -> dict:
    out: dict = {}
    for pid, rs in d["ratings"].items():
        for r in rs:
            c = out.setdefault(r["place"], {"answered": 0, "done": 0, "passed_through": 0, "unsure": 0,
                                            "experienced": 0, "stated": 0, "missing": 0})
            c["answered"] += 1
            if r["done"] == "yes":
                c["done"] += 1
                c["experienced" if r["enjoyment"] is not None else "missing"] += 1
            elif r["done"] == "no":
                c["stated" if r["appeal"] is not None else "missing"] += 1
            else:
                c[r["done"]] += 1
    return out


def near_tag_pairs(d: dict, cohort: list[str]) -> dict:
    """Pairs of places the cards' tags can't tell apart (cosine ≥ NEAR_TAGS): how often people rate them at least
    NOISE_FLOOR points apart, and, person by person, ODYS's accuracy on those pairs against the population average's.
    Reported, never decisive (the review: few pairs, mostly museum-like; ODYS's inputs on them are mostly the tags)."""
    cards = _cards(d)
    pairs = sorted({(a, b) for a in places() for b in places() if a < b and a in cards and b in cards
                    and _cos(_tag_vec(cards, a), _tag_vec(cards, b)) >= NEAR_TAGS - 1e-9})
    seen = differ = 0
    diffs = []
    for pid in cohort:
        rows = {r["place"]: r for r in evaluable(d, pid, "experienced")}
        sub = [r for r in rows.values() if any(r["place"] in p for p in pairs)]
        if len(sub) < 2:
            continue
        rk = rankers(d, pid, sub, "experienced")
        idx = {r["place"]: k for k, r in enumerate(sub)}
        good_m = good_b = tot = 0.0
        for a, b in pairs:
            if a not in idx or b not in idx:
                continue
            seen += 1
            ya, yb = rows[a]["y"], rows[b]["y"]
            if abs(ya - yb) < NOISE_FLOOR:
                continue
            differ += 1
            tot += 1
            for name, acc in ((MINE, "m"), (BASE, "b")):
                s = (rk[name][idx[a]] - rk[name][idx[b]]) * (ya - yb)
                v = 1.0 if s > 0 else 0.5 if s == 0 else 0.0
                if acc == "m":
                    good_m += v
                else:
                    good_b += v
        if tot:
            diffs.append(good_m / tot - good_b / tot)
    return {"place_pairs": [list(p) for p in pairs], "rated_pairs": seen,
            "rated_differently": (differ / seen) if seen else None,
            "odys_minus_population": t_interval(diffs), "people": len(diffs)}


def by_type(d: dict, per: dict) -> dict:
    out: dict = {}
    mine, base = per.get(MINE, {}), per.get(BASE, {})
    for pid, p in d["people"].items():
        if pid not in mine or pid not in base:
            continue
        keys = [f"interest: {f}" for f in p.get("fields") or []] or ["interest: none"]
        keys += [f"company: {p.get('company') or 'unstated'}", f"based: {p.get('based') or 'unstated'}"]
        for k in keys:
            out.setdefault(k, []).append(mine[pid] - base[pid])
    return {k: ({"n": len(v), "paired": t_interval(v)} if len(v) >= MIN_TYPE else {"n": len(v), "paired": None})
            for k, v in sorted(out.items())}


def go_no_go(d: dict, exp: dict) -> dict:
    """The numbers a properly sized second round needs: visit rates, completion, missingness, and the spread of the
    paired differences, with the people that spread would need for a gain of 0.1 at 80% power."""
    ratings = [r for rs in d["ratings"].values() for r in rs]
    v = exp["vs"].get(BASE)
    sd = v["sd"] if v else None
    return {"participants": len(d["people"]), "analysable": exp["people"],
            "done_rate": (sum(r["done"] == "yes" for r in ratings) / len(ratings)) if ratings else None,
            "missing_rate": (sum((r["done"] == "yes" and r["enjoyment"] is None) or
                                 (r["done"] == "no" and r["appeal"] is None) for r in ratings) / len(ratings))
            if ratings else None,
            "sd_of_differences": sd,
            "people_for_0.1": math.ceil((1.96 + 0.84) ** 2 * sd ** 2 / 0.01) if sd else None}


def report(res: dict) -> str:
    f = lambda v: "–" if v is None else f"{v:+.3f}"  # noqa: E731

    def iv(c):
        return ("too few people" if not c else
                f"{c['mean']:+.3f} (t 95% {c['t'][0]:+.3f} to {c['t'][1]:+.3f}; bootstrap {c['boot'][0]:+.3f} to "
                f"{c['boot'][1]:+.3f}; {c['n']} people)")
    L = ["# The human pilot: results", "",
         "Generated by `brain/scripts/human_pilot_analysis.py` with the method fixed in "
         "`validation/human-pilot/methodology.md`. **What it can show:** about these people, on these 20 places. "
         "A \"shown\" means \"worth a properly sized round\", not proof (the pilot is small).", "",
         f"**Decision rule (fixed in advance): ODYS's personalisation is better than what most people like — "
         f"{res['decision'].upper()}.**",
         f"**Beyond picking from their interests (co-primary, reported): {res['beyond_interests'].upper()}.**", "",
         f"Primary analysis: UK-based people ({res['cohort']['primary']}); visitors from abroad ({res['cohort']['abroad']}) "
         "are reported only by type (D116).", ""]
    for kind in ("experienced", "stated"):
        ds = res["datasets"][kind]
        L += [f"## {kind.capitalize()} {'(primary)' if kind == 'experienced' else '(secondary: predicted appeal, never decides)'}",
              "", f"People with at least {MIN_PLACES} evaluable places: **{ds['people']}**", "",
              "| Ranking | Mean Spearman | Mean pairwise accuracy |", "|---|---|---|"]
        for k in ds["spearman"]:
            L.append(f"| {k} | {f(ds['spearman'][k])} | {ds['pairwise'].get(k, float('nan')):.3f} |")
        L += ["", "**ODYS personalised (without the price) minus each, paired over the same people:**", ""]
        L += [f"- {k}: {iv(ds['vs'][k])}" for k in CO_PRIMARY]
        L.append("")
    lo = res["leave_one_place_out"]
    L += ["**Leave one place out** (the mean difference's range, each place left out in turn):", ""]
    L += [f"- against {k}: " + ("–" if lo[k] is None else f"{lo[k][0]:+.3f} to {lo[k][1]:+.3f}") for k in lo]
    L += ["", "## Sensitivities (never decide)", ""]
    for k, v in res["sensitivity"].items():
        L.append(f"- {k}: {json.dumps(v, default=lambda x: round(x, 3) if isinstance(x, float) else str(x))}")
    ns = res["near_swipe"]
    L += ["", "## Places near what they told ODYS, and the rest (pairwise accuracy, ODYS − population)", ""]
    L += [f"- {k}: {v['people']} people, " + ("–" if not v["odys_minus_population"] else
                                              f"{v['odys_minus_population'][0]:+.3f} ({v['odys_minus_population'][1]:+.3f} to "
                                              f"{v['odys_minus_population'][2]:+.3f})") for k, v in ns.items()]
    nt = res["near_tags"]
    L += ["", "## Outside the tag vocabulary (reported, never decisive)", "",
          f"Place pairs with near-identical card tags (cosine ≥ {NEAR_TAGS}): {len(nt['place_pairs'])}; rated by the same "
          f"person: {nt['rated_pairs']}; rated {NOISE_FLOOR}+ points apart: "
          f"{('–' if nt['rated_differently'] is None else format(nt['rated_differently'], '.0%'))}. ODYS − population "
          "accuracy on those, person by person: " +
          ("too few" if not nt["odys_minus_population"] else
           f"{nt['odys_minus_population'][0]:+.3f} ({nt['odys_minus_population'][1]:+.3f} to "
           f"{nt['odys_minus_population'][2]:+.3f}), {nt['people']} people"), "",
          "## By type of traveller (experienced; no claim below 10 people)", "", "| Type | People | ODYS − population |",
          "|---|---|---|"]
    for k, v in res["types"].items():
        L.append(f"| {k} | {v['n']} | " + (f"{v['paired'][0]:+.3f} ({v['paired'][1]:+.3f} to {v['paired'][2]:+.3f})"
                                          if v["paired"] else "too few to say") + " |")
    L += ["", "## Coverage and missingness", "",
          "| Place | Answered | Done | Only passed through | Not sure | Experienced rating | Stated appeal | Missing |",
          "|---|---|---|---|---|---|---|---|"]
    for k, v in sorted(res["coverage"].items()):
        L.append(f"| {k} | {v['answered']} | {v['done']} | {v['passed_through']} | {v['unsure']} | {v['experienced']} | "
                 f"{v['stated']} | {v['missing']} |")
    g = res["go_no_go"]
    gaps = res["gap_days"]
    L += ["", "## For the next round", "",
          f"- Participants {g['participants']}, analysable {g['analysable']}; done rate "
          f"{'–' if g['done_rate'] is None else format(g['done_rate'], '.0%')}; missing "
          f"{'–' if g['missing_rate'] is None else format(g['missing_rate'], '.0%')}.",
          f"- SD of the paired differences: {'–' if g['sd_of_differences'] is None else format(g['sd_of_differences'], '.2f')}"
          f"; people for a gain of 0.1 at 80% power: {g['people_for_0.1'] or '–'}.",
          f"- Days between the parts: median {int(np.median(gaps)) if gaps else '–'}."]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--engine-src", default=str(ROOT / "src"))
    a = ap.parse_args()
    src = Path(a.engine_src).resolve()
    d = load(Path(a.data), **allowed_values(src))
    d["_scores"], d["_nobody"], d["_meta"] = engine_scores(d, src)
    res = analyse(d)
    Path(a.out).write_text(report(res))
    Path(a.out).with_suffix(".json").write_text(json.dumps(
        {k: v for k, v in res.items() if k != "datasets"} | {"datasets": {k: {kk: vv for kk, vv in v.items()
                                                                              if kk != "per_person"}
                                                                          for k, v in res["datasets"].items()}},
        indent=1, default=str))
    print(f"written {a.out}: decision {res['decision']}")


if __name__ == "__main__":
    main()
