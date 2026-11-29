"""Duplicate matching (batch 12, m374): candidates against each other, and against ODYS's own cards.

A match is by the card's own Overture id, or by name words and distance. An ambiguous pair (similar names a little
further apart, or very close with different names) is queued for review, never merged silently. Nothing is
merged into one row: the entity map only links ids (the source register's advice for mixed licences).
"""

from __future__ import annotations

import re
import unicodedata

from .discover import _km

STOP = {"the", "london", "ltd", "limited", "of", "and", "at", "uk", "co", "cafe", "restaurant", "bar", "shop",
        "store", "official", "a", "an", "in", "on", "st", "street"}
SAME_M, NEAR_M, CARD_M = 60, 150, 200


def words(name: str) -> set[str]:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", s.replace("&", " and ")) if w not in STOP and len(w) > 1}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def against_cards(c: dict, cards: list) -> tuple[str | None, str]:
    """(card id, how) if the candidate is a place ODYS already has a card for."""
    oid = c["provenance"]["id"]
    for m in cards:
        if getattr(m.place, "overture_id", None) == oid:
            return m.id, "the card's Overture id"
    w = words(c["name"])
    best = None
    for m in cards:
        p = m.start() or (m.place if m.place.lat is not None else None)
        if p is None:
            continue
        d = _km((c["lat"], c["lon"]), (p.lat, p.lon)) * 1000
        j = max(jaccard(w, words(m.place.name)), jaccard(w, words(m.title)))
        if d <= CARD_M and j >= 0.5 and (best is None or j > best[1]):
            best = (m.id, j, d)
    if best:
        return best[0], f"name words {best[1]:.2f} alike, {best[2]:.0f} m apart"
    return None, ""


def run(cands: list[dict], cards: list) -> dict:
    """The entity map: each candidate's status (new, an existing card, a duplicate of another, or ambiguous)."""
    out, kept = [], []
    for c in sorted(cands, key=lambda c: -c["confidence"]):
        card, how = against_cards(c, cards)
        if card:
            out.append({"key": c["key"], "name": c["name"], "status": "existing card", "card": card, "how": how})
            continue
        w = words(c["name"])
        dup, amb = None, None
        for k in kept:
            d = _km((c["lat"], c["lon"]), (k["lat"], k["lon"])) * 1000
            j = jaccard(w, words(k["name"]))
            if (j >= 0.6 and d <= SAME_M) or (j == 1.0 and d <= NEAR_M):
                dup = (k, j, d)
                break
            if (j >= 0.6 and d <= NEAR_M) or (d <= 15 and j < 0.6):
                amb = amb or (k, j, d)
        if dup:
            out.append({"key": c["key"], "name": c["name"], "status": "duplicate", "of": dup[0]["key"],
                        "how": f"name words {dup[1]:.2f} alike, {dup[2]:.0f} m apart"})
        elif amb:
            out.append({"key": c["key"], "name": c["name"], "status": "ambiguous", "with": amb[0]["key"],
                        "how": f"name words {amb[1]:.2f} alike, {amb[2]:.0f} m apart: review"})
            kept.append(c)
        else:
            out.append({"key": c["key"], "name": c["name"], "status": "new"})
            kept.append(c)
    n = len(out) or 1
    counts = {s: sum(1 for x in out if x["status"] == s) for s in ("new", "existing card", "duplicate", "ambiguous")}
    return {"entities": out, "counts": counts, "duplicate_rate": round((counts["duplicate"] + counts["existing card"]) / n, 3)}
