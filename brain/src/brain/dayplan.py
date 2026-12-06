"""The day planner behind every plan a person gets: the Test B plans (`brain.testb`) and the app (`brain.api`).

One engine, so the app plans exactly as Test B did (D107):
- the person's utility for each ready card, S = x·(b_population + δ_person);
- one lunch stop when the day spans midday (D102), buffers after each leg (D100);
- longer stays for a relaxed person (D102); cards at places they didn't enjoy are never planned (D100);
- with `familiar`, one place they loved plus new places (D100; off for the real Test B, on in the app, D103);
- rain swaps that respect their weights (D102); "Best" lines only when the stop's time matches (D100, D105);
- participant-facing wording: travel legs, approach, costs (D100–D102).
"""

from __future__ import annotations

import math
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

import yaml

from .aspiration import AspirationMap
from .features import Conditions, moment_features
from .moments import Moment, Point
from .personal import DeltaPosterior
from .planner import (PACE_TRAVEL, PACE_TRAVEL_BUDGET, STEEP_AFTER, STEEP_OVER_COST, TRAVEL_OVER_COST, Candidate, DayPlan, LegWeights, candidate_for, extend_dwell, fits_day, hhmm, parse_hhmm,
                      plan_day, spread_to_end)
from .population import PopulationModel
from .scoring import contributions, named_weights, value_gbp
from .travel import LondonEstimate


# ---- inputs -------------------------------------------------------------------------

def load_swipe_items(path: Path) -> dict[int, Moment]:
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    out = {}
    for num, it in d["items"].items():
        out[int(num)] = Moment.model_validate({
            "id": it.get("moment_id") or f"swipe_{int(num):02d}", "title": it["name"],
            "place": {"name": it["name"]}, "features": {"place": it["place"], "moment": it["moment"]},
            "cost_gbp": it.get("cost_gbp"), "source": "swipe-item"})
    return out


# m326 (the London gate; Abram's acceptance tests, 24 Nov): a day may end at most this early, and no wait longer than
# FREE_TIME_MIN is left unexplained
EARLY_MAX_MIN = 45
FREE_TIME_MIN = 20


def _hm(n: int) -> str:
    h, m = divmod(int(n), 60)
    return f"{h} hr {m} min" if h and m else f"{h} hr" if h else f"{m} min"


def say(st: dict, text: str, first: bool = False) -> None:
    """m349: a sentence for the person about this stop (free time, a later start, an estimate, no dinner). It goes on
    the stop's text lines (the blind pair's format, which shows only those) and on `notes`, which the apps show under
    the stop on the day; before the journey audit's fix the day view never showed it. In place."""
    for field in ("lines", "notes"):
        cur = list(st.get(field) or [])
        st[field] = [text] + cur if first else cur + [text]


def state_free_time(stops: list[dict], day_start: str, by_id: Mapping[str, Moment] | None = None,
                    day_end: str | None = None, weekday: str | None = None, date: str | None = None) -> None:
    """m326 (G1, G2): a wait before a stop (the planner waits for its best time or its opening) first becomes a longer
    stay at the place before it, up to the top of that card's own time range (`dwell_targets`) and within its times to
    go; so does the end of the day, after the last stop. What's still over FREE_TIME_MIN is said as the next stop's
    first line, as time to yourself near where you are, never an unexplained gap. In place."""
    by_id = by_id or {}

    def stretch(st: dict, room: int) -> int:
        m = by_id.get(_base(st["moment_id"]))
        if m is None or room <= 0 or st.get("lunch") or str(st["moment_id"]).startswith(("lunch@", "dinner@", "mine")):
            return 0
        a, d = parse_hhmm(st["arrive"]), parse_hhmm(st["depart"])
        top = dwell_targets(by_id, [m.id])[m.id]
        close = max((hi for lo, hi in m.windows(weekday, date) if lo <= a <= hi), default=d)
        extra = max(0, min(room, top - (d - a), close - d))
        if extra:
            st["depart"] = hhmm(d + extra)
        return extra

    prev, prev_end, prev_name = None, parse_hhmm(day_start), None
    for st in stops:
        arrive, travel = parse_hhmm(st["arrive"]), int(st.get("travel_min") or 0)
        idle = arrive - travel - prev_end
        if prev is not None and idle > 0:
            idle -= stretch(prev, idle)
        if idle > FREE_TIME_MIN and prev is None:
            # m331: before the first stop it's a later start, not a wait: the planner begins when the first place
            # is ready (an opening, or the day's shape)
            say(st, f"A gentle start: your first stop is at {st['arrive']}, so the time before it is yours.", first=True)
            st["free_before_min"], st["free_before_kind"] = idle, "start"
        elif idle > FREE_TIME_MIN:
            where = f" near {prev_name}" if prev_name else ""
            line = (f"Free time first: about {_hm(idle)} to yourself{where}. Linger, or find a coffee, then head here "
                    f"for {st['arrive']}.")
            say(st, line, first=True)
            st["free_before_min"], st["free_before_kind"] = idle, "wait"
        prev, prev_end = st, parse_hhmm(st["depart"])
        # m345: where they are, by the place's own name ("the Royal Festival Hall"), never a stop's whole title
        # pasted into the sentence ("near A rest in the Royal Festival Hall's free foyers")
        card = by_id.get(_base(str(st.get("moment_id") or "")))
        prev_name = st.get("end_name") or (re.split(r"[,:(]", card.place.name)[0].strip() if card else
                                           _short_title(st.get("title") or ""))
    if prev is not None and day_end:   # the end of the day: a longer last stay, within its times
        stretch(prev, parse_hhmm(day_end) - prev_end)


def free_after(stops: list[dict], day_end: str | None, by_id: Mapping[str, Moment] | None = None,
               weekday: str | None = None, date: str | None = None, day_feel: str | None = None) -> dict | None:
    """m346 (Abram, 24 Nov, G2c: "Is remaining time clearly disclosed and genuinely useful?"; "Free time is clearly
    presented without making the traveller feel that something is missing"): the time left after the last stop, when
    it's more than EARLY_MAX_MIN, said as the person's own, with the one thing the plan knows they can do with it: stay
    on where they are, while it's open. A relaxed day says it's the day they asked for; a fuller one says why nothing
    was added. Never a reason the planner didn't have."""
    if not stops or not day_end:
        return None
    last = stops[-1]
    if str(last.get("moment_id") or "").startswith("mine"):
        return None                     # the person's own plans end the day
    start, end = parse_hhmm(last["depart"]), parse_hhmm(day_end)
    if end - start <= EARLY_MAX_MIN:
        return None
    free = end - start
    card = (by_id or {}).get(_base(str(last.get("moment_id") or "")))
    name = (re.split(r"[,:(]", card.place.name)[0].strip() if card else None)
    stay_on = None
    # m352 (review): never "open until" for a public street, a bridge or a place open all day and night
    always = card is not None and re.search(r"always open|24 hours", card.best_time.hours or "", re.I)
    if card is not None and not always:
        arrive = parse_hhmm(last["arrive"])
        close = max((hi for lo, hi in card.windows(weekday, date) if lo <= arrive <= hi), default=start)
        if close - start >= 20:
            # m355 (a review of d6c6ab6: "Tate Modern is open until 17:00" was the traveller's end, not the gallery's
            # 18:00): the place's own closing time
            stay_on = f"{name} is open until {hhmm(close)} if you'd like to stay on."
    head = (f"A relaxed day, as you asked: the rest of it is yours from {last['depart']}"
            if day_feel == "relaxed" else
            f"The rest of the day is yours from {last['depart']}")
    text = f"{head}, about {_hm(free)} until {day_end}."
    if day_feel != "relaxed":
        text += " It's kept free rather than filled with a place that suits you less."
    if stay_on:
        text += " " + stay_on
    return {"from": last["depart"], "until": day_end, "min": free, "text": text, "stay_on": bool(stay_on)}


BACK_NEAR_KM, BACK_AWAY_KM = 0.6, 3.0   # m353: back within 600 m of a place left earlier, after going over 3 km away


def backtracks(stops: list[dict], loved: set[str] | frozenset[str] = frozenset(), meals: bool = False) -> list[str]:
    """m353 (Abram, 25 Nov: "repeated crossings"): the stops that come back within BACK_NEAR_KM of a place the day left
    earlier, after going more than BACK_AWAY_KM away (a crossing of London twice). Never a place they loved, a meal
    or their own time, which are worth the return.

    m384 (`meal_route` experiment; Abram: "Fix the route validation so that the complete sequence includes …
    lunch, dinner"): with `meals`, a lunch, dinner or coffee stop is checked like any other, so a dinner that takes
    the day back to where it was is caught. A meal or café the traveller chose themselves (a loved card) still never
    counts, nor does their own time. A slot comes back as its own id ("dinner@m_x", "m_x#dinner") so the day can be
    re-planned without that slot; a place comes back as its card."""
    def km(a, b):
        dy, dx = (a["lat"] - b["lat"]) * 111.2, (a["lon"] - b["lon"]) * 111.2 * math.cos(math.radians(a["lat"]))
        return math.hypot(dx, dy)
    out = []
    pins = [st.get("pin") for st in stops]
    for j, st in enumerate(stops):
        mid = str(st.get("moment_id") or "")
        key = str(st.get("key") or mid)
        slot = mid.startswith(("lunch@", "dinner@", "coffee@")) or key.endswith(("#lunch", "#dinner"))
        if not pins[j] or _base(mid) in loved or mid.startswith("mine") or (slot and not meals):
            continue
        for i in range(j - 1):
            if pins[i] and km(pins[i], pins[j]) < BACK_NEAR_KM and max(
                    (km(pins[i], pins[k]) for k in range(i + 1, j) if pins[k]), default=0) > BACK_AWAY_KM:
                out.append(key if slot else _base(mid))
                break
    return out


def party_cost(stops: list[dict], by_id: Mapping[str, Moment], adults: int, children: int) -> dict:
    """m353: what a day costs a party: each place at its adult price for the adults and its children's price for the
    children (free places are free for all), meals and fares per person. Where a card doesn't give a children's price
    the adult one is used and the place is named, so the total is never lower than the real one."""
    total, unknown = 0.0, []
    for st in stops:
        c = float(st.get("cost_gbp") or 0)
        m = by_id.get(_base(str(st.get("moment_id") or "")))
        child = c if c == 0 else (m.child_cost_gbp if m is not None and m.child_cost_gbp is not None and
                                  st.get("cost_kind") != "food" else None)
        if children and child is None and c > 0 and st.get("cost_kind") != "food":
            unknown.append(st.get("title") or st.get("moment_id"))
        total += c * adults + (c if child is None else child) * children
    fares = transport_gbp(stops)
    return {"total_gbp": round(total + fares * (adults + children), 2), "adults": adults, "children": children,
            "child_price_unknown": unknown, "fares_each_gbp": fares}


def party_breakdown(stops: list[dict], by_id: Mapping[str, Moment], adults: int, children: list[int],
                    adult_budgets: list[float | None] = (), group_budget: float | None = None) -> dict:
    """m356 (Abram, 25 Nov: budgets per person, with a group total): each traveller's estimated cost and the party's,
    with what's verified and what's estimated, how costs are split, and any budget a day goes over. Children pay a
    card's own children's price where its source gives one; otherwise the adult price, named. TfL's children's fares
    aren't verified, so children's fares are shown at the adult fare and said to be so (the total may be lower)."""
    fares = transport_gbp(stops)
    adult_cost, child_cost = {}, {}
    unknown, not_for = [], []
    for st in stops:
        c = float(st.get("cost_gbp") or 0)
        m = by_id.get(_base(str(st.get("moment_id") or "")))
        adult_cost[id(st)] = c
        food = st.get("cost_kind") == "food" or str(st.get("moment_id") or "").startswith(("lunch@", "dinner@"))
        known = c == 0 or (m is not None and m.child_cost_gbp is not None and not food)
        child_cost[id(st)] = c if c == 0 or food else (m.child_cost_gbp if known else c)
        if children and not known and not food:
            unknown.append(st.get("title") or st.get("moment_id"))
        min_age = (m.rules or {}).get("min_age") if m is not None else None
        if children and min_age and min(children) < min_age:
            not_for.append(f"{st.get('title')}: from age {min_age}")
    adult_day = round(sum(adult_cost.values()) + fares, 2)
    child_day = round(sum(child_cost.values()) + fares, 2)
    people = [{"label": f"Adult {i + 1}", "kind": "adult", "cost_gbp": adult_day,
               "budget_gbp": (adult_budgets[i] if i < len(adult_budgets) else None)} for i in range(adults)]
    people += [{"label": f"Child {i + 1} ({age})", "kind": "child", "cost_gbp": child_day, "budget_gbp": None}
               for i, age in enumerate(children)]
    for x in people:
        x["over_gbp"] = round(x["cost_gbp"] - x["budget_gbp"], 2) if x["budget_gbp"] is not None and \
            x["cost_gbp"] > x["budget_gbp"] + 0.5 else None
    total = round(sum(x["cost_gbp"] for x in people), 2)
    notes = ["Each person pays for their own tickets, food and fares: nothing in this day is shared, so nothing is "
             "split."]
    if unknown:
        notes.append("Children's prices aren't known for " + ", ".join(unknown) + ", so the adult price is used.")
    if children and fares:
        notes.append("Children's fares are shown at the adult fare: TfL's children's fares aren't checked yet, so the "
                     "real total may be lower.")
    over_group = round(total - group_budget, 2) if group_budget is not None and total > group_budget + 0.5 else None
    return {"travellers": people, "total_gbp": total, "group_budget_gbp": group_budget, "over_group_gbp": over_group,
            "verified": "Tickets: from each place's own page, with the date checked", "estimated":
            "Meals without a named place, and fares", "notes": notes, "not_for_children": not_for}


MEALS_APART_MIN = 180   # m360 (Abram, 26 Nov): three hours between the starts of two substantial meals (was 120, m353)
# m360: what a substantial meal is. A restaurant meal, a card that is a meal (`meal: lunch`), and the day's lunch and
# dinner slots. Coffee, pastries, a market tasting, a bakery or a street-food snack aren't, and are never held apart:
# "Do not suppress genuine food discoveries simply because they are close together" (Abram)
MEAL_KINDS = frozenset({"restaurant"})


@lru_cache(maxsize=1)
def _default_kinds() -> dict[str, str]:
    from .config import DATA_DIR
    return load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")


def substantial_meal(st: dict, card_kinds: Mapping[str, str] | None = None) -> bool:
    """m360: a stop that is a full lunch or dinner, as opposed to a tasting, a snack or coffee."""
    key, mid = str(st.get("key") or ""), str(st.get("moment_id") or "")
    if mid.startswith(("lunch@", "dinner@")) or key.endswith(("#lunch", "#dinner")) or st.get("lunch"):
        return True
    base = _base(mid)
    kinds = card_kinds if card_kinds is not None else _default_kinds()
    m_kind = kinds.get(base)
    return m_kind in MEAL_KINDS or (st.get("meal") == "lunch")


def meals_close(stops: list[dict], card_kinds: Mapping[str, str] | None = None) -> list[str]:
    """m353, m360 (Abram, 26 Nov: "A substantial restaurant lunch followed by another substantial lunch 141 minutes
    later should be rejected"): the named substantial meals that start less than MEALS_APART_MIN after another one.
    A tasting, a snack or coffee is never counted. A generic meal slot, or the person's own plan, isn't named here:
    it's the named place that goes."""
    out, last = [], None
    for st in stops:
        if not substantial_meal(st, card_kinds):
            continue
        at = parse_hhmm(st["arrive"])
        mid = str(st.get("moment_id") or "")
        if last is not None and at - last < MEALS_APART_MIN and not mid.startswith(("lunch@", "dinner@", "mine")):
            out.append(_base(mid))
            continue
        last = at
    return out


TRANSFER_ALWAYS_OK = 30   # m329: a journey of up to this long is never called disproportionate


def disproportionate(stops: list[dict], loved: set[str] | frozenset[str] = frozenset()) -> list[dict]:
    """m329: stops reached by a journey longer than the visit itself (and longer than TRANSFER_ALWAYS_OK): 57 min on
    the Tube for a 50-min visit isn't a good end to a gentle day. m331 (Abram): a place they said they loved is never
    called disproportionate: "a 35-minute journey to a place someone loves for two hours can be worthwhile"."""
    out = []
    for st in stops:
        if _base(st["moment_id"]) in loved:
            continue
        t = int(st.get("travel_min") or 0)
        stay = parse_hhmm(st["depart"]) - parse_hhmm(st["arrive"])
        if t > TRANSFER_ALWAYS_OK and t > stay:
            out.append(st)
    return out


def avoidable_wait(stops: list[dict], day_start: str, by_id: Mapping[str, Moment], day_end: str | None,
                   weekday: str | None, date: str | None) -> int:
    """m331: the minutes of waiting a plan would still state mid-day (over FREE_TIME_MIN each), after longer stays;
    a later start doesn't count. Measured on a copy, so the plan isn't changed."""
    import copy
    trial = copy.deepcopy(stops)
    state_free_time(trial, day_start, by_id, day_end, weekday, date)
    return sum(st.get("free_before_min", 0) for st in trial if st.get("free_before_kind") == "wait")


def travel_over(stops: list[dict], pace: str | None, skip: Iterable[str] = (), steep: bool = False) -> int:
    """m333: minutes of the day's travel past its pace's budget (PACE_TRAVEL_BUDGET); 0 with no pace. m387
    (`travel_budget_v2`): the journeys to the cards in `skip` (the places the traveller explicitly asked for) are the
    accepted exception, so they aren't counted here; they still count everywhere else. `travel_steep`: each minute
    past the budget's allowance (STEEP_AFTER) counts as the solver counts it, STEEP_OVER_COST / TRAVEL_OVER_COST more."""
    budget = PACE_TRAVEL_BUDGET.get(pace) if pace else None
    skip = set(skip)
    over = max(0, sum(int(st.get("travel_min") or 0) for st in stops
                      if _base(str(st.get("moment_id") or "")) not in skip) - budget) if budget else 0
    return over + (STEEP_OVER_COST // TRAVEL_OVER_COST) * max(0, over - STEEP_AFTER) if steep else over


def _travelled(stops: list[dict], cards: set[str] | frozenset[str] = frozenset()) -> int:
    """m387: the minutes of the journeys to these cards (every journey, without `cards`)."""
    return sum(int(st.get("travel_min") or 0) for st in stops
               if not cards or _base(str(st.get("moment_id") or "")) in cards)


def travel_record(stops: list[dict], target: int | None, hard_max: int | None, loved: Iterable[str] = (),
                  must_go: Iterable[str] = (), earlier_min: int = 0) -> dict:
    """m387 (Abram, Batch 18): the day's travel against the soft target and the traveller's own maximum, kept on every
    planned day as structured data (reporting only). `minutes` is the sum of the stops' `travel_min`; the journeys to
    the places they asked for (`to_must_go_min`) and to the other places they loved (`to_loved_min`) are counted
    apart. An overrun is the accepted must-go exception only when the day is within its target without the journeys
    to the places they asked for. `hard_violation` counts `earlier_min` too (an earlier stretch of the same day)."""
    must, loved_ = set(must_go), set(loved) - set(must_go)
    minutes = _travelled(stops)
    to_must = _travelled(stops, must) if must else 0
    over = max(0, minutes - target) if target else 0
    return {"minutes": minutes, "target": target, "hard_max": hard_max, "over_target_min": over,
            "to_loved_min": _travelled(stops, loved_) if loved_ else 0, "to_must_go_min": to_must,
            "exception": "must_go" if over and to_must and minutes - to_must <= target else None,
            "hard_violation": hard_max is not None and minutes + earlier_min > hard_max}


NEAR_CHOSEN_KM = 1.0    # m387: a stop this close to a place they loved or asked for is "close to" it
WALK_JOURNEY_MIN = 15   # m387: a journey this short is never named as the reason for a day's travel


def _pin_km(a: Mapping, b: Mapping) -> float:
    dy, dx = (a["lat"] - b["lat"]) * 111.2, (a["lon"] - b["lon"]) * 111.2 * math.cos(math.radians(a["lat"]))
    return math.hypot(dx, dy)


def _names(stops: list[dict], cards: set[str]) -> str:
    return " and ".join([st["title"] for st in stops if _base(str(st.get("moment_id") or "")) in cards][:2])


def counted_stops(stops: list[dict]) -> int:
    """m387: the stops that count towards the number asked for (planner._counted): all but dinner, a coffee and the
    person's own time."""
    return sum(1 for st in stops if not st.get("mine") and not str(st.get("moment_id") or "").startswith(
        ("dinner@", "coffee@", "mine")) and not str(st.get("key") or "").endswith("#dinner"))


def fewer_line(hard_max: int) -> str:
    """m387: a day with fewer stops than asked because of the traveller's own travel limit (checked before it's said)."""
    return (f"Fewer stops than you asked for today: more wouldn't fit within the {hard_max}-min travel limit you set. "
            "Raise the limit for a fuller day.")


def nothing_fits_line(hard_max: int) -> str:
    """m387: a day with nothing planned because of the traveller's own travel limit (checked before it's said)."""
    return f"Nothing fits this day within the {hard_max}-min travel limit you set. Raise the limit to plan it."


def travel_lines(rec: dict, stops: list[dict], loved: Iterable[str] = (), must_go: Iterable[str] = (),
                 left_out: Sequence[str] = ()) -> list[str]:
    """m387 (Abram, Batch 18): what the day's travel means, in plain words, from its `travel_record`. Silent when the
    day is within its target and nothing was left out. Three cases are kept apart:
    - over the soft target: a warning with the reason (the journeys to places they loved, kept as the trade-off, or
      the longest journey);
    - over it because of a place they asked for: the accepted exception, said as such;
    - their own maximum: a place it kept out (`left_out`, titles), or that it was kept. It never says a limit was kept
      when it wasn't."""
    must, loved_ = set(must_go), set(loved) - set(must_go)
    out = []
    h = rec.get("hard_max")
    if rec["over_target_min"]:
        line = (f"More travel than your usual today: about {rec['minutes']} min of journeys, against about "
                f"{rec['target']} for your pace.")
        if rec["to_must_go_min"]:
            line += (f" {rec['to_must_go_min']} min of it is getting to {_names(stops, must)}, which you asked for"
                     + (", so we've allowed the extra travel." if rec["exception"] == "must_go" else "."))
        if rec["to_loved_min"]:
            names = _names(stops, loved_)
            line += (f" {rec['to_loved_min']} min of it is getting to {names}, kept because "
                     + ("they're places" if " and " in names else "it's a place") + " you said you loved.")
        far = max(stops, key=lambda st: int(st.get("travel_min") or 0)) if stops else None
        chosen = [st for st in stops if _base(str(st.get("moment_id") or "")) in must | loved_]
        if far is not None and far not in chosen and int(far.get("travel_min") or 0) > WALK_JOURNEY_MIN:
            t = int(far.get("travel_min") or 0)
            # the journey out to a place they loved or asked for can end at its neighbour (the museum beside the
            # hill): said as what it is, by where it ends, never moved onto the loved place's own journey
            by = next((st for st in chosen if far.get("pin") and st.get("pin")
                       and _pin_km(far["pin"], st["pin"]) <= NEAR_CHOSEN_KM), None)
            if by is not None:
                why = ("which you asked for" if _base(str(by.get("moment_id") or "")) in must
                       else "a place you said you loved")
                line += f" The longest journey, about {t} min, is out to {far['title']}, close to {by['title']}, {why}."
            else:
                line += f" The longest journey is about {t} min, to {far['title']}."
        if h is not None and not rec["hard_violation"]:
            line += f" It stays within the {h}-min limit you set."
        out.append(line)
    if h is not None and rec["hard_violation"]:   # never planned so; said if it ever happens
        out.append(f"About {rec['minutes']} min of journeys today: more than the {h}-min limit you set.")
    for title in left_out[:2]:
        out.append(f"{title} isn't in today's plan: getting there would take the day past the {h}-min travel limit "
                   "you set. Raise the limit to include it.")
    return out


def _short_title(title: str) -> str:
    return title.split(":")[0].strip() if title else ""


def load_swipe_types(path: Path) -> dict[int, list[str]]:
    """m326: each swipe place's kind (catalogue.TAXONOMY types), e.g. Sky Garden → [tower, roof_garden]."""
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    return {int(num): list(it.get("types") or []) for num, it in d["items"].items()}


def load_card_kinds(path: Path) -> dict[str, str]:
    """m326: each London card's kind, from the catalogue (data/catalogue/london.yaml); a missing file means none."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return {k: v.get("type") for k, v in (d.get("experiences") or {}).items() if v.get("type")}


HIGH_VIEWS = ("tower", "roof_garden")   # m331: catalogue kinds that show London from above (one a day)
RIDE_CATEGORY = "transport_experience"  # m333: the river bus, boat trips, the cable car: rides, not stops


@lru_cache(maxsize=1)
def high_views() -> frozenset[str]:
    """m331: the cards that show London from above (a tower or a roof garden): a day holds at most one."""
    from .config import DATA_DIR
    kinds = load_card_kinds(DATA_DIR / "catalogue" / "london.yaml")
    return frozenset(k for k, v in kinds.items() if v in HIGH_VIEWS)


@lru_cache(maxsize=1)
def rides() -> frozenset[str]:
    """m333: the cards that are rides (catalogue category transport_experience): a ride starts from a stop near its
    start, so the journey to Greenwich comes with Greenwich (Abram, 24 Nov)."""
    from .config import DATA_DIR
    path = DATA_DIR / "catalogue" / "london.yaml"
    if not path.exists():
        return frozenset()
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f) or {}
    return frozenset(k for k, v in (d.get("experiences") or {}).items() if v.get("category") == RIDE_CATEGORY)


def kept_out(ready: list[Moment], swipes: list[tuple[int, str]], swipe_types: Mapping[int, list[str]],
             card_kinds: Mapping[str, str], company: str | None,
             activity: str | None = None, children: Sequence[int] | None = None,
             explicit_kinds: Sequence[str] = ()) -> list[tuple[str, list[str]]]:
    """m326 (the London gate, G4 and G5; Abram's acceptance tests, 24 Nov): cards never planned for this person, as
    extra "didn't enjoy" entries (D100 keeps those out of every plan):
    - **a kind they didn't enjoy:** every card of a kind (a rooftop garden, a tower, a market) where they said they
      didn't enjoy a place of that kind, unless they loved or were fine with another place of the same kind;
    - **an age rule:** a card whose own rules set a minimum age (`rules.min_age`), when they travel as a family. The
      children's ages aren't asked, so a family never gets it (the Santander Cycles bike ride needs riders of 14+);
    - **only with children** (m340): a card for children with their adults (`rules.with_children`: the Diana Memorial
      Playground admits only adults supervising children up to 12) is never planned unless they travel as a family;
    - **a gentle pace** (m329, Abram: "never compromise the traveller's stated pace"): someone who asked for a gentle
      day never gets a strenuous card (`active` 2: a bike ride, a swim, karting).

    m358: a trip's own children (`children`, their ages, from "Who's going") count too, whatever the profile says: an
    age rule keeps a card out when any child is under it, and a place only for children with their adults is allowed."""
    # m369 (Abram, 28 Nov: "One disliked museum must not automatically exclude every museum"): a place they didn't
    # enjoy keeps out that place's own cards (D100, in the callers), and similar places lose a little
    # (`similar_penalties`); a whole kind is kept out only when they said so of the kind itself (`explicit_kinds`:
    # a visitor's "Not for me" on a kinds-of-places card). `swipes` and `swipe_types` stay for the callers.
    out = []
    said = set(explicit_kinds)
    kinds = [m.id for m in ready if card_kinds.get(m.id) in said]
    if kinds:
        out.append(("kinds you said aren't for you: " + ", ".join(sorted(said)), kinds))
    if children:
        aged = [m.id for m in ready if (m.rules or {}).get("min_age") and min(children) < m.rules["min_age"]]
        if aged:
            out.append(("a minimum age, with children", aged))
        # a place for children up to an age (the playground: up to 12) needs a child that young in the party
        old = [m.id for m in ready if (m.rules or {}).get("with_children") and (m.rules or {}).get("max_child_age")
               is not None and min(children) > m.rules["max_child_age"]]
        if old:
            out.append(("only with younger children", old))
    elif company == "family":
        aged = [m.id for m in ready if (m.rules or {}).get("min_age")]
        if aged:
            out.append(("a minimum age, with children", aged))
    else:   # m340: a place only for children with their adults (the Diana Memorial Playground) is for families only
        kids = [m.id for m in ready if (m.rules or {}).get("with_children")]
        if kids:
            out.append(("only with children", kids))
    if activity == "gentle":
        hard = [m.id for m in ready if (m.features.place.get("active") or 0) >= 2]
        if hard:
            out.append(("a gentle pace", hard))
    return out


def similar_penalties(ready: list[Moment], swipes: list[tuple[int, str]], swipe_cards: Mapping[int, tuple[str, list[str]]],
                      know) -> dict[str, float]:
    """m369: each card's loss for being like a place they didn't enjoy, by the same rule as the engine
    (`match.similar_cut`). A swipe place with no card counts by its kind ("swipe:N" in `know.kinds`)."""
    from .match import similar_cut

    def targets(item: int) -> list[str]:
        return list(swipe_cards[item][1]) or [f"swipe:{item}"]
    dislikes = [(t, swipe_cards[i][0]) for i, r in swipes if r == "didnt_enjoy" and i in swipe_cards
                for t in targets(i)]
    if not dislikes:
        return {}
    likes = [t for i, r in swipes if r in ("loved", "fine") and i in swipe_cards for t in targets(i)]
    out = {}
    for m in ready:
        cut, *_ = similar_cut(m.id, dislikes, likes, know)
        if cut:
            out[m.id] = cut
    return out


def load_app_items(path: Path, later: bool = False) -> list[int]:
    """The swipe places the app shows before the first plan (D110, D112): `app_items`, or all of them if the list is
    missing. With `later`, the ones asked in "Improve future plans" (`app_items_later`)."""
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    items = [int(i) for i in (d.get("app_items_later") or [] if later else d.get("app_items") or d["items"])]
    unknown = set(items) - {int(i) for i in d["items"]}
    if unknown:
        raise ValueError(f"app_items not in items: {sorted(unknown)}")
    return items


def load_swipe_phrases(path: Path) -> dict[int, str]:
    """D117: each swipe place in a few words ("food with a bit of atmosphere"), for the reactions and "So far"."""
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    return {int(num): it["phrase"] for num, it in d["items"].items() if it.get("phrase")}


def load_swipe_cards(path: Path) -> dict[int, tuple[str, list[str]]]:
    """Each swipe place's name and the moment cards at the same place (D100)."""
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    return {int(num): (it["name"], list(it.get("cards") or [])) for num, it in d["items"].items()}


@dataclass
class Brief:
    """The same brief for both plans (test-plan.md): same day, times, number of stops and budget."""
    start_name: str
    start: Point
    start_time: str
    end_time: str
    stops: int
    budget_gbp: float | None = None
    day_label: str = "A day out in London"
    weekday: str | None = None     # "mon".."sun": cards closed that day are left out
    date: str | None = None        # m329: "YYYY-MM-DD": a card's dated closures and early closings apply
    extra: bool = False            # m329: more places than asked, to fill the day: only genuine matches (no floor relaxing)
    base_stops: int | None = None  # m333: with `extra`, the places the person asked for; the rest must be strong matches
    extra_bonus: float | None = None   # m346: with `extra`, what each extra place is worth to the solver (by day feel)
    pace: str | None = None        # m331: the person's stated pace ("gentle", "medium", "full_on"): journey costs
    temp_c: float | None = None
    rain_prob: float | None = None
    time_limit_s: float = 2.0
    lunch_gbp: float = 15.0        # D102 (GUESS): the flexible lunch slot's cost per person
    sunset: str | None = None      # D105: "hh:mm" on the day the plans are for; sets the sunset-based "Best" lines
    lunch: bool = True             # D122: False for a trip's one place on the way from the airport (never lunch)
    mine: tuple[Block, ...] = ()   # m200: the person's own time that day, planned around
    relaxed: bool = False          # m200: "a relaxed day": longer at each place, as for a person whose pace is relaxed
    max_theme: int = 2             # m376: D127's history-and-culture stops a day (the `history` experiment can raise it)
    history_groups: tuple[tuple[str, str], ...] = ()   # m376 `history_kinds`: (card, its kind) pairs, one of a kind a day
    history_adjacent: bool = False   # m378 `history_heavy`: an explicit history-heavy day may put history stops in a row
    daylight: bool = False         # m382 `daylight` experiment: daylight-only outdoor cards between sunrise and sunset
    coffee: tuple[str, ...] = ()   # m382 `coffee` experiment: venues (data/coffee.yaml) offered as a sit-down coffee
    avoid_slots: tuple[str, ...] = ()   # m384 `meal_route`: meal or café slots ruled out ("dinner@m_x", "m_x#dinner")
    extra_ok: frozenset | None = None   # m384 `full_discovery`: cards that may be an extra place (good discovery or better)
    fast_search: bool = False      # m385 `fast_search` experiment: the same model, encoded for the solver's own checks
    loved_value: bool = False      # m396 `loved_value` experiment: a loved place's own bounded contribution (preference.py)
    level_free: bool = False       # m401 `level_free` experiment: tastes read against the average card (preference.py)
    solutions_per_s: float | None = None   # m401 `det_search`: the search ends on a count of solutions, not the clock
    fill_fix: bool = False         # m401 `fill_fix`: the two fallback fixes in planner.plan_day
    food_in_budget: bool = True    # m217: lunch counts towards the budget unless the person leaves food out of it
    # m387 (Abram, Batch 18): the traveller's own maximum for the day's journeys, in minutes: a hard limit, never
    # exceeded (with or without any experiment: a restriction they set is never ignored)
    travel_max_min: int | None = None
    must_go: tuple[str, ...] = ()  # m387: the cards the traveller explicitly asked for (not merely loved)
    travel_v2: bool = False        # m387 `travel_budget_v2` experiment: every journey at full cost, must-go exception
    travel_steep: bool = False     # m387 `travel_steep` (with v2): much more per minute past the target's allowance
    # m403 `value_choice` (experiment): the chance of Good an extra place needs, to be worth adding rather than
    # leaving the time free (0.5 = the floor, 0.65 = today's "strong match"). With it set, a try with extra places
    # pays the solver no per-place bonus, and every try carries what the day is worth against that bar
    # (PlanNotes.choice_value), which is what api.trip_days chooses the day by
    extra_bar_p: float | None = None
    # m403 `extra_top` (experiment): an extra place must also be among the person's own best this many cards
    extra_top: int | None = None
    # m404 `rest_not_place` (experiment): a seated rest is not one of the cards a day is planned from, unless it
    # was asked for by name, is a place they loved, or a plan being changed already holds it
    rest_not_place: bool = False


@dataclass(frozen=True)
class Block:
    """m200: time that's the person's own: "plans" (meeting someone, a booking) or "free" (rest, shop, wander)."""
    kind: str                      # plans | free
    start_min: int
    end_min: int
    location: str = "near"         # m201: near (one of the day's places) | elsewhere | unknown (plans only)
    meal: bool = False             # m201: the person eats during these plans, so the day has no lunch stop

    @property
    def title(self) -> str:
        return "Your plans" if self.kind == "plans" else "Free time"

    @property
    def away(self) -> bool:
        """m201 (Abram, 7 Nov): plans somewhere else, or not decided yet, aren't assumed to be near the places."""
        return self.kind == "plans" and self.location != "near"


# m201, m202 (Abram, 7 Nov): time left to get to plans that aren't near the day's places, and back. "Somewhere else"
# is a travel allowance; "not decided" is more cautious, since the plans could be anywhere. Both GUESSES, to test on
# real journeys (after-9-Nov #84).
AWAY_MIN = {"elsewhere": 30, "unknown": 45}


def overlaps_lunch(b: Block) -> bool:
    """m201: whether a block covers part of lunchtime (a lunch stop can start 11:30-13:30 and lasts 45 min). The apps
    ask "Will you eat during this time?" only then."""
    lo, hi = LUNCH_START
    return b.start_min < hi + LUNCH_MIN and b.end_min > lo


MINE_HOSTS = 12   # m200 (GUESS): a block's slot sits beside one of the 12 best places (or the start), to keep the solver quick


def mine_candidates(real: list, brief: Brief) -> list:
    """m200: each of the person's blocks inside the day, as one slot near the start and beside each of the best
    places: pinned to its own times, worth nothing to the solver, and exactly one of them is in the plan."""
    day_start, day_end = parse_hhmm(brief.start_time), parse_hhmm(brief.end_time)
    hosts = sorted(real, key=lambda c: c.utility, reverse=True)[:MINE_HOSTS]
    out = []
    for k, b in enumerate(brief.mine):
        if not (day_start <= b.start_min < b.end_min <= day_end):
            continue
        # m201: plans away from the places get time either side to get there and back, as far as the day allows
        allow = AWAY_MIN.get(b.location, AWAY_MIN["unknown"]) if b.away else 0
        ahead = min(allow, b.start_min - day_start)
        behind = min(allow, day_end - b.end_min)
        lo, hi = b.start_min - ahead, b.end_min + behind
        slot = lambda mid, p: Candidate(mid, p, p, hi - lo, ((lo, hi),), 0.0, 0.0, None, "moment", mine=f"mine{k}")
        out += [slot(f"mine{k}@{c.moment_id}", c.end) for c in hosts] + [slot(f"mine{k}@start", brief.start)]
    return out


def mine_block(stop_id: str, brief: Brief) -> Block | None:
    """The block a "mine<k>@…" slot stands for."""
    if not stop_id.startswith("mine"):
        return None
    k = int(stop_id[4:stop_id.index("@")])
    return brief.mine[k] if k < len(brief.mine) else None


def load_brief(path: Path) -> Brief:
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    d["start"] = Point(**d["start"])
    return Brief(**d)


@dataclass
class PlanNotes:
    """For the review only (never sent): the familiar favourite and what happened to each loved place (D100),
    the person's pace and the lunch stop (D102)."""
    favourite: str | None = None
    loves: list[tuple[str, str]] = field(default_factory=list)       # (place, what happened to it)
    dislikes: list[tuple[str, str]] = field(default_factory=list)
    pace: str = "even"                                               # relaxed | even | packed
    lunch: str = ""
    value: float = 0.0             # the plan's worth by the person's own estimated weights (stops − transfer penalties)
    value_usual: float | None = None   # D113: the usual plan's worth, when the popularity nudge was tried
    nudged: bool = False               # D113: the nudged plan was kept (it lost ≤ NUDGE_CAP against the usual one)
    # m387: `value` keeps its definition (a journey to a loved place at the base transfer cost only), so it compares
    # with earlier batches; `value_full` charges every journey its full cost for the person's pace (Abram, Batch 18)
    value_full: float = 0.0
    limit_out: list[str] = field(default_factory=list)   # m387: cards left out by the traveller's own travel limit
    leg_cost: tuple | None = None   # m393: (legacy, full) penalty callables (travel_min, card id), for each discovery's own journey
    # m402: every candidate card's predicted appeal on this day, as the solver was given it less the variety nudge
    # (the panel reads the order the model puts the cards in; kept in memory for the request only)
    appeal: dict[str, float] = field(default_factory=dict)
    # m401 `det_search`: a counted search ran into its time cap, so this plan may not repeat (planner.DayPlan)
    search_capped: bool = False
    # m403 `value_choice`: what this day is worth to the person against the bar for an extra place, and how many
    # places it holds (meals, the person's own time, a coffee and a seated rest are not places). None with no
    # experiment
    choice_value: float | None = None
    choice_places: int = 0


BUFFER_WALK_MIN, BUFFER_TRANSIT_MIN = 5, 10   # D100 (GUESS): breathing space after a walk / a Tube or bus leg


DAY_NAMES = dict(mon="Mondays", tue="Tuesdays", wed="Wednesdays", thu="Thursdays", fri="Fridays",
                 sat="Saturdays", sun="Sundays")


# D102 (GUESSES): every plan that spans midday has one meal stop, starting 11:30-13:30: a food card, or a flexible
# "lunch near X" slot of 45 min. The bonus (in utility units) makes the solver keep a lunch over an extra sight.
LUNCH_START = (11 * 60 + 30, 13 * 60 + 30)


LUNCH_MIN = 45

# m326 (the London gate, G2; reviews of 24 Nov: "evening food for night people"): a day that runs into the evening
# gets one dinner stop, like lunch: a flexible "dinner near X" slot of an hour, starting 18:00-20:30, scored as neutral.
# It counts as one of the day's places, so a day that would otherwise end early is filled with a meal, not padding.
DINNER_START = (18 * 60, 20 * 60 + 30)
DINNER_MIN = 60
DINNER_FROM_END = 19 * 60 + 30     # only for a day that ends at 19:30 or later
DINNER_OF_LUNCH = 1.5              # GUESS: dinner costs about 1.5 times the day's lunch
EXTRA_MIN_P = 0.65                 # m333: an extra place's chance of Good, at least (the places asked for: 0.5)
# m386 (Abram, Batch 18: "A discovery may only be included in a proposed itinerary if its complete incremental value is
# worthwhile after travel time, transport cost, opening hours, suitability, preference fit, and its effect on the
# remaining day. Compare including it against ending the day earlier"), experiment `discovery_offer`: a Full day's
# try that adds a good discovery is kept only when the person's own value of the whole day (its places' predicted
# enjoyment less every journey's cost, PlanNotes.value, or value_full under travel_budget_v2) beats the day that ends
# earlier by at least DISCOVERY_MIN_GAIN, D113's own tolerance for a near-tie. Otherwise it is only offered, labelled.
DISCOVERY_MIN_GAIN = 0.1


# m393 (Abram, Batch 18 review: "restaurants, cafés, food stops, meal slots, transport, toilets and rest stops are not
# discoveries; they belong to their own recommendation categories"): what counts as a visitor experience, in one place
NON_EXPERIENCE_KINDS = frozenset({"restaurant", "cafe", "bakery", "food_street", "toilet", "transport", "station"})
NON_EXPERIENCE_SLOTS = ("lunch@", "dinner@", "coffee@", "mine")


def is_visitor_experience(moment: "Moment | None", kind: str | None = None, key: str | None = None) -> bool:
    """m393: a genuine visitor experience, from the card's own fields and the catalogue kind. Not: a restaurant,
    café, bakery or other food stop (the catalogue kind, a meal card, or a card priced as food), a meal or coffee slot
    ("lunch@", "dinner@", "coffee@", "<card>#lunch", "<card>#dinner"), transport or a toilet, or a rest (a card with
    the feeling word "Resting", or a park break). A walk, market, view or ride is one."""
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


def discoveries_in(stops: list[dict], classes: Mapping[str, str], cards: Mapping[str, "Moment"] | None = None,
                   kinds: Mapping[str, str] | None = None) -> list[str]:
    """The good discoveries (the match engine's class) among a day's places; m393: only visitor experiences, when
    the cards are given (a food stop, a rest or a slot is judged as an ordinary stop, never as a discovery)."""
    return [_base(st["moment_id"]) for st in stops
            if st.get("rateable") and classes.get(_base(st["moment_id"])) == "good_discovery"
            and (cards is None or is_visitor_experience((cards or {}).get(_base(st["moment_id"])),
                                                        (kinds or {}).get(_base(st["moment_id"])),
                                                        st.get("key") or st["moment_id"]))]


def beyond_the_ask(disc: list[str], earlier: list[dict], tried: list[dict], asked: int,
                   cards: Mapping[str, "Moment"] | None = None, kinds: Mapping[str, str] | None = None) -> list[str]:
    """m394 (Batch 19's evaluation: Sam's Friday kept 2 visitor experiences for the 3 asked when its extra tries were
    offered rather than included, because the shorter day counted a rest stop as one of them): a discovery that only
    brings the day up to the number of places the traveller asked for meets their request and isn't optional, so it
    isn't judged as a discovery. Of `disc` (the try's added discoveries), the best by predicted enjoyment, up to the
    earlier-ending day's shortfall of visitor experiences against `asked`, are taken out; the rest are returned."""
    def main(st):
        b = _base(st["moment_id"])
        return st.get("rateable") and is_visitor_experience((cards or {}).get(b), (kinds or {}).get(b),
                                                            st.get("key") or st["moment_id"])
    short = max(0, asked - sum(1 for st in earlier if main(st)))
    if not short or not disc:
        return list(disc)
    pred = {_base(st["moment_id"]): st.get("predicted") or 0.0 for st in tried}
    meets = set(sorted(disc, key=lambda m: -pred.get(m, 0.0))[:short])
    return [m for m in disc if m not in meets]


EARLY_END_LINE = ("We've found no additional strong matches that fit the remaining time and your travel "
                  "preferences.")
OFFER_LINE = "Here is an optional nearby discovery you could consider."


# m393: what each discovery adds, by its own figures (leave-one-out), apart from the whole try's change
MOVED_MIN = 10   # a place that now starts at least this much earlier or later has moved


def discovery_figures(mid: str, stops: list[dict], earlier: list[dict] | None, view, start, legs, *, fit: str | None,
                      p_good: float | None, own: float, earlier_own: float | None, full: bool) -> dict:
    """m393: one discovery's own value in the day it was tried in. `stops` is the try, `earlier` the day that ends
    earlier, `view` the travel estimate the plan used, `legs(travel_min, base_id)` the plan's leg penalty (the full
    cost under `travel_budget_v2`). The journey it adds is the legs into and out of it less the direct leg that would
    replace them; `incremental_value` is its enjoyment less that journey's cost; `try_change` the whole try's change
    against ending earlier (the include/offer test), which is shared by every discovery in that try."""
    idx = next((i for i, st in enumerate(stops) if _base(st["moment_id"]) == mid and st.get("rateable")), None)
    st = stops[idx] if idx is not None else {}
    enjoy = st.get("predicted")
    leg_in = int(st.get("travel_min") or 0)
    nxt = stops[idx + 1] if idx is not None and idx + 1 < len(stops) else None
    leg_out = int(nxt.get("travel_min") or 0) if nxt else 0
    a = stops[idx - 1].get("pin") if idx else (start.model_dump() if start is not None else None)
    direct = 0
    if nxt is not None and a and nxt.get("pin"):
        direct = int(round(view.minutes(Point(**a), Point(**nxt["pin"]))))
    elif nxt is not None:
        direct = max(leg_in, leg_out)   # no pin to measure from: the longer of the two legs, the cautious reading
    added = max(0, leg_in + leg_out - direct)
    after = _base(nxt["moment_id"]) if nxt else ""
    cost = legs(leg_in, mid) + (legs(leg_out, after) if nxt else 0.0) - (legs(direct, after) if nxt else 0.0)
    pen = round(max(0.0, cost), 4)
    ids = lambda sts: [_base(x["moment_id"]) for x in sts if x.get("rateable")]   # noqa: E731
    gone, moved = [], []
    if earlier is not None:
        now = {_base(x["moment_id"]): x for x in stops if x.get("rateable")}
        for x in earlier:
            b = _base(x["moment_id"])
            if not x.get("rateable"):
                continue
            if b not in now:
                gone.append(b)
            elif abs(parse_hhmm(now[b]["arrive"]) - parse_hhmm(x["arrive"])) >= MOVED_MIN:
                moved.append(b)
    end_now = max((parse_hhmm(x["depart"]) for x in stops), default=0)
    end_before = max((parse_hhmm(x["depart"]) for x in earlier or []), default=end_now)
    return {"fit": fit, "p_good": None if p_good is None else round(p_good, 3),
            "enjoyment": None if enjoy is None else round(float(enjoy), 3),
            "added_journey_min": added, "journey_cost": pen, "full_cost": bool(full),
            "incremental_value": None if enjoy is None else round(float(enjoy) - pen, 3),
            "effect_on_day": {"dropped": gone, "moved": moved, "ends_later_min": max(0, end_now - end_before)},
            "try_change": None if earlier_own is None else round(own - earlier_own, 3)}


def discovery_worthwhile(own_with: float, own_without: float | None, min_gain: float = DISCOVERY_MIN_GAIN) -> bool:
    """m386: include a discovery only when the whole day with it is worth clearly more to the person than the day
    that ends earlier without it; with no day to compare, never."""
    return own_without is not None and own_with - own_without >= min_gain
DINNER_BONUS = 1.0                 # m334: what a dinner adds to a day that runs into the evening (utility units)


LUNCH_BONUS = 5.0


# m321 (Abram, 21-23 Nov: "it is not showing in any London trip"): a food card is offered as the lunch stop when the
# person is predicted to like it at least as much as an ordinary lunch. Its price counts only above the ordinary
# lunch's (`Brief.lunch_gbp`), which the person pays either way; the "lunch near X" slot is scored 0 for the same
# reason. Before, a food card needed +0.5 with its whole price counted, so no food place reached a London trip.
LUNCH_CARD_MIN = 0.0
POP_COST_PER_GBP = 0.025   # the population's cost weight, 0.25 per £10 (priors.yaml), when no person's is given


# Journey round 2 (8 Oct): a day that starts at least this long before the lunch window (10:15 or earlier) never
# opens with lunch. Without it, 21 of 36 simulated trip days (free 10:00-18:00) waited and began with lunch at 11:30.
LUNCH_NOT_FIRST_GAP_MIN = 75


def spans_lunch(start_min: int, end_min: int) -> bool:
    """Whether a day from start to end (minutes) gets a lunch stop (D102)."""
    lo, hi = LUNCH_START
    return end_min >= lo + LUNCH_MIN and start_min <= hi



# D113 (m153, decisions/plan-variety.md): the popularity nudge. A second plan is made with each card's utility lowered
# by NUDGE_GAMMA × its reference share of simulated plans (data/popularity.yaml), and kept only if, by the person's
# own estimated weights, it's worth at most NUDGE_CAP less than the usual plan: 0.1 utility ≈ £4 at the population's
# cost weight (−0.25 per £10). Checked on 150 fresh simulated people (m156): the Royal Festival Hall 38% → 28% of
# plans, overlap 0.16 → 0.13, fit no worse.
NUDGE_GAMMA, NUDGE_CAP = 3.0, 0.1
SEEDED_WITH_BLOCKS = False   # m216: two-stage planning, built and benchmarked, off: no clear gain at 1 s (decisions/planner-optimisation.md)


def _base(cid: str) -> str:
    """A card's id from a planner id: "m_x#lunch" (the card as the lunch stop) → "m_x"."""
    return cid.split("#")[0]


def _sunset(brief: Brief) -> int | None:
    return parse_hhmm(brief.sunset) if brief.sunset else None


def pace_of(pop: PopulationModel, post: DeltaPosterior) -> str:
    """relaxed / packed from a confident packed-day weight, else even (D102)."""
    w = next((w for w in named_weights(pop, post) if w.name == "packed_pace"), None)
    if w is None or not w.confident:
        return "even"
    return "relaxed" if w.direction == "dislikes" else "packed"


def dwell_targets(by_id: dict[str, Moment], ids: list[str]) -> dict[str, int]:
    """D102: a relaxed person's stay at each stop: the top of the card's range, and at least 45 min in a garden
    or 60 in a park (a green place with "park" in its name)."""
    out = {}
    for mid in ids:
        m = by_id[mid]
        exp = m.experience.duration_min
        top = float(max(exp) if isinstance(exp, list) else exp)
        if (m.features.place.get("green_nature") or 0) >= 2:
            top = max(top, 60.0 if "park" in m.place.name.lower() else 45.0)
        out[mid] = int(round(float(m.approach.duration_min or 0) + top + float(m.experience.queue_min or 0)))
    return out


def lunch_candidates(real: list, by_id: dict[str, Moment], brief: Brief,
                     liked: Mapping[str, float] | None = None, cost_per_gbp: float = POP_COST_PER_GBP,
                     food_pull: float = 0.0) -> list:
    """The planner's candidates plus the lunch options (D102): each food card the person is predicted to like at
    least as much as an ordinary lunch (m321) again as "<id>#lunch", allowed to start only in the lunch window
    (sharing a variant group with the card, so a plan holds one of the two), and a flexible "lunch near X" slot beside
    every place, scored as neutral (0). Nothing is added if the day doesn't span lunch. `liked` holds the person's own
    utilities when the planner's are nudged (D113), so a popular food card still counts as liked. `cost_per_gbp` is
    the person's own cost weight per £ (a positive size): the ordinary lunch's money is given back to the food card,
    since the person spends it either way."""
    day_start, day_end = parse_hhmm(brief.start_time), parse_hhmm(brief.end_time)
    if not brief.lunch or not spans_lunch(day_start, day_end):
        # meal cards only ever serve as lunch (D104); an evening still gets its dinner slot (m326)
        return with_dinners([c for c in real if not by_id[c.moment_id].meal], real, by_id, brief, liked,
                            cost_per_gbp, food_pull)
    lo, hi = LUNCH_START
    out = []
    for c in real:
        m = by_id[c.moment_id]
        own = (liked or {}).get(c.moment_id, c.utility)
        credit = cost_per_gbp * min(m.cost_gbp or 0.0, float(brief.lunch_gbp))   # m321: the ordinary lunch's money
        if (m.features.place.get("food") or 0) >= 2 and (m.cost_gbp or 0) > 0 and own + credit >= LUNCH_CARD_MIN:
            wins = tuple((max(a, lo), min(b, hi + c.duration_min)) for a, b in c.windows
                         if max(a, lo) + c.duration_min <= min(b, hi + c.duration_min))
            if wins:
                c = replace(c, group=c.group or f"meal:{c.moment_id}")
                out.append(replace(c, moment_id=f"{c.moment_id}#lunch", windows=wins, lunch=True,
                                   utility=c.utility + credit))
        if not m.meal:
            out.append(c)
    slot = lambda mid, p: Candidate(mid, p, p, LUNCH_MIN, ((lo, hi + LUNCH_MIN),), 0.0, float(brief.lunch_gbp),
                                    None, "moment", lunch=True)
    out += [slot(f"lunch@{c.moment_id}", c.end) for c in real]
    out.append(slot("lunch@start", brief.start))   # D104: lunch near the start point, too
    return with_dinners(out, real, by_id, brief, liked, cost_per_gbp, food_pull)


def with_dinners(out: list, real: list, by_id: Mapping[str, Moment], brief: Brief,
                 liked: Mapping[str, float] | None, cost_per_gbp: float, food_pull: float) -> list:
    """`out` plus the evening's dinner options (m334), with each food card that serves as a dinner sharing a group with
    its visit, so a plan holds one of the two."""
    dinners = dinner_candidates(real, brief, by_id, liked, cost_per_gbp, food_pull)
    named = {c.moment_id.split("#")[0]: c.group for c in dinners if "#dinner" in c.moment_id}
    out = [replace(c, group=named[c.moment_id]) if c.moment_id in named and not c.lunch else c for c in out]
    return out + dinners


def dinner_candidates(real: list, brief: Brief, by_id: Mapping[str, Moment] | None = None,
                      liked: Mapping[str, float] | None = None, cost_per_gbp: float = POP_COST_PER_GBP,
                      food_pull: float = 0.0) -> list:
    """m326: a "dinner near X" slot beside every place, for a day ending at DINNER_FROM_END or later; one dinner a
    plan. m334 (Abram, 24 Nov: "Dinner should be scored against the person's food interest, budget and preferences,
    not inserted as an unpersonalised placeholder"; "use named, verified venues when possible"):
    - every dinner carries DINNER_BONUS (a day that runs into the evening includes dinner unless it doesn't fit the
      day or its budget) plus the person's own liking for food (`food_pull`, their weight on food, never below 0);
    - each food card open in the dinner window (Beigel Bake, the Soho and Chinatown evening, a steakhouse) is also a
      named dinner, "<id>#dinner", scored by the person's own liking for it plus the ordinary dinner's money, as
      lunch's food cards are (m321). Cards that only serve lunch (`meal: lunch`) never are."""
    if not brief.lunch or parse_hhmm(brief.end_time) < DINNER_FROM_END:
        return []
    lo, hi = DINNER_START
    gbp = round(float(brief.lunch_gbp) * DINNER_OF_LUNCH)
    out = [Candidate(f"dinner@{c.moment_id}", c.end, c.end, DINNER_MIN, ((lo, hi + DINNER_MIN),),
                     DINNER_BONUS + food_pull, float(gbp), None, "moment", dinner=True) for c in real]
    for c in real:
        m = (by_id or {}).get(c.moment_id)
        if m is None or m.meal or (m.features.place.get("food") or 0) < 2 or not (m.cost_gbp or 0) > 0:
            continue
        wins = tuple((max(a, lo), min(b, hi + c.duration_min)) for a, b in c.windows
                     if max(a, lo) + c.duration_min <= min(b, hi + c.duration_min))
        own = (liked or {}).get(c.moment_id, c.utility)
        credit = cost_per_gbp * min(m.cost_gbp or 0.0, float(gbp))   # the ordinary dinner's money, given back
        if wins and own + credit >= LUNCH_CARD_MIN:   # liked at least as much as an ordinary dinner
            out.append(replace(c, moment_id=f"{c.moment_id}#dinner", windows=wins, dinner=True,
                               group=c.group or f"meal:{c.moment_id}", utility=c.utility + credit + DINNER_BONUS))
    return out


def leg_text(t: int | None, mode: str, came_from: str, exit_station: str | None, arrive_at: str | None,
             first: bool, route: str | None = None) -> str:
    """D102: a Tube or bus leg from a stop starts with the walk to a station, then names where you go.
    Stage 1 (TfL): with TfL's route, the real lines ("walk to Westminster Station, then Jubilee line to London
    Bridge")."""
    if t is None or t <= 2:
        return ""
    if mode == "walk":
        return f"Getting there: about {t} min on foot from {came_from}."
    # 19 Oct review: one colon per line ("about 26 min: walk to …" read as a second label), so the steps are a sentence
    if route:
        steps = route[:1].upper() + route[1:]
        return f"Getting there: about {t} min from {came_from}. {steps}." if first else \
            f"Getting there: about {t} min. {steps}."
    dest = f" to {arrive_at}" if arrive_at else ""
    if first:
        return f"Getting there: about {t} min by Tube or bus from {came_from}{dest}."
    walk = f"Walk to {exit_station}" if exit_station else "Walk to the nearest station"
    return f"Getting there: about {t} min. {walk}, then take the Tube or bus{dest}."


def personal_plan(pop: PopulationModel, post: DeltaPosterior, moments: list[Moment], brief: Brief,
                  travel: LondonEstimate, must_do: str | None = None, amap: AspirationMap | None = None,
                  fields: frozenset[str] = frozenset(), end_window: tuple[int, int] | None = None,
                  loved: list[tuple[str, list[str]]] = (), disliked: list[tuple[str, list[str]]] = (),
                  familiar: bool = False, keep: set[str] | frozenset[str] = frozenset(),
                  exclude: set[str] | frozenset[str] = frozenset(), popularity: Mapping[str, float] | None = None,
                  cap: float = NUDGE_CAP, penalty: Mapping[str, float] | None = None,
                  place: Mapping[str, float] | None = None, level: float = 0.0, rating_level: float = 0.0,
                  ) -> tuple[DayPlan, list[dict], list[dict], PlanNotes]:
    """The personalised plan (see `_personal_plan`). D113: with `popularity` (card → reference share of plans), a
    second plan is made with each card's utility lowered by NUDGE_GAMMA × its share, and it is kept only if, by the
    person's own estimated weights, it loses at most `cap` against the usual plan and is no less feasible.
    m401 (experiments): `place` is each card's own place effect and `level` the person's answering level, both from
    `preference.fit_person`; with neither, the plan is exactly as before."""
    args = (pop, post, moments, brief, travel, must_do, amap, fields, end_window, loved, disliked, familiar,
            keep, exclude)
    own = dict(penalty=penalty, place=place, level=level, rating_level=rating_level)
    usual = _personal_plan(*args, **own)
    if not popularity:
        return usual
    # the second solve only looks for near-ties, so it gets half the time (at least 0.3 s): a plan request stays quick
    quick = replace(brief, time_limit_s=max(0.3, brief.time_limit_s / 2))
    nudged = _personal_plan(*args[:3], quick, *args[4:], offset={k: NUDGE_GAMMA * v for k, v in popularity.items()},
                            **own)
    plan0, notes0 = usual[0], usual[3]
    plan1, notes1 = nudged[0], nudged[3]
    feasible = bool(plan1.stops) and (plan1.status == "ok" or plan0.status != "ok")
    # m387: with `travel_budget_v2`, judged as the solver judged it: every journey at its full cost
    worth = (lambda n: n.value_full) if brief.travel_v2 else (lambda n: n.value)  # noqa: E731
    if feasible and worth(notes1) >= worth(notes0) - cap:
        notes1.nudged, notes1.value_usual = True, notes0.value
        return nudged
    notes0.value_usual = notes0.value
    return usual


def _personal_plan(pop: PopulationModel, post: DeltaPosterior, moments: list[Moment], brief: Brief,
                   travel: LondonEstimate, must_do: str | None, amap: AspirationMap | None, fields: frozenset[str],
                   end_window: tuple[int, int] | None, loved: list[tuple[str, list[str]]],
                   disliked: list[tuple[str, list[str]]], familiar: bool, keep: set[str] | frozenset[str],
                   exclude: set[str] | frozenset[str], offset: Mapping[str, float] | None = None,
                   penalty: Mapping[str, float] | None = None,
                   place: Mapping[str, float] | None = None, level: float = 0.0, rating_level: float = 0.0,
                   ) -> tuple[DayPlan, list[dict], list[dict], PlanNotes]:
    """The personalised plan. `end_window` (earliest, latest end in minutes) keeps it ending within
    30 min of the generic plan (D97); if that can't be met, it plans without it and says so in `status`.

    D100: cards at places the person didn't enjoy are never planned. With `familiar`, the plan holds exactly one
    card at a place they loved (the best combination of the top three that fit the day), and the other stops are
    places they haven't marked as loved. `loved` and `disliked` are (swipe place, its card ids).
    D102: one of the stops is lunch when the day spans midday; a relaxed person gets longer stays where the day
    has room; rain swaps respect the person's weights.
    D110 ("swap this stop"): `keep` holds the other stops of the plan being changed, and `exclude` the cards swapped
    out so far; their day/night variants are left out too, so the swap brings something different.
    D113: `offset` lowers cards' utilities for the solver only. Everything reported (predicted, left out, rain swaps,
    `notes.value`) uses the person's own utilities."""
    b = pop.b_person(post.mean)
    cond = Conditions(brief.temp_c, brief.rain_prob)
    rain = brief.rain_prob is not None and brief.rain_prob >= 0.5
    gone = {m.variant_of for m in moments if m.id in exclude and m.variant_of}
    usable = [m for m in moments if m.plannable() and m.open_on(brief.weekday, brief.date)
              and m.id not in exclude and not (m.variant_of and m.variant_of in gone)]
    if rain:
        usable = [m for m in usable if m.best_time.weather != ["dry"]]
    by_id = {m.id: m for m in usable}
    asp = {m.id: (amap.match(m, fields) if amap else 0.0) for m in usable}
    disliked_ids = {cid for _, ids in disliked for cid in ids} - {must_do}
    loved_ids = {cid for _, ids in loved for cid in ids} - disliked_ids
    floor = pop.cutpoints["rating"][1]
    pen = penalty or {}   # m369: a place like one they didn't enjoy loses a little (`similar_penalties`), never banned
    u_hat = {m.id: float(pop.vector(moment_features(m, cond, aspiration_match=asp[m.id])) @ b) - pen.get(m.id, 0.0)
             for m in usable if m.id not in disliked_ids}
    # m396, m401 (experiments `loved_value`, `level_free`): the person × place model. Each card at a place the person
    # answered about carries that place's own effect, and their answering level comes off every card, so appeal is
    # "this place, for this person", apart from general taste. The price is still in x · b and journeys are untouched.
    place_fx = dict(place or {}) if brief.loved_value else {}
    level_fx = float(level) if brief.level_free else 0.0
    if place_fx or level_fx:
        from . import preference
        u_hat = preference.adjust(u_hat, place=place_fx, level=level_fx)
    off = offset or {}
    # a card the nudge pushes below the floor drops out; if the day can't then be filled, the usual plan is kept
    real = [candidate_for(m, u_hat[m.id] - off.get(m.id, 0.0), brief.weekday, brief.date) for m in usable if m.id not in disliked_ids]
    idx = {n: i for i, n in enumerate(pop.names)}
    real = [replace(c, loved=True) if c.moment_id in loved_ids else c for c in real]   # m331: never far for them
    # m404 `rest_not_place` (experiment). m384 (Abram, Batch 17): "A rest stop is optional, never an attraction, never
    # compared with one as a weak attraction." A seated rest (the feeling word "Resting") is scored like any card,
    # and with nothing against it (free, calm, indoors, a short journey) it filled a stop for 87 of 160 panel
    # travellers, who rated it 2.6 of 5; on 34 days it took one of the places they had asked for (Batch 22). With the
    # experiment it is not one of the cards a day is planned from: not a place, not an extra, not a rain backup or a
    # "left out" suggestion, and no meal is planned "near" it. It stays a card of the day when they asked for it by
    # name (the must-do, a must-go), when it is a place they loved, and when a plan being changed holds it or a meal
    # near it (`keep`: a swap, and the way the `recovery` experiment plans its break; a swap that cannot keep its
    # stops is planned afresh, and then without the rest). Whether a break is due is not decided here
    rest_gone: set[str] = set()
    if brief.rest_not_place:
        stays = {must_do, *brief.must_go, *(k.split("@")[-1].split("#")[0] for k in keep)} | loved_ids
        rest_gone = {c.moment_id for c in real if c.rest and c.moment_id not in stays}
        real = [c for c in real if c.moment_id not in rest_gone]
    # m403 `value_choice` (experiment): the bar an extra place must clear, as an appeal (the chance of Good
    # `extra_bar_p` on the rating model's own scale; 0.5 is the floor). A bar per place, not per hour: a first version
    # priced free time by the hour and the review found it paid a place for being long.
    by_value = brief.extra_bar_p is not None
    bar = floor + math.log(brief.extra_bar_p / (1 - brief.extra_bar_p)) / pop.scales["rating"] if by_value else None
    # m403 `extra_top` (experiment; level_free lets more cards over the bar, and the places it added were ordinary
    # ones): an extra place must also be one of the person's own best `extra_top` cards. Their best over every card
    # they could be offered, not only those left today, so a later trip day doesn't slide down the list
    top_ids = None
    if brief.extra and brief.extra_top:
        every = {m.id: float(pop.vector(moment_features(m, cond, aspiration_match=(amap.match(m, fields) if amap else 0.0)))
                             @ b) - pen.get(m.id, 0.0) for m in moments if m.plannable() and m.id not in disliked_ids
                 and m.id not in rest_gone}   # m404: a rest that cannot be planned takes none of the best places
        if place_fx or level_fx:
            from . import preference
            every = preference.adjust(every, place=place_fx, level=level_fx)
        top_ids = frozenset(sorted(every, key=lambda k: (-every[k], k))[:brief.extra_top])
    cands = lunch_candidates(real, by_id, brief, liked=u_hat,
                             cost_per_gbp=max(0.0, -float(b[idx["cost_per_10gbp"]]) / 10.0),
                             food_pull=max(0.0, float(b[idx["food"]]))) + \
        mine_candidates(real, brief) + coffee_candidates(brief)
    if brief.avoid_slots:   # m384: a slot that took the day back to where it was; the card itself stays plannable
        cands = [c for c in cands if c.moment_id not in brief.avoid_slots]
    # m331: London from above once a day: two towers minutes apart felt repetitive (ChatGPT's review, 24 Nov)
    # m345: a place called "at sunset" is planned at sunset when the date's sunset is known: arriving within its
    # sunset window (`best_around_sunset`), staying as long as it lasts. Its fixed times were an autumn guess, so
    # "Waterloo Bridge at sunset" was planned at 17:06 in December, after dark
    if brief.sunset:
        sun_at = parse_hhmm(brief.sunset)
        sun = {m.id: m for m in usable if m.best_time.best_around_sunset and "sunset" in m.title.lower()}
        # m352 (a London local's review, 25 Nov: "Waterloo Bridge 'at sunset' leaves at 15:44-15:48, before sunset"):
        # the visit spans the sunset itself: it starts no earlier than its own length, less 10 min, before sunset
        cands = [replace(c, windows=((sun_at + max(sun[c.moment_id].best_time.best_around_sunset[0],
                                                   10 - c.duration_min),
                                      sun_at + sun[c.moment_id].best_time.best_around_sunset[1] + c.duration_min),))
                 if c.moment_id in sun else c for c in cands]
    # m382 `daylight` (experiment, off by default): an ordinary outdoor experience (`best_time.daylight`) is visited
    # between the date's sunrise and sunset, inside its access hours; a window too short for the visit drops
    if brief.daylight and brief.date:
        light = daylight_window(brief)
        if light:
            dl = {m.id for m in usable if m.best_time.daylight}
            cands = [clip_to_light(c, *light) if c.moment_id in dl and not c.lunch else c for c in cands]
    highs, ride_ids = high_views(), rides()
    cands = [replace(c, group="views:from-above") if c.moment_id in highs and not c.group and not c.lunch else c
             for c in cands]
    cands = [replace(c, ride=True) if c.moment_id in ride_ids and not c.lunch else c for c in cands]
    if brief.history_groups:   # m376 experiment: one history stop of a kind a day; m378: a variant card too
        hg = dict(brief.history_groups)
        cands = [replace(c, kind_group=hg[c.moment_id]) if c.moment_id in hg and not c.lunch else c for c in cands]
    by_cand = {c.moment_id: c for c in cands}
    legs = LegWeights(b[idx["transfer_15_30"]], b[idx["transfer_30_plus"]], b[idx["packed_pace"]],
                      *PACE_TRAVEL.get(brief.pace or "", (1.0, 0.0)),   # m331: journeys cost more at a gentle pace
                      # m387: with travel_budget_v2, a loved place's journey in full. m401: and with `loved_value`,
                      # whose place effect is the loved place's own value: a cheaper journey as well would count the
                      # same answer twice (m396: "journeys and money stay fully charged")
                      loved_free=not (brief.travel_v2 or brief.loved_value))
    day_start, day_end = parse_hhmm(brief.start_time), parse_hhmm(brief.end_time)
    common = dict(floor=floor, max_stops=brief.stops, min_stops=brief.stops,
                  # m333: the day's travel against its pace's budget (none for the Test B pair, which has no pace)
                  travel_budget_min=PACE_TRAVEL_BUDGET.get(brief.pace) if brief.pace else None,
                  # m333: an extra place is a strong match: a chance of Good of at least EXTRA_MIN_P. m384
                  # (`full_discovery`, Full days only): a good discovery may be an extra place too, so the bar is the
                  # places-asked-for one (the floor), and a place the match engine classes below good discovery (low
                  # confidence, poor match, not suitable) is never an extra
                  # m403 `value_choice`: the bar is the day feel's own (`extra_bar_p`) in place of the 0.65 line;
                  # `extra_top`: a card outside the person's best is weak (it may fill a place asked for, never an extra)
                  weak_below=((bar if by_value else floor if brief.extra_ok is not None else
                               floor + math.log(EXTRA_MIN_P / (1 - EXTRA_MIN_P)) / pop.scales["rating"])
                              if brief.extra and brief.base_stops else None),
                  weak_ids=((frozenset(c.moment_id for c in cands if _base(c.moment_id) not in brief.extra_ok)
                             if brief.extra and brief.extra_ok is not None else frozenset())
                            | (frozenset(c.moment_id for c in cands if _base(c.moment_id) not in top_ids
                                         and not c.lunch and not c.dinner and not c.mine)
                               if top_ids is not None else frozenset())),
                  weak_max=brief.base_stops if brief.extra else None,
                  budget_gbp=brief.budget_gbp, time_limit_s=brief.time_limit_s, max_theme=brief.max_theme,
                  theme_adjacent=brief.history_adjacent,
                  buffer_walk_min=BUFFER_WALK_MIN, buffer_transit_min=BUFFER_TRANSIT_MIN, lunch_bonus=LUNCH_BONUS,
                  lunch_not_first=day_start <= LUNCH_START[0] - LUNCH_NOT_FIRST_GAP_MIN,
                  # m202: on a day with the person's own time, lunch that can't fit doesn't become an extra place
                  max_places=(brief.stops - (1 if brief.lunch and spans_lunch(day_start, day_end) else 0))
                  if brief.mine else None,
                  # m216: on days with the person's own time, the solver starts from a valid plan built step by
                  # step (stage 1) and improves it (stage 2). Other days, and Test B, plan exactly as before.
                  seeded=SEEDED_WITH_BLOCKS and bool(brief.mine), relax_floor=not brief.extra,
                  retry_min=not brief.extra,   # m331: an extra place fits at once, or the try is dropped
                  # m403 `value_choice`: no per-place bonus: a place is added for what it is worth, never to fill
                  extra_bonus=(0.0 if by_value else brief.extra_bonus) if brief.extra else None, fast=brief.fast_search,
                  **({"solutions_per_s": brief.solutions_per_s} if brief.solutions_per_s else {}),   # m401 `det_search`
                  **({"fill_fix": True} if brief.fill_fix else {}),                                  # m401 `fill_fix`
                  # m387: the traveller's own maximum, always; the must-go exception and the steeper cost past the
                  # target's allowance only with `travel_budget_v2`
                  travel_max_min=brief.travel_max_min,
                  soft_skip=frozenset(brief.must_go) if brief.travel_v2 else frozenset(),
                  steep_cost=STEEP_OVER_COST if brief.travel_v2 and brief.travel_steep and brief.pace else 0)
    base_must = ({must_do} if must_do else set()) | {k for k in keep if k in by_cand}
    kept_loved = {k for k in base_must if _base(k) in loved_ids}
    notes = PlanNotes(pace=pace_of(pop, post), appeal=dict(u_hat))
    targets = dwell_targets(by_id, [c.moment_id for c in real]) if notes.pace == "relaxed" or brief.relaxed else {}

    def solve(sub: list, must: set[str]) -> DayPlan:
        latest = min(day_end, end_window[1]) if end_window else day_end
        plan = None
        if end_window:   # D97: end within 30 min of the generic plan
            plan = plan_day(sub, brief.start, day_start, latest, travel, legs, must_include=must, **common)
            if plan.status != "ok" or not plan.stops:
                plan = None
        if plan is None:
            plan = plan_day(sub, brief.start, day_start, day_end, travel, legs, must_include=must, **common)
        if targets and plan.stops:
            extend_dwell(plan, by_cand, targets, latest)
        if end_window and plan.stops:
            ok = spread_to_end(plan, by_cand, end_window[0], latest)
            if (not ok or plan.stops[-1].depart_min > end_window[1]) and plan.status == "ok":
                plan.status = "could not end within 30 min of the generic plan: fix by hand"
        return plan

    loved_all = {c.moment_id for c in cands if _base(c.moment_id) in loved_ids}
    if familiar and loved_ids:
        # when swapping, a kept stop at a loved place stays the one familiar favourite
        options = sorted((c for c in real if c.moment_id in loved_ids and fits_day(c, day_start, day_end)
                          and (not kept_loved or c.moment_id in {_base(k) for k in kept_loved})
                          and (brief.budget_gbp is None or c.cost_gbp <= brief.budget_gbp)),
                         key=lambda c: c.utility, reverse=True)[:3]
        best, beyond = None, []
        for fav in options:
            forced_ids = [fav.moment_id] + [x for x in (f"{fav.moment_id}#lunch",) if x in by_cand]
            for forced in forced_ids:
                sub = [c for c in cands if c.moment_id not in loved_all or _base(c.moment_id) == fav.moment_id]
                trial = solve(sub, base_must | {forced})
                if trial.status == "ok" and forced in {st.moment_id for st in trial.stops} \
                        and (best is None or trial.value > best.value):
                    best, notes.favourite = trial, fav.moment_id
                if forced in trial.limit_out and fav.moment_id not in beyond:   # m387: their travel limit
                    beyond.append(fav.moment_id)
        plan = best if best is not None else solve([c for c in cands if c.moment_id not in loved_all], base_must)
        if best is None:   # no loved place fitted: the ones their own travel limit kept out are said
            plan.limit_out = sorted(set(plan.limit_out) | set(beyond))
    else:
        plan = solve(cands, base_must)

    stops, prev_point, prev_name, prev_exit = [], brief.start, brief.start_name, brief.start_name
    after_away = None   # m201: minutes allowed after plans away from the places, for the next stop's travel line
    for st in plan.stops:
        c = by_cand[st.moment_id]
        mode = travel.mode(prev_point, c.start)
        route = getattr(travel, "route", lambda a, b: None)(prev_point, c.start) if mode != "walk" else None
        if (blk := mine_block(st.moment_id, brief)):
            host = by_id.get(st.moment_id[st.moment_id.index("@") + 1:])
            place = (host.leave_name() if host else brief.start_name) if (host or stops) else brief.start_name
            near = f"near {place}" if stops else f"from {brief.start_name}"
            ahead, behind = blk.start_min - st.arrive_min, st.depart_min - blk.end_min   # never `post`: the weights
            gap = (f"we've left {ahead} min before and {behind} min after to get there and back" if ahead and behind else
                   f"we've left {ahead or behind} min {'before' if ahead else 'after'} to get {'there' if ahead else 'back'}"
                   if ahead or behind else "allow time to get there and back")
            what = (f"Somewhere else: {gap}." if blk.location == "elsewhere" else
                    f"Where isn't decided yet, so {gap}." if blk.away else
                    f"Your own time, {near}." if blk.kind == "plans" else
                    f"Yours to rest, shop or wander, {near}. Nothing is planned.")
            if blk.meal:
                what += " You're eating during these plans, so the day has no lunch stop."
            stop = {"title": blk.title, "approach": "", "what": what,
                    "best": "", "best_windows": [], "queue": 0, "moment_id": st.moment_id, "predicted": None,
                    "why": [], "mine": blk.kind, "mine_away": (ahead, behind) if blk.away else None,
                    "travel_text": "" if blk.away else leg_text(st.travel_min, mode, prev_name, prev_exit, None,
                                                                not stops, route)}
            nxt = (c.end, "your plans" if blk.away else place,
                   None if blk.away else prev_exit if host is None else host.exit_station())
        elif st.moment_id == "lunch@start":
            place = brief.start_name
            stop = {"title": f"Lunch near {place}", "approach": "",
                    "what": meal_what(brief), "best": "", "best_windows": [],
                    "queue": 0, "moment_id": st.moment_id, "predicted": None, "why": [],
                    "travel_text": leg_text(st.travel_min, mode, prev_name, prev_exit, place, not stops, route)}
            nxt = (c.end, place, brief.start_name)
        elif st.moment_id.startswith("dinner@"):
            host = by_id[st.moment_id[len("dinner@"):]]
            place = host.leave_name()
            stop = {"title": f"Dinner near {place}", "approach": "",
                    "what": meal_what(brief, dinner=True), "best": "", "best_windows": [],
                    "queue": 0, "moment_id": st.moment_id, "predicted": None, "why": [], "feel_word": "Dinner",
                    "travel_text": leg_text(st.travel_min, mode, prev_name, prev_exit, host.approach.from_, not stops, route)}
            nxt = (c.end, place, host.exit_station())
        elif st.moment_id.startswith("coffee@"):   # m382: a real venue, its seating and price as its pages state
            from . import coffee
            v = next(x for x in coffee.venues() if x.id == st.moment_id[len("coffee@"):])
            stop = {"title": f"A sit-down coffee at {v.name}", "approach": "",
                    "what": f"Time to sit down for a while. {coffee.seating_line(v)} {coffee.price_line(v)} "
                            f"{coffee.entry_line(v)}",
                    "best": "", "best_windows": [], "queue": 0, "moment_id": st.moment_id, "predicted": None, "why": [],
                    "feel_word": "Resting", "coffee_source": v.source, "coffee_estimate": v.price_gbp is None,
                    "travel_text": leg_text(st.travel_min, mode, prev_name, prev_exit, v.name, not stops, route)}
            nxt = (c.end, v.name, None)
        elif st.moment_id.startswith("lunch@"):
            host = by_id[st.moment_id[len("lunch@"):]]
            # the slot sits where the host card ends: after the host, that's where you are; otherwise (no end point
            # of its own) it's where you arrive for it, e.g. Cutty Sark DLR station before the Greenwich hill
            after_host = bool(stops) and _base(stops[-1]["moment_id"]) == host.id
            place = host.leave_name() if after_host or host.experience.end_point else \
                (clean(host.approach.from_) or host.leave_name())
            stop = {"title": f"Lunch near {place}", "approach": "",
                    "what": meal_what(brief), "best": "", "best_windows": [],
                    "queue": 0, "moment_id": st.moment_id, "predicted": None, "why": [],
                    "travel_text": leg_text(st.travel_min, mode, prev_name, prev_exit, host.approach.from_, not stops, route)}
            nxt = (c.end, place, host.exit_station())
        else:
            m = by_id[_base(st.moment_id)]
            worth = value_gbp(pop, b, m, cond, aspiration_match=asp[m.id])   # "worth about £V to you" (D88, D112)
            if place_fx or level_fx:   # m401: the same appeal the plan was chosen on, in pounds at their cost weight
                worth += (place_fx.get(m.id, 0.0) - level_fx) * 10.0 / -float(b[idx["cost_per_10gbp"]])
            stop = {"worth_gbp": round(worth) if worth >= 1 else None,   # D127: kept for the curve's heights only
                    "match": None,   # m275: the app's line is reasons.factor_line (api.py); never a chance of Good
                    "feel_word": feel_word(m), "reveal": is_reveal(m),   # D119: "How the day moves", "The reveal"
                    # the moment card's approach line (D112): from where, the path, where you arrive; card text only
                    # 19 Oct review: walking in from somewhere else, the card's station is the nearest one, not where
                    # you come from ("13 min on foot from Charing Cross" beside "From: Temple station" read as a slip)
                    "approach_steps": [{"label": k, "text": v} for k, v in
                                       (("Nearest station" if mode == "walk" and "station" in (m.approach.from_ or "").lower()
                                         and clean(m.approach.from_) != prev_name else "From", clean(m.approach.from_)),
                                        ("The way in", clean(m.approach.path)),
                                        ("You arrive", clean(m.place.name))) if v],
                    "title": m.display_title(), "approach": approach_text(m, walked_from_stop=True),
                    "what": clean(m.experience.what_happens), "best": clean(m.best_time.light),
                    "book_ahead": clean(m.best_time.book_ahead),   # journey audit: said on the stop
                    "checked": m.last_checked or "",   # journey round 2: "Checked on 8 Oct" on the stop
                    "hours": clean(m.best_time.hours),
                    "best_windows": m.best_windows(_sunset(brief)), "queue": m.experience.queue_min or 0,
                    "moment_id": m.id, "predicted": round(u_hat[m.id], 3),
                    # m401: the part of `predicted` that is this place's own effect, and (level_free) the person's
                    # own rating level, which `predicted` leaves out and a calibration check must add back. Kept
                    # with the stored plan for the evaluation, never sent (api.PRIVATE_STOP_KEYS); the keys exist
                    # only when their experiment made them, so a plan with no experiment is stored as before
                    **({"predicted_place": round(place_fx[m.id], 3)} if m.id in place_fx else {}),
                    **({"predicted_level": round(float(rating_level), 3)} if brief.level_free and rating_level else {}),
                    "why": contributions(pop, b, moment_features(m, cond, st.travel_min, asp[m.id])),
                    "travel_text": leg_text(st.travel_min, mode, prev_name, prev_exit, m.approach.from_, not stops, route)}
            nxt = (m.end(), m.leave_name(), m.exit_station())
            if st.moment_id.endswith("#dinner"):   # m334: a food card as the evening's dinner
                stop["feel_word"] = "Dinner"
        away = stop.pop("mine_away", None)
        stop.update({"key": st.moment_id,   # the planner's id ("<card>#lunch" when a food card is the lunch), for `keep`
                     # m201: plans away from the places show at their own times; the time either side is for travel
                     "arrive": hhmm(st.arrive_min + (away[0] if away else 0)),
                     "depart": hhmm(st.depart_min - (away[1] if away else 0)), "travel_min": st.travel_min,
                     "travel_mode": mode, "from": prev_name, "cost_gbp": c.cost_gbp,
                     "cost_kind": "food" if c.lunch or st.moment_id.startswith("dinner@") else "free" if c.mine
                     else "coffee" if st.moment_id.startswith("coffee@")   # m382: never a meal
                     else by_id[_base(st.moment_id)].price_kind(),
                     "rain_swap": "", "lunch": c.lunch, "familiar": _base(st.moment_id) == notes.favourite})
        if after_away is not None and not stop.get("mine"):   # m201: from plans we can't place, the allowance
            stop["travel_text"] = (f"Getting there: from your plans. We've allowed about {after_away} min."
                                   if after_away else "Getting there: from your plans. Allow time to get here.")
            stop["from"] = "your plans"
        after_away = away[1] if away else None
        stops.append(stop)
        prev_point, prev_name, prev_exit = nxt
    lunch_stop = next((s for s in stops if s["lunch"]), None)
    if lunch_stop is None and brief.lunch and spans_lunch(day_start, day_end):
        # m202: plans over lunchtime, with time either side, can leave no room for lunch: say so, never drop it silently
        for s in stops:
            blk = mine_block(s["moment_id"], brief) if s.get("mine") else None
            if blk and overlaps_lunch(blk) and not blk.meal:
                s["what"] += " There's no room for a lunch stop around them, so eat before or during them."
                break
    notes.lunch = (f"{lunch_stop['title']} at {lunch_stop['arrive']}" if lunch_stop else
                   "none fitted: add one by hand" if any(c.lunch for c in cands) else "the day doesn't span lunch")
    # Rain swaps are backups, not part of the planned day: a loved place can be one; a disliked place never is,
    # nor a place the person is predicted not to enjoy, nor one with a feature they clearly dislike (D102).
    dislikes = {w.name for w in named_weights(pop, post) if w.confident and w.direction == "dislikes"}
    allowed = {c.moment_id for c in real if u_hat[c.moment_id] >= floor
               and not any(moment_features(by_id[c.moment_id], cond, aspiration_match=asp[c.moment_id]).get(f, 0) >= 1.0
                           for f in dislikes)}
    own = {k: replace(c, utility=u_hat[_base(k)]) if _base(k) in u_hat else c for k, c in by_cand.items()}
    add_rain_swaps(stops, plan, by_id, own, allowed, brief, travel)   # backups ranked by the person's own weights
    # Only moments that fit the day's hours count as "left out" (D99: no evening cards in a 12:00-17:00 day)
    visited = {_base(s["moment_id"]) for s in stops}
    left_out = [{"moment_id": c.moment_id, "title": by_id[c.moment_id].title, "predicted": round(u_hat[c.moment_id], 3)}
                for c in sorted(real, key=lambda c: u_hat[c.moment_id], reverse=True)
                if fits_day(c, day_start, day_end) and c.moment_id not in visited][:3]
    all_ready = {m.id: m for m in moments}
    notes.loves = [(name, love_note(ids, all_ready, by_cand, plan, notes.favourite, familiar, brief, rain, travel))
                   for name, ids in loved]
    notes.dislikes = [(name, "kept out of the plan" if any(i in all_ready for i in ids) else "no moment card")
                      for name, ids in disliked]
    # the plan's worth by the person's own weights: stop utilities (a "lunch near X" slot scores 0) minus transfer
    # penalties. The stop count is fixed by the brief, so the floor and pace terms are the same for every plan
    legacy, full = replace(legs, loved_free=True), replace(legs, loved_free=False)   # m387: one definition each
    notes.value = round(sum(u_hat.get(_base(st.moment_id), 0.0) - legacy.penalty(st.travel_min, _base(st.moment_id) in loved_ids)
                            for st in plan.stops), 4)
    notes.value_full = round(sum(u_hat.get(_base(st.moment_id), 0.0) - full.penalty(st.travel_min)
                                 for st in plan.stops), 4)
    notes.limit_out = sorted({_base(k) for k in plan.limit_out})
    notes.search_capped = bool(plan.search_capped)   # m401: read by the evaluation's harness, never sent
    if by_value:
        # m403: each place counts for its appeal over the bar, plus the person's own weight on a fuller day (the
        # term the solver pays per place when the number isn't fixed; half the "packed day" weight, as it is two
        # more places in the question that estimates it), less every journey in full. Planned lengths and appeals
        # only: a stay lengthened after the solve earns nothing. A meal counts for the value the solver ranks one
        # meal against another by, on the person's own weights (the popularity nudge added back): a "lunch near X"
        # slot nothing, a dinner its bonus (m334), a named food card the person's liking for it. Without that a try
        # whose dinner is a food place they like, a journey away, looked worse than one with a "dinner near X"
        # slot, and a try with no dinner looked best of all (the second review, 5 Dec). The solver's bonus for
        # having a lunch at all is left out (nearly every try has one), and a meal is not measured against the
        # bar: the bar is for places.
        places = [st for st in plan.stops if (c := by_cand[st.moment_id]) and not (c.lunch or c.dinner or c.mine)
                  and not st.moment_id.startswith("coffee@") and _base(st.moment_id) in u_hat]
        meals = sum(by_cand[st.moment_id].utility + off.get(_base(st.moment_id), 0.0) for st in plan.stops
                    if by_cand[st.moment_id].lunch or by_cand[st.moment_id].dinner)
        # A seated rest (the feeling word "Resting") is part of the day and of its worth, but it is not one of the
        # places they asked for (the gate's G2a, m346): counted as one, a day of two places and a rest passed for
        # the three asked (found on the gate, 5 Dec: sam, 4 Dec)
        notes.choice_places = sum(not by_cand[st.moment_id].rest for st in places)
        notes.choice_value = round(float(sum(u_hat[_base(st.moment_id)] - bar + float(b[idx["packed_pace"]]) / 2.0
                                             for st in places) + meals
                                         - sum(full.penalty(st.travel_min) for st in plan.stops)), 4)
    notes.leg_cost = (lambda t, c: legacy.penalty(t, c in loved_ids), lambda t, c: full.penalty(t))   # m393
    return plan, stops, left_out, notes


def coffee_candidates(brief: Brief) -> list:
    """m382 `coffee`: a "sit-down coffee at <venue>" slot for each venue the brief offers, at the venue's own position
    and opening times that date; one a plan (`group`), never the day's first stop, scored as neutral (0) like the
    lunch slot: a pause, not an experience."""
    if not brief.coffee:
        return []
    from . import coffee
    by = {v.id: v for v in coffee.venues()}
    out = []
    for vid in brief.coffee:
        v = by.get(vid)
        wins = coffee.windows(v, brief.weekday, brief.date) if v else ()
        if wins:
            p = Point(lat=v.lat, lon=v.lon)
            out.append(Candidate(f"coffee@{vid}", p, p, coffee.COFFEE_MIN, wins, 0.0, coffee.cost(v), "coffee",
                                 "moment", rest=True))
    return out


def daylight_window(brief: Brief) -> tuple[int, int] | None:
    """m382: (sunrise, sunset) in minutes on the brief's date, where the day starts."""
    from datetime import date as _date
    from .sun import sunrise, sunset
    d = _date.fromisoformat(brief.date)
    up, down = sunrise(d, brief.start.lat, brief.start.lon), sunset(d, brief.start.lat, brief.start.lon)
    return (parse_hhmm(up), parse_hhmm(down)) if up and down else None


def clip_to_light(c: Candidate, up: int, down: int) -> Candidate:
    """m382: a daylight-only visit inside its access windows and between sunrise and sunset; windows too short for the
    visit are dropped (none left: the card can't be planned that day)."""
    w = tuple((max(a, up), min(b, down)) for a, b in c.windows if min(b, down) - max(a, up) >= c.duration_min)
    return replace(c, windows=w)


def love_note(ids: list[str], ready: dict[str, Moment], cands: dict, plan: DayPlan, favourite: str | None,
              familiar: bool, brief: Brief, rain: bool, travel: LondonEstimate) -> str:
    """Why a place the person loved is in the plan or not (D100): no card, closed, hours, budget, distance or the
    one-favourite rule. For Abram's review; never sent."""
    have = [i for i in ids if i in ready]
    if not have:
        return "no moment card yet"
    planned = {_base(st.moment_id) for st in plan.stops}
    if favourite in have:
        return "in the plan, as the familiar favourite"
    if planned & set(have):
        return "in the plan"
    day_start, day_end = parse_hhmm(brief.start_time), parse_hhmm(brief.end_time)

    def could_fit(m: Moment) -> bool:
        return (m.plannable() and m.open_on(brief.weekday, brief.date) and not (rain and m.best_time.weather == ["dry"])
                and fits_day(candidate_for(m, 0.0), day_start, day_end)
                and (brief.budget_gbp is None or (m.cost_gbp is not None and m.cost_gbp <= brief.budget_gbp)))
    # m255: an unknown price can't be checked against a budget, so it never passes as free

    # judge the place by its card that could fit the day, if any (the day boat, not the night boat)
    m = max((ready[i] for i in have), key=lambda m: (could_fit(m), cands[m.id].utility if m.id in cands else -99))
    if not m.plannable():
        why = "its card isn't complete yet"
    elif not m.open_on(brief.weekday, brief.date):
        why = f"closed on {DAY_NAMES.get((brief.weekday or '')[:3], brief.weekday)}"
    elif rain and m.best_time.weather == ["dry"]:
        why = "it's outdoors and rain is forecast"
    elif not fits_day(candidate_for(m, 0.0), day_start, day_end):
        hours = ", ".join(f"{hhmm(a)}–{hhmm(b)}" for a, b in m.windows())
        why = f"its hours ({hours}) don't fit {brief.start_time}–{brief.end_time}"
    elif brief.budget_gbp is not None and m.cost_gbp is None:
        why = "its price isn't known, so it can't be checked against your budget"
    elif brief.budget_gbp is not None and m.cost_gbp > brief.budget_gbp:
        why = f"it costs {_money(m.cost_gbp)}, over the {_money(brief.budget_gbp)} budget"
    elif familiar and favourite:
        why = f"only one familiar favourite per plan, and {_lower_article(ready[favourite].title)} fitted the day better"
    elif familiar:
        why = "it didn't fit alongside the other stops"
    else:
        why = "it scored lower than the stops chosen, with the travel between them"
    near = [travel.minutes(ready[_base(st.moment_id)].end(), m.start()) for st in plan.stops
            if _base(st.moment_id) in ready and m.start() is not None]
    if near:
        why += f"; about {round(min(near))} min from the nearest stop"
    return why


def _lower_article(title: str) -> str:
    first, _, rest = title.partition(" ")
    return f"{first.lower()} {rest}" if first in ("A", "An", "The") else title


def _outdoors(m: Moment) -> bool:
    return (m.features.place.get("outdoor_exposure") or 0) >= 2 or m.best_time.weather == ["dry"]


def add_rain_swaps(stops: list[dict], plan: DayPlan, by_id: dict[str, Moment], cands: dict, allowed: set[str],
                   brief: Brief, travel: LondonEstimate, max_min: float = 20.0) -> None:
    """D100: for each outdoor stop, an indoor or covered moment nearby that fits the same time, written as
    "If it rains: …". Each swap is used once, and only `allowed` moments are used (D102: the person's weights).
    If no stop gets one and there is no indoor stop, the best allowed indoor moment within 30 min of any stop (at
    any time of the day) goes on that stop."""
    day_start, day_end = parse_hhmm(brief.start_time), parse_hhmm(brief.end_time)
    planned = {_base(st.moment_id) for st in plan.stops}
    groups = {by_id[i].variant_of for i in planned if i in by_id and by_id[i].variant_of}
    # m355 (a review of d6c6ab6: Poppie's "£22… still fits your day's budget" against £70 was false: the day's fares were
    # left out): the day's spending as its summary counts it, fares included
    spend = sum(s["cost_gbp"] for s in stops) + transport_gbp(stops)
    # m355 (review: fish and chips offered as the rain option for a free view): a meal is never a rain option
    pool = [m for m in by_id.values() if m.id not in planned and m.id in allowed and m.id in cands
            and m.kind == "moment" and not m.meal and not _outdoors(m) and m.cost_kind != "food"
            and (m.features.place.get("food") or 0) < 2
            and (m.variant_of is None or m.variant_of not in groups)]
    used: set[str] = set()

    def pick(st, stop: dict, limit: float, any_time: bool, free_only: bool = False):
        here = by_id[_base(st.moment_id)].start()
        best = None
        for m in pool:
            if m.id in used or (free_only and (m.cost_gbp or 0) > 0):
                continue
            c = cands[m.id]
            lo, hi = (day_start, day_end) if any_time else (max(day_start, st.arrive_min - 30),
                                                             min(day_end, st.arrive_min + 30 + c.duration_min))
            if not fits_day(c, lo, hi):
                continue
            if brief.budget_gbp is not None and (m.cost_gbp is None or
                                                 spend - stop["cost_gbp"] + m.cost_gbp > brief.budget_gbp):
                continue                                   # m255: an unknown price never fits a budget as free
            t = travel.minutes(here, m.start())
            if t > limit:
                continue
            score = c.utility - 0.02 * t
            if best is None or score > best[0]:
                best = (score, m, t, travel.mode(here, m.start()))
        return best

    def line(m: Moment, t: float, mode: str, st=None, stop: dict | None = None, limit: float = 20.0,
             any_time: bool = False) -> str:
        """m353 (Abram, 25 Nov: "A rainy-day alternative can require a ticket… provided ODYS tells the traveller the
        admission price, whether booking is required, whether the alternative is already included in the day's
        budget, how far away it is, and whether there is a free alternative"): every paid option says all five."""
        how = "on foot" if mode == "walk" else "by Tube or bus"
        out = f"{m.display_title()}, about {max(5, math.ceil(t / 5) * 5)} min away {how}."
        cost = float(m.cost_gbp or 0)
        if cost <= 0:
            return out + " Free."
        here_cost = float((stop or {}).get("cost_gbp") or 0)
        more = cost - here_cost
        # m355 (review: "It costs £12, £12 more than this stop" read clumsily): the difference only when this stop costs too
        out += f" It costs {_money(cost)} a person" + (f", {_money(more)} more than this stop" if here_cost > 0 and more > 0
                                                       else "") + ", and "
        out += ("it still fits your day's budget." if brief.budget_gbp is not None else
                "that isn't in the day's cost above.")
        if m.best_time.book_ahead:
            out += f" Book ahead: {m.best_time.book_ahead.rstrip('.')}."
        if st is not None and (free := pick(st, stop, limit, any_time, free_only=True)):
            out += f" Free instead: {free[1].display_title()}, about {max(5, math.ceil(free[2] / 5) * 5)} min away."
        return out

    real = [(st, s) for st, s in zip(plan.stops, stops) if _base(st.moment_id) in by_id]
    outdoor = [(st, s) for st, s in real if _outdoors(by_id[_base(st.moment_id)])]
    for st, s in outdoor:
        if (hit := pick(st, s, max_min, any_time=False)):
            used.add(hit[1].id)
            s["rain_swap"] = line(hit[1], hit[2], hit[3], st, s, max_min)
            s["rain_swap_id"] = hit[1].id   # m341: so the app can swap to it in one tap
    indoor = [st for st, _ in real if (by_id[_base(st.moment_id)].features.place.get("outdoor_exposure") or 0) == 0]
    if outdoor and not used and not indoor:
        hits = [(h, s) for st, s in outdoor if (h := pick(st, s, 30.0, any_time=True))]
        if hits:
            hit, s = max(hits, key=lambda x: x[0][0])
            st0 = next(st for st, s0 in outdoor if s0 is s)
            s["rain_swap"] = line(hit[1], hit[2], hit[3], st0, s, 30.0, any_time=True)
            s["rain_swap_id"] = hit[1].id


GENERIC_STOP_MIN = 45   # GUESS: used when a generic stop has no `depart` time


_VERBS = {"walk", "take", "go", "enter", "leave", "cross", "follow", "climb", "step", "ride", "head", "turn",
          "come", "start"}


def _same_place(a: str, b: str) -> bool:
    a, b = a.lower().strip(), b.lower().strip()
    return bool(a and b) and (a in b or b in a)


def approach_text(m: Moment, walked_from_stop: bool = False, came_from: str | None = None) -> str:
    """How to arrive, as full sentences (D100): "From X station, walk ..." when the path starts with a verb, else
    "Start at X. <path>". The card's "from" is left out after a walk from the previous stop (you aren't coming
    from it), when the path already says where from, and when you are already coming from there."""
    path = _sentence(clean(m.approach.path))
    frm = clean(m.approach.from_)
    if (not frm or walked_from_stop or path.lower().startswith("from ")
            or (came_from and _same_place(came_from, frm))):
        return path
    if not path:
        return f"Start at {frm}."
    if path.split()[0].lower().strip(",:;") in _VERBS:
        return f"From {frm}, {path[0].lower()}{path[1:]}"
    return f"Start at {frm}. {path}"


def _sentence(text: str) -> str:
    return text + "." if text and text[-1] not in ".!?" else text


_MARKER = re.compile(r"\s*\((?:GUESS|CHECKED|FOUNDER|FRIEND|UNVERIFIED)\b[^)]*\)")


# D100: the transport estimate. Each Tube or bus leg is counted as one Zone 1 pay-as-you-go single, capped at the
# Zones 1-2 daily cap. Sources: TfL fare API (London Bridge -> Westminster, valid from 4 Jul 2026: £3.00 off-peak,
# £3.10 peak; read 2026-09-28) and TfL adult fares 2026 (daily cap £8.90; read 2026-09-27).
TUBE_FARE_GBP = 3.00


DAILY_CAP_GBP = 8.90


def clean(text: str | None) -> str:
    """Participant-facing text: drop the cards' internal notes, e.g. "(GUESS)" or "(CHECKED: ...)"."""
    return _MARKER.sub("", text or "").strip()


def _travel_line(s: dict) -> str:
    if "travel_text" in s:          # personal stops: worded in personal_plan (D102)
        return s["travel_text"]
    if s.get("travel_min") is None:
        return ""
    how = "on foot" if s["travel_mode"] == "walk" else "by Tube or bus"
    src = f" from {s['from']}" if s.get("from") else ""
    return f"Getting there: about {int(s['travel_min'])} min {how}{src}."


def _money(c: float) -> str:
    return f"£{c:,.0f}" if float(c).is_integer() else f"£{c:,.2f}"


def _cost(c: float | None) -> str:
    if c is None:                                  # m255: unknown is never shown as free
        return "price not known"
    return "free" if not c else _money(c)


def _cost_line(s: dict) -> str:
    """Never call food "entry" (D100)."""
    c = s.get("cost_gbp")
    if s.get("mine"):   # m200: the person's own time: what it costs is theirs to know
        return ""
    if c is None:       # m255: unknown is never "free"
        return "Price not known"
    if not c:
        return "Cost: free"
    if str(s.get("key") or s.get("moment_id") or "").startswith("coffee@"):   # m382: a stated price, or our estimate
        return f"Drink: about {_money(c)}, ODYS's estimate" if s.get("coffee_estimate") else f"Drink: {_money(c)}"
    if str(s.get("key") or s.get("moment_id") or "").startswith(("lunch@", "dinner@")):
        # m349 (Abram: "Never display an apparently precise £6 meal estimate against a generic 'café, pub or food
        # stall' recommendation without an underlying source"): a meal with no named place says it's an estimate
        return f"Food: about {_money(c)}, ODYS's estimate"
    return {"food": f"Food: about {_money(c)}", "ticket": f"Ticket: {_money(c)}",
            "hire": f"Hire: {_money(c)}"}.get(s.get("cost_kind") or "entry", f"Entry: {_money(c)}")


def transport_gbp(stops: list[dict]) -> float:
    legs = sum(1 for s in stops if s.get("travel_min") is not None and s.get("travel_mode") != "walk")
    return round(min(legs * TUBE_FARE_GBP, DAILY_CAP_GBP), 2)


def _leave(s: dict) -> str:
    return s.get("depart") or hhmm(parse_hhmm(s["arrive"]) + GENERIC_STOP_MIN)


def _best_line(s: dict) -> str:
    """"Best: …" only when the stop's own time matches (D100)."""
    if not s.get("best"):
        return ""
    a, b = parse_hhmm(s["arrive"]), parse_hhmm(_leave(s))
    return f"Best: {s['best']}" if any(lo < b and a < hi for lo, hi in s.get("best_windows") or []) else ""


ESTIMATE_MEAL = "The price is ODYS's planning estimate for a meal nearby, not a menu price."
ESTIMATE_FARES = (f"Fares are estimated: £{TUBE_FARE_GBP:.2f} a Tube or bus journey, at most £{DAILY_CAP_GBP:.2f} a day "
                  "(TfL's fares, read Sep 2026). TfL charges the real fare.")


def meal_what(brief: Brief, dinner: bool = False) -> str:
    """m345: a meal slot's words follow the meal the budget planned (daybudget.LUNCHES): a cheaper lunch reads as
    one, so "about £6" never sits beside "a café, pub or food stall"."""
    gbp = float(brief.lunch_gbp)
    if gbp >= 15:
        return "Pick a restaurant, pub or food hall nearby." if dinner else "Pick a café, pub or food stall nearby."
    if gbp > 0:
        return ("A cheaper dinner: a takeaway, café or market stall nearby." if dinner else
                "A cheaper lunch: a bakery, market stall or supermarket nearby.")
    return "Bring something to eat, or buy it nearby." if not dinner else "Eat wherever suits you nearby."


def say_estimates(stops: list[dict]) -> None:
    """m343 (Abram, 24 Nov: "clearly distinguish estimated costs, verified venue information, booking requirements
    and journey trade-offs"): a meal with no named place says its price is our estimate, and the day's first Tube or
    bus journey says how fares are estimated. A named place's own facts carry their "checked on" date already
    (`checked`). In place, on the app's stops; never for the blind Test B pair."""
    said = False
    for st in stops:   # m349: once a day, on the first meal it's true of (never the same sentence twice in a day)
        key = str(st.get("key") or st["moment_id"])
        if key.startswith(("lunch@", "dinner@")) and st.get("cost_gbp") and not said:
            say(st, ESTIMATE_MEAL)
            said = True
    first = next((st for st in stops if st.get("travel_mode") not in (None, "walk") and st.get("travel_min")), None)
    if first is not None:
        say(first, ESTIMATE_FARES)


def say_no_dinner(stops: list[dict], brief: Brief) -> None:
    """m334: a day that runs into the evening (to DINNER_FROM_END or later) with no dinner in it says so on its last
    stop, and why when it's the budget, never leaving it out silently. In place, on the app's stops."""
    if not stops or not brief.lunch or parse_hhmm(brief.end_time) < DINNER_FROM_END:
        return
    if any(str(s.get("key") or s["moment_id"]).startswith("dinner@") or "#dinner" in str(s.get("key") or "")
           or (s.get("cost_kind") == "food" and parse_hhmm(s.get("arrive") or "00:00") >= DINNER_START[0] - 30)
           for s in stops):   # a food stop in the evening (Beigel Bake at 17:56) is the dinner
        return
    dinner = round(float(brief.lunch_gbp) * DINNER_OF_LUNCH)
    spent = sum(float(s.get("cost_gbp") or 0) for s in stops) + transport_gbp(stops)
    if brief.budget_gbp is not None and spent + dinner > brief.budget_gbp:
        line = (f"Dinner isn't in the plan: with about {_money(dinner)} for it, today would go over your "
                f"{_money(brief.budget_gbp)} budget.")
    else:
        line = "Dinner isn't in the plan: no dinner stop fitted around the evening's places."
    say(stops[-1], line)


def plan_change(old: list[dict], new: list[dict], since: str | None = None) -> dict:
    """m336: what a replacement plan changes, from the stops as the app has them: the stops that left and came in, the
    finish, what it costs (entry, food and fares) and the time spent travelling, with one plain line saying it.
    m341: `since` (a time): "re-plan the rest of today" is compared with the part of the old day still ahead, so the
    stops already done aren't counted as left out."""
    if since:
        old = [st for st in old if parse_hhmm(st.get("depart") or "23:59") > parse_hhmm(since)]
    key = lambda st: str(st.get("key") or st["moment_id"])
    places = lambda sts: [st for st in sts if st.get("rateable")]
    gone = [st for st in places(old) if key(st) not in {key(x) for x in new}]
    came = [st for st in places(new) if key(st) not in {key(x) for x in old}]
    cost = lambda sts: round(sum(float(st.get("cost_gbp") or 0) for st in sts) + transport_gbp(sts), 2)
    travel = lambda sts: sum(int(st.get("travel_min") or 0) for st in sts)
    finish = lambda sts: sts[-1]["depart"] if sts else None
    out = {"out": [st["title"] for st in gone], "in": [st["title"] for st in came],
           "finish_before": finish(old), "finish_after": finish(new),
           "cost_before_gbp": cost(old), "cost_after_gbp": cost(new),
           "travel_before_min": travel(old), "travel_after_min": travel(new)}
    parts = []
    if gone and came:
        parts.append(f"Instead of {_short_title(gone[0]['title'])}: {_short_title(came[0]['title'])}"
                     + (f" and {len(came) - 1} more" if len(came) > 1 else "") + ".")
    elif came:
        parts.append(f"New: {', '.join(_short_title(st['title']) for st in came)}.")
    elif gone:
        parts.append(f"Left out: {', '.join(_short_title(st['title']) for st in gone)}.")
    if out["finish_after"] and out["finish_after"] != out["finish_before"]:
        parts.append(f"The day ends at {out['finish_after']} (was {out['finish_before']}).")
    d = round(out["cost_after_gbp"] - out["cost_before_gbp"], 2)
    if abs(d) >= 0.5:
        parts.append(f"It costs about {_money(abs(d))} {'more' if d > 0 else 'less'}.")
    t = out["travel_after_min"] - out["travel_before_min"]
    if abs(t) >= 5:
        parts.append(f"{abs(t)} min {'more' if t > 0 else 'less'} getting around.")
    out["text"] = " ".join(parts) or "Nothing else changes."
    return out


def summary_lines(brief: Brief, stops: list[dict]) -> list[str]:
    """The plan's two header lines: where and when it starts, with the lunch, and what it costs (D100)."""
    spend, fare = sum(s["cost_gbp"] for s in stops), transport_gbp(stops)
    money = (f"about {_money(spend)} for food and entry" if spend else "free entry") + \
            (f", plus about {_money(fare)} transport" if fare else ", all on foot")
    lunch = ", including lunch" if any(s.get("lunch") for s in stops) else ""
    return [f"Start: {brief.start_name} at {brief.start_time} · {len(stops)} stops{lunch}", f"Costs: {money}"]


def plan_totals(stops: list[dict], travel: LondonEstimate) -> dict:
    """The app's summary line (D110): cost per person, walking between stops and the finish time.

    Walking counts the legs planned on foot, at the planner's walking pace (a GUESS, travel.py); walking inside a
    stop and to and from stations is not included, so the app says "between stops"."""
    spend, fare = sum(s["cost_gbp"] for s in stops), transport_gbp(stops)
    walk_min = sum(s["travel_min"] or 0 for s in stops if s.get("travel_mode") == "walk")
    # m355 (Abram, 25 Nov: "Walking and public transport must have separate measurements… Keep the overall journey
    # measurement, but don't combine everything into one number"): the Tube or bus legs (door to door: the walk to the
    # station and the wait are inside the estimate) and the waits the day states, apart from walking
    transit_min = sum(s["travel_min"] or 0 for s in stops if s.get("travel_mode") not in (None, "walk"))
    wait_min = sum(int(s.get("free_before_min") or 0) for s in stops if s.get("free_before_kind") == "wait")
    return {"cost_gbp": round(spend + fare, 2), "spend_gbp": round(spend, 2), "transport_gbp": fare,
            "walk_min": round(walk_min), "walk_km": round(walk_min * travel.walking.speed_m_per_min / 1000, 1),
            "transit_min": round(transit_min), "transit_legs": sum(1 for s in stops if s.get("travel_mode") not in
                                                                  (None, "walk") and s.get("travel_min")),
            "wait_min": wait_min, "journey_min": round(walk_min + transit_min),
            "finish": stops[-1]["depart"] if stops else None}


def _header(label: str, brief: Brief, stops: list[dict]) -> list[str]:
    return [f"Plan {label}: {brief.day_label}", *summary_lines(brief, stops)]


def _stop_lines(s: dict) -> list[str]:
    parts = (_travel_line(s), s.get("approach"), s.get("what"),
             s.get("queue") and f"Allow about {int(s['queue'])} min to queue.", _best_line(s), _cost_line(s),
             s.get("rain_swap") and f"If it rains: {s['rain_swap']}")
    return [x for x in parts if x]


# ---- the app's view of a plan (D107) --------------------------------------------------

# The priors' labels are written for Abram's review ("... inspires them"); the app speaks to the person
APP_LABELS = {"aspiration_match": "one of your interests"}   # D110: plain words, not "fields that inspire you"

# D119: one word for the kind of moment a stop is, on "How the day moves" and the stop's line. It comes from the
# card's tags, so it's the same for everyone: a description of the moment, never a prediction about the person.
# First match wins; a card can set its own (`feel_word`) when the tags pick a poor one.
FEEL_RULES = (
    ("Awe", lambda t: t("awe") >= 2),
    ("Active", lambda t: t("active") >= 2),
    ("Absorbed", lambda t: t("absorption") >= 2),
    ("Big views", lambda t: t("movement_views") >= 2),
    ("Calm", lambda t: t("green_nature") >= 2),
    ("Lively", lambda t: t("food") >= 2),
    ("Wonder", lambda t: t("contrast_reveal") >= 2),
    ("Curious", lambda t: t("history_culture") >= 2),
)


# D127 (algorithm review, 20 Oct) put words on the rating model's chance of "Good" or better, P(y >= 3) =
# F(scale * u - c_2|3): "A strong match for you" at 75%, "A good match" at 50%. m275 (Abram, 12 Nov): those lines
# aren't checked against real ratings yet, so the app no longer shows them (reasons.factor_line names the factors
# instead). The bands stay inside the Brain, for ranking (triplength) and for checking calibration (evaluation.py).
MATCH_STRONG, MATCH_GOOD = 0.75, 0.5


def match_band(pop: PopulationModel, u: float) -> str:
    """"strong", "good" or "other": the internal band of the chance of Good, never shown to the person."""
    c = pop.cutpoints["rating"][1]
    p = 1.0 / (1.0 + math.exp(-(pop.scales["rating"] * u - c)))
    return "strong" if p >= MATCH_STRONG else ("good" if p >= MATCH_GOOD else "other")


def feel_word(m: Moment | None) -> str:
    """"Lunch" for a lunch slot; "Wandering" for an area vibe (D72); else the first rule the card's tags meet."""
    if m is None:
        return "Lunch"
    if m.feel_word:
        return m.feel_word
    if m.kind == "area":
        return "Wandering"
    t = lambda name: m.tag(name) or 0
    return next((w for w, rule in FEEL_RULES if rule(t)), "Easy")


def is_reveal(m: Moment | None) -> bool:
    """D119: the arrival is the moment (a strong contrast/reveal tag), so the app marks it "The reveal"."""
    return m is not None and (m.tag("contrast_reveal") or 0) >= 2


def stop_point(stop_id: str, by_id: dict[str, Moment], brief: Brief) -> Point | None:
    """Where a stop's map pin goes: the card's start, or for a flexible lunch slot, where it sits."""
    if stop_id.startswith("mine") and (b := mine_block(stop_id, brief)) and b.away:
        return None   # m201: we don't know where they are, so no pin
    if stop_id == "lunch@start" or (stop_id.startswith("mine") and stop_id.endswith("@start")):
        return brief.start
    if stop_id.startswith("coffee@"):   # m382: the venue's own position
        from . import coffee
        v = next((x for x in coffee.venues() if x.id == stop_id[len("coffee@"):]), None)
        return Point(lat=v.lat, lon=v.lon) if v else None
    if stop_id.startswith(("lunch@", "dinner@")) or stop_id.startswith("mine"):
        host = by_id.get(stop_id[stop_id.index("@") + 1:])
        return host.end() if host else None
    m = by_id.get(_base(stop_id))
    return m.start() if m else None


def app_stop(s: dict, point: Point | None) -> dict:
    """One stop as the app shows it: the same wording as the Test B plans, plus a map pin and "chosen for"."""
    return {"moment_id": s["moment_id"], "key": s.get("key", s["moment_id"]), "title": s["title"],
            "arrive": s["arrive"], "depart": s["depart"],
            "travel_min": s["travel_min"], "travel_mode": s["travel_mode"], "travel_text": s.get("travel_text", ""),
            "approach": s["approach"], "what": s["what"], "queue_min": s.get("queue") or 0,
            "best_text": _best_line(s), "cost_gbp": s["cost_gbp"], "cost_kind": s["cost_kind"],
            "cost_text": _cost_line(s), "rain_swap": s["rain_swap"], "rain_swap_id": s.get("rain_swap_id"),
            "lunch": s["lunch"],
            "familiar": s.get("familiar", False),
            "rateable": not s["moment_id"].startswith(("lunch@", "dinner@", "mine", "coffee@")),
            "mine": s.get("mine"),   # m200: "plans" or "free" for the person's own time, else None
            "worth_gbp": s.get("worth_gbp"),
            "match": s.get("match"),
            "feel_word": s.get("feel_word") or ("Your time" if s.get("mine") else "Lunch"),
            "reveal": s.get("reveal", False),   # D119
            "approach_steps": s.get("approach_steps") or [],
            "book_ahead": s.get("book_ahead") or "",
            "checked": s.get("checked") or "",
            "hours": s.get("hours") or "",
            "best_light": s.get("best") or "",     # the card's light line, whatever the stop's time (D112)
            "best_window": next((f"{hhmm(a)}–{hhmm(b)}" for a, b in s.get("best_windows") or []), ""),
            "pin": point.model_dump() if point else None,
            "chosen_for": [APP_LABELS.get(w["feature"], w["label"]) for w in s.get("why") or []
                           if w["contribution"] > 0][:2],
            "why": s.get("why") or [], "lines": _stop_lines(s)}


def generic_app_stop(i: int, s: dict) -> dict:
    """Build 2: a stop of the generic Test B plan (testb.generic_stops) as the app shows it. It has no card, so no
    photo, map pin or feeling word; it can still be rated after the visit, as "generic:<i>"."""
    out = app_stop({**s, "moment_id": f"generic:{i}", "depart": _leave(s), "travel_text": _travel_line(s)}, None)
    out["feel_word"] = "Lunch" if s.get("lunch") else None
    return out


# Build 2: what the blind Plan 1 / Plan 2 pair may show of a stop. Both plans are reduced to the same text fields
# (the Test B plan format), so photos, map pins, feeling words and reasons can't give the personal plan away
BLIND_FIELDS = ("title", "arrive", "depart", "travel_min", "travel_mode", "travel_text", "approach", "what",
                "queue_min", "best_text", "cost_gbp", "cost_kind", "cost_text", "rain_swap", "lunch", "lines")


_SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")


def _first_sentence(text: str | None) -> str:
    return _SENTENCE_END.split(text.strip(), maxsplit=1)[0] if text else ""


def blind_stop(s: dict, label: str, i: int) -> dict:
    """D127 (screen review round 2, 20 Oct): the cards' stories are longer and their titles subtitled, while the
    generic plan's lines are short, so a tester could pick the plan that reads richer, or spot which is which. In the
    blind view both plans get the same shape: the title up to its colon, one sentence for the way in and one for what
    happens."""
    out = {k: s.get(k) for k in BLIND_FIELDS}
    title = (s.get("title") or "").split(": ", 1)[0]
    approach, what = _first_sentence(s.get("approach")), _first_sentence(s.get("what"))
    queue = s.get("queue_min")
    lines = [s.get("travel_text"), approach, what, queue and f"Allow about {int(queue)} min to queue.",
             s.get("best_text"), s.get("cost_text"), s.get("rain_swap") and f"If it rains: {s['rain_swap']}"]
    out.update(title=title, approach=approach, what=what, lines=[x for x in lines if x])
    out.update(moment_id=f"plan{label}-{i}", key=f"plan{label}-{i}", familiar=False, rateable=False, pin=None,
               chosen_for=[], why=[], reasons=[], card=None, worth_gbp=None, match=None, feel_word=None, reveal=False,
               approach_steps=[], best_light="", best_window="")
    return out


def on_ride_course(stops: list[dict], by_id: Mapping[str, Moment], loved: set[str] | frozenset[str]) -> bool:
    """m372: a stop whose pin lies along a ride's own course the same day (planner.along_ride), a place they didn't
    love: the London gate's G12 check. The solver applies the same rule to a stop's end point; this reads the pin, so
    a search that finds a day the two disagree on can be told apart (searchtime.escalate's `worse`)."""
    from .planner import along_ride
    rides = [by_id[b] for st in stops if (b := st["moment_id"].split("#")[0]) in by_id and by_id[b].route]
    for m in rides:
        c = candidate_for(m, 0.0)
        for st in stops:
            b = st["moment_id"].split("#")[0]
            if b != m.id and b not in loved and st.get("pin") and along_ride(Point(**st["pin"]), c):
                return True
    return False
