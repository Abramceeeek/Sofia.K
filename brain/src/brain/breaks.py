"""Scheduled recovery breaks (m378, Abram, batch 14): what counts as a real break in a day's plan.

| Stop | A break? |
|---|---|
| a museum or gallery visit, quiet or not | no |
| walking through a park or garden | no: a park counts only when a card schedules a sit |
| a seated rest or a seated café break (a card in `data/breaks.yaml`) | yes |
| a substantial seated meal (the plan's lunch or dinner slot, or a sit-down restaurant card) | yes |
| unplanned waiting or a gap between stops | no |
| the person's own time (a block they asked for) | it ends the run: ODYS plans nothing in it |

Every break lasts at least BREAK_MIN minutes. The London gate (G2b, Relaxed days: no more than 3 h of visits without
a break), the solver bench and the recovery experiment all read this one definition. Nothing in a live plan does.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache

BREAK_MIN = 20   # the London gate's own measure (minutes)
BREAK_KINDS = ("seated meal", "café", "seated rest")


@lru_cache(maxsize=4)
def seated_cards(path: str | None = None) -> dict[str, str]:
    """card id → its kind of break ("seated meal", "café", "seated rest"), from data/breaks.yaml."""
    import yaml
    from .config import DATA_DIR
    with open(path or DATA_DIR / "breaks.yaml", encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    out = {k: (v or {}).get("kind") for k, v in (d.get("seated") or {}).items()}
    bad = {k: v for k, v in out.items() if v not in BREAK_KINDS}
    if bad:
        raise ValueError(f"breaks.yaml: unknown kinds {bad}")
    return out


def _m(hhmm: str) -> int:
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def classify(stop: Mapping, seated: Mapping[str, str] | None = None) -> str:
    """One planned stop: "seated meal", "café", "seated rest", "own time" or "activity"."""
    seated = seated_cards() if seated is None else seated
    mid = str(stop.get("moment_id") or "")
    if mid.startswith("mine"):
        return "own time"
    stay = _m(stop["depart"]) - _m(stop["arrive"])
    if stay < BREAK_MIN:
        return "activity"
    if mid.startswith(("lunch@", "dinner@")):   # the plan's own lunch or dinner slot: time set aside to sit and eat
        return "seated meal"
    base = mid.split("#")[0]                     # a named card as the lunch ("m_x#lunch") is judged by the card
    return seated.get(base) or "activity"


def is_break(kind: str) -> bool:
    return kind in BREAK_KINDS or kind == "own time"


def longest_run(stops: Iterable[Mapping], seated: Mapping[str, str] | None = None) -> int:
    """The longest stretch of activity without a break, in minutes, as the gate counts it: each stop's stay, plus the
    journey to it once a run has started. A break (or the person's own time) ends the run; waiting neither adds to a
    run nor ends it."""
    run = longest = 0
    for st in stops:
        if is_break(classify(st, seated)):
            run = 0
            continue
        run += _m(st["depart"]) - _m(st["arrive"]) + (int(st.get("travel_min") or 0) if run else 0)
        longest = max(longest, run)
    return longest


def count(stops: Iterable[Mapping], seated: Mapping[str, str] | None = None) -> dict[str, int]:
    """How many scheduled breaks of each kind a day holds (own time apart)."""
    out = {k: 0 for k in BREAK_KINDS}
    for st in stops:
        k = classify(st, seated)
        if k in out:
            out[k] += 1
    return out
