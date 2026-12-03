"""Hidden tastes for the preference benchmark, version 2 (batch 10, m370). **Synthetic, never people.**

Independent of the engine by construction, and more so than version 1 (`hidden_truth.py`, kept for comparison):
- **Imports nothing from `brain`** (`tests/test_preference_bench.py` checks the imports and the strings).
- **Two truth sources, so no single author's assumptions decide the result:**
  - "A": `hidden_truth.py`'s attributes (catalogue kind and the card's words), written by Claude;
  - "B": `validation/benchmark/independent_attributes.yaml`, rated by a separate assessor who saw only each card's
    title and its description of the visit, never ODYS's tags, kinds, records or engine.
- **Tastes the engine can't see:** every traveller weighs all the hidden attributes, most of which the person model
  has no feature for, and each place has a private part no attribute explains.
- **Unusual travellers on purpose:** people who avoid famous sights, love crowds, don't care for food, want only
  quiet, or only thrills. Not everyone resembles the average.
- **Noisy, incomplete and contradictory answers:** reactions carry noise; some places are "haven't been"; some
  answers contradict the traveller's own taste; an interest is sometimes picked that they don't really hold.
- **"This or that" answered from the hidden taste**, through the task's own words, with logistic noise; "no
  preference" only when the two days are near-equal for them (version 1 answered "no preference" 74% of the time).

Every number here is a GUESS chosen to look like a plausible mix of people. None is evidence about real travellers.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml

import hidden_truth as v1

DIMS = ("art", "history", "science", "food", "nature", "views", "shopping", "nightlife", "kids", "active",
        "culture", "architecture", "walk", "ride", "quiet", "busy", "famous", "local")

# Each archetype's mean taste on DIMS (plus "cost": price sensitivity). Unusual ones are marked.
ARCHETYPES = {
    "food": {"food": 1.5}, "quiet": {"quiet": 1.2, "nature": 0.8, "busy": -1.2},
    "history": {"history": 1.5, "culture": 0.5}, "kids": {"kids": 1.5, "science": 0.5, "active": 0.4},
    "budget": {"cost": 1.5}, "art": {"art": 1.5, "architecture": 0.5}, "views": {"views": 1.5, "architecture": 0.4},
    "shopper": {"shopping": 1.5}, "night": {"nightlife": 1.5, "food": 0.5}, "science": {"science": 1.5},
    # the unusual: unlike the average, and the people a population ranking serves worst
    "anti_famous": {"famous": -1.5, "local": 1.2},            # avoids the sights everyone goes to
    "crowd_lover": {"busy": 1.3, "quiet": -1.0, "nightlife": 0.6},
    "no_food": {"food": -1.5},
    "thrill": {"active": 1.6, "ride": 0.8, "quiet": -0.5},
    "slow": {"quiet": 1.0, "walk": -1.0, "active": -1.2},     # little walking, nothing strenuous
    "mixed": {"art": 0.9, "food": -0.9, "views": 0.9, "famous": -0.6},
}
UNUSUAL = ("anti_famous", "crowd_lover", "no_food", "thrill", "slow", "mixed")
BASE = 0.15        # a small liking for everything
TASTE_SD = 0.4     # how one traveller differs from their archetype
PLACE_SD = 0.5     # the private, place-by-place part (a dislike of one place is often about that place alone)
REACT_SD = 0.4     # noise between true enjoyment and a reaction
NOT_BEEN = 0.25    # chance they haven't been to a swipe place
CONTRADICT = 0.10  # chance a reaction is drawn at random instead (contradictory answers)
FALSE_FIELD = 0.10  # chance of picking an interest they don't really hold
CHOICE_SCALE = 1.5  # logit scale of a "this or that" answer
NEAR_EQUAL = 0.15  # utility gap under which they say "no preference"


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:8], 16)


@dataclass(frozen=True)
class Place:
    id: str
    title: str
    cost: float
    attrs: dict[str, float]


def load_places(data_dir: Path, source: str, attributes: Path | None = None) -> dict[str, Place]:
    """The ready places with hidden attributes from source "A" (v1's) or "B" (the independent assessor's)."""
    v1_places, _, _ = v1.load_world(data_dir)
    if source == "A":
        out = {}
        for pid, p in v1_places.items():
            a = {d: p.attrs.get(d, 0.0) for d in DIMS if d in v1.DIMS}
            a["busy"] = p.busy
            a["quiet"] = max(0.0, 1.0 - p.busy - 0.2)
            out[pid] = Place(pid, p.title, p.cost, a)
        return out
    rated = yaml.safe_load(Path(attributes).read_text())
    return {pid: Place(pid, p.title, p.cost, {d: float(rated[pid].get(d, 0.0)) for d in DIMS})
            for pid, p in v1_places.items() if pid in rated}


@dataclass(frozen=True)
class Hidden:
    key: str
    archetype: str
    taste: dict[str, float]
    eps: dict[str, float]
    children: tuple[int, ...]

    def enjoy(self, p: Place) -> float:
        u = sum(self.taste.get(d, 0.0) * p.attrs.get(d, 0.0) for d in DIMS)
        return u - self.taste.get("cost", 0.0) * p.cost / 20.0 + self.eps.get(p.id, 0.0)


def make_traveller(archetype: str, n: int, places: dict[str, Place], salt: str = "") -> Hidden:
    rng = np.random.default_rng(_seed("taste2", archetype, n, salt))
    mean = ARCHETYPES[archetype]
    taste = {d: BASE + mean.get(d, 0.0) + float(rng.normal(0, TASTE_SD)) for d in DIMS}
    taste["cost"] = max(0.0, mean.get("cost", 0.3) + float(rng.normal(0, TASTE_SD / 2)))
    eps = {pid: float(np.random.default_rng(_seed("eps2", archetype, n, salt, pid)).normal(0, PLACE_SD))
           for pid in places}
    return Hidden(f"{archetype}-{n}", archetype, taste, eps, (6, 9) if archetype == "kids" else ())


def observe(h: Hidden, places: dict[str, Place], items: dict[int, list[str]], shown: list[int],
            n_swipes: int | None = None) -> dict:
    """What they tell the app. `n_swipes` limits how many places they answer (the "too little to say" tests)."""
    rng = np.random.default_rng(_seed("observe2", h.key))
    us = sorted(h.enjoy(p) for p in places.values())
    hi, lo = us[int(0.75 * len(us))], us[int(0.25 * len(us))]
    swipes = {}
    for it in shown[:n_swipes] if n_swipes is not None else shown:
        cards = [c for c in items.get(it, []) if c in places]
        if not cards or rng.random() < NOT_BEEN:
            swipes[it] = "havent_been"
            continue
        if rng.random() < CONTRADICT:
            swipes[it] = str(rng.choice(["loved", "fine", "didnt_enjoy"]))
            continue
        u = np.mean([h.enjoy(places[c]) for c in cards]) + rng.normal(0, REACT_SD)
        swipes[it] = "loved" if u >= hi else "didnt_enjoy" if u <= lo else "fine"
    t = h.taste
    fields = [f for f, ds in (("food", ("food",)), ("history_culture", ("history", "culture")), ("nature", ("nature",)))
              if (max(t[d] for d in ds) > 1.0 and rng.random() < 0.8) or rng.random() < FALSE_FIELD]
    why = [w for w, ok in (("peaceful", t["quiet"] > 0.9), ("excited", t["active"] > 1.0 or t["nightlife"] > 1.0),
                           ("curious", max(t["history"], t["science"], t["art"]) > 1.0),
                           ("connected", bool(h.children)), ("restored", t["nature"] > 1.0)) if ok][:2]
    profile = {"based": "london", "company": "family" if h.children else str(rng.choice(["solo", "friends", "partner"])),
               "budget_band": "under_20" if t["cost"] > 1.0 else "40_70",
               "activity": "full_on" if t["active"] > 1.0 else "gentle" if t["active"] < -0.5 else "medium",
               "chronotype": "neither", "fields": fields, "why_travel": why}
    return {"profile": profile, "swipes": swipes, "children": h.children, "choice_seed": _seed("choice2", h.key)}


def _task_value(h: Hidden, text: str) -> float:
    """A day described in a "this or that" task, valued by the hidden taste, from its own words only."""
    t = h.taste
    v = 0.0
    m = re.search(r"longest transfer (\d+) min", text)
    if m:
        v -= max(0, int(m.group(1)) - 15) / 35.0 * (0.6 + 0.4 * max(0.0, t["quiet"]))
    if "rainy" in text:
        v -= 0.4 + 0.3 * max(0.0, t["nature"])
    elif "cold" in text:
        v -= 0.2
    if "5 stops" in text:
        v += 0.5 * t["active"] - 0.4 * max(0.0, t["quiet"])
    if "busy" in text:
        v += 0.5 * t["busy"] - 0.5 * max(0.0, t["quiet"])
    m = re.search(r"£(\d+)", text)
    if m:
        v -= t["cost"] * int(m.group(1)) / 60.0
    m = re.search(r"about (\d+) km walking", text)
    if m:
        v += (int(m.group(1)) - 5) / 5.0 * (0.4 * t["walk"] + 0.2 * t["active"])
    return v


def choose(h: Hidden, task: dict, rng: np.random.Generator) -> str:
    """A or B by the hidden taste with logistic noise; "N" only when the days are near-equal for them."""
    d = _task_value(h, task["A"]) - _task_value(h, task["B"])
    if abs(d) < NEAR_EQUAL:
        return "N"
    p_a = 1.0 / (1.0 + np.exp(-CHOICE_SCALE * d))
    return "A" if rng.random() < p_a else "B"


def similar_truth(places: dict[str, Place], a: str, b: str) -> float:
    """How alike two places are in the hidden attributes (cosine), for the locality and similar-place tests."""
    x = np.array([places[a].attrs.get(d, 0.0) for d in DIMS])
    y = np.array([places[b].attrs.get(d, 0.0) for d in DIMS])
    n = np.linalg.norm(x) * np.linalg.norm(y)
    return float(x @ y / n) if n else 0.0
