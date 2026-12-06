"""The day planner: an orienteering problem with time windows in OR-Tools (Area 4).

Each candidate moment is an optional stop. Its prize is its predicted utility for this person
above a floor (by default the 2|3 rating threshold, so a stop enters the plan only if it is
predicted to feel at least "fine"). Transfers cost utility through the person's own transfer
weights, with the thresholds from `features.leg_features`. The solver chooses and orders stops.
It never writes text: the LLM explanation comes later, from the structured `why` of each stop.

Peak-end (D8, D15) is a toggle, off by default: when on, the planner solves once per candidate
final stop and adds an end bonus for how good the last stop is, then keeps the best plan.

Two rules for the seed moments (D72):
- variants of one moment (the same boat ride by day and by night) share a `group`, and a plan
  holds at most one of them;
- "area vibe" entries (a Soho wander, outdoor dining streets) are capped at `max_areas` per day
  (default 1) and are never reported as the day's peak, because they fill a day rather than make it.

The person's own time (m200, product direction step 2): "Your plans 13:00-15:00" or "Free time 16:00-18:00" is a
block the plan goes around. It comes as one slot beside each place (and the start), pinned to its times; at most one
of a block's slots is in a plan, and a large bonus (`MINE_BONUS`, as lunch's) brings one in whenever the day allows,
so the block sits beside one of the day's places (wherever the travel is least). It isn't one of the day's places. (An "exactly one" rule left the
solver's first, greedy solution with nothing to aim for, and days with a block went unplanned: 6 Nov.)

One rule for the day's shape (D127, from the algorithm review, 20 Oct): at most `max_theme` (2) history-and-culture
stops a day, and never two of them in a row, so a day isn't three museums back to back (35% of simulated personal
plans had two in a row). Lunch doesn't count, and a lunch between two of them breaks the run.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, replace

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from .features import leg_features, moment_features
from .moments import Moment, Point
from .travel import TravelTimes

DET_CAP_MIN_S = 10.0   # m401 (Batch 21): with a solution count, the time limit is only a safety cap: at least this long
DET_CAP_FACTOR = 20    # ... and at least this many times the limit it replaces
SCALE = 1000  # utility units → integer solver cost; travel adds 1 per minute as a tie-breaker
MINE_BONUS = 50.0   # m200: the person's own time outweighs any place (lunch's bonus is 5)
FLOOR_SPARES = 3    # m206 (GUESS): when the floor is lowered to fill a day, this many more of the best cards come in


@dataclass(frozen=True)
class Candidate:
    moment_id: str
    start: Point
    end: Point
    duration_min: int
    windows: tuple[tuple[int, int], ...]   # the visit must fit inside one window (minutes from midnight)
    utility: float                          # moment-level score for this person and these conditions
    cost_gbp: float = 0.0                   # per person, for the budget constraint
    group: str | None = None                # variants of one moment: at most one per plan
    kind: str = "moment"                    # "moment" or "area" (area vibe)
    lunch: bool = False                     # D102: a meal stop; a plan holds at most one, and `lunch_bonus` pulls one in
    theme: str | None = None                # D127: "history" for a history-and-culture stop (at most 2, never in a row)
    mine: str | None = None                 # m200: the person's own block this slot stands for (exactly one per block)
    loved: bool = False                     # m331: a place they said they loved: its journey costs only the usual amount
    rest: bool = False                      # m331: a rest (feel word "Resting"): never the day's first stop
    ride: bool = False                      # m333: a ride (the river bus): reached from somewhere near its start
    dinner: bool = False                    # m334: a dinner (a "dinner near X" slot or a food card): one a plan
    route: tuple[Point, ...] = ()           # m353: a ride's course (its stops), start to end
    # m378 history_kinds: a kind of experience, at most one a day, apart from `group` so a day-and-night variant is held
    # to both. Last, so no positional construction (candidate_for passes kind by position) can shift into it.
    kind_group: str | None = None


ALONG_M, ENDS_M = 700, 1500   # m353: within 700 m of a ride's course, and more than 1.5 km from where it starts and ends


def _seg_m(p: Point, a: Point, b: Point) -> float:
    """Metres from p to the segment a-b (an equirectangular projection: fine within a city)."""
    k = math.cos(math.radians(p.lat))
    ax, ay, bx, by, px, py = a.lon * k, a.lat, b.lon * k, b.lat, p.lon * k, p.lat
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy)) * 111_320


def along_ride(p: Point, ride: Candidate) -> bool:
    """m353: p lies on the stretch of a ride's course away from its two ends (going there means going back over it)."""
    pts = ride.route
    if len(pts) < 2:
        return False
    if min(_seg_m(p, a, b) for a, b in zip(pts, pts[1:])) > ALONG_M:
        return False
    return _seg_m(p, pts[0], pts[0]) > ENDS_M and _seg_m(p, pts[-1], pts[-1]) > ENDS_M


def on_course(o: "Candidate", ride: "Candidate") -> bool:
    """m374 (batch 12): a stop is on a ride's course if its start or its end is (along_ride). The London gate judges
    a stop by its map pin, the card's start; this rule read only the end, so a longer search found a day the two
    disagreed on (the Millennium Bridge, then the Uber Boat past it: validation/solver-time/report.md §3)."""
    return along_ride(o.start, ride) or along_ride(o.end, ride)


def candidate_for(m: Moment, utility: float, weekday: str | None = None, date: str | None = None) -> Candidate:
    """The planner's view of a plannable moment."""
    return Candidate(m.id, m.start(), m.end(), int(round(m.duration_min())), tuple(m.windows(weekday, date)),
                     float(utility), float(m.cost_gbp or 0.0), m.variant_of, m.kind,
                     theme="history" if moment_features(m).get("history_culture", 0) >= 1 else None,
                     rest=(m.feel_word or "") == "Resting", route=tuple(m.route))


@dataclass(frozen=True)
class LegWeights:
    transfer_15_30: float
    transfer_30_plus: float
    packed_pace: float = 0.0   # plan-level: 5 stops vs 3, spread as β/2 per stop
    # m331 (Abram, 24 Nov: "a peaceful day involves spending more time in the right neighbourhood, not visiting more
    # places"): the person's own pace scales the cost of a journey (`pace_mult`), and every minute past a short walk
    # adds `per_min`, so a day keeps to its part of town. A journey to a place they said they loved costs only the
    # usual amount: distance never overrides a strong preference.
    pace_mult: float = 1.0
    per_min: float = 0.0
    # m387 (Abram, Batch 18: "a loved place does not make its journey free"): with `travel_budget_v2` this is False and
    # every journey pays its full cost for the person's pace; the place's value lives in its predicted enjoyment
    loved_free: bool = True

    def penalty(self, travel_min: float, loved: bool = False) -> float:
        h = leg_features(travel_min)
        base = max(0.0, -(self.transfer_15_30 * h["transfer_15_30"] + self.transfer_30_plus * h["transfer_30_plus"]))
        if loved and self.loved_free:
            return base
        return base * self.pace_mult + self.per_min * max(0.0, float(travel_min or 0) - WALK_MIN)


# m331: journey costs by the person's stated pace (onboarding's "gentle / medium / full on"), as (multiplier on the
# transfer penalties, cost per minute past WALK_MIN). Calibrated on the London gate's six travellers (24 Nov). No stated
# pace keeps the old costs, so the generic plan and anyone who skipped the question plan as before.
WALK_MIN = 15
PACE_TRAVEL = {"gentle": (2.0, 0.02), "medium": (1.0, 0.008), "full_on": (0.7, 0.004)}


@dataclass(frozen=True)
class PlannedStop:
    moment_id: str
    arrive_min: int
    depart_min: int
    travel_min: int
    utility: float
    leg_penalty: float


@dataclass
class DayPlan:
    stops: list[PlannedStop]
    value: float                      # Σ(utility − floor) − Σ leg penalties (+ end bonus if on)
    peak_moment_id: str | None
    end_bonus_applied: bool
    dropped: list[str] = field(default_factory=list)
    status: str = "ok"
    objective: int | None = None      # the solver's own cost (lower is better): compares two searches of one model
    limit_out: list[str] = field(default_factory=list)   # m387: must-do stops left out by the traveller's travel limit
    # m401 (Batch 21): a solution-count search (`solutions_per_s`) ran into its time cap instead of its count, so the
    # plan is not guaranteed to be the same on another run. Always False for the usual wall-clock search.
    search_capped: bool = False


def hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def parse_hhmm(s: str) -> int:
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def _start_ranges(c: Candidate, day_start: int, day_end: int) -> list[tuple[int, int]]:
    """Allowed service-start times: inside a window and inside the day, with room to finish."""
    out = []
    for lo, hi in c.windows:
        lo2, hi2 = max(lo, day_start), min(hi, day_end) - c.duration_min
        if lo2 <= hi2:
            out.append((lo2, hi2))
    return out


def fits_day(c: Candidate, day_start: int, day_end: int) -> bool:
    """Whether the moment can be done at all between `day_start` and `day_end` (e.g. not an evening card in a day
    that ends at 17:00)."""
    return bool(_start_ranges(c, day_start, day_end))


# m326 (Abram, 24 Nov: "labelling a wait … doesn't necessarily make it a good travel experience"): the objective's
# cost for each minute spent waiting before a stop (its best time or its opening), in the solver's units (SCALE per
# unit of utility). Chosen on the London gate's six travellers (validation/london-examples/gate.md).
WAIT_COST = 5.0
EXTRA_STOP_BONUS = 0.5   # m331: per place, in utility units, on a try with extra places (plan_day)
PACE_TRAVEL_BUDGET = {"gentle": 60, "medium": 90, "full_on": 120, "unstated": 90}   # m333: travel a day, minutes
TRAVEL_OVER_COST = 5    # m333: per minute of a day's travel over its pace's budget: the same as a minute's wait
                        # (swept 0-20 on the London gate, 24 Nov; see _solve)
# m387 `travel_steep` (with `travel_budget_v2`, Batch 18): past the soft target plus STEEP_AFTER minutes (the London gate's own allowance,
# G11), each further minute of travel that isn't a journey to a place the traveller explicitly asked for costs
# STEEP_OVER_COST, so a deeper or shallower search finds the same compact day. Still a cost, never a rule: a day worth
# the journeys can go past it, and says so. Chosen on the London gate (validation/planner-experiments/budget-b18.md).
STEEP_AFTER = 20
STEEP_OVER_COST = 50
RIDE_APPROACH_MAX = 20  # m333: the stop before a ride is at most this far from where the ride starts...
RIDE_FAR_COST = 2.0     # ...or, for a ride that is the day's must-do (a loved one), the journey to it costs this
                        # much more (utility units), so it follows a stop near its start where the day has one
START_LATE_COST = 1   # m331: per minute of setting off after the day's start (a tie-breaker; see _solve)   # 0 → 5: stated waits 15 → 11, minutes 802 → 557, early ends unchanged (24 Nov)


def _matrices(cands: list[Candidate], start_point: Point, travel: TravelTimes, buffer_walk_min: int,
              buffer_transit_min: int) -> tuple[list[list[int]], list[list[int]]]:
    """The day's journey minutes T (node 0 is the start) and the D100 buffers B between stops.

    m385 (Batch 17, profiled): each distinct pair of points is asked of `travel` once. The lunch and dinner slots
    beside every place stand at that place's point, so the friends' 189-candidate Friday has about 40 distinct points:
    some 1,600 look-ups instead of 36,000 for T and as many again for B (0.1 s of every solve's set-up). The values
    are the same ones, so the matrices are identical (tests/test_planner_fast.py)."""
    n = len(cands)
    sk = [(c.start.lat, c.start.lon) for c in cands]
    ek = [(c.end.lat, c.end.lon) for c in cands]
    mins: dict = {}

    def minutes(a: Point, ka: tuple, j: int) -> int:
        k = (ka, sk[j - 1])
        if k not in mins:
            mins[k] = math.ceil(travel.minutes(a, cands[j - 1].start))
        return mins[k]

    T = [[0] * (n + 2) for _ in range(n + 2)]
    k0 = (start_point.lat, start_point.lon)
    for j in range(1, n + 1):
        T[0][j] = minutes(start_point, k0, j)
        for i in range(1, n + 1):
            if i != j:
                T[i][j] = minutes(cands[i - 1].end, ek[i - 1], j)
    # D100: a small buffer between two stops (more after a Tube or bus leg), so a plan is never packed to the
    # minute. It only moves arrival times; the travel minutes shown to people stay the estimate.
    mode = getattr(travel, "mode", None)
    modes: dict = {}
    B = [[0] * (n + 2) for _ in range(n + 2)]
    if buffer_walk_min or buffer_transit_min:
        for i in range(1, n + 1):
            for j in range(1, n + 1):
                if i != j and not (cands[i - 1].mine or cands[j - 1].mine):   # m202: the person's own time has
                    # its own allowance either side (or sits where they are), so no extra gap beside it
                    if mode is None:
                        transit = False
                    else:
                        k = (ek[i - 1], sk[j - 1])
                        if k not in modes:
                            modes[k] = mode(cands[i - 1].end, cands[j - 1].start) != "walk"
                        transit = modes[k]
                    B[i][j] = buffer_transit_min if transit else buffer_walk_min
    return T, B


def _solve(cands: list[Candidate], start_point: Point, day_start: int, day_end: int,
           travel: TravelTimes, legs: LegWeights, floor: float, max_stops: int,
           forced_last: int | None, time_limit_s: float, max_wait_min: int,
           min_stops: int | None = None, budget_gbp: float | None = None,
           must_include: frozenset[str] = frozenset(), stop_bonus: float = 0.0,
           max_areas: int = 1, buffer_walk_min: int = 0, buffer_transit_min: int = 0,
           lunch_bonus: float = 0.0, lunch_not_first: bool = False, max_theme: int = 2,
           theme_adjacent: bool = False,
           max_places: int | None = None, fixed_count: bool = False,
           strategy: str = "PARALLEL_CHEAPEST_INSERTION", seeded: bool = False,
           travel_budget_min: int | None = None, weak_below: float | None = None,
           weak_max: int | None = None, weak_ids: frozenset[str] = frozenset(),
           solutions_per_s: float | None = None,
           fast: bool = False, travel_max_min: int | None = None, soft_skip: frozenset[str] = frozenset(),
           steep_cost: int = 0) -> DayPlan | None:
    n = len(cands)
    START, END = 0, n + 1
    ranges = [_start_ranges(c, day_start, day_end) for c in cands]
    T, B = _matrices(cands, start_point, travel, buffer_walk_min, buffer_transit_min)
    service = [0] + [c.duration_min for c in cands] + [0]

    manager = pywrapcp.RoutingIndexManager(n + 2, 1, [START], [END])
    routing = pywrapcp.RoutingModel(manager)

    def time_of(i: int, j: int) -> int:
        return service[i] + (0 if j == END else T[i][j] + B[i][j])

    def time_cb(fi, ti):   # today's search: the same value, called back per arc (kept as it was, for a fair baseline)
        i, j = manager.IndexToNode(fi), manager.IndexToNode(ti)
        return service[i] + (0 if j == END else T[i][j] + B[i][j])

    # m385 `fast_search` (experiment): the same values, precomputed per node pair and handed to OR-Tools as matrices
    # and vectors, so the search reads them in C++ instead of calling back into Python (profiled, 1 Dec: on the
    # friends' 189-candidate day the first solution alone took 0.44 s of the 1 s, almost all of it in callbacks)
    nodes = range(n + 2)
    time_idx = (routing.RegisterTransitMatrix([[time_of(i, j) for j in nodes] for i in nodes]) if fast
                else routing.RegisterTransitCallback(time_cb))
    routing.AddDimension(time_idx, max_wait_min, day_end, False, "Time")
    tdim = routing.GetDimensionOrDie("Time")
    tdim.CumulVar(routing.Start(0)).SetRange(day_start, min(day_start + max_wait_min, day_end))
    tdim.CumulVar(routing.End(0)).SetRange(day_start, day_end)
    if WAIT_COST:   # m326 (the London gate): waiting for a stop's time costs a little, so routes that idle lose
        tdim.SetSlackCostCoefficientForAllVehicles(int(round(WAIT_COST)))
        # m331: setting off after the day's start costs a minute's worth per minute, a tie-breaker: with nothing to
        # wait for, go when the first place opens; a wait the day needs goes before the first stop (time at the stay)
        # rather than in the middle of the day (WAIT_COST). Tried and dropped (24 Nov, the London gate): a start cost
        # at WAIT_COST ended days early instead (Priya's Sunday, 145 min early); a cost per minute of finishing
        # early started days an hour late to finish "on time", rewarded longer walks, and once planned nothing
        # rather than one good place (OR-Tools leaves an empty route's costs out).
        tdim.SetCumulVarSoftUpperBound(routing.Start(0), day_start, START_LATE_COST)

    pens: dict = {}

    def cost_of(i: int, j: int) -> int:
        if j == END:
            return 0
        t = T[i][j]
        # m333: a must-do ride (a loved one) reached from far away costs more (see the rule below)
        far = RIDE_FAR_COST if cands[j - 1].ride and cands[j - 1].moment_id in must_include \
            and t > RIDE_APPROACH_MAX else 0.0
        k = (t, cands[j - 1].loved, far)
        if k not in pens:   # the same value, worked out once per (minutes, loved, far)
            pens[k] = int(round(SCALE * (legs.penalty(t, cands[j - 1].loved) + far))) + t
        return pens[k]

    def cost_cb(fi, ti):
        i, j = manager.IndexToNode(fi), manager.IndexToNode(ti)
        if j == END:
            return 0
        t = T[i][j]
        far = RIDE_FAR_COST if cands[j - 1].ride and cands[j - 1].moment_id in must_include \
            and t > RIDE_APPROACH_MAX else 0.0
        return int(round(SCALE * (legs.penalty(t, cands[j - 1].loved) + far))) + t

    routing.SetArcCostEvaluatorOfAllVehicles(
        routing.RegisterTransitMatrix([[cost_of(i, j) for j in nodes] for i in nodes]) if fast
        else routing.RegisterTransitCallback(cost_cb))

    def unary(f, cb) -> int:   # a per-node value: a vector (fast_search), else today's callback
        return routing.RegisterUnaryTransitVector([f(i) for i in nodes]) if fast else \
            routing.RegisterUnaryTransitCallback(cb)

    # m200: the person's own time isn't one of the places; m346 (the London gate, G2a): nor is dinner, which comes on
    # top of the places they asked for and never takes one of them
    count_idx = unary(
        lambda i: 1 if 1 <= i <= n and not cands[i - 1].mine and not cands[i - 1].dinner else 0,
        lambda fi: 1 if 1 <= manager.IndexToNode(fi) <= n and not cands[manager.IndexToNode(fi) - 1].mine
        and not cands[manager.IndexToNode(fi) - 1].dinner else 0)
    routing.AddDimension(count_idx, 0, max_stops, True, "Stops")
    if min_stops:
        routing.GetDimensionOrDie("Stops").CumulVar(routing.End(0)).SetMin(min(min_stops, max_stops))
    if max_places is not None:   # m202: lunch that can't fit is never replaced by a place the person didn't ask for
        places_idx = unary(
            lambda i: 1 if 1 <= i <= n and not cands[i - 1].mine and not cands[i - 1].lunch
            and not cands[i - 1].dinner else 0,
            lambda fi: 1 if 1 <= manager.IndexToNode(fi) <= n and not cands[manager.IndexToNode(fi) - 1].mine
            and not cands[manager.IndexToNode(fi) - 1].lunch and not cands[manager.IndexToNode(fi) - 1].dinner else 0)
        routing.AddDimension(places_idx, 0, max_places, True, "Places")
    if budget_gbp is not None:
        cost_idx = unary(
            lambda i: math.ceil(cands[i - 1].cost_gbp) if 1 <= i <= n else 0,
            lambda fi: (math.ceil(cands[manager.IndexToNode(fi) - 1].cost_gbp)
                        if 1 <= manager.IndexToNode(fi) <= n else 0))
        routing.AddDimension(cost_idx, 0, int(math.floor(budget_gbp)), True, "Budget")

    pace_bonus = legs.packed_pace / 2.0
    prizes = [0.0] * (n + 2)   # what the solver gains by visiting each node (utility units), for the seed
    for j in range(1, n + 1):
        idx = manager.NodeToIndex(j)
        r = ranges[j - 1]
        cv = tdim.CumulVar(idx)
        cv.SetRange(r[0][0], r[-1][1])
        for (_, hi_prev), (lo_next, _) in zip(r, r[1:]):
            if hi_prev + 1 <= lo_next - 1:
                cv.RemoveInterval(hi_prev + 1, lo_next - 1)
        if j == forced_last:
            routing.solver().Add(routing.NextVar(idx) == routing.End(0))
            continue  # mandatory: no disjunction
        if cands[j - 1].moment_id in must_include:
            continue  # a must-do stop (trip intent): mandatory
        if cands[j - 1].mine:   # m200: one slot of the block, pulled in by its bonus (at most one, below)
            prizes[j] = MINE_BONUS
            routing.AddDisjunction([idx], int(round(SCALE * MINE_BONUS)))
            continue
        # m206 (WS7 benchmark): when the day's number of stops is fixed, the pace term is the same for every plan, so
        # it stays out of the prize. Added in, a dislike of packed days pushed the prizes of several places to the
        # zero clamp, and the solver then chose among them by travel time alone, not by the person's tastes.
        pace = 0.0 if fixed_count else pace_bonus
        prize = cands[j - 1].utility - floor + pace + stop_bonus + (lunch_bonus if cands[j - 1].lunch else 0.0)
        prizes[j] = max(0.0, prize)
        routing.AddDisjunction([idx], int(round(SCALE * max(0.0, prize))))

    solver = routing.solver()
    n_dims = [0]

    def at_most(members: list[int], k: int) -> None:
        """At most k of these stops (routing indices) in the plan. m385 `fast_search`: as a capacity dimension (1 per
        member) the routing filters check natively; a constraint added to the solver instead is checked by
        propagation for every insertion the first-solution heuristic tries (profiled: 0.4 s of a 0.5-1 s search)."""
        if fast:
            on = {manager.IndexToNode(i) for i in members}
            n_dims[0] += 1
            routing.AddDimension(routing.RegisterUnaryTransitVector([int(i in on) for i in nodes]), 0, k, True,
                                 f"AtMost{n_dims[0]}")
        else:
            solver.Add(solver.Sum([routing.ActiveVar(i) for i in members]) <= k)

    def never_next(a: int, b: int) -> None:
        """Stop b (a routing index) never straight after a. `fast_search`: the arc is taken out of a's domain."""
        if fast:
            routing.NextVar(a).RemoveValue(b)
        else:
            solver.Add(routing.NextVar(a) != b)

    groups: dict[str, list[int]] = {}
    for j, c in enumerate(cands, start=1):
        if c.group:
            groups.setdefault(c.group, []).append(manager.NodeToIndex(j))
        if c.kind_group:
            groups.setdefault(f"kind::{c.kind_group}", []).append(manager.NodeToIndex(j))
    for members in groups.values():
        if len(members) > 1:
            at_most(members, 1)
    blocks: dict[str, list[int]] = {}
    for j, c in enumerate(cands, start=1):
        if c.mine:
            blocks.setdefault(c.mine, []).append(manager.NodeToIndex(j))
    for members in blocks.values():   # m200: the person's own time is in the plan once
        at_most(members, 1)
    meals = [manager.NodeToIndex(j) for j, c in enumerate(cands, start=1) if c.lunch]
    if len(meals) > 1:
        at_most(meals, 1)
    # m333 (Abram: "review every extra place... it must match the person's actual preferences"): beyond the places
    # the person asked for (`weak_max`), every place is a strong match (utility at least `weak_below`)
    weak = [manager.NodeToIndex(j) for j, c in enumerate(cands, start=1) if _weak(c, weak_below, weak_ids)]
    if weak_max is not None and len(weak) > weak_max:
        at_most(weak, weak_max)
    dinners = [manager.NodeToIndex(j) for j, c in enumerate(cands, start=1) if c.dinner]
    if len(dinners) > 1:   # m334: one dinner, named or not
        at_most(dinners, 1)
    for j, c in enumerate(cands, start=1):   # m331: a day starts with something to do, never a rest
        if c.rest:
            never_next(routing.Start(0), manager.NodeToIndex(j))
    # m333 (Abram, 24 Nov: "do not create a 50-minute transfer simply to reach a pier"): a ride starts from a stop
    # near its start (Greenwich's hill, or lunch there, before the boat), never straight after a long journey. Not for
    # a ride that is the day's must-do (a place they loved, "worth a journey"): as a rule it left the solver no first
    # solution and the loved boat dropped out of the trip, so for it the long approach costs RIDE_FAR_COST instead
    for j, c in enumerate(cands, start=1):
        if c.ride and c.moment_id not in must_include:
            for i in range(0, n + 1):
                if i != j and T[i][j] > RIDE_APPROACH_MAX:
                    never_next(routing.Start(0) if i == 0 else manager.NodeToIndex(i), manager.NodeToIndex(j))
    # m353 (Abram, 25 Nov: "taking someone past the Southbank Centre on a boat and then sending them back by Tube to
    # visit something they could have reached on foot is poor planning"): a stop along the stretch a ride covers, away
    # from where it starts and ends, isn't on the same day as the ride (it would mean going back over the same water),
    # unless it's a place they loved
    for j, c in enumerate(cands, start=1):
        if c.ride and c.route:
            along = [k for k, o in enumerate(cands, start=1)
                     if k != j and not o.ride and not o.mine and not o.loved and on_course(o, c)]
            if fast and along:   # `fast_search`: the ride counts len(along), each stop on its course 1, capacity
                # len(along): the ride and any of them never share a day, and without the ride any number may
                w = {k: 1 for k in along} | {j: len(along)}
                n_dims[0] += 1
                routing.AddDimension(routing.RegisterUnaryTransitVector([w.get(i, 0) for i in nodes]), 0, len(along),
                                     True, f"AtMost{n_dims[0]}")
                continue
            for k in along:
                solver.Add(routing.ActiveVar(manager.NodeToIndex(j)) +
                           routing.ActiveVar(manager.NodeToIndex(k)) <= 1)
    soft_on = travel_budget_min is not None and bool(TRAVEL_OVER_COST)
    if soft_on or travel_max_min is not None:
        # m333 (Abram: "consider total daily travel burden"): each leg was judged on its own, so a day of 25-min
        # hops (Priya's Saturday, 135 min) looked fine leg by leg. A minute of travel past the pace's budget costs
        # what a minute's wait does, so a day of far-apart places loses to one of nearby places unless they're
        # worth the journeys. Swept on the gate (24 Nov): 0 left 289 min over budget; 5 cut that to 225 with the
        # least unused time; 10-20 cut it to 168-196 but ended days hours early (Priya's Saturday at 14:38) and
        # brought waits back, since waiting became cheaper than going somewhere.
        # m387 (Abram, Batch 18: "the planner must never exceed it unless the user changes it"): the day's every
        # journey, as the plan shows it (the journey back isn't one of the day's), is held within the traveller's own
        # maximum as a hard capacity, in both encodings. Without one, the capacity is the whole day, as before.
        travel_cb = (routing.RegisterTransitMatrix([[0 if j == END else T[i][j] for j in nodes] for i in nodes]) if fast
                     else routing.RegisterTransitCallback(lambda fi, ti: 0 if manager.IndexToNode(ti) == END
                                                          else T[manager.IndexToNode(fi)][manager.IndexToNode(ti)]))
        routing.AddDimension(travel_cb, 0, 24 * 60 if travel_max_min is None else max(0, int(travel_max_min)), True,
                             "Travel")
        soft = routing.GetDimensionOrDie("Travel")
        skip = {j for j, c in enumerate(cands, start=1) if c.moment_id.split("#")[0] in soft_skip}
        if soft_on and skip:
            # m387 `travel_budget_v2`: a journey to a place the traveller explicitly asked for is the soft target's
            # accepted exception (it still counts in full towards their own maximum, above, and on the plan); every
            # other journey is held to the target, so the rest of the day stays compact
            soft_cb = (routing.RegisterTransitMatrix([[0 if j == END or j in skip else T[i][j] for j in nodes]
                                                      for i in nodes]) if fast
                       else routing.RegisterTransitCallback(
                           lambda fi, ti: 0 if (j := manager.IndexToNode(ti)) == END or j in skip
                           else T[manager.IndexToNode(fi)][j]))
            routing.AddDimension(soft_cb, 0, 24 * 60, True, "TravelSoft")
            soft = routing.GetDimensionOrDie("TravelSoft")
        if soft_on:
            soft.SetCumulVarSoftUpperBound(routing.End(0), int(travel_budget_min), TRAVEL_OVER_COST)
            if steep_cost:   # m387 `travel_budget_v2`: past target + STEEP_AFTER, each minute costs much more
                soft.SetSoftSpanUpperBoundForVehicle(
                    pywrapcp.BoundCost(int(travel_budget_min) + STEEP_AFTER, int(steep_cost)), 0)
    if lunch_not_first:   # journey round 2: a morning starts with a place, not lunch
        for i in meals:
            never_next(routing.Start(0), i)
    areas = [manager.NodeToIndex(j) for j, c in enumerate(cands, start=1) if c.kind == "area"]
    if len(areas) > max_areas:
        at_most(areas, max_areas)
    # D127: history and culture at most `max_theme` times a day, and never straight after another (an inactive
    # stop's next is itself, so the rule only binds stops in the plan)
    themed = [manager.NodeToIndex(j) for j, c in enumerate(cands, start=1) if c.theme == "history" and not c.lunch]
    if len(themed) > max_theme:
        at_most(themed, max_theme)
    for a in themed if not theme_adjacent else ():   # m378 experiment: an explicit history-heavy day may run on
        for b in themed:
            if a != b:
                never_next(a, b)

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = getattr(routing_enums_pb2.FirstSolutionStrategy, strategy)
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    params.time_limit.FromMilliseconds(int(time_limit_s * 1000))
    cap_s = None
    if solutions_per_s:
        # m401 (Batch 21, Abram m396: "controlled search limits"): the search stops after a fixed number of solutions,
        # not after a fixed time, so the plan no longer depends on how busy the machine is. The count is a rate per
        # second of the time limit it replaces, so every split of that limit (the portfolio, the half-time tries, the
        # limit probe) stays a proportional count. The time limit stays only as a safety cap.
        params.solution_limit = max(1, round(solutions_per_s * time_limit_s))
        cap_s = max(DET_CAP_MIN_S, DET_CAP_FACTOR * time_limit_s)
        params.time_limit.FromMilliseconds(int(cap_s * 1000))
    started = time.perf_counter()
    sol = None
    if seeded and forced_last is None:
        # m216 (Abram, 7 Nov): stage 1, a valid day built step by step; stage 2, the solver improves it within the
        # time limit. The search no longer depends on finding a good start itself (on a busy machine it sometimes
        # didn't), and if it can't improve the seed, the seed is the plan. An invalid seed falls back to the old way.
        route = _greedy_route(cands, T, B, service, ranges, day_start, max_wait_min, prizes, legs,
                              max_stops=max_stops, max_places=max_places, budget_gbp=budget_gbp,
                              max_areas=max_areas, max_theme=max_theme, lunch_not_first=lunch_not_first,
                              must=must_include, weak_below=weak_below, weak_max=weak_max,
                              theme_adjacent=theme_adjacent, weak_ids=weak_ids, travel_max_min=travel_max_min)
        routing.CloseModelWithParameters(params)
        initial = routing.ReadAssignmentFromRoutes([[manager.NodeToIndex(j) for j in route]], True) if route else None
        if initial is not None:
            sol = routing.SolveFromAssignmentWithParameters(initial, params) or initial
    if sol is None:
        sol = routing.SolveWithParameters(params)
    # m401: reaching the cap means the count didn't end the search, so a repeat run may differ
    capped = cap_s is not None and time.perf_counter() - started >= 0.98 * cap_s
    if sol is None:
        return None

    stops: list[PlannedStop] = []
    index, prev = routing.Start(0), START
    while not routing.IsEnd(index):
        index = sol.Value(routing.NextVar(index))
        node = manager.IndexToNode(index)
        if 1 <= node <= n:
            c = cands[node - 1]
            arrive = sol.Min(tdim.CumulVar(index))
            pen = legs.penalty(T[prev][node], c.loved)
            stops.append(PlannedStop(c.moment_id, arrive, arrive + c.duration_min, T[prev][node],
                                     round(c.utility, 3), round(pen, 3)))
            prev = node
    visited = {s.moment_id for s in stops}
    own = {c.moment_id for c in cands if c.mine}
    value = sum((0.0 if s.moment_id in own else s.utility - floor + pace_bonus) - s.leg_penalty for s in stops)
    kind = {c.moment_id: c.kind for c in cands}
    peaks = [s for s in stops if kind[s.moment_id] != "area" and s.moment_id not in own] or \
        [s for s in stops if s.moment_id not in own]
    peak = max(peaks, key=lambda s: s.utility).moment_id if peaks else None
    return DayPlan(stops, round(value, 3), peak, False,
                   dropped=[c.moment_id for c in cands if c.moment_id not in visited], objective=sol.ObjectiveValue(),
                   search_capped=capped)


def _weak(c: Candidate, weak_below: float | None, weak_ids: frozenset[str] = frozenset()) -> bool:
    """m333: a place that can't be one of the extra places beyond those the person asked for: below the strong-match
    bar, or (m384 `full_discovery`) a place the match engine doesn't class as a must-go, strong match or good
    discovery for them. Meals, a sit-down coffee (m384: a rest, not a place) and their own time are never weak."""
    if c.lunch or c.dinner or c.mine or c.moment_id.startswith("coffee@"):
        return False
    return (weak_below is not None and c.utility < weak_below) or c.moment_id in weak_ids


def _greedy_route(cands: list[Candidate], T: list[list[int]], B: list[list[int]], service: list[int],
                  ranges: list[list[tuple[int, int]]], day_start: int, max_wait: int, prizes: list[float],
                  legs: LegWeights, *, max_stops: int, max_places: int | None, budget_gbp: float | None,
                  max_areas: int, max_theme: int, lunch_not_first: bool, must: frozenset[str],
                  weak_below: float | None = None, weak_max: int | None = None,
                  theme_adjacent: bool = False, weak_ids: frozenset[str] = frozenset(),
                  travel_max_min: int | None = None) -> list[int]:
    """m216, stage 1: a valid day built one stop at a time, keeping every rule the solver keeps (hours, waits, budget,
    one of a group, one lunch, one area, history at most twice and never in a row, the stop and place counts) and
    never taking a stop that would make one of the person's own blocks unreachable. Each step takes the stop worth
    most to the solver (its prize less the leg's penalty). Returns node numbers in order (1-based); may be short or
    empty, in which case the solver starts on its own as before."""
    n = len(cands)
    budget = None if budget_gbp is None else int(math.floor(budget_gbp))

    def start_at(j: int, frm: int, ready: int) -> int | None:
        arrive = ready + T[frm][j] + B[frm][j]
        for lo, hi in ranges[j - 1]:
            s = max(arrive, lo)
            if s <= hi:
                return s if s - arrive <= max_wait else None
        return None

    blocks: dict[str, list[int]] = {}
    for j, c in enumerate(cands, start=1):
        if c.mine:
            blocks.setdefault(c.mine, []).append(j)
    route, used = [], set()
    prev, ready = 0, day_start
    groups, done_blocks = set(), set()
    meals = areas = hist = spent = stops = places = travelled = 0
    last_hist = dined = False
    n_weak = 0
    while True:
        best = None
        for j in range(1, n + 1):
            c = cands[j - 1]
            if j in used or (c.group and c.group in groups) or (c.mine and c.mine in done_blocks) or \
                    (c.kind_group and f"kind::{c.kind_group}" in groups):
                continue
            if (c.lunch and (meals or (lunch_not_first and not route))) or (c.rest and not route):
                continue
            if any(on_course(c, cands[r - 1]) for r in route if cands[r - 1].ride and not c.loved) or (
                    c.ride and c.route and any(on_course(cands[r - 1], c) for r in route
                                               if not cands[r - 1].mine and not cands[r - 1].loved)):
                continue   # m353: never back over a ride's own course
            if c.ride and c.moment_id not in must and T[prev][j] > RIDE_APPROACH_MAX:   # m333: near its start
                continue
            if c.dinner and dined:   # m334: one dinner
                continue
            is_weak = _weak(c, weak_below, weak_ids)
            if is_weak and weak_max is not None and n_weak >= weak_max:   # m333: extra places strong only
                continue
            if c.kind == "area" and areas >= max_areas:
                continue
            themed = c.theme == "history" and not c.lunch
            if themed and (hist >= max_theme or (last_hist and not theme_adjacent)):
                continue
            cost = math.ceil(c.cost_gbp)
            if budget is not None and spent + cost > budget:
                continue
            if travel_max_min is not None and travelled + T[prev][j] > travel_max_min:   # m387: their own maximum
                continue
            if not c.mine and not c.dinner and (stops >= max_stops or (max_places is not None and not c.lunch
                                                                       and places >= max_places)):
                continue
            if not c.mine and prizes[j] <= 0 and c.moment_id not in must:
                continue
            s = start_at(j, prev, ready)
            if s is None:
                continue
            end = s + service[j]
            if any(k != c.mine and k not in done_blocks and not any(start_at(x, j, end) is not None for x in slots)
                   for k, slots in blocks.items()):
                continue   # it would leave one of the person's own blocks out of reach
            score = SCALE * (prizes[j] - legs.penalty(T[prev][j], cands[j - 1].loved)) - T[prev][j]
            if best is None or score > best[0]:
                best = (score, j, end, themed, cost)
        if best is None:
            return route
        _, j, end, themed, cost = best
        c = cands[j - 1]
        route.append(j)
        used.add(j)
        travelled += T[prev][j]
        prev, ready = j, end
        if c.group:
            groups.add(c.group)
        if c.kind_group:
            groups.add(f"kind::{c.kind_group}")
        if c.mine:
            done_blocks.add(c.mine)
        elif not c.dinner:   # m346: dinner is on top of the places asked for
            stops += 1
            places += 0 if c.lunch else 1
        meals += c.lunch
        dined = dined or c.dinner
        n_weak += _weak(c, weak_below, weak_ids)
        areas += c.kind == "area"
        hist += themed
        last_hist = themed
        spent += cost


LIMIT_PROBE_S = 0.5     # m387: the one search that asks whether the travel limit is what left a must-do out
PORTFOLIO_SPLIT = 0.8   # m216 (GUESS, benchmarked): the share of the time limit the usual search gets on a seeded day


def _solve_best(usable: list[Candidate], args: dict) -> DayPlan | None:
    """m216: on a seeded day, two searches of the same model share the time limit: the usual one (the solver's own
    first solution) and the two-stage one (a valid day built step by step, then improved). The plan with the lower
    solver cost wins, so the day is never worse than either search finds, and the total time is unchanged. Any other
    day is one usual search, exactly as before."""
    if not args.get("seeded"):
        return _solve(usable, forced_last=None, **args)
    limit = args["time_limit_s"]
    plans = [_solve(usable, forced_last=None, **{**args, "seeded": False, "time_limit_s": limit * PORTFOLIO_SPLIT}),
             _solve(usable, forced_last=None, **{**args, "seeded": True, "time_limit_s": limit * (1 - PORTFOLIO_SPLIT)})]
    found = [p for p in plans if p is not None]
    if not found:
        return None
    best = min(found, key=lambda p: p.objective)
    best.search_capped = any(p.search_capped for p in found)   # m401: either search hitting its cap taints the choice
    return best


def _counted(p: "DayPlan", cands: list) -> int:
    """m346: the stops that count towards the day's number: all but dinner and the person's own time."""
    off = {c.moment_id for c in cands if c.dinner or c.mine}
    return sum(st.moment_id not in off for st in p.stops)


def plan_day(cands: list[Candidate], start_point: Point, day_start: int, day_end: int,
             travel: TravelTimes, legs: LegWeights, *, floor: float = -0.75, max_stops: int = 5,
             min_stops: int | None = None, budget_gbp: float | None = None,
             must_include: set[str] | frozenset[str] = frozenset(),
             peak_end: bool = False, end_bonus: float = 0.5, n_end_candidates: int = 5,
             time_limit_s: float = 1.0, max_wait_min: int = 60, max_areas: int = 1,
             buffer_walk_min: int = 0, buffer_transit_min: int = 0, lunch_bonus: float = 0.0,
             lunch_not_first: bool = False, max_theme: int = 2, max_places: int | None = None,
             theme_adjacent: bool = False, seeded: bool = False, relax_floor: bool = True, retry_min: bool = True,
             travel_budget_min: int | None = None, weak_below: float | None = None,
             weak_max: int | None = None, extra_bonus: float | None = None,
             weak_ids: frozenset[str] = frozenset(), fast: bool = False, travel_max_min: int | None = None,
             soft_skip: frozenset[str] = frozenset(), steep_cost: int = 0,
             solutions_per_s: float | None = None, fill_fix: bool = False) -> DayPlan:
    """Choose and order the stops for one day.

    Candidates below the floor or with no feasible time window are left out before solving,
    except must-do stops, which stay in if they fit a window. `min_stops` asks for at least that
    many stops (Test B: the same number as the generic plan). If it can't be met, the planner
    solves again without it and says so in `status`.

    m387: `travel_max_min` is the traveller's own maximum for the day's journeys, never exceeded: a must-do stop that
    can't fit within it is left out, and `limit_out` names it when the limit is why (`status` says so too).
    `soft_skip` and `steep_cost` are `travel_budget_v2`'s (see `_solve`).

    m401 (Batch 21): `solutions_per_s` replaces the wall-clock search limit by a solution count (see `_solve`), so a
    plan is the same on a busy machine. `fill_fix` makes two fallbacks count real places only: the floor relaxation
    ignores dinner and coffee slots, and the bonus ladder returns its fullest plan, not its last. Both default off.
    """
    must = frozenset(must_include)
    if min_stops:
        # m187 (algorithm review, 20 Oct): the floor keeps out stops predicted to fall short of "Good", but it must
        # never leave a day short of its places. In simulation about 1 person in 8 had only 0-2 cards above it, so
        # their day had 0-2 places (and Test B's pair would differ in length). Then the person's own best cards come
        # in instead. A place they said they didn't enjoy never does: dayplan leaves those out before this.
        # m401 (Batch 21, `fill_fix`): dinner and coffee slots are not places. Counted as places they always clear the
        # floor, so the relaxation below never fired on a day that carried them and a short day stayed short.
        places = sorted((c.utility for c in cands if not c.lunch and not c.mine and _start_ranges(c, day_start, day_end)
                         and not (fill_fix and (c.dinner or c.moment_id.startswith("coffee@")))),
                        reverse=True)
        # m206 (WS7 benchmark): with spares. Letting in exactly `min_stops` cards left a day short whenever those
        # couldn't fit together (an evening after three places that close at 18:00 gave one place, not three).
        # m329 (Abram, 24 Nov): never for places added only to fill a day (`relax_floor` False): an extra place
        # must be a genuine match, not "an activity inserted because the planner needs another stop"
        if relax_floor and places and sum(u > floor for u in places) < min_stops:
            floor = min(floor, places[min(min_stops + FLOOR_SPARES, len(places)) - 1] - 1e-6)
    usable = [c for c in cands if (c.utility > floor or c.moment_id in must or c.lunch or c.mine)
              and _start_ranges(c, day_start, day_end)]
    skipped = [c.moment_id for c in cands if c not in usable]
    missing_must = sorted(must - {c.moment_id for c in usable})
    if not usable:
        return DayPlan([], 0.0, None, False, dropped=skipped, status="no feasible moments")

    args = dict(start_point=start_point, day_start=day_start, day_end=day_end, travel=travel,
                legs=legs, floor=floor, max_stops=max_stops, time_limit_s=time_limit_s,
                max_wait_min=max_wait_min, budget_gbp=budget_gbp, must_include=must & {c.moment_id for c in usable},
                min_stops=min_stops, max_areas=max_areas,
                buffer_walk_min=buffer_walk_min, buffer_transit_min=buffer_transit_min, lunch_bonus=lunch_bonus,
                lunch_not_first=lunch_not_first, max_theme=max_theme, max_places=max_places,
                theme_adjacent=theme_adjacent,
                fixed_count=bool(min_stops) and min_stops >= max_stops, seeded=seeded,
                travel_budget_min=travel_budget_min, weak_below=weak_below, weak_max=weak_max, weak_ids=weak_ids,
                fast=fast, travel_max_min=travel_max_min, soft_skip=frozenset(soft_skip), steep_cost=steep_cost,
                solutions_per_s=solutions_per_s)
    status = "ok"
    if min_stops and not retry_min:
        # m331: a try with extra places (dayplan's Brief.extra): no hard minimum, which defeats the first-solution
        # heuristic, and no ladder of retries (five more solves); one search where each place adds a modest bonus,
        # so the day fills only with places whose journey and wait cost less than they're worth
        args = {**args, "min_stops": None, "fixed_count": False,   # m346: a full day's extra places count for more
                "stop_bonus": EXTRA_STOP_BONUS if extra_bonus is None else extra_bonus}
        best = _solve_best(usable, args)
    else:
        best = _solve_best(usable, args)
    if best is None and min_stops and not retry_min:
        status = f"could not fit {min_stops} stops"
    elif best is None and min_stops:
        # The hard minimum can defeat the first-solution heuristic. Drop it and instead add a
        # growing per-stop bonus (in utility units) until the plan has enough stops.
        args["min_stops"] = None
        rungs: list[tuple[float, DayPlan]] = []
        for bonus in (0.0, 0.5, 1.0, 2.0, 4.0):
            best = _solve_best(usable, {**args, "stop_bonus": bonus})
            if best is not None:
                rungs.append((bonus, best))
            if best is not None and _counted(best, usable) >= min_stops:
                break
        if best is not None and _counted(best, usable) >= min_stops:
            args["stop_bonus"] = bonus
        else:
            status = f"could not fit {min_stops} stops"
            if fill_fix and rungs:
                # m401 (Batch 21, `fill_fix`): no rung reached the number, so keep the fullest plan any rung found
                # (the smallest bonus on a tie, which accepts the shortest journeys), not whatever the last rung
                # gave: that one carries the largest per-stop bonus and could be empty
                best = max(rungs, key=lambda r: (_counted(r[1], usable), -r[0]))[1]
    limit_out: list[str] = []
    if best is None and args["must_include"]:
        musts = args["must_include"]
        args["must_include"] = frozenset()
        best = _solve_best(usable, args)
        status = "could not fit the must-do stop"
        if travel_max_min is not None:
            # m387: was it the traveller's own travel limit? Asked once, only on this path: the same day without the
            # limit. If it holds the must-do and travels past the limit, the limit is why, and the plan says so
            probe = _solve_best(usable, {**args, "must_include": musts, "travel_max_min": None,
                                         "time_limit_s": min(time_limit_s, LIMIT_PROBE_S)})
            if probe is not None and sum(st.travel_min for st in probe.stops) > travel_max_min:
                limit_out = sorted(musts)
                status = "could not fit the must-do stop within the travel limit"

    if peak_end:
        def with_bonus(p: DayPlan | None) -> float:
            if p is None or not p.stops:
                return -math.inf
            return p.value + end_bonus * (p.stops[-1].utility - floor)

        top = sorted((k for k in range(len(usable)) if not usable[k].mine), key=lambda k: usable[k].utility,
                     reverse=True)[:n_end_candidates]
        best_score = with_bonus(best)
        for k in top:
            p = _solve(usable, forced_last=k + 1, **args)
            if p is not None and min_stops and _counted(p, usable) < min_stops:
                continue
            if with_bonus(p) > best_score:
                capped = bool(best is not None and best.search_capped) or p.search_capped   # m401: carried over
                best, best_score = p, with_bonus(p)
                best.search_capped = capped
        if best is not None and best.stops:
            best.value = round(best_score, 3)
            best.end_bonus_applied = True
    if best is None:
        return DayPlan([], 0.0, None, peak_end, dropped=[c.moment_id for c in cands], status="no solution",
                       limit_out=limit_out)
    best.dropped = sorted(set(best.dropped) | set(skipped))
    if missing_must:
        status = f"must-do not available that day: {', '.join(missing_must)}"
    best.status = status
    best.limit_out = limit_out
    return best


def spread_to_end(plan: DayPlan, cands: dict[str, Candidate], min_end: int, day_end: int) -> bool:
    """Move the stops later, keeping their order, until the last one ends at `min_end` or later (D97).

    The extra time is shared out as longer breaks before each stop (the first break is a later start),
    and no stop is moved outside its time windows or past `day_end`. Changes `plan.stops` in place and
    returns whether the plan now ends at `min_end` or later.
    """
    if not plan.stops:
        return False
    end = plan.stops[-1].depart_min
    extra = min(min_end, day_end) - end
    if extra <= 0:
        return end >= min_end
    n = len(plan.stops)
    share = [extra // n + (1 if k < extra % n else 0) for k in range(n)]
    carry, prev_depart, new = 0, None, []
    for k, st in enumerate(plan.stops):
        c = cands[st.moment_id]
        # keep at least the solver's gap before this stop (travel plus any buffer, D100)
        gap = st.arrive_min - plan.stops[k - 1].depart_min if k else 0
        earliest = st.arrive_min if prev_depart is None else max(st.arrive_min, prev_depart + max(gap, st.travel_min))
        want = earliest + share[k] + carry
        dur = st.depart_min - st.arrive_min   # the stop's own length (extend_dwell may have lengthened it)
        latest = max((hi - dur for lo, hi in c.windows if lo <= earliest <= hi - dur), default=earliest)
        latest = min(latest, day_end - dur)
        arrive = max(earliest, min(want, latest))
        carry = want - arrive
        new.append(PlannedStop(st.moment_id, arrive, arrive + dur, st.travel_min, st.utility, st.leg_penalty))
        prev_depart = arrive + dur
    plan.stops = new
    return plan.stops[-1].depart_min >= min_end


def extend_dwell(plan: DayPlan, cands: dict[str, Candidate], targets: dict[str, int], latest_end: int) -> None:
    """D102: for a relaxed person, lengthen stays toward `targets` (total minutes at the stop), in plan order, where
    the day has room. Later stops move back by the same amount; nothing leaves its time window or ends after
    `latest_end`. Changes `plan.stops` in place."""
    stops = list(plan.stops)

    def window_end(st: PlannedStop) -> int:
        c = cands[st.moment_id]
        return max((hi for lo, hi in c.windows if lo <= st.arrive_min <= hi), default=st.depart_min)

    for k, st in enumerate(stops):
        want = targets.get(st.moment_id, 0) - (st.depart_min - st.arrive_min)
        if want <= 0:
            continue
        room = min([latest_end - stops[-1].depart_min, window_end(st) - st.depart_min]
                   + [window_end(x) - x.depart_min for x in stops[k + 1:]])
        extra = max(0, min(want, room))
        if extra:
            stops[k] = replace(st, depart_min=st.depart_min + extra)
            for j in range(k + 1, len(stops)):
                stops[j] = replace(stops[j], arrive_min=stops[j].arrive_min + extra,
                                   depart_min=stops[j].depart_min + extra)
    plan.stops = stops
