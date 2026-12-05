"""Scheduled recovery breaks (m378, Abram, batch 14): what counts as a real break in a day's plan.

| Stop | A break? |
|---|---|
| a museum or gallery visit, quiet or not | no |
| walking through a park or garden | no: a park counts only when a card schedules a sit |
| a seated rest or a seated café break (a card in `data/breaks.yaml`) | yes |
| a substantial seated meal (the plan's lunch or dinner slot, or a sit-down restaurant card) | yes |
| unplanned waiting or a gap between stops | no |
| choral evensong (seated, but an experience) | no |
| the person's own time (a block they asked for) | not a confirmed break: it interrupts the run of planned
activity (ODYS plans nothing in it), and is counted apart, never as recovery (m380) |

Every break lasts at least BREAK_MIN minutes. `breakdown` sorts a day's time into Abram's categories (m380):
confirmed seated rest, a seated meal or café, the person's own time, walking or outdoor exploration, visiting,
waiting, and travel. The London gate (G2b, Relaxed days: no more than 3 h of visits without
a break), the solver bench and the recovery experiment all read this one definition. Nothing in a live plan does.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from functools import lru_cache

BREAK_MIN = 20   # the London gate's own measure (minutes)
BREAK_KINDS = ("seated meal", "café", "seated rest")
OUTDOOR_WORDS = ("Wandering", "Calm", "Drifting")   # walking or outdoor exploration (an area wander, a park, a drift)
NEAR_MIN = 15    # m380: a run within this of a limit is recorded apart, so a two-minute difference is looked at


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
    if mid.startswith("coffee@"):   # m382: a sit-down coffee at a venue whose own pages state seating (coffee.py)
        return "café"
    base = mid.split("#")[0]                     # a named card as the lunch ("m_x#lunch") is judged by the card
    return seated.get(base) or "activity"


def is_break(kind: str) -> bool:
    """A confirmed recovery break (m380: the person's own time isn't one)."""
    return kind in BREAK_KINDS


def longest_run(stops: Iterable[Mapping], seated: Mapping[str, str] | None = None) -> int:
    """The longest stretch of activity without a confirmed break, in minutes, as the gate counts it: each stop's
    stay, plus the journey to it once a run has started. A confirmed break ends the run. The person's own time
    interrupts the planned run too (ODYS plans nothing in it) but is never counted as recovery (`breakdown`, m380);
    waiting neither adds to a run nor ends it."""
    run = longest = 0
    for st in stops:
        k = classify(st, seated)
        if is_break(k) or k == "own time":
            run = 0
            continue
        run += _m(st["depart"]) - _m(st["arrive"]) + (int(st.get("travel_min") or 0) if run else 0)
        longest = max(longest, run)
    return longest


def breakdown(stops: list[Mapping], seated: Mapping[str, str] | None = None) -> dict[str, int]:
    """m380: a day's minutes by what the person is doing: confirmed seated rest, a seated meal or café, their own
    time, walking or outdoor exploration, visiting, waiting (an unplanned gap), and travel."""
    out = {"seated rest": 0, "seated meal or café": 0, "own time": 0, "walking or outdoors": 0, "visiting": 0,
           "waiting": 0, "travel": 0}
    for i, st in enumerate(stops):
        stay = _m(st["depart"]) - _m(st["arrive"])
        travel = int(st.get("travel_min") or 0)
        out["travel"] += travel
        if i:
            out["waiting"] += max(0, _m(st["arrive"]) - _m(stops[i - 1]["depart"]) - travel)
        k = classify(st, seated)
        if k == "seated rest":
            out["seated rest"] += stay
        elif k in ("seated meal", "café"):
            out["seated meal or café"] += stay
        elif k == "own time":
            out["own time"] += stay
        elif (st.get("feel_word") or "") in OUTDOOR_WORDS or str(st.get("moment_id") or "").startswith("a_"):
            out["walking or outdoors"] += stay
        else:
            out["visiting"] += stay
    return out


def near_limit(longest: int, limit: int) -> bool:
    """m380: within NEAR_MIN of a limit, either side (182 against 180 is looked at, not waved through)."""
    return abs(longest - limit) <= NEAR_MIN


def count(stops: Iterable[Mapping], seated: Mapping[str, str] | None = None) -> dict[str, int]:
    """How many scheduled breaks of each kind a day holds (own time apart)."""
    out = {k: 0 for k in BREAK_KINDS}
    for st in stops:
        k = classify(st, seated)
        if k in out:
            out[k] += 1
    return out
