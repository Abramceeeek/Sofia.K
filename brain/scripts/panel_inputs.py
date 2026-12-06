"""m402 (Batch 21; m396: "ground truth from independent scenario definitions, never from ODYS's tags or scores"): the
inputs the panel's assessors see. Each assessor is given a traveller scenario (benchmarks/panel/segments.json, written
in traveller terms) and these plain facts about each ready card and each onboarding question, and nothing else: no
tag, no weight, no score, no "why it works", no feel word. Run from brain/: `python scripts/panel_inputs.py`.

SYNTHETIC PEOPLE, diagnostic only: never evidence that real travellers will enjoy ODYS more (m396)."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))

import yaml  # noqa: E402

from brain.config import DATA_DIR  # noqa: E402
from brain.moments import load_moments  # noqa: E402

OUT = HERE.parent / "benchmarks" / "panel"
clean = lambda t: re.sub(r"\s+", " ", (t or "").replace("*", "")).strip()


def cards() -> list[dict]:
    """The facts a traveller could read on a listing: what it is, where, how long, the price, the hours."""
    out = []
    for m in sorted(load_moments(DATA_DIR / "moments"), key=lambda m: m.id):
        if m.status != "ready" or not m.plannable():
            continue
        out.append({"id": m.id, "title": clean(m.plan_title or m.title), "place": clean(m.place.name),
                    "what_happens": clean(m.experience.what_happens),
                    "minutes": int(round(m.duration_min() or 0)),
                    "price_gbp": m.cost_gbp, "child_price_gbp": m.child_cost_gbp,
                    "hours": clean(m.best_time.hours), "book_ahead": clean(m.best_time.book_ahead) or None,
                    "kind": "a wander through an area" if m.kind == "area" else "one experience"})
    return out


def instrument() -> dict:
    items = yaml.safe_load((DATA_DIR / "swipe_items.yaml").read_text(encoding="utf-8"))
    ob = yaml.safe_load((DATA_DIR / "onboarding.yaml").read_text(encoding="utf-8"))
    asp = yaml.safe_load((DATA_DIR / "aspiration.yaml").read_text(encoding="utf-8"))
    tasks: dict[int, dict] = {}
    with open(DATA_DIR / "conjoint_design.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            tasks.setdefault(int(row["task"]), {})[row["plan"]] = row["description"]
    return {
        "swipe": {"prompt": ob["swipe"]["prompt"],
                  "reactions": ["loved", "fine", "didnt_enjoy", "havent_been"],
                  "places": {str(i): it["name"] for i, it in items["items"].items()},
                  "asked_first": items["app_items"]},
        "this_or_that": {"prompt": ob["conjoint"]["prompt"], "answers": ["A", "B", "N"],
                         "tasks": {str(t): tasks[t] for t in sorted(tasks)}, "asked_first": ob["conjoint"]["upfront"]},
        "feelings": {"prompt": ob["why_travel"]["prompt"], "options": ob["why_travel"]["options"]},
        "interests": {"prompt": asp["question"], "options": [f for f in asp["fields"] if f != "none"]},
        "about_you": {"budget_band": ["under_20", "20_40", "40_70", "70_plus"],
                      "company": ["solo", "friends", "partner", "family"],
                      "chronotype": ["morning", "night", "neither"], "activity": ["gentle", "medium", "full_on"]},
        "rating_scale": {"1": "Disappointing", "2": "Fine", "3": "Good", "4": "Great", "5": "Unforgettable"},
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    c, ins = cards(), instrument()
    (OUT / "cards.json").write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (OUT / "instrument.json").write_text(json.dumps(ins, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    digest = hashlib.sha256(json.dumps([c, ins], sort_keys=True).encode()).hexdigest()[:12]
    print(f"{len(c)} cards, {len(ins['swipe']['places'])} swipe places, {len(ins['this_or_that']['tasks'])} tasks; "
          f"inputs {digest}")


if __name__ == "__main__":
    main()
