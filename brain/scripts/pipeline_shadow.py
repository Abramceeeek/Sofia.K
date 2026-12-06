"""Shadow evaluation (batch 12, m374): would the pipeline's researched records help the travellers the gate fails?

Nothing live changes. The researched records (`brain/data/pipeline/london/places/`) become temporary cards in a
copy of the data directory, and every gate traveller's trip is planned once with the copy and once without, through
the real API. A record becomes a shadow card only with:
- a location;
- hours quoted from a stored official page that `catalogue.parse_hours` can read (else the card can't be planned
  safely);
- a price quoted from a stored page (a number, or "free").
Its tags come from `experiences.legacy_tags` (unknown reads as 0); a missing duration uses 60 min (a GUESS, counted
in the report). The shadow cards are marked ready in the copy only.

Usage: python scripts/pipeline_shadow.py [--out ../validation/pipeline/shadow.md]
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))
D = ROOT / "data" / "pipeline" / "london"
CACHE = ROOT / ".cache" / "pipeline" / "pages"
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


OUTDOOR_KINDS = ("park",)   # m382: records whose experience is an ordinary outdoor visit (daylight, not the gates)


def _hhmm(m: int) -> str:
    return f"{m // 60:02d}:{m % 60:02d}"


def shadow_cards(assume_free: frozenset[str] = frozenset()) -> tuple[list[dict], list[dict]]:
    """(cards, skipped with the reason) from the validated records.

    m378: a shadow card's tags come from the record's first experience even while it's a draft. The live rule
    (`legacy_tags`) reads only ready experiences, and every pipeline record's experiences wait for review, so until
    batch 14 every shadow card had no tags at all and the planner could only see its price and place.
    `assume_free` (a what-if, never planner-safe): records whose only gap is an unstated price, planned as if a
    person had confirmed free entry; the report says so on every row."""
    import pipeline_run as pr
    from brain.catalogue import parse_hours
    from brain.experiences import legacy_tags, parse_place
    from brain.pipeline.evidence import check_claims
    man = pr.manifest()
    cards, skipped = [], []
    for path in sorted((D / "places").glob("*.yaml")):
        raw = yaml.safe_load(path.read_text())
        place, _ = check_claims(parse_place(raw, str(path)), man, CACHE)
        claims = list(place.claims().values())
        # m376: the planner-safe stage (evidence.planner_safe): supported hours, a known price (free, donation or an
        # adult ticket; unknown is never free), no hard fact its quote doesn't support
        from brain.pipeline.evidence import _claims, planner_safe, semantic_problems
        rawc = {c["id"]: c for c in _claims(raw)}
        _, res = check_claims(parse_place(raw, str(path)), man, CACHE)
        found = {r["claim"]: r["quote_found"] for r in res}
        safe, why = planner_safe(raw, found)
        whatif = place.id in assume_free and why == [w for w in why if w.startswith("no known price")] and why
        if whatif:
            why = []
        good = lambda c: found.get(c.id) and not semantic_problems(rawc.get(c.id, {}))  # noqa: E731
        from brain.pipeline.evidence import closure_dates, planner_hours
        hours = next((c for c in claims if c.fact_type == "hours" and good(c) and planner_hours(rawc.get(c.id, {}))),
                     None)
        closed = sorted({d for c in claims if c.fact_type == "closure" and good(c)
                         for d in closure_dates(rawc.get(c.id, {}))})
        booking = next((c.claim for c in claims if c.fact_type == "booking" and good(c)), None)
        price = None if whatif else next((c for c in claims if c.fact_type == "price" and good(c) and (
            rawc[c.id].get("price_kind") in ("free", "donation") or rawc[c.id].get("applies_to") in ("adult", "all"))),
            None)
        table = parse_hours(hours.claim) if hours else None
        if hours and not table:
            why.append("hours not machine-readable")
        cost = 0.0 if whatif else None
        if price:
            kind = rawc[price.id].get("price_kind")
            nums = re.findall(r"£\s?(\d+(?:\.\d{1,2})?)", price.claim)
            cost = 0.0 if kind in ("free", "donation") else (float(nums[0]) if nums else None)
            if cost is None:
                why.append("price has no number")
        if why or not place.experiences:
            skipped.append({"record": place.id, "why": why or ["no experience"]})
            continue
        from dataclasses import replace as _replace
        draft = _replace(place, legacy_from=(place.experiences[0].id,))   # m378: the draft experience, shadow only
        tags = {k: (v or 0) for k, v in legacy_tags(draft).items()}
        e = place.experiences[0]
        days = [d for d in DAYS if table.get(d)]
        windows = {d: [f"{_hhmm(a)}-{_hhmm(b)}" for a, b in table[d]] for d in days}
        common = max(windows.values(), key=lambda w: sum(1 for v in windows.values() if v == w))
        dur = list(e.duration_min) if e.duration_min else 60
        place_tags = ("movement_views", "food", "green_nature", "history_culture", "iconic", "local_novel", "crowds",
                      "walking_effort", "active", "outdoor_exposure", "photo_potential")
        cards.append({
            "id": f"pl_{place.id.removeprefix('p_')}", "title": e.title, "status": "ready", "kind": "moment",
            "place": {"name": place.name, "lat": place.lat, "lon": place.lon},
            "approach": {"start_point": {"lat": place.lat, "lon": place.lon}, "duration_min": 2},
            "experience": {"what_happens": e.what_you_do, "duration_min": dur},
            "best_time": {"time_of_day": common, "days": days if len(days) < 7 else [],
                          "time_of_day_days": {d: w for d, w in windows.items() if w != common},
                          "time_of_day_dates": {d: [] for d in closed},
                          **({"book_ahead": booking} if booking else {}),
                          "weather": ["any"], "opening_hours": hours.claim,
                          # m382: a park's hours are its access (the gates); the walk itself is a daylight visit,
                          # planned between that date's sunrise and sunset with the `daylight` experiment
                          **({"daylight": True, "light": "Daylight"} if raw.get("kind") in OUTDOOR_KINDS else {})},
            "features": {"place": {t: int(tags.get(t, 0)) for t in place_tags},
                         "moment": {t: int(tags.get(t, 0)) for t in ("contrast_reveal", "absorption", "awe",
                                                                    "social_pull")}},
            "cost_gbp": cost, "source": "pipeline-shadow", "last_checked": str(hours.checked),
            "_default_duration": e.duration_min is None, "_what_if": bool(whatif)})
    return cards, skipped


_OWN: dict = {}


def _capture_own_value() -> None:
    """m382 (worker C's review, F1): the stored plan value (`db.Plan.value`) is the solver's, with the D113 popularity
    offsets and other solver terms in it. The standard's measure is the person's own: each stop's predicted enjoyment by
    their own weights, less each journey's cost by their own weights and pace (`PlanNotes.value`). It isn't stored, so
    this records it from each plan the planner makes, keyed by the day and its stops (offline, this script only)."""
    import brain.dayplan as dp
    if getattr(dp.personal_plan, "_own", False):
        return
    real = dp.personal_plan

    def wrap(*a, **kw):
        out = real(*a, **kw)
        brief = a[3] if len(a) > 3 else kw["brief"]
        _OWN[(brief.date, tuple(st["moment_id"] for st in out[1]))] = out[3].value
        return out
    wrap._own = True
    dp.personal_plan = wrap


def plan_all(data_dir: Path, experiments: frozenset[str] = frozenset(), daylight_ids: frozenset[str] = frozenset()) -> dict:
    """Every gate traveller's trip through the real API, once. m382: with what Abram's standard reads beside the
    value: the gate's failures by check, the trip's travel and cost, and any daylight-only stop outside daylight."""
    import brain.ops as ops
    from datetime import date as _date
    from fastapi.testclient import TestClient
    from brain import db
    from brain.api import create_app
    from brain.config import Settings
    from brain.sun import sunrise, sunset
    import london_gate as gate
    import london_examples as ex
    ops.LIMITS["install"] = (100000, 3600)
    _capture_own_value()
    tmp = tempfile.mkdtemp()
    s = Settings(today=ex.START, database_url=f"sqlite:///{tmp}/s.db", data_dir=data_dir, admin_token="x", alert_webhook_url=None,
                 planner_time_limit_s=gate.TIME_LIMIT_S, planner_experiments=experiments)
    out = {}
    with TestClient(create_app(s)) as c:
        for p in gate.travellers():
            r = c.post("/v1/installs", json={"channel": "stranger", "src": "shadow", "consent": {
                "version": "2026-09", "research": True, "ai_processing": False}})
            h, uid = {"Authorization": f"Bearer {r.json()['token']}"}, r.json()["user_id"]
            c.put("/v1/me/profile", headers=h, json=p["profile"])
            c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
            trip = c.post("/v1/me/trips/days", headers=h, json={"start_date": ex.START.isoformat(), **p["trip"]}).json()
            f = gate.check(p, trip, gate.chances(c.app, uid))
            q = f.get("_q") or {}
            with c.app.state.Session() as ss:
                plans = ss.query(db.Plan).filter(db.Plan.user_id == uid, db.Plan.kind == "personal").all()
                util = sum(float(st["predicted"]) for pl in plans
                           for st in pl.stops if st.get("predicted") is not None and st.get("rateable"))
                # the solver's stored value (kept for comparison with batch 15, which used it)
                value = sum(float(pl.value) for pl in plans if pl.value is not None)
                # m382 (F1): the person's own value of each day, as the planner made it
                own = [_OWN.get((pl.date, tuple(st["moment_id"] for st in pl.stops))) for pl in plans]
                places = sum(1 for pl in plans for st in pl.stops if st.get("rateable"))
            days = [d for d in trip["days"] if d.get("plan")]
            used, dark = [], []
            for d in days:
                day = _date.fromisoformat(d["date"])
                up, down = sunrise(day), sunset(day)
                for st in d["plan"]["stops"]:
                    mid = st["moment_id"].split("#")[0]
                    if mid.startswith("pl_"):
                        used.append(mid)
                        if mid in daylight_ids and (st["arrive"] < up or st["depart"] > down):
                            dark.append(f"{mid} {d['date']} {st['arrive']}-{st['depart']} (daylight {up}-{down})")
            out[p["key"]] = {"fails": {g: len(v) for g, v in f.items() if g in gate.GATES and v},
                             "utility": round(util, 2), "value": round(value, 2), "days": len(days),
                             "own": round(sum(x for x in own if x is not None), 3),
                             "own_missing": sum(1 for x in own if x is None), "places": places,
                             "travel": sum(q.get("travel", {}).values()),
                             "cost": round(sum(((d["plan"].get("totals") or {}).get("cost_gbp") or 0) for d in days), 2),
                             "shadow_used": used, "outside_daylight": dark}
    return out


MATERIAL_PER_DAY = 0.1   # m382: D113's tolerance (dayplan.NUDGE_CAP, about £4 by the person's own weights) a day


def verdict(diffs: list[float], days: int, planned: bool = True, worse: list[str] = (),
            enjoy: float = 0.0) -> str:
    """m382 (Abram's production-benefit standard; worker C's review F2, F3): `diffs` are the person's own value changes
    in the matched pairs where the record was planned. A gain is *stable* when every such pair gains, the mean gain is
    more than D113's tolerance, and the places' own enjoyment doesn't fall by more than it (`enjoy`, the mean change):
    a day that is "worth more" only because it travels less, while the places themselves are less enjoyed, is a trade-off,
    never a gain. *Harm* when the mean loses more than the tolerance. A trip where no record was planned is never
    credited to the records. A gate check that fails more often with the records is named beside the verdict."""
    tol = MATERIAL_PER_DAY * days
    if not planned or not diffs:
        return "no record planned"
    m = sum(diffs) / len(diffs)
    if m > tol and enjoy < -tol:
        v = "trade-off: less travel, less enjoyed places"
    elif min(diffs) > 0 and m > tol:
        v = "stable gain"
    elif m < -tol:
        v = "harm"
    else:
        v = "no clear change"
    return v + (f", but more {' and '.join(worse)} failures" if worse else "")


def sign_p(diffs: list[float]) -> float:
    """One-sided sign test: the chance of at least this many gains among the non-zero pairs if gain and loss were
    equally likely."""
    from math import comb
    nz = [d for d in diffs if abs(d) > 1e-9]
    k, n = sum(1 for d in nz if d > 0), len(nz)
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "validation" / "pipeline" / "shadow.md"))
    ap.add_argument("--assume-free", default="", help="m378 what-if: records planned as if free entry were confirmed")
    ap.add_argument("--repeat", type=int, default=3, help="m382: matched pairs (today, then with the records)")
    ap.add_argument("--time-limit", type=float, default=None,
                    help="m381: the solver's limit per search (default: the gate's, as in production). m382: a longer "
                         "limit is a diagnostic only, never a reason to promote")
    ap.add_argument("--only", default="", help="m382: only these records become shadow cards (comma-separated ids)")
    ap.add_argument("--experiments", default="", help="m382: planner experiments on in both arms (e.g. daylight)")
    ap.add_argument("--from-json", default="", help="m382: re-render a finished run's report from its JSON")
    a = ap.parse_args()
    import london_gate
    from brain.experiments import parse
    if a.from_json:
        old = json.loads(Path(a.from_json).read_text())
        bases, shads, cards, skipped = old["base"], old["shadow"], old["cards"], old["skipped"]
        london_gate.TIME_LIMIT_S, a.repeat = old["time_limit"], old["pairs"]
        a.time_limit = None if old["time_limit"] == 1.0 else old["time_limit"]
        xp = frozenset(old["experiments"])
    else:
        if a.time_limit:
            london_gate.TIME_LIMIT_S = a.time_limit
        xp = parse(a.experiments)
        cards, skipped = shadow_cards(frozenset(x for x in a.assume_free.split(",") if x))
        if a.only:
            only = {x.strip() for x in a.only.split(",")}
            cards = [c for c in cards if "p_" + c["id"].removeprefix("pl_") in only]
        daylight_ids = frozenset(c["id"] for c in cards if c["best_time"].get("daylight"))
        shadow = Path(tempfile.mkdtemp()) / "data"
        shutil.copytree(ROOT / "data", shadow)
        for c in cards:
            body = {k: v for k, v in c.items() if not k.startswith("_")}
            (shadow / "moments" / f"{c['id']}.yaml").write_text(yaml.safe_dump(body, sort_keys=False,
                                                                               allow_unicode=True))
        # m382 (worker C's review, F6): a new card has no popularity share, so the D113 nudge, which lowers every
        # other card by its share, would favour it. Each shadow card gets the median share of today's cards instead
        pop_file = shadow / "popularity.yaml"
        if pop_file.exists() and cards:
            pop = yaml.safe_load(pop_file.read_text()) or {}
            sh = sorted((pop.get("shares") or {}).values())
            if sh:
                med = sh[len(sh) // 2]
                pop["shares"] = {**pop["shares"], **{c["id"]: med for c in cards}}
                pop_file.write_text(yaml.safe_dump(pop, sort_keys=False, allow_unicode=True))
        # m382 (Abram: "Use matched baseline-versus-candidate comparisons"): each pair plans today's catalogue and then
        # the catalogue with the records, back to back on the same machine, so the pair shares its conditions
        # m382 (F3): the order alternates pair by pair, so neither arm always runs first
        bases, shads = [], []
        for i in range(a.repeat):
            if i % 2 == 0:
                bases.append(plan_all(ROOT / "data", xp, daylight_ids))
                shads.append(plan_all(shadow, xp, daylight_ids))
            else:
                s_ = plan_all(shadow, xp, daylight_ids)
                bases.append(plan_all(ROOT / "data", xp, daylight_ids))
                shads.append(s_)

    def stat(xs):
        return sum(xs) / len(xs), min(xs), max(xs)
    wi = [c["id"] for c in cards if c.get("_what_if")]
    gates = sorted({g for r in bases + shads for v in r.values() for g in v["fails"]})
    L = ["# Shadow evaluation: would the researched records help? (m374–m382)", "",
         *([f"**A what-if, not planner-safe:** {', '.join(wi)} planned as if a person had confirmed free entry, which "
            "their pages don't state. Unknown is never free in anything real.", ""] if wi else []),
         "Generated by `brain/scripts/pipeline_shadow.py`. Every gate traveller's trip, planned through the real API "
         "with today's cards and with the pipeline's records added as temporary cards in a copy of the data, in "
         f"**{a.repeat} matched pairs** (today, then with the records, back to back). **Nothing live changed.**", "",
         f"Solver limit: **{london_gate.TIME_LIMIT_S:g} s a search**"
         + (" (production's)." if not a.time_limit else " (a diagnostic, longer than production's 1 s: never a reason "
            "to promote, m382)."), "",
         f"Planner experiments on in both arms: {', '.join(sorted(xp)) or 'none'}. Shadow cards: "
         f"{', '.join(c['id'] for c in cards)}.", "",
         "**The measure** is the planner's full value for the trip: the person's predicted enjoyment of each stop above "
         "their floor, less every journey's cost by their own weights and pace. **The verdict** (Abram's standard, "
         f"m382): a *stable gain* when every pair gains and the mean gain is more than D113's tolerance "
         f"({MATERIAL_PER_DAY} a day, about £4); *harm* when the mean loses more than that; else *no clear change*. "
         "Today's own spread across the pairs is the solver's variation.", "",
         "| Traveller | Own value today: mean (spread) | With the records | Each pair's change (\\* = a record planned) | "
         "Places' enjoyment today → with | Places | Verdict (sign test) | Gate failures today → with | Travel (min) | "
         "Cost (£) | Records planned (pairs) | Outside daylight |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    rows = {}
    for k in bases[0]:
        bv, sv = stat([r[k]["own"] for r in bases]), stat([r[k]["own"] for r in shads])
        pairs = [(s[k]["own"] - b[k]["own"], bool(s[k]["shadow_used"])) for b, s in zip(bases, shads)]
        credited = [d for d, used_ in pairs if used_]
        days = bases[0][k]["days"]
        ub, us = stat([r[k]["utility"] for r in bases]), stat([r[k]["utility"] for r in shads])
        enjoy = sum(s[k]["utility"] - b[k]["utility"] for b, s in zip(bases, shads) if s[k]["shadow_used"]) / max(
            1, len(credited))
        fb = {g: sum(r[k]["fails"].get(g, 0) for r in bases) / a.repeat for g in gates}
        fs = {g: sum(r[k]["fails"].get(g, 0) for r in shads) / a.repeat for g in gates}
        v = verdict(credited, days, planned=bool(credited), worse=[g for g in gates if fs[g] - fb[g] >= 0.5],
                    enjoy=enjoy)
        fl = ", ".join(f"{g} {fb[g]:.1f}→{fs[g]:.1f}" for g in gates if fb[g] or fs[g]) or "none"
        tb, ts = stat([r[k]["travel"] for r in bases]), stat([r[k]["travel"] for r in shads])
        cb, cs = stat([r[k]["cost"] for r in bases]), stat([r[k]["cost"] for r in shads])
        pb, ps = stat([r[k]["places"] for r in bases]), stat([r[k]["places"] for r in shads])
        used = sorted({u for r in shads for u in r[k]["shadow_used"]})
        n_used = {u: sum(u in r[k]["shadow_used"] for r in shads) for u in used}
        dark = sorted({x for r in shads for x in r[k]["outside_daylight"]})
        miss = sum(r[k]["own_missing"] for r in bases + shads)
        rows[k] = {"pairs": pairs, "verdict": v, "days": days, "enjoy": enjoy, "sign_p": sign_p(credited),
                   "own_missing": miss}
        L.append(f"| {k} | {bv[0]:.2f} ({bv[2] - bv[1]:.2f}) | {sv[0]:.2f} | "
                 f"{', '.join(f'{d:+.2f}' + ('*' if u_ else '') for d, u_ in pairs)} | {ub[0]:.2f} → {us[0]:.2f} | "
                 f"{pb[0]:.1f} → {ps[0]:.1f} | **{v}**" + (f" (p = {sign_p(credited):.3f})" if credited else "") +
                 f" | {fl} | {tb[0]:.0f} → {ts[0]:.0f} | {cb[0]:.2f} → {cs[0]:.2f} | "
                 f"{', '.join(f'{u} ({n}/{a.repeat})' for u, n in n_used.items()) or '—'} | {'; '.join(dark) or 'none'}"
                 + (f" | ({miss} day values not captured)" if miss else "") + " |")
    L += ["", "**Read with care** (worker C's review, `validation/pipeline/b16-method-review.md`): one date (Fri 4 to "
          "Sun 6 Dec 2026) with no forecast, so outdoor places are valued as if dry; a record's unknown tags read as 0; "
          "a new card has no popularity share, so the D113 nudge never lowers it. The solver's stored value "
          "(`db.Plan.value`), used in batch 15, carries the nudge's offsets and is not the person's own value.", ""]
    L += ["", "**The shadow cards** (tags from the record's draft experience; a person reviews them before anything is "
          "ready):", "", "| Card | Tags | Price used | Access hours | Visit | Closed | What-if |",
          "|---|---|---|---|---|---|---|"]
    for c in cards:
        bt = c["best_time"]
        tags = ", ".join(f"{k} {v}" for k, v in {**c["features"]["place"], **c["features"]["moment"]}.items() if v)
        L.append(f"| {c['id']} | {tags or 'none'} | £{c['cost_gbp']:.2f} | {', '.join(bt['time_of_day'])} "
                 f"{'/'.join(bt['days']) or 'daily'} | {'daylight only (sunrise to sunset that date)' if bt.get('daylight') else 'the hours'} | "
                 f"{len(bt.get('time_of_day_dates') or {})} dates | {'yes: price assumed' if c.get('_what_if') else '—'} |")
    if not a.only:
        L += ["", "**Skipped records** (why a record couldn't become a safe card):", ""]
        L += [f"- `{x['record']}`: {', '.join(x['why'])}" for x in skipped]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    Path(a.out).with_suffix(".json").write_text(json.dumps({
        "time_limit": london_gate.TIME_LIMIT_S, "experiments": sorted(xp), "pairs": a.repeat, "base": bases,
        "shadow": shads, "verdicts": rows, "cards": cards, "skipped": skipped}, indent=1, default=str))
    print(f"written {a.out}: {len(cards)} shadow cards")


if __name__ == "__main__":
    main()
