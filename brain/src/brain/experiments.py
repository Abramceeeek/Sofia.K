"""Batch 13 planner experiments (m376; Abram: "Do not immediately change permanent planner behaviour").

Three rules, each off unless named in `settings.planner_experiments` (BRAIN_PLANNER_EXPERIMENTS, comma-separated):
- `anchor`: a loved place far from the day's start becomes the day's geographical anchor. The rest of that stretch
  is chosen from places near it, so the day doesn't cross London to reach it. The loved place stays as it is today:
  a must-do the planner may still leave out if it can't fit (m331), never an unconditional requirement. An explicit
  request and an ordinary liking are unchanged.
- `history`: the cap on history-and-culture stops (D127: two a day) becomes personal. It stays at two, rises to
  three for a person whose stated interest is history and culture, and to four only for an explicitly requested
  history-heavy day (`TripDaysIn.history_day`). The global cap is unchanged.
- `history_kinds` (with `history`): when the cap rises above two, no two history stops of the same kind of
  experience in a day (`data/history_kinds.yaml`: two painting galleries are one kind), so a third stop is a
  different experience, not a near-copy.
- `history_heavy` (with `history`, m378): on a day the person explicitly asks to be history-heavy
  (`TripDaysIn.history_day`), up to four history stops, with no other kind of stop required between them (D127's
  "never two in a row" is lifted for that day only), and never two of the same kind (`history_kinds`' rule, on for
  that day). Every other rule (hours, journeys, budget, the places asked for) is unchanged.
- `history_similar` (with `history`, m380): like `history_kinds`, but only near-copies are held to one a day
  (`data/history_similar.yaml`: painting galleries, writers' houses, design museums). Experiences that merely share a
  broad kind may share a day, so coherent pairs stay possible (the Painted Hall and the Queen's House).
- `recovery`: a day whose continuous activity runs past the person's own threshold gets a real break. The break is
  a place to rest (Resting or Calm: a park, a garden, a seated foyer) planned into the run; never waiting, and never
  a visit. A quiet museum is visiting, not resting (Abram: travel, walking, visiting, resting and waiting are
  separate). The break is kept only if the day loses at most RECOVERY_LOSS_MAX of predicted enjoyment (the D113
  tolerance, about £4). The first version (commit 3205091) also took Quiet visits as breaks; its result is kept in
  `validation/planner-experiments/report.md`.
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

KNOWN = frozenset({"anchor", "anchor_soft", "coffee", "coffee_auto", "daylight", "det_search", "discovery_offer",
                   "extra_top", "fast_search", "fill_fix", "full_discovery", "history", "level_free", "loved_choice",
                   "loved_value", "history_heavy", "history_kinds", "history_similar", "meal_route", "recovery",
                   "rest_not_place", "travel_budget_v2", "travel_said", "travel_steep", "value_choice"})
# m404 (after Batch 22). Off by default.
# - `rest_not_place`: a seated rest (a card with the feeling word "Resting"; today the Royal Festival Hall's foyers)
#   is not one of the cards a day is planned from. Abram's m384: "A rest stop is optional, never an attraction, never
#   compared with one as a weak attraction." Today's planner scores it like any card, and with nothing against it
#   (free, calm, indoors) it was planned for 87 of 160 panel travellers, who rated it 2.6 of 5. With the experiment
#   it is not a place, not an extra, not a rain backup, and no meal is planned "near" it. It stays when asked for by
#   name (the must-do, a must-go), when it is a place they loved, and when a plan being changed holds it or a meal
#   near it (`keep`, which is also how `recovery` plans its break). It does not decide when a break is due: that is
#   `recovery`'s and the coffee stop's question, which no measurement has yet answered well (m377, m381). On every
#   path that plans a day (a trip day, a single day, a swap), never for the blind Test B pair. Beside `value_choice`
#   that rule's own rest-free try finds nothing to do.
# m403 (Batch 22; Batch 18's finding, section 1.3: a trip day was chosen by the fewest "minutes wrong", never by what
# the day is worth to the person, and that explained 73% of the value travellers lost). Both off by default.
# - `value_choice`: a stretch's tries (the places asked for, then up to the day feel's extra places) are compared by
#   the person's own value: each place's appeal over the bar an extra place must clear, plus their own weight on a
#   fuller day, plus what the day's meals add (a "near X" lunch nothing, a dinner its bonus, a named food card the
#   person's own liking for it: the values the solver ranks one meal against another by; a meal's value doesn't move
#   with the bar, so at a higher bar a dinner counts for more against an extra place), less every journey in full.
#   The try kept is the one that holds the most of the places they asked for and, among those, is worth the most
#   (`better_day`). A place is a main place: a meal, their own time, a coffee and a seated rest are not (the gate's
#   G2a), so where the day as asked spends a stop on a rest, a try with one stop more that holds every place asked
#   for is kept instead, when there is one: a Relaxed day has no tries with more stops, and a try can be refused
#   for a journey out of proportion or for what later days need. Where a try spent a stop on a rest and no try
#   holds the places asked for, the day as asked is planned once more with the seated rests left out (never a rest
#   they asked for by name), and kept if it holds more of them: so a Relaxed day changes too, where a rest had
#   taken one of its places. On a try with extra places the solver is paid no
#   per-place bonus, so the tries themselves change too, not only the choice between them: the bonus only made the
#   solver add places the choice would then refuse. The bar is a chance of Good, by day feel (EXTRA_BAR_P; BRAIN_EXTRA_BAR_P
#   for a sweep): 0.65 is today's "strong match", 0.5 the floor, and never below the floor. It is Abram's to set.
#   For someone who dislikes packed days the bar in force is higher than the one named (their own weight comes off
#   each place in the choice). The solver's own rule is m335's count, unchanged: a day with extra places holds at
#   most as many places under the named bar as the number asked for. So the place a fuller day adds is not
#   necessarily over the bar; the day holds at least as many places over it as it has places beyond those asked.
#   A first version priced free time by the hour; the review found that paid a place for being long, so the bar is
#   per place. Steps after the choice still judge by minutes: the re-plan that removes a crossing back (m353; under
#   this experiment it never leaves fewer than the places asked for, though it may drop an extra place and lower
#   the day's worth, and it logs the places and worth before and after), the recovery break and the coffee stop
#   (other experiments), and the adaptive search when it is on. So the day delivered can differ from the try chosen.
#   Those three do not check the places asked for: `recovery` puts its break in the place of a stop by its own
#   rule (RECOVERY_EXTRA_SLOT), so named together with this experiment a day can still come out a place short.
#   Not measured together here.
# - `extra_top`: an extra place must also be among the person's own best EXTRA_TOP cards. Written for `level_free`,
#   which lets more cards over the bar (the places it added were ordinary ones, Batch 21). The two may be named
#   together: the bar and the best-cards rule both apply.
# m401 (Batch 21, the person × place model; all off by default, production unchanged):
# - `loved_value` (m396's experiment, now built): each place the person answered about gets its own bounded effect,
#   a bounded share of what their shared weights left unexplained, so a loved place counts as that place and not
#   only as its tags (preference.py). Its price is charged as before and, with this experiment named, every journey
#   to it in full (the older discount on a loved place's journey would count the same answer twice).
# - `level_free`: tastes are read against the average card, so answering generously or harshly no longer lifts or
#   sinks every card; it re-orders them (preference.py).
# - `loved_choice` (m396: "Don't convert Loved into Must-go"): a loved place is no longer the day's must-do or the
#   single-day plan's forced favourite; it is planned when its own value earns its place. A place the traveller
#   explicitly asked for (must-go) is unchanged.
# m401 (the evaluation's search, m396 "controlled search limits"): `det_search` ends each search on a count of
# solutions (DET_SOLUTIONS_PER_S per second of the usual limit) instead of the clock, so the same request gives
# the same plan on any machine and under any load. For evaluation; production's wall-clock limit is unchanged.
# m401 `fill_fix`: two defects in filling a day (planner.plan_day): meal and coffee slots were counted as places when
# deciding whether too few cards clear the floor, and when no retry reached the asked number the last retry's plan was
# returned rather than the best one.
# m387 (Abram, Batch 18: approved): `meal_route` (the whole sequence checked for a return, meals included) and
# `travel_said` (a day over its travel target says so, and why) are now the planner's normal behaviour, always on.
# Their names stay accepted here as harmless no-ops, so older scripts and settings that name them still run.
APPROVED = frozenset({"meal_route", "travel_said"})
# m387 `travel_budget_v2` (Batch 18, off by default): every journey counts in full for the person's pace, a loved
# place's too (its value is in its predicted enjoyment), and a journey to a place the traveller explicitly asked for (a
# must-go) is the soft target's accepted exception, explained. `travel_steep` (with it): past the target plus 20 min,
# each other minute of travel costs much more (planner.STEEP_OVER_COST), in the solver and in the choice between a
# stretch's tries, so the day depends less on how deep the search went. The traveller's own hard maximum
# (`travel_max_min`) is enforced whether or not either is on.
# m385 `fast_search` (Batch 17, the solver): the day's model unchanged, handed to OR-Tools in the form its own filters
# check (journey and cost values as matrices, "at most k of these" rules as capacity dimensions, "never straight after"
# rules as removed arcs) instead of Python callbacks and solver constraints. Same rules, same costs; the search reaches
# a first solution in ~0.01 s instead of ~0.45 s, so the 1 s limit is spent improving the day
# (validation/planner-experiments/solver-b17.md).
# m382 (Abram, Batch 16: "Approve the new history version behind a flag, retaining the previous implementation as a
# rollback option"): the two-level history model as one flag, and the earlier version kept whole as its rollback.
# - history_v2: a cap of three for a stated history interest, four different experiences on a requested history-heavy
#   day, near-copies one a day (data/history_similar.yaml); the 14 broad kinds are descriptive only.
# - history_v1: the same, but at most one of each broad kind a day (data/history_kinds.yaml, the 11 kinds).
# m392 (Abram, Batch 19: "Use fast_search and travel_budget_v2 together as the preferred development configuration.
# Keep both controlled by explicit feature flags. Do not enable them in production"): `dev_candidate` names the two
# together, each still its own flag; nothing is on unless named in BRAIN_PLANNER_EXPERIMENTS, which production never
# sets. `travel_steep` is not part of it (rejected).
# m403: `value_choice`'s bar: the chance of Good an extra place needs, by day feel, to be worth adding rather than
# leaving the time free. Both start at 0.65, today's "strong match" line (m333), so at the default the bar itself
# doesn't move: what changes is the choice between the tries and the bonus they are no longer paid. The sweep in
# report-b22.md shows what a lower or higher bar does. A Relaxed day has no extra places, so it has no bar. Never
# below 0.5: an extra place under the floor is a weaker recommendation (m374).
EXTRA_BAR_P = {"relaxed": 0.65, "balanced": 0.65, "full": 0.65}
EXTRA_BAR_MIN, EXTRA_BAR_MAX = 0.5, 0.95
# m403: `extra_top`'s number: a person with no answers has 13 of the 74 ready cards over the 0.65 bar
EXTRA_TOP = 13


def worth_more(new: float | None, best: float | None) -> bool:
    """m403 (`value_choice`): is a day worth more to the person than the best so far? A tie keeps the earlier try,
    which holds fewer places."""
    return new is not None and (best is None or new > best + 1e-9)


def better_day(new_places: int, new_value: float | None, best_places: int, best_value: float | None,
               need: int) -> bool:
    """m403 (`value_choice`): does a try replace the best day so far? `need` is the number of places they asked
    for, and a day's places are its main places: a meal, their own time, a coffee and a seated rest are not. A day
    short of `need` never replaces one that holds more of it, whatever it is worth: the places a traveller asked
    for are never reduced, and a day that holds more of them replaces one that holds fewer. Between days that hold
    as much of it, the one worth more to the person wins. Places beyond `need` count only through what they are
    worth, so the result doesn't depend on the order of the tries."""
    new_held, best_held = min(new_places, need), min(best_places, need)
    if new_held != best_held:
        return new_held > best_held
    return worth_more(new_value, best_value)


def holds_the_places(new_places: int, best_places: int, need: int) -> bool:
    """m403 (`value_choice`): a day re-planned after the choice (the crossing-back fix, which judges by minutes)
    must hold as many of the places asked for as the day chosen. A try with extra places has no minimum, so its
    re-plan could come back shorter."""
    return min(new_places, need) >= min(best_places, need)

# m401: `det_search`'s budget: 400 solutions for each second of the usual limit (so the half-time tries get 200). At
# 400, 93% of the gate's solves are no worse than the 1 s wall-clock search and the mean gap is nil, in about the same
# time; 1000 reaches 100% at three times the time (validation/planner-experiments/search-budget-b21.md).
DET_SOLUTIONS_PER_S = 400.0

BUNDLES = {"history_v2": frozenset({"history", "history_heavy", "history_similar"}),
           "history_v1": frozenset({"history", "history_heavy", "history_kinds"}),
           "dev_candidate": frozenset({"fast_search", "travel_budget_v2"})}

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


ANCHOR_FREE_KM = 1.5     # anchor_soft: no cost within this of the anchor
ANCHOR_PER_KM = 0.25     # then this much utility per km (a strong match 3 km away still competes)
ANCHOR_MAX = 1.0         # and never more than this


def anchor_penalty(pool: list, anchor, start, travel) -> tuple[dict[str, float] | None, dict]:
    """The soft anchor (m376, after the hard anchor's first measurement emptied days): every place stays, but each km
    beyond ANCHOR_FREE_KM from the loved place costs ANCHOR_PER_KM of utility, at most ANCHOR_MAX."""
    p = anchor.start()
    if p is None or start is None:
        return None, {"anchored": False, "why": "no location"}
    mins = travel.minutes(start, p)
    if mins <= ANCHOR_MIN:
        return None, {"anchored": False, "why": f"{mins:.0f} min from the start"}
    pen = {}
    for m in pool:
        q = m.start()
        if q is not None and m.id != anchor.id:
            pen[m.id] = min(ANCHOR_MAX, ANCHOR_PER_KM * max(0.0, _km(p, q) - ANCHOR_FREE_KM))
    return pen, {"anchored": True, "from_start_min": round(mins), "penalised": sum(1 for v in pen.values() if v > 0)}


# ---- history --------------------------------------------------------------------------------------------------------
HISTORY_DEFAULT, HISTORY_STRONG, HISTORY_DAY = 2, 3, 4


def history_groups(path=None) -> dict[str, str]:
    """`history_kinds`: card → "history:<kind>" from data/history_kinds.yaml (at most one of a kind a day)."""
    import yaml
    from .config import DATA_DIR
    with open(path or DATA_DIR / "history_kinds.yaml", encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return {card: f"history:{kind}" for kind, cards in (d.get("kinds") or {}).items() for card in cards}


def history_broad_kinds(path=None) -> dict[str, str]:
    """m382: card → its broad kind of history experience (14 kinds, data/history_similar.yaml `broad`). Descriptive:
    reported for variety, never a rule."""
    import yaml
    from .config import DATA_DIR
    with open(path or DATA_DIR / "history_similar.yaml", encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return {card: kind for kind, cards in (d.get("broad") or {}).items() for card in cards}


def history_similar_groups(path=None) -> dict[str, str]:
    """m380 `history_similar`: card → "similar:<group>" from data/history_similar.yaml (near-copies only)."""
    import yaml
    from .config import DATA_DIR
    with open(path or DATA_DIR / "history_similar.yaml", encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return {card: f"similar:{g}" for g, cards in (d.get("similar") or {}).items() for card in cards}


def history_cap(profile: Mapping | None, history_day: bool = False) -> int:
    """Two by default (D127); three for a stated history-and-culture interest; four only on request."""
    if history_day:
        return HISTORY_DAY
    fields = set((profile or {}).get("fields") or [])
    return HISTORY_STRONG if "history_culture" in fields else HISTORY_DEFAULT


# ---- recovery -------------------------------------------------------------------------------------------------------
BREAK_MIN = 20                       # a break is at least this long (the London gate's own measure)
REST_WORDS = ("Resting", "Calm")   # batch 13 only; m378 reads breaks.py (a seated rest, never a walk or a visit)
RECOVERY_LOSS_MAX = 0.1              # D113's tolerance (dayplan.NUDGE_CAP): 0.1 utility ≈ £4
RECOVERY_TRIES = 3
RECOVERY_EXTRA_SLOT = False          # m380 (probe): try the break as an extra stop, not in place of a place asked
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
    """The day's runs of continuous activity, in minutes: visits plus the walking between them. A run ends only at a
    scheduled break (brain/breaks.py, m378: a seated meal, café or rest, or the person's own time). A seated journey
    and waiting neither add to a run nor end it. `by_id` and `feel_word` are kept for the callers' signature."""
    from . import breaks
    runs, run = [], 0
    for st in stops:
        stay = _m(st["depart"]) - _m(st["arrive"])
        if breaks.is_break(k := breaks.classify(st)) or k == "own time":   # m380: own time interrupts, not recovery
            runs.append(run)
            run = 0
            continue
        if run and st.get("travel_mode") in (None, "walk"):
            run += int(st.get("travel_min") or 0)
        run += stay
    runs.append(run)
    return [r for r in runs if r > 0]


def break_candidates(pool: list, used: set[str], feel_word) -> list:
    """Places that schedule a seated rest or a café break (data/breaks.yaml, m378): never a visit or a walk."""
    from . import breaks
    seated = breaks.seated_cards()
    return [m for m in pool if m.id not in used and seated.get(m.id) in ("seated rest", "café")]


# m396 (Abram, Batch 20: "Approve dev_candidate as the default development configuration, while retaining the previous
# planner as a rollback option… This does not authorise production deployment"): the evaluation scripts (the London
# gate, the bench) plan with DEV_DEFAULT when no experiment is named; `legacy` names the previous planner (no planner
# experiment) for rollback comparisons. The server reads only BRAIN_PLANNER_EXPERIMENTS, which production never sets,
# so production is unchanged.
DEV_DEFAULT = "dev_candidate"
LEGACY = "legacy"


def development(raw: str | None) -> frozenset[str]:
    """The evaluation scripts' planner: DEV_DEFAULT when nothing is named, none for `legacy`, else as named."""
    return parse(DEV_DEFAULT if raw is None or not raw.strip() else raw)


def parse(raw: str | None) -> frozenset[str]:
    names = {x.strip().lower() for x in (raw or "").split(",") if x.strip()}
    if LEGACY in names:   # m396: the previous planner, for rollback; never mixed with experiments
        if names != {LEGACY}:
            raise ValueError("legacy is the previous planner on its own: name no experiment with it")
        return frozenset()
    unknown = names - KNOWN - set(BUNDLES)
    if unknown:
        raise ValueError(f"unknown planner experiments: {sorted(unknown)} (known: {sorted(KNOWN | set(BUNDLES))})")
    out = set(names - set(BUNDLES))
    for b in names & set(BUNDLES):
        out |= BUNDLES[b]
    if "travel_steep" in out and "travel_budget_v2" not in out:   # m387: a part of v2, never on its own
        raise ValueError("travel_steep is part of travel_budget_v2: name both")
    if {"history_kinds", "history_similar"} <= out:   # m382: one history version at a time, never a silent mix
        raise ValueError("history_kinds (history_v1) and history_similar (history_v2) are two versions of one rule: "
                         "name one")
    return frozenset(out)
