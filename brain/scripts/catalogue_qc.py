"""Automated quality control for London's place data (m373, the accelerated launch programme, deliverable 5).

Deterministic checks over the moment cards and their checked layer: no AI, no network. Each finding has a level:
- error: something a plan could get wrong today (a closure the planner can't read, a point outside London);
- review: something a person should look at (a possible duplicate, an unsupported claim, a price the official page
  disagrees with);
- stale: a fact older than quality.STALE_DAYS (180) or OLD_DAYS (365).

It reports and never edits a card: every fix goes through the card's own source (CLAUDE.md rule 1, D91).

Usage:
  python scripts/catalogue_qc.py [--out validation/catalogue-qc/report.md] [--today 2026-11-29]
Exit code 1 if there is any error-level finding (for CI, once Abram decides to make it blocking).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

# Greater London's bounding box, with a margin (GUESS from the GLA boundary: about 51.28-51.70 N, 0.51 W-0.34 E)
LONDON_BOX = (51.25, 51.72, -0.56, 0.37)
START_FAR_M = 2500        # a card's start more than this from its place's own point is worth a look
DUPLICATE_M = 40          # two cards this close, at places with the same name words, may be one experience twice
STALE_DAYS, OLD_DAYS = 180, 365
DIET_WORDS = re.compile(r"\b(halal|kosher|vegan|vegetarian|gluten[- ]free|allerg\w*|nut[- ]free|dairy[- ]free)\b", re.I)
BANK_HOLIDAY_CLOSED = re.compile(r"clos\w*[^.;]{0,40}bank holiday|bank holidays?[^.;]{0,20}clos\w*", re.I)
FESTIVE = re.compile(r"\b(christmas|boxing day|new year'?s day|25 dec\w*|26 dec\w*|1 jan\w*)\b", re.I)


def _m(a, b) -> float:
    """Metres between two (lat, lon) points (equirectangular: fine at city scale)."""
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    y = math.radians(b[0] - a[0])
    return 6_371_000 * math.hypot(x, y)


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (s or "").lower())} - {"london", "the", "with", "from"}


def bank_holidays(today: date, data: Path) -> list[str]:
    """England and Wales bank holidays in the next 12 months (GOV.UK's file in the repo)."""
    d = json.loads((data / "calendar" / "bank_holidays.json").read_text())
    end = today + timedelta(days=365)
    return [e["date"] for e in d["divisions"]["england-and-wales"]["events"]
            if today.isoformat() <= e["date"] <= end.isoformat()]


def check(cards: list, checked: dict, today: date, holidays: list[str]) -> list[dict]:
    out: list[dict] = []

    def add(level, card, check_, detail):
        out.append({"level": level, "card": card, "check": check_, "detail": detail})
    ready = [m for m in cards if m.status == "ready"]
    for m in ready:
        pts = [("start", m.start()), ("end", m.end())] + (
            [("place", type("P", (), {"lat": m.place.lat, "lon": m.place.lon})())] if m.place.lat is not None else [])
        for label, p in pts:
            if p is None:
                continue
            if not (LONDON_BOX[0] <= p.lat <= LONDON_BOX[1] and LONDON_BOX[2] <= p.lon <= LONDON_BOX[3]):
                add("error", m.id, "coordinates", f"{label} point {p.lat:.4f}, {p.lon:.4f} is outside Greater London")
        if m.start() and m.place.lat is not None:
            d = _m((m.start().lat, m.start().lon), (m.place.lat, m.place.lon))
            if d > START_FAR_M:
                add("review", m.id, "coordinates", f"starts {d / 1000:.1f} km from its place's own point")
        # closures the text states but the planner can't read
        text = " ".join(x for x in (m.best_time.opening_hours or "", m.best_time.hours or "",
                                    ((checked.get(m.id) or {}).get("hours") or {}).get("text", "")) if x)
        dates = m.best_time.time_of_day_dates or {}
        if BANK_HOLIDAY_CLOSED.search(text) and not re.search(r"except", text, re.I):
            missing = [h for h in holidays if h not in dates]
            if missing:
                add("error", m.id, "closure dates", f"its hours say it closes on bank holidays; {len(missing)} of the next "
                    f"{len(holidays)} have no structured date ({', '.join(missing[:3])}{'…' if len(missing) > 3 else ''})")
        elif BANK_HOLIDAY_CLOSED.search(text):
            missing = [h for h in holidays if h not in dates]
            if missing:
                add("review", m.id, "closure dates", "its hours name bank-holiday closures with exceptions; "
                    f"{len(missing)} of the next {len(holidays)} have no structured date")
        if FESTIVE.search(text) and re.search(r"clos", text, re.I) and not dates:
            add("review", m.id, "closure dates", "its hours mention a festive closure, and the card has no dated hours")
        # claims a plan could repeat with no evidence
        prose = " ".join(x for x in (m.title, m.experience.what_happens or "", m.experience.why_it_works or "") if x)
        if hit := sorted({w.lower() for w in DIET_WORDS.findall(prose)}):
            add("review", m.id, "dietary claim", f"the card's text says {', '.join(hit)}: needs a named, dated source "
                "(food.py: a map tag is never certification)")
        # evidence and age
        if not m.last_checked:
            add("review", m.id, "evidence", "no last_checked date")
        else:
            try:
                age = (today - date.fromisoformat(m.last_checked[:10])).days
            except ValueError:
                add("error", m.id, "evidence", f"last_checked {m.last_checked!r} isn't a date")
                age = None
            if age is not None and age > OLD_DAYS:
                add("stale", m.id, "age", f"checked {age} days ago (over {OLD_DAYS})")
            elif age is not None and age > STALE_DAYS:
                add("stale", m.id, "age", f"checked {age} days ago (over {STALE_DAYS})")
        if (m.source or "founder") == "founder" and m.id not in checked:
            add("review", m.id, "evidence", "source is the founder's own experience and no official page is in the "
                "checked layer")
        if m.cost_gbp is None:
            add("error", m.id, "price", "a ready card with no price")
        c = (checked.get(m.id) or {}).get("price") or {}
        if isinstance(c, dict) and c.get("card_differs"):
            add("review", m.id, "price", f"the official page differs from the card: {c.get('text') or c.get('value')}")
    # possible duplicates: close together, same name words, not variants of one moment
    for i, a in enumerate(ready):
        for b in ready[i + 1:]:
            if not (a.start() and b.start()) or (a.variant_of and a.variant_of == b.variant_of):
                continue
            d = _m((a.start().lat, a.start().lon), (b.start().lat, b.start().lon))
            if d <= DUPLICATE_M and _words(a.place.name) & _words(b.place.name):
                add("review", f"{a.id} + {b.id}", "duplicate", f"{d:.0f} m apart at '{a.place.name}' and "
                    f"'{b.place.name}': two moments at one place, or one twice?")
    return out


def report(findings: list[dict], n_ready: int, today: date) -> str:
    by = {lv: [f for f in findings if f["level"] == lv] for lv in ("error", "review", "stale")}
    L = ["# London catalogue quality control", "",
         f"Generated by `brain/scripts/catalogue_qc.py` on {today.isoformat()}: {n_ready} ready cards; "
         f"**{len(by['error'])} errors**, {len(by['review'])} to review, {len(by['stale'])} stale. Deterministic checks "
         "only. Nothing was changed: each fix goes through the card's own source.", ""]
    counts: dict = {}
    for f in findings:
        counts.setdefault(f["check"], {"error": 0, "review": 0, "stale": 0})[f["level"]] += 1
    L += ["| Check | Errors | To review | Stale |", "|---|---|---|---|"]
    L += [f"| {k} | {v['error']} | {v['review']} | {v['stale']} |" for k, v in sorted(counts.items())]
    for lv, title in (("error", "Errors (a plan could be wrong today)"), ("review", "To review"), ("stale", "Stale")):
        if by[lv]:
            L += ["", f"## {title}", ""] + [f"- `{f['card']}` ({f['check']}): {f['detail']}" for f in by[lv]]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT.parent / "validation" / "catalogue-qc" / "report.md"))
    ap.add_argument("--today", default=date.today().isoformat())
    a = ap.parse_args()
    from brain.moments import load_moments
    data = ROOT / "data"
    today = date.fromisoformat(a.today)
    cards = load_moments(data / "moments")
    checked = (yaml.safe_load((data / "catalogue" / "london_checked.yaml").read_text()) or {}).get("cards") or {}
    findings = check(cards, checked, today, bank_holidays(today, data))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report(findings, sum(m.status == "ready" for m in cards), today))
    out.with_suffix(".json").write_text(json.dumps(findings, indent=1))
    n_err = sum(f["level"] == "error" for f in findings)
    print(f"written {out}: {n_err} errors, {len(findings) - n_err} other findings")
    return 1 if n_err else 0


if __name__ == "__main__":
    raise SystemExit(main())
