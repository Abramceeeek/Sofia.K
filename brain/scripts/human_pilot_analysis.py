"""The human pilot's analysis (batch 11, m371), fixed before any data: `validation/human-pilot/methodology.md`.

Usage:
  python scripts/human_pilot_analysis.py DATA_DIR --out REPORT.md [--engine-src DIR]

DATA_DIR holds four CSV files (participant data never lives in this repository; pass a path outside it):
  participants.csv        participant, order (part1_first | part2_first), based, company, activity, fields, why_travel
                          (fields and why_travel: ";"-separated)
  onboarding_swipes.csv   participant, item, reaction (loved | fine | didnt_enjoy | havent_been)
  onboarding_choices.csv  participant, task, choice (A | B | N)
  ratings.csv             participant, place, visited (yes | no | unsure), enjoyment (1-5 or blank),
                          again (yes | maybe | no or blank), appeal (1-5 or blank)

Blank means missing ("can't remember", "don't know", skipped): never a low rating. An unvisited place's appeal is
stated, kept apart from experienced enjoyment. The engine (shadow mode) sees only part 1.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PLACES = ROOT.parent / "validation" / "human-pilot" / "places.yaml"
MIN_PLACES = 4      # evaluable places a person needs for a correlation
MIN_TYPE = 10       # people a type needs before any claim is made about it
NEAR_TAGS = 0.9     # cosine of card tags above which two places can't be told apart by the tags


def _read(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(v: str | None) -> float | None:
    v = (v or "").strip()
    return float(v) if v else None


def load(data: Path) -> dict:
    people = {r["participant"]: r for r in _read(data / "participants.csv")}
    swipes: dict[str, dict[int, str]] = {}
    for r in _read(data / "onboarding_swipes.csv"):
        swipes.setdefault(r["participant"], {})[int(r["item"])] = r["reaction"]
    choices: dict[str, list[dict]] = {}
    for r in _read(data / "onboarding_choices.csv"):
        choices.setdefault(r["participant"], []).append({"task": int(r["task"]), "choice": r["choice"]})
    ratings: dict[str, list[dict]] = {}
    for r in _read(data / "ratings.csv"):
        ratings.setdefault(r["participant"], []).append(
            {"place": r["place"], "visited": r["visited"].strip().lower(), "enjoyment": _num(r.get("enjoyment")),
             "again": (r.get("again") or "").strip().lower() or None, "appeal": _num(r.get("appeal"))})
    return {"people": people, "swipes": swipes, "choices": choices, "ratings": ratings}


def engine_scores(d: dict, engine_src: Path) -> tuple[dict[str, dict[str, float]], dict[str, float], dict]:
    """The engine's score for every pilot place, for each person from their part-1 answers, and for nobody."""
    sys.path.insert(0, str(engine_src))
    from fastapi.testclient import TestClient
    import brain.ops as ops
    from brain.api import create_app
    from brain.config import Settings
    ops.LIMITS["install"] = (100000, 3600)
    tmp = tempfile.mkdtemp()
    settings = Settings(database_url=f"sqlite:///{tmp}/hp.db", data_dir=engine_src.parent / "data", admin_token="x",
                        alert_webhook_url=None, planner_time_limit_s=0.5)
    out: dict[str, dict[str, float]] = {}
    with TestClient(create_app(settings)) as c:
        def install():
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "human-pilot",
                                             "consent": {"version": "2026-09", "research": True, "ai_processing": False}})
            return {"Authorization": f"Bearer {r.json()['token']}"}

        def scores(h):
            r = c.get("/v1/me/matches", headers=h)
            assert r.status_code == 200, r.text
            return {m["place"]: float(m["score"]) for m in r.json()["matches"]}
        nobody = scores(install())
        for pid, p in d["people"].items():
            h = install()
            prof = {k: p[k] for k in ("based", "company", "activity") if p.get(k)}
            prof["fields"] = [f for f in (p.get("fields") or "").split(";") if f]
            prof["why_travel"] = [f for f in (p.get("why_travel") or "").split(";") if f][:2]
            c.put("/v1/me/profile", headers=h, json=prof)
            sw = d["swipes"].get(pid, {})
            if sw:
                c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": r} for i, r in sw.items()]})
            ch = d["choices"].get(pid, [])
            if ch:
                c.post("/v1/me/conjoint", headers=h, json={"items": ch})
            out[pid] = scores(h)
        app = c.app
        meta = {"amap": app.state.amap, "cards_at": app.state.swipe_cards}
    return out, nobody, meta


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
    if len(a) < 2 or len(set(b)) < 2 or len(set(a)) < 2:
        return None
    return float(np.corrcoef(_rank(a), _rank(b))[0, 1])


def pairwise(a, b) -> float | None:
    """The share of pairs with different outcomes that the scores order the right way (ties in scores count half)."""
    good = tot = 0.0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            if b[i] == b[j]:
                continue
            tot += 1
            s = (a[i] - a[j]) * (b[i] - b[j])
            good += 1.0 if s > 0 else 0.5 if s == 0 else 0.0
    return good / tot if tot else None


def evaluable(d: dict, pid: str, kind: str) -> list[dict]:
    """The rows of one dataset that count for a person: held-out places, or reference places they hadn't been to in
    part 1; never one they reacted to; missing answers left out."""
    pl = yaml.safe_load(PLACES.read_text())
    held, ref = set(pl["held_out"]), set(pl["reference"])
    cards_at = d["_meta"]["cards_at"]
    reacted = {c for i, r in d["swipes"].get(pid, {}).items() if r != "havent_been" for c in cards_at.get(i, ("", []))[1]}
    rows = []
    for r in d["ratings"].get(pid, []):
        if r["place"] in reacted or (r["place"] not in held and r["place"] not in ref):
            continue
        if kind == "experienced" and r["visited"] == "yes" and r["enjoyment"] is not None:
            rows.append({"place": r["place"], "y": r["enjoyment"], "again": r["again"]})
        elif kind == "stated" and r["visited"] in ("no", "unsure") and r["appeal"] is not None:
            rows.append({"place": r["place"], "y": r["appeal"]})
    return rows


def rankers(d: dict, pid: str, rows: list[dict], kind: str) -> dict[str, list[float]]:
    """Each ranking's scores for this person's evaluable places."""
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
    fields = set(f for f in (d["people"][pid].get("fields") or "").split(";") if f)
    from brain.moments import load_moments
    cards = d.setdefault("_cards", {m.id: m for m in load_moments(ROOT / "data" / "moments")})
    pref = {r["place"]: (1.0 if amap and r["place"] in cards and amap.fields_of(cards[r["place"]]) & fields else 0.0)
            + loo[r["place"]] / 10.0 for r in rows}
    return {"ODYS personalised": [mine.get(r["place"], 0.0) for r in rows],
            "ODYS population-only": [nobody.get(r["place"], 0.0) for r in rows],
            "Population average (other people)": [loo[r["place"]] for r in rows],
            "Simple preference baseline": [pref[r["place"]] for r in rows]}


def boot(diffs: list[float], n: int = 2000, seed: int = 7) -> tuple[float, float, float] | None:
    if len(diffs) < 2:
        return None
    rng = np.random.default_rng(seed)
    a = np.array(diffs)
    bs = [float(np.mean(rng.choice(a, len(a)))) for _ in range(n)]
    return float(a.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def analyse(d: dict) -> dict:
    res: dict = {"datasets": {}}
    for kind in ("experienced", "stated"):
        per: dict[str, dict[str, float]] = {}
        pw: dict[str, dict[str, float]] = {}
        for pid in d["people"]:
            rows = evaluable(d, pid, kind)
            ys = [r["y"] for r in rows]
            if len(rows) < MIN_PLACES or len(set(ys)) < 2:
                continue
            for name, xs in rankers(d, pid, rows, kind).items():
                rho = spearman(xs, ys)
                if rho is not None:
                    per.setdefault(name, {})[pid] = rho
                acc = pairwise(xs, ys)
                if acc is not None:
                    pw.setdefault(name, {})[pid] = acc
        base = "Population average (other people)"
        mine = "ODYS personalised"
        common = sorted(set(per.get(mine, {})) & set(per.get(base, {})))
        paired = boot([per[mine][p] - per[base][p] for p in common])
        res["datasets"][kind] = {
            "people": len(per.get(mine, {})),
            "spearman": {k: float(np.mean(list(v.values()))) for k, v in per.items()},
            "pairwise": {k: float(np.mean(list(v.values()))) for k, v in pw.items()},
            "paired_vs_population": paired, "per_person": per}
    res["coverage"] = coverage(d)
    res["near_tags"] = near_tag_pairs(d)
    res["types"] = by_type(d, res["datasets"]["experienced"]["per_person"])
    res["order"] = order_effect(d, res["datasets"]["experienced"]["per_person"])
    exp = res["datasets"]["experienced"]
    ok1 = exp["paired_vs_population"] is not None and exp["paired_vs_population"][1] > 0
    acc = res["near_tags"].get("odys_accuracy")
    ok2 = acc is None or acc >= 0.5
    res["decision"] = "shown" if (ok1 and ok2) else "not shown"
    return res


def coverage(d: dict) -> dict:
    out: dict = {}
    for pid, rs in d["ratings"].items():
        for r in rs:
            c = out.setdefault(r["place"], {"answered": 0, "visited": 0, "experienced": 0, "stated": 0,
                                            "missing": 0})
            c["answered"] += 1
            if r["visited"] == "yes":
                c["visited"] += 1
                c["experienced" if r["enjoyment"] is not None else "missing"] += 1
            else:
                c["stated" if r["appeal"] is not None else "missing"] += 1
    return out


def near_tag_pairs(d: dict) -> dict:
    """Pairs of places the cards' tags can't tell apart: how often people rate them differently, and how often ODYS
    orders those pairs the right way (its gain outside the tag vocabulary)."""
    from brain.moments import MOMENT_TAGS, PLACE_TAGS, load_moments
    cards = {m.id: m for m in load_moments(ROOT / "data" / "moments")}

    def vec(c):
        return np.array([float(cards[c].tag(t) or 0) for t in PLACE_TAGS + MOMENT_TAGS])
    good = tot = differ = seen = 0.0
    for pid in d["people"]:
        rows = [r for r in evaluable(d, pid, "experienced") if r["place"] in cards]
        sc = d["_scores"][pid]
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = vec(rows[i]["place"]), vec(rows[j]["place"])
                n = np.linalg.norm(a) * np.linalg.norm(b)
                if not n or a @ b / n < NEAR_TAGS:
                    continue
                seen += 1
                dy = rows[i]["y"] - rows[j]["y"]
                if dy == 0:
                    continue
                differ += 1
                ds = sc.get(rows[i]["place"], 0.0) - sc.get(rows[j]["place"], 0.0)
                tot += 1
                good += 1.0 if ds * dy > 0 else 0.5 if ds == 0 else 0.0
    return {"pairs": int(seen), "rated_differently": (differ / seen) if seen else None,
            "odys_accuracy": (good / tot) if tot else None}


def by_type(d: dict, per: dict) -> dict:
    out: dict = {}
    mine, base = per.get("ODYS personalised", {}), per.get("Population average (other people)", {})
    for pid, p in d["people"].items():
        if pid not in mine or pid not in base:
            continue
        keys = [f"interest: {f}" for f in (p.get("fields") or "").split(";") if f] or ["interest: none"]
        keys += [f"company: {p.get('company') or 'unstated'}", f"based: {p.get('based') or 'unstated'}"]
        for k in keys:
            out.setdefault(k, []).append(mine[pid] - base[pid])
    return {k: ({"n": len(v), "paired": boot(v)} if len(v) >= MIN_TYPE else {"n": len(v), "paired": None})
            for k, v in sorted(out.items())}


def order_effect(d: dict, per: dict) -> dict:
    mine = per.get("ODYS personalised", {})
    groups: dict = {}
    for pid, p in d["people"].items():
        if pid in mine:
            groups.setdefault(p.get("order") or "unstated", []).append(mine[pid])
    return {k: {"n": len(v), "mean": float(np.mean(v))} for k, v in groups.items()}


def report(res: dict) -> str:
    f = lambda v: "–" if v is None else f"{v:+.3f}"  # noqa: E731
    L = ["# The human pilot: results", "",
         "Generated by `brain/scripts/human_pilot_analysis.py` with the method fixed in "
         "`validation/human-pilot/methodology.md`.", "",
         f"**Decision rule (fixed in advance): ODYS better than what most people like — {res['decision'].upper()}.**", ""]
    for kind in ("experienced", "stated"):
        ds = res["datasets"][kind]
        p = ds["paired_vs_population"]
        L += [f"## {kind.capitalize()} {'(primary)' if kind == 'experienced' else '(secondary: predicted appeal, never decides)'}",
              "", f"People with at least {MIN_PLACES} evaluable places: **{ds['people']}**", "",
              "| Ranking | Mean Spearman | Mean pairwise accuracy |", "|---|---|---|"]
        for k in ds["spearman"]:
            L.append(f"| {k} | {f(ds['spearman'][k])} | {ds['pairwise'].get(k, float('nan')):.3f} |")
        L += ["", "ODYS personalised − population average: " +
              (f"{p[0]:+.3f} (95% interval {p[1]:+.3f} to {p[2]:+.3f}, bootstrap over people)" if p else "too few people"), ""]
    nt = res["near_tags"]
    L += ["## Outside the tag vocabulary", "",
          f"Pairs of places with near-identical card tags (cosine ≥ {NEAR_TAGS}) rated by the same person: {nt['pairs']}. "
          f"Rated differently: {('–' if nt['rated_differently'] is None else f'{nt['rated_differently']:.0%}')}. "
          f"ODYS orders those the right way: {('–' if nt['odys_accuracy'] is None else f'{nt['odys_accuracy']:.0%}')} (0.5 is chance).", "",
          "## By type of traveller (experienced; no claim below 10 people)", "", "| Type | People | ODYS − population |", "|---|---|---|"]
    for k, v in res["types"].items():
        L.append(f"| {k} | {v['n']} | " + (f"{v['paired'][0]:+.3f} ({v['paired'][1]:+.3f} to {v['paired'][2]:+.3f})"
                                          if v["paired"] else "too few to say") + " |")
    L += ["", "## Coverage and missingness", "", "| Place | Answered | Been | Experienced rating | Stated appeal | Missing |",
          "|---|---|---|---|---|---|"]
    for k, v in sorted(res["coverage"].items()):
        L.append(f"| {k} | {v['answered']} | {v['visited']} | {v['experienced']} | {v['stated']} | {v['missing']} |")
    L += ["", "## Order of the two parts", ""] + [f"- {k}: {v['n']} people, mean ODYS Spearman {v['mean']:+.3f}"
                                                  for k, v in res["order"].items()]
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--out", required=True)
    ap.add_argument("--engine-src", default=str(ROOT / "src"))
    a = ap.parse_args()
    d = load(Path(a.data))
    d["_scores"], d["_nobody"], d["_meta"] = engine_scores(d, Path(a.engine_src).resolve())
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
