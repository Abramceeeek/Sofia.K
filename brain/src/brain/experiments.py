"""Batch 13 planner experiments (m376; Abram: "Do not immediately change permanent planner behaviour").

Three rules, each off unless named in `settings.planner_experiments` (BRAIN_PLANNER_EXPERIMENTS, comma-separated):
- `anchor`: a loved place far from the day's start becomes the day's geographical anchor. The rest of that stretch
  is chosen from places near it, so the day doesn't cross London to reach it. The loved place stays as it is today:
  a must-do the planner may still leave out if it can't fit (m331), never an unconditional requirement. An explicit
  request and an ordinary liking are unchanged.
- `history`: the cap on history-and-culture stops (D127: two a day) becomes personal. It stays at two, rises to
  three for a person whose stated interest is history and culture, and to four only for an explicitly requested
  history-heavy day (`TripDaysIn.history_day`). The global cap is unchanged.
- `recovery`: a day whose continuous activity runs past the person's own threshold gets a real break. The break is
  a restful stop (Resting, Calm or Quiet: a park, a garden, a quiet room) planned into the run; never waiting.
  The threshold follows the person's needs:
  - a Relaxed day (breathing room, Day Feel);
  - a gentle pace (physical, Pace);
  - children in the party.

  Day Feel and Pace stay separate inputs.

Every rule is measured alone and combined (`scripts/solver_budget_bench.py run --experiments …`) before any is
proposed for permanent adoption.
"""

from __future__ import annotations

import logging
import math
from collections.abc import Iterable, Mapping

log = logging.getLogger("brain.experiments")

KNOWN = frozenset({"anchor", "history", "recovery"})

# ---- anchor ---------------------------------------------------------------------------------------------------------
ANCHOR_MIN = 20          # minutes from the day's start to the loved place above which the day is built around it
ANCHOR_KM = 2.0          # the places considered, within this of the anchor
ANCHOR_WIDEN_KM = 3.0    # widened once if the anchored pool is too small
ANCHOR_MIN_POOL = 12     # the fewest places a stretch's pool may hold before widening


def _km(a, b) -> float:
    x = math.radians(b.lon - a.lon) * math.cos(math.radians((a.lat + b.lat) / 2))
    y = math.radians(b.lat - a.lat)
    return 6371.0 * math.hypot(x, y)


def anchor_pool(pool: list, anchor, start, travel) -> tuple[list, dict]:
    """(the stretch's pool, what was done). Unchanged if the loved place is near the start, or has no location."""
    p = anchor.start()
    if p is None or start is None:
        return pool, {"anchored": False, "why": "no location"}
    mins = travel.minutes(start, p)
    if mins <= ANCHOR_MIN:
        return pool, {"anchored": False, "why": f"{mins:.0f} min from the start"}
    for km in (ANCHOR_KM, ANCHOR_WIDEN_KM):
        near = [m for m in pool if m.id == anchor.id or ((q := m.start()) is not None and _km(p, q) <= km)]
        if len(near) >= ANCHOR_MIN_POOL:
            return near, {"anchored": True, "km": km, "pool": len(near), "from_start_min": round(mins)}
    return pool, {"anchored": False, "why": f"only {len(near)} places within {ANCHOR_WIDEN_KM} km"}


# ---- history --------------------------------------------------------------------------------------------------------
HISTORY_DEFAULT, HISTORY_STRONG, HISTORY_DAY = 2, 3, 4


def history_cap(profile: Mapping | None, history_day: bool = False) -> int:
    """Two by default (D127); three for a stated history-and-culture interest; four only on request."""
    if history_day:
        return HISTORY_DAY
    fields = set((profile or {}).get("fields") or [])
    return HISTORY_STRONG if "history_culture" in fields else HISTORY_DEFAULT


# ---- recovery -------------------------------------------------------------------------------------------------------
BREAK_MIN = 20                       # a break is at least this long (the London gate's own measure)
REST_WORDS = ("Resting", "Calm", "Quiet")
RELAXED_RUN, GENTLE_RUN, CHILD_RUN = 120, 150, 120   # minutes of continuous activity before a break is due


def recovery_need(profile: Mapping | None, day_feel: str | None, children: Iterable[int] | None) -> int | None:
    """The longest continuous activity this traveller should have, or None (no recovery rule for them)."""
    needs = []
    if day_feel == "relaxed":
        needs.append(RELAXED_RUN)              # Day Feel: breathing room
    if (profile or {}).get("activity") == "gentle":
        needs.append(GENTLE_RUN)               # Pace: physical recovery
    if children and any(a < 12 for a in children):
        needs.append(CHILD_RUN)
    return min(needs) if needs else None


def _m(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def activity_runs(stops: list[dict], by_id: Mapping, feel_word) -> list[int]:
    """The day's runs of continuous activity, in minutes: visits plus the walking between them. A run ends at a meal,
    a food stop, a restful stop (Resting, Calm, Quiet) or free time of BREAK_MIN or more. A seated journey and
    waiting neither add to a run nor end it."""
    runs, run = [], 0
    for st in stops:
        base = st["moment_id"].split("#")[0]
        m = by_id.get(base)
        if st.get("free_before_min", 0) >= BREAK_MIN and st.get("free_before_kind") == "free":
            runs.append(run)
            run = 0
        meal = base.startswith(("lunch@", "dinner@")) or (m is not None and (m.cost_kind == "food" or m.meal))
        rest = m is not None and feel_word(m) in REST_WORDS
        stay = _m(st["depart"]) - _m(st["arrive"])
        if meal or (rest and stay >= BREAK_MIN) or st.get("mine"):
            runs.append(run)
            run = 0
            continue
        if run and st.get("travel_mode") in (None, "walk"):
            run += int(st.get("travel_min") or 0)
        run += stay
    runs.append(run)
    return [r for r in runs if r > 0]


def break_candidates(pool: list, used: set[str], feel_word) -> list:
    """Restful places that can be a real break."""
    return [m for m in pool if m.id not in used and feel_word(m) in REST_WORDS]


def parse(raw: str | None) -> frozenset[str]:
    names = {x.strip().lower() for x in (raw or "").split(",") if x.strip()}
    unknown = names - KNOWN
    if unknown:
        raise ValueError(f"unknown planner experiments: {sorted(unknown)} (known: {sorted(KNOWN)})")
    return frozenset(names)
