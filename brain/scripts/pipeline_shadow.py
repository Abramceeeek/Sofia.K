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
                          "weather": ["any"], "opening_hours": hours.claim},
            "features": {"place": {t: int(tags.get(t, 0)) for t in place_tags},
                         "moment": {t: int(tags.get(t, 0)) for t in ("contrast_reveal", "absorption", "awe",
                                                                    "social_pull")}},
            "cost_gbp": cost, "source": "pipeline-shadow", "last_checked": str(hours.checked),
            "_default_duration": e.duration_min is None, "_what_if": bool(whatif)})
    return cards, skipped


def plan_all(data_dir: Path) -> dict:
    import brain.ops as ops
    from fastapi.testclient import TestClient
    from brain import db
    from brain.api import create_app
    from brain.config import Settings
    import london_gate as gate
    import london_examples as ex
    ops.LIMITS["install"] = (100000, 3600)
    tmp = tempfile.mkdtemp()
    s = Settings(database_url=f"sqlite:///{tmp}/s.db", data_dir=data_dir, admin_token="x", alert_webhook_url=None,
                 planner_time_limit_s=gate.TIME_LIMIT_S)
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
            with c.app.state.Session() as ss:
                plans = ss.query(db.Plan).filter(db.Plan.user_id == uid, db.Plan.kind == "personal").all()
                util = sum(float(st["predicted"]) for pl in plans
                           for st in pl.stops if st.get("predicted") is not None and st.get("rateable"))
                # m380 (Abram: "use the full planner objective, including the traveller's journey costs"): each day's
                # stored value is the planner's own: the person's predicted enjoyment of each stop above their floor,
                # less every journey's cost by their own weights and pace
                value = sum(float(pl.value) for pl in plans if pl.value is not None)
            used = [st["moment_id"].split("#")[0] for d in trip["days"] for st in (d.get("plan") or {}).get("stops", [])]
            out[p["key"]] = {"fails": {g: len(v) for g, v in f.items() if g in gate.GATES and v},
                             "utility": round(util, 2), "value": round(value, 2),
                             "shadow_used": [u for u in used if u.startswith("pl_")]}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "validation" / "pipeline" / "shadow.md"))
    ap.add_argument("--assume-free", default="", help="m378 what-if: records planned as if free entry were confirmed")
    ap.add_argument("--repeat", type=int, default=3, help="m380: repeated runs, to tell a change from solver noise")
    ap.add_argument("--time-limit", type=float, default=None,
                    help="m381: the solver's limit per search (default: the gate's, as in production). Repeats at one "
                         "limit only show run-to-run noise; a longer limit shows whether a change comes from the "
                         "search's time budget (more candidates, the same second)")
    a = ap.parse_args()
    import london_gate
    if a.time_limit:
        london_gate.TIME_LIMIT_S = a.time_limit
    cards, skipped = shadow_cards(frozenset(x for x in a.assume_free.split(",") if x))
    shadow = Path(tempfile.mkdtemp()) / "data"
    shutil.copytree(ROOT / "data", shadow)
    for c in cards:
        body = {k: v for k, v in c.items() if not k.startswith("_")}
        (shadow / "moments" / f"{c['id']}.yaml").write_text(yaml.safe_dump(body, sort_keys=False, allow_unicode=True))
    bases = [plan_all(ROOT / "data") for _ in range(a.repeat)]
    shads = [plan_all(shadow) for _ in range(a.repeat)]
    base, shad = bases[0], shads[0]

    def stat(runs, k, f):
        xs = [f(r[k]) for r in runs]
        return sum(xs) / len(xs), min(xs), max(xs)
    wi = [c["id"] for c in cards if c.get("_what_if")]
    L = ["# Shadow evaluation: would the researched records help? (batch 12, m374; batch 13, m376; batch 14, m378)",
         "",
         *([f"**A what-if, not planner-safe:** {', '.join(wi)} planned as if a person had confirmed free entry, which "
            "their pages don't state. Unknown is never free in anything real.", ""] if wi else []),
         "m378: shadow cards take their tags from the record's draft experience (before batch 14 they had none, so the "
         "planner saw only a card's price and place).", "",
         "Generated by `brain/scripts/pipeline_shadow.py`. Every gate traveller's trip, planned through the real API once "
         "with today's cards and once with the pipeline's records added as temporary cards in a copy of the data. **Nothing "
         "live changed.**", "",
         f"Solver limit: **{london_gate.TIME_LIMIT_S:g} s a search**"
         + (" (production's)." if not a.time_limit else " (m381: longer than production's 1 s, to separate the "
            "search's time budget from the cards' own effect)."), "",
         f"Shadow cards built: **{len(cards)}** (with a default 60-min duration: "
         f"{sum(1 for c in cards if c['_default_duration'])}); records skipped: {len(skipped)}.", "",
         f"m380: **{a.repeat} runs each**, and the comparison is the **planner's full value** for the trip: the person's "
         "predicted enjoyment of each stop above their floor, less every journey's cost by their own weights and pace "
         "(what the planner maximises). Stop enjoyment alone is shown too; a change inside the runs' own range is noise.",
         "",
         "| Traveller | Planner value today (mean, range) | With the shadow cards | Change | Stop enjoyment today → "
         "shadow | Gate failures today → shadow (mean) | Shadow cards planned (runs) |",
         "|---|---|---|---|---|---|---|"]
    for k in base:
        bv, sv = stat(bases, k, lambda r: r["value"]), stat(shads, k, lambda r: r["value"])
        bu, su = stat(bases, k, lambda r: r["utility"]), stat(shads, k, lambda r: r["utility"])
        bf, sf = stat(bases, k, lambda r: sum(r["fails"].values())), stat(shads, k, lambda r: sum(r["fails"].values()))
        used = sorted({u for r in shads for u in r[k]["shadow_used"]})
        n_used = {u: sum(u in r[k]["shadow_used"] for r in shads) for u in used}
        d = sv[0] - bv[0]
        noise = sv[1] <= bv[2] and bv[1] <= sv[2]   # the two runs' ranges overlap: not told apart from noise
        L.append(f"| {k} | {bv[0]:.2f} ({bv[1]:.2f} to {bv[2]:.2f}) | {sv[0]:.2f} ({sv[1]:.2f} to {sv[2]:.2f}) | "
                 f"{d:+.2f}{' (within noise)' if noise else ''} | {bu[0]:.2f} → {su[0]:.2f} | {bf[0]:.1f} → {sf[0]:.1f} | "
                 f"{', '.join(f'{u} ({n}/{a.repeat})' for u, n in n_used.items()) or '—'} |")
    L += ["", "**The shadow cards** (tags from the record's draft experience; a person reviews them before anything is "
          "ready):", "", "| Card | Tags | Price used | Hours | Closed | What-if |", "|---|---|---|---|---|---|"]
    for c in cards:
        bt = c["best_time"]
        tags = ", ".join(f"{k} {v}" for k, v in {**c["features"]["place"], **c["features"]["moment"]}.items() if v)
        L.append(f"| {c['id']} | {tags or 'none'} | £{c['cost_gbp']:.2f} | {', '.join(bt['time_of_day'])} "
                 f"{'/'.join(bt['days']) or 'daily'} | {len(bt.get('time_of_day_dates') or {})} dates | "
                 f"{'yes: price assumed' if c.get('_what_if') else '—'} |")
    L += ["", "**Skipped records** (why a record couldn't become a safe card):", ""]
    L += [f"- `{x['record']}`: {', '.join(x['why'])}" for x in skipped]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(L) + "\n")
    Path(a.out).with_suffix(".json").write_text(json.dumps({"base": bases, "shadow": shads, "cards": cards,
                                                            "skipped": skipped}, indent=1, default=str))
    print(f"written {a.out}: {len(cards)} shadow cards")


if __name__ == "__main__":
    main()
