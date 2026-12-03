"""m372 (batch 11; Abram: "Approve adaptive solver time, with strict limits and measurement"): more search time only
for a stretch of a trip day whose plan, after the usual search, still has something measurably wrong, and whose problem
is complex enough that the search's time could be the cause.

- **The usual search is unchanged for every stretch:** `settings.planner_time_limit_s`, 1 s in production.
- **The trigger is quality, not size:** the best plan's excess (`api.trip_days`: minutes of an early end past
  EARLY_MAX_MIN, avoidable waiting, and travel past the pace's budget) is at least MIN_EXCESS.
- **And more search can plausibly fix it** (`complex_enough`), judged on several signals, never the candidate count
  alone: what is wrong (the route, or an early end), the places the stretch must sequence, the constraints on them
  (a must-do, the person's own time, a travel budget, fixed-time places) and the candidates.
- **Escalation:** the stretch is searched again at 2× the usual time, never more than MAX_SEARCH_S a search.
  - The step's plan is kept only if it lowers the excess.
  - **Measured (validation/solver-time/report.md, the London gate's travellers):**
    - a gain came only where the shortfall was in the route (3 of 5 escalations), never where the day ended over 30
      minutes early (0 of 18): that day lacks fitting places, which more search doesn't create;
    - 3× (3 s) never improved on 2× (2 of 2 tries, 28 s each), and a fixed 3 s matched a fixed 2 s on every gate
      check, so 3× isn't a step.
    - an excess of 23 minutes (Sam's travel over budget) never gained in 8 tries; 34 and 54 did, so MIN_EXCESS is 30.
- **A request stops escalating** once it has run REQUEST_MAX_S. The apps wait 90 s for a reply (BrainClient).
- **Each stretch is logged** (`brain.searchtime`, counts only, no personal data): its signals, steps, times and
  outcome.
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

log = logging.getLogger("brain.searchtime")

MULTIPLIERS = (2.0,)       # the escalation steps, × the usual search time (1, 2 and 3 s tested: 3 s added nothing)
MAX_SEARCH_S = 2.0         # the strict maximum for one escalated search, whatever the usual time is set to
REQUEST_MAX_S = 45.0       # a request stops escalating after this long (half the apps' 90 s wait)
MIN_EXCESS = 30            # minutes still wrong below which a plan isn't searched again (measured: 23, Sam's
                           # travel over budget, never gained in 8 tries; 34 and 54 did. Set on the gate's
                           # travellers, so re-checked from the logs on real plans)
FIXED_SLACK_MIN = 30       # a place whose window leaves at most this much slack has a fixed time
# complex_enough's thresholds (see its docstring; measured in validation/solver-time/report.md)
EARLY_SEARCHABLE = 30      # an early end (past EARLY_MAX_MIN) above this is the day, not the search
COMPLEX_SIZE = 20.0        # places to sequence × log2(candidates)
COMPLEX_CONSTRAINTS = 2    # or this many side constraints
PROBE = False              # measurement only (scripts/solver_budget_bench.py): escalate every stretch with excess


def steps(base_s: float) -> tuple[float, ...]:
    """The escalation budgets for a usual search of `base_s`: MULTIPLIERS × it, capped at MAX_SEARCH_S, longer
    only."""
    out: list[float] = []
    for m in MULTIPLIERS:
        b = round(min(MAX_SEARCH_S, m * base_s), 3)
        if b > base_s and b not in out:
            out.append(b)
    return tuple(out)


@dataclass(frozen=True)
class Signals:
    """What is known about a stretch's planning problem after its usual search."""
    excess: int            # minutes still wrong in the best plan (early + wait + travel_over)
    early: int             # of which: an early end past EARLY_MAX_MIN
    wait: int              # avoidable waiting mid-day
    travel_over: int       # travel past the pace's budget
    stops: int             # the places the stretch asks for
    tries_max: int         # the most places tried, with the extra places the day feel allows
    candidates: int        # ready places not yet used by the trip
    timed: int             # of which: places with a fixed time that day (a service, a dated opening)
    must_do: bool          # a loved place the day must hold
    own_blocks: int        # the person's own time in the stretch
    travel_budget: bool    # the pace sets a daily travel budget
    minutes: int           # the stretch's length

    def size(self) -> float:
        """The search's size: places to sequence × log2(candidates), the depth and breadth of the search."""
        return self.tries_max * math.log2(max(2, self.candidates))

    def constraints(self) -> int:
        return int(self.must_do) + int(self.own_blocks > 0) + int(self.travel_budget) + int(self.timed > 0)


def complex_enough(sig: Signals) -> tuple[bool, str]:
    """Whether more search time could plausibly fix what's still wrong. Several signals, not the candidate count
    alone (Abram, batch 11):
    - nothing to fix: no (excess below MIN_EXCESS);
    - a day ending more than EARLY_SEARCHABLE minutes too early lacks fitting places: no (0 gains in 18, measured);
    - a stretch too short to hold another place's worth of time isn't a search problem;
    - a large search (places to sequence × log2(candidates) of COMPLEX_SIZE or more), or one with COMPLEX_CONSTRAINTS
      or more side constraints (a must-do, the person's own time, a travel budget, fixed-time places).
    Returns (decision, the reason, for the log)."""
    if sig.excess < MIN_EXCESS:
        return False, f"excess {sig.excess} < {MIN_EXCESS}"
    if PROBE:
        return True, "probe"
    if sig.early > EARLY_SEARCHABLE:
        return False, f"ends {sig.early} min too early: the day, not the search"
    if sig.minutes < 120:
        return False, f"stretch {sig.minutes} min"
    if sig.size() >= COMPLEX_SIZE:
        return True, f"size {sig.size():.0f}"
    if sig.constraints() >= COMPLEX_CONSTRAINTS:
        return True, f"{sig.constraints()} constraints"
    return False, f"size {sig.size():.0f}, {sig.constraints()} constraints"


@dataclass
class Record:
    """One stretch's search, for the log and the measurement."""
    part: str
    base_s: float
    signals: Signals
    escalate: bool = False
    reason: str = ""
    steps: list[dict] = field(default_factory=list)   # each: budget_s, excess, secs, kept
    kept_s: float = 0.0
    stopped: str = ""

    def out(self) -> dict:
        return {"part": self.part, "base_s": self.base_s, **asdict(self.signals), "size": round(self.signals.size(), 1),
                "constraints": self.signals.constraints(), "escalate": self.escalate, "reason": self.reason,
                "steps": self.steps, "kept_s": self.kept_s or self.base_s, "stopped": self.stopped}

    def emit(self) -> None:
        d = self.out()
        steps_txt = ", ".join(f"{x['budget_s']:g}s→{x['excess']} ({x['secs']:.1f}s{' kept' if x['kept'] else ''})"
                              for x in self.steps) or "none"
        log.info("search time: %s, %d places (up to %d), %d candidates, excess %d; %s (%s); steps: %s%s",
                 self.part, self.signals.stops, self.signals.tries_max, self.signals.candidates, self.signals.excess,
                 "escalated" if self.escalate else "usual only", self.reason, steps_txt,
                 f"; stopped: {self.stopped}" if self.stopped else "", extra={"searchtime": d})


def escalate(rec: Record, best: tuple, want, tries: Callable[[float], tuple], started: float,
             clock: Callable[[], float] = time.perf_counter,
             worse: Callable[[tuple, tuple], bool] | None = None) -> tuple:
    """Search the stretch again at each of `steps(rec.base_s)`, if `rec.escalate`. `best` is the usual search's plan
    (its excess at index 3) and `tries(budget)` searches the stretch's stop counts at that budget, returning (plan or
    None, the loved place still asked for).
    - A step's plan replaces `best` only if its excess is lower, and `worse(step, best)` (a defect the usual plan
      didn't have, e.g. a route back across London or a stop on a ride's own course) is false. Measured: the family's
      longer search cut their excess from 54 to 29 minutes, but put the Millennium Bridge on the Uber Boat's course the
      same day (the gate's G12), so that plan isn't kept.
    - No gain ends the escalation; so does an excess below MIN_EXCESS, and the request having run REQUEST_MAX_S since
      `started`.
    Returns (best, want), and fills in `rec`'s steps."""
    for step in steps(rec.base_s) if rec.escalate else ():
        if clock() - started > REQUEST_MAX_S:
            rec.stopped = "the request's time"
            break
        t1 = clock()
        cand, cand_want = tries(step)
        defect = cand is not None and worse is not None and worse(cand, best)
        gain = cand is not None and cand[3] < best[3] and not defect
        rec.steps.append({"budget_s": step, "excess": None if cand is None else int(cand[3]),
                          "secs": round(clock() - t1, 2), "kept": gain, "defect": defect})
        if not gain:
            rec.stopped = "no gain"
            break
        best, want, rec.kept_s = cand, cand_want, step
        if best[3] < MIN_EXCESS:
            break
    return best, want
