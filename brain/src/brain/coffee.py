"""The sit-down coffee slot (batch 16, m382; experiment `coffee`, off by default).

Abram: "I prefer a reusable sit-down coffee break slot over creating one special café card … it must find a real café
or other suitable place around the itinerary. It must not create a fictional venue or promise that seating is
available." The slot:
- is a real venue from `data/coffee.yaml`, each fact quoted from the venue's own site. A venue whose pages don't state
  seating is never loaded, so the slot never promises a seat that no source states;
- uses the venue's own opening hours on that date, and its position;
- costs the venue's quoted price for a hot drink. Where none is quoted it uses COFFEE_GBP_GUESS, a GUESS, said as an
  estimate on the stop. It counts towards the day's money budget either way;
- lasts COFFEE_MIN minutes (Abram: "approximately 20–40 minutes initially, subject to testing");
- is a seated café break for the recovery measure (`breaks.classify`), never a substantial meal (meal spacing,
  lunch and dinner are untouched), and is never rated: it is a pause, not an experience;
- is optional: the planner adds one only to a Relaxed day whose activity runs past RELAXED_LIMIT, and keeps it only
  if the day loses no more than D113's tolerance (Abram: "Do not insert low-scoring breaks simply to pass the gate").
Food preferences: none are asked in v0 (D123), so there is nothing to respect yet beyond the budget.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import lru_cache

log = logging.getLogger("brain.coffee")

COFFEE_MIN = 30            # minutes (Abram: about 20–40 to start)
COFFEE_GBP_GUESS = 4.0     # GUESS: a hot drink where the venue states no price; said on the stop as an estimate
RELAXED_LIMIT = 180        # Abram (m380): "Keep three hours for Relaxed days" (the London gate's G2b)
NEAR_KM = 1.0              # a venue within this of a stop in the long run is "around the itinerary"
TRIES = 3                  # venues tried, nearest the middle of the run first
COFFEE_TRAVEL_MAX = 15     # m384: minutes of journey a coffee may add to the day ("no artificial travel")
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


@dataclass(frozen=True)
class Venue:
    id: str
    name: str
    lat: float
    lon: float
    hours: dict          # day ("mon".."sun") → tuple of (open, close) in minutes
    closed: frozenset    # ISO dates the venue's own pages say it is closed
    seating: str         # the quote that states seating
    price_gbp: float | None
    price_quote: str | None
    source: str
    host_card: str | None = None
    entry: str | None = None   # a quote on whether the café can be reached without a ticket, or None (unknown)
    seating_by: str | None = None   # m384: who checked the seating when no page could be read by ODYS ("Abram, 1 Dec")
    hours_dates: dict = None        # m384: a date's own hours ("2026-12-02": () closed), over the day of the week
    price_by: str | None = None     # m384: who checked the price when ODYS couldn't read it


def _mins(hhmm: str) -> int:
    h, m = hhmm.strip().split(":")
    return int(h) * 60 + int(m)


def parse(d: dict) -> Venue | None:
    """One venue from data/coffee.yaml, or None (logged) when it can't be used safely: no seating quote, no position
    or no readable hours."""
    seat_d = d.get("seating") or {}
    seat = (seat_d.get("quote") or seat_d.get("checked") or "").strip()   # m384: a page's words, or a named check
    if not seat or d.get("lat") is None or d.get("lon") is None:
        log.info("coffee venue %s left out: %s", d.get("id"), "no seating quote" if not seat else "no position")
        return None
    hours = {}
    for day, spans in (d.get("hours") or {}).items():
        if day not in DAYS:
            return None
        hours[day] = tuple((_mins(s.split("-")[0]), _mins(s.split("-")[1])) for s in spans)
    if not hours:
        return None
    dated = {}
    for day, spans in (d.get("hours_dates") or {}).items():
        dated[str(day)] = tuple((_mins(s.split("-")[0]), _mins(s.split("-")[1])) for s in spans or [])
    price = d.get("price") or {}
    return Venue(id=d["id"], name=d["name"], lat=float(d["lat"]), lon=float(d["lon"]), hours=hours,
                 closed=frozenset(str(x) for x in d.get("closed") or []), seating=seat,
                 price_gbp=float(price["amount"]) if price.get("amount") is not None else None,
                 price_quote=price.get("quote"), source=d.get("url") or "", host_card=d.get("host_card"),
                 entry=((d.get("entry") or {}).get("quote") or None),
                 seating_by=seat_d.get("verified_by") if not seat_d.get("quote") else None,
                 hours_dates=dated, price_by=price.get("verified_by"))


@lru_cache(maxsize=4)
def venues(path: str | None = None) -> tuple[Venue, ...]:
    import yaml
    from .config import DATA_DIR
    with open(path or DATA_DIR / "coffee.yaml", encoding="utf-8") as f:
        raw = (yaml.safe_load(f) or {}).get("venues") or []
    return tuple(v for v in (parse(d) for d in raw) if v)


def windows(v: Venue, weekday: str | None, date: str | None) -> tuple[tuple[int, int], ...]:
    """The venue's own opening times that date (none when its pages say it is closed)."""
    if date and date in v.closed:
        return ()
    if date and v.hours_dates and date in v.hours_dates:   # m384: a dated change (the Royal Festival Hall's closure)
        return v.hours_dates[date]
    return v.hours.get(weekday or "", ())


def cost(v: Venue) -> float:
    return v.price_gbp if v.price_gbp is not None else COFFEE_GBP_GUESS


def entry_line(v: Venue) -> str:
    """m382 (worker C's review): what the venue says about reaching the café, or that it doesn't say."""
    if v.entry:
        return f"On getting in, the venue says: \u201c{v.entry}\u201d"
    return "The venue's page doesn't say whether you need a ticket to reach the café."


def seating_line(v: Venue) -> str:
    """m384: the venue's own words on seating, or, where ODYS couldn't read its page, who checked it and what."""
    if v.seating_by:
        return f"Seating: {v.seating} (checked by {v.seating_by})."
    return f"The venue says: \u201c{v.seating}\u201d"


def price_line(v: Venue) -> str:
    if v.price_gbp is not None and v.price_by:
        return f"About £{v.price_gbp:.2f} for a hot drink (the venue's menu, checked by {v.price_by})."
    if v.price_gbp is not None:
        return f"£{v.price_gbp:.2f} for a hot drink, from the venue's own price list."
    return f"The venue doesn't state its prices: about £{COFFEE_GBP_GUESS:.0f} is our estimate."


# ---- m399 (Abram, Batch 20): a requested coffee goes inside the day's longest stretch of activity ---------------------
TRIES_REQUESTED = 4   # venues tried for a request (near that stretch, nearest its middle first)
DIET_LINE = ("ODYS doesn't ask about food or drink preferences yet, so this café isn't matched to any: check it suits "
             "you.")


def _key(st) -> str:
    return str(st.get("key") or st["moment_id"])


def longest_stretch(stops: list[dict], seated: dict | None = None) -> dict | None:
    """The day's longest run of activity without a confirmed break, counted as `breaks.longest_run` counts it (each
    stop's stay plus the journey to it once the run has started), with where it sits: the keys of its stops, when it
    starts (the first stop's arrival) and ends (the last stop's departure), and its length. The first of equal runs
    wins. None when the day holds no activity."""
    from . import breaks
    best: dict | None = None
    run: list[dict] = []
    length = 0
    for st in stops:
        k = breaks.classify(st, seated)
        if breaks.is_break(k) or k == "own time":
            run, length = [], 0
            continue
        length += breaks._m(st["depart"]) - breaks._m(st["arrive"]) + (int(st.get("travel_min") or 0) if run else 0)
        run.append(st)
        if best is None or length > best["minutes"]:
            best = {"minutes": length, "keys": [_key(x) for x in run],
                    "start": run[0]["arrive"], "end": run[-1]["depart"]}
    return best


def splits_stretch(stretch: dict, stops: list[dict]) -> bool:
    """Is the coffee in `stops` between two stops of that stretch (so it breaks the run in two, rather than sitting
    before it, after it or in a gap elsewhere)? Judged by the stretch's own stops, wherever the new plan put them."""
    keys = stretch["keys"]
    order = [_key(st) for st in stops]
    at = next((i for i, st in enumerate(stops) if str(st["moment_id"]).startswith("coffee@")), None)
    if at is None:
        return False
    before = [i for i, k in enumerate(order) if k in keys and i < at]
    after = [i for i, k in enumerate(order) if k in keys and i > at]
    # nothing but the coffee itself may break the run between its first and last remaining stop
    return bool(before and after)
