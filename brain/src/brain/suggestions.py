"""m399 (Abram, Batch 20): optional discoveries, computed AFTER a day's plan is final (experiment `discovery_offer`).

The redesign, in his words: a suggestion must not change the planned itinerary, and the core candidate pool is never
widened. So this module never takes part in building a day. It is handed the finished stops, copies them, and returns
a list of suggestions: genuine visitor experiences that are not in the plan, good-discovery or better by the match
engine, open that date at a time that fits, within the budget left, and suitable for the party (the match engine's
restrictions). For each it works out the best way to fit it into the day as planned (between two stops or at the end),
what that costs in journey and money, and what it would move or push later. It chooses nothing for the traveller:
accepting one is a fresh itinerary calculation (`POST /v1/me/trips/days/accept`).

(The older m393/m394 helpers in dayplan.py judged discoveries inside the day's construction; this module doesn't use
them. `is_visitor_experience` is copied here as the one definition this design relies on.)
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from .moments import Moment, Point

# what is not a visitor experience: a restaurant, café, bakery or other food stop, transport, a toilet, a rest, or a
# meal or coffee slot
NON_EXPERIENCE_KINDS = frozenset({"restaurant", "cafe", "bakery", "food_street", "toilet", "transport", "station"})
NON_EXPERIENCE_SLOTS = ("lunch@", "dinner@", "coffee@", "mine")

SUGGEST_CLASSES = ("must_go", "strong_match", "good_discovery")   # good discovery or better
LIMIT = 3                  # at most this many suggestions on a day
ADDED_JOURNEY_MAX = 20     # minutes a suggestion may add to the day's journeys (GUESS: no artificial travel)
WAIT_MAX = 15              # minutes a suggestion may wait for its venue to open
MOVED_MIN = 10             # a planned stop that now starts at least this much later has moved
MEAL_SHIFT_MAX = 30        # a meal slot is never pushed more than this
FARE_GBP = 2.8             # GUESS (dayplan.TUBE_FARE_GBP's order): one fare for a leg that is not a walk
WALK_MAX_MIN = 12          # a leg this short or shorter is walked, as the planner does

EARLY_END_LINE = ("We've found no additional strong matches that fit the remaining time and your travel "
                  "preferences.")
OFFER_LINE = "Here is an optional nearby discovery you could consider."


def is_visitor_experience(moment: Moment | None, kind: str | None = None, key: str | None = None) -> bool:
    """A genuine visitor experience, from the card's own fields and the catalogue kind. Not: a restaurant, café,
    bakery or other food stop (the catalogue kind, a meal card, or a card priced as food), a meal or coffee slot
    ("lunch@", "dinner@", "coffee@", "<card>#lunch", "<card>#dinner"), transport or a toilet, or a rest (the feeling
    word "Resting", or a park break). A walk, market, view or ride is one."""
    key = key or (moment.id if moment is not None else "")
    if key.startswith(NON_EXPERIENCE_SLOTS) or key.endswith(("#lunch", "#dinner")):
        return False
    if kind in NON_EXPERIENCE_KINDS:
        return False
    if moment is None:
        return True
    if moment.meal or moment.cost_kind == "food" or (moment.feel_word or "") == "Resting":
        return False
    return "park_break" not in moment.id


def _base(mid: str) -> str:
    return str(mid).split("#")[0]


def _m(hhmm: str) -> int:
    h, m = str(hhmm).split(":")
    return int(h) * 60 + int(m)


def _hhmm(mins: int) -> str:
    return f"{mins // 60:02d}:{mins % 60:02d}"


def _is_meal(st: Mapping) -> bool:
    k = str(st.get("key") or st["moment_id"])
    return k.startswith(("lunch@", "dinner@")) or k.endswith(("#lunch", "#dinner"))


@dataclass(frozen=True)
class Fit:
    """What one candidate would do to the day as planned, at its best place in it."""
    after: str | None        # the planned stop it follows (a stop's key), or None at the start of the day
    added_journey_min: int
    wait_min: int
    start_min: int
    end_min: int
    moved: tuple[str, ...]   # planned stops that now start 10 min or more later
    ends_later_min: int
    new_end_min: int
    fare_gbp: float          # the added fares, by the planner's own flat fare per leg that isn't a walk
    legs: tuple[int, int]    # journey in and out of it (out is 0 at the end of the day)


def _pin(st: Mapping) -> Point | None:
    pin = st.get("pin")
    return Point(**pin) if pin else None


def _leg(view, a: Point, b: Point) -> int:
    return int(round(view.minutes(a, b)))


def _fare(minutes: int) -> float:
    return 0.0 if minutes <= WALK_MAX_MIN else FARE_GBP


def best_fit(stops: list[dict], m: Moment, *, view, start: Point, start_min: int, end_min: int,
             cards: Mapping[str, Moment], weekday: str | None, date: str | None) -> Fit | None:
    """The best place for card `m` in the finished day, tried between each pair of stops and at the end. A place is
    feasible when the card is open for its whole stay, it waits at most WAIT_MAX, the later stops can still be done
    (each inside its own opening hours, a meal not moved more than MEAL_SHIFT_MAX, the day not past `end_min`), and
    it adds at most ADDED_JOURNEY_MAX minutes of journey. The best has the least added journey, then the least
    lateness, then the fewest moved stops. The stops are only read."""
    a_pt, b_pt = m.start(), m.end()
    dur = int(round(m.duration_min() or 0))
    if a_pt is None or b_pt is None or dur <= 0:
        return None
    wins = m.windows(weekday, date)
    n = len(stops)
    best: tuple | None = None
    for k in range(-1, n):   # after stop k (-1: the first thing in the day)
        prev = stops[k] if k >= 0 else None
        if k >= 0 and prev.get("pin") is None:
            continue
        here = _pin(prev) if prev else start
        t_prev = _m(prev["depart"]) if prev else start_min
        if k + 1 < n and (stops[k + 1].get("pin") is None and stops[k + 1].get("travel_min") is None):
            continue
        nxt = stops[k + 1] if k + 1 < n else None
        leg_in = _leg(view, here, a_pt)
        arrive = t_prev + leg_in
        # open for the whole stay, waiting at most WAIT_MAX for it to open
        begin = None
        for lo, hi in (wins or [(0, 24 * 60)]):
            s0 = max(arrive, lo)
            if s0 + dur <= hi and s0 - arrive <= WAIT_MAX:
                begin = s0
                break
        if begin is None:
            continue
        done = begin + dur
        added, fare = leg_in, _fare(leg_in)
        leg_out = 0
        moved: list[str] = []
        t = done
        ok = True
        if nxt is not None:
            old_leg = int(nxt.get("travel_min") or 0)
            npin = _pin(nxt)
            leg_out = _leg(view, b_pt, npin) if npin is not None else old_leg
            added = leg_in + leg_out - old_leg
            fare = _fare(leg_in) + _fare(leg_out) - _fare(old_leg)
            # carry the lateness down the day; each later stop keeps its stay
            prev_depart, travel = done, leg_out
            for j in range(k + 1, n):
                st = stops[j]
                stay = _m(st["depart"]) - _m(st["arrive"])
                arr = max(_m(st["arrive"]), prev_depart + travel)
                dep = arr + stay
                if arr - _m(st["arrive"]) >= MOVED_MIN:
                    moved.append(str(st.get("key") or st["moment_id"]))
                if _is_meal(st) and arr - _m(st["arrive"]) > MEAL_SHIFT_MAX:
                    ok = False
                    break
                card = cards.get(_base(st["moment_id"]))
                if card is not None and st.get("rateable") and "#" not in str(st.get("key") or ""):
                    ws = card.windows(weekday, date)
                    if ws and not any(lo <= arr and dep <= hi for lo, hi in ws):
                        ok = False
                        break
                prev_depart = dep
                travel = int(stops[j + 1].get("travel_min") or 0) if j + 1 < n else 0
            t = prev_depart
        if not ok or t > end_min or added > ADDED_JOURNEY_MAX or added < 0:
            continue
        old_end = max((_m(st["depart"]) for st in stops), default=start_min)
        fit = Fit(after=(str(prev.get("key") or prev["moment_id"]) if prev else None), added_journey_min=added,
                  wait_min=begin - arrive, start_min=begin, end_min=done, moved=tuple(moved),
                  ends_later_min=max(0, t - old_end), new_end_min=t, fare_gbp=round(max(0.0, fare), 2),
                  legs=(leg_in, leg_out))
        rank = (fit.added_journey_min, fit.ends_later_min, len(fit.moved), fit.wait_min)
        if best is None or rank < best[0]:
            best = (rank, fit)
    return best[1] if best else None


def _why(res, m: Moment) -> str:
    """Why it is suggested, from the traveller's own answers where the match engine has them."""
    if getattr(res, "reason", None):
        return res.reason
    pos = [p["label"].lower() for p in (getattr(res, "positives", None) or [])[:2]]
    if pos:
        return "It leans on " + " and ".join(pos) + ", which your answers point to."
    return "It fits the answers you gave, though less closely than your planned places."


def suggest(stops: list[dict], *, pool: list[Moment], planned: set[str], used: set[str], exclude: set[str],
            cards: Mapping[str, Moment], kinds: Mapping[str, str], classify: Callable[[Moment], object],
            utility: Callable[[Moment], float], p_good: Callable[[float], float], view, start: Point,
            start_time: str, end_time: str, weekday: str | None, date: str | None, budget_gbp: float | None,
            variant_taken: Callable[[Moment], bool] = lambda m: False, limit: int = LIMIT) -> list[dict]:
    """The day's optional discoveries, best first (at most `limit`). `classify(card)` is the match engine's judgement
    (`.cls`, `.restrictions`, `.reason`, `.positives`); `utility(card)` the person's own predicted enjoyment;
    `p_good(u)` the chance of Good or better for it. `stops` is never changed (a copy is searched)."""
    day = copy.deepcopy(stops)
    if not day or not any(st.get("rateable") for st in day):
        return []
    spent = sum(float(st.get("cost_gbp") or 0) for st in day)
    left = None if budget_gbp is None else budget_gbp - spent
    s0, e0 = _m(start_time), _m(end_time)
    out: list[tuple[float, dict]] = []
    for m in pool:
        if m.id in planned or m.id in used or m.id in exclude or variant_taken(m):
            continue
        if not is_visitor_experience(m, kinds.get(m.id)):
            continue
        if not (m.plannable() and m.open_on(weekday, date)):
            continue
        res = classify(m)
        if res.cls not in SUGGEST_CLASSES or res.restrictions:
            continue
        cost = float(m.cost_gbp or 0)
        if left is not None and cost > left:
            continue
        fit = best_fit(day, m, view=view, start=start, start_min=s0, end_min=e0, cards=cards, weekday=weekday,
                       date=date)
        if fit is None:
            continue
        u = float(utility(m))
        pg = float(p_good(u))
        titles = {str(st.get("key") or st["moment_id"]): st.get("title") for st in day}
        out.append((u, {
            "moment_id": m.id, "title": m.display_title(), "label": "Something to discover",
            "fit": res.cls, "p_good": round(pg, 3), "enjoyment": round(u, 3),
            "added_journey_min": fit.added_journey_min,
            "added_cost_gbp": round(cost + fit.fare_gbp, 2), "entry_gbp": round(cost, 2),
            "fare_gbp": fit.fare_gbp,
            "fits": ("end of the day" if fit.after == (str(day[-1].get("key") or day[-1]["moment_id"]))
                     else "start of the day" if fit.after is None
                     else f"after {titles.get(fit.after) or fit.after}"),
            "from": _hhmm(fit.start_min), "to": _hhmm(fit.end_min),
            "effect_on_day": {"dropped": [], "moved": [_base(x) for x in fit.moved],
                              "ends_later_min": fit.ends_later_min, "ends_at": _hhmm(fit.new_end_min)},
            "why_suggested": _why(res, m),
            "if_chosen": ("Choosing it plans the day again with it in; ODYS then shows what moves, what leaves and "
                          "when the day ends."),
        }))
    out.sort(key=lambda r: (-r[0], r[1]["added_journey_min"]))
    res_ = []
    for _, d in out[:limit]:
        moves = len(d["effect_on_day"]["moved"])
        d["text"] = (f"{d['title']}: something to discover if you'd like a fuller day. {d['why_suggested']} "
                     f"It would add about {d['added_journey_min']} min of travel and £{d['added_cost_gbp']:.0f}"
                     + (f", move {moves} planned stop{'s' if moves != 1 else ''}" if moves else "")
                     + (f" and end the day {d['effect_on_day']['ends_later_min']} min later"
                        if d["effect_on_day"]["ends_later_min"] else "") + ".")
        res_.append(d)
    return res_
