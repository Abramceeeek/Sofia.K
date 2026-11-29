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
        "store", "official", "a", "an", "in", "on", "st", "street", "londra", "londres", "londen", "saint"}
SAME_M, NEAR_M, CARD_M, CARD_FAR_M = 60, 150, 200, 600
CARD_PARK_M, BIG_PLACES = 1200, {"park", "garden", "botanical_garden", "nature_reserve"}


def words(name: str) -> set[str]:
    s = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z0-9]+", s.replace("&", " and ")) if w not in STOP and len(w) > 1}


def contained(a: set[str], b: set[str]) -> float:
    """The share of the shorter name's words in the longer one (two words at least): a card's place name describes
    the moment ("Natural History Museum: Mammals hall (blue whale model)"), so it holds the venue's name and more."""
    return len(a & b) / min(len(a), len(b)) if min(len(a), len(b)) >= 2 else jaccard(a, b)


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
        # a card's start can be a walk from the building (the NHM's starts at South Kensington station): every point
        pts = [p for p in (m.start(), m.end(), m.place if m.place.lat is not None else None) if p is not None]
        if not pts:
            continue
        d = min(_km((c["lat"], c["lon"]), (p.lat, p.lon)) for p in pts) * 1000
        j = max(contained(w, words(m.place.name)), contained(w, words(m.title)))
        near = CARD_FAR_M if j >= 0.8 else CARD_M   # the same name a little further off is still the same place
        if j >= 1.0 and {c.get("category"), c.get("basic")} & BIG_PLACES:
            near = CARD_PARK_M   # m376: a park's point can be at its far edge (St James's Park: 656 m from the card)
        if d <= near and j >= 0.5 and (best is None or j > best[1]):
            best = (m.id, j, d)
    if best:
        return best[0], f"name words {best[1]:.2f} alike, {best[2]:.0f} m apart"
    return None, ""


def site_key(url: str | None) -> str | None:
    """A website as host and path, without the scheme, www, a trailing slash or a query: two records with the same
    one name the same page. A bare home page of a big organisation (royalparks.org.uk) isn't specific enough."""
    if not url:
        return None
    u = re.sub(r"^[a-z]+://", "", url.strip().lower()).removeprefix("www.").split("?")[0].split("#")[0].rstrip("/")
    u = re.sub(r"\.aspx$|\.html?$", "", u).replace("_", "-").replace("royalparks.gov.uk", "royalparks.org.uk")
    return u if "/" in u else None


def run(cands: list[dict], cards: list) -> dict:
    """The entity map: each candidate's status (new, an existing card, a duplicate of another, or ambiguous)."""
    out, kept = [], []
    for c in sorted(cands, key=lambda c: -c["confidence"]):
        card, how = against_cards(c, cards)
        if card and how.startswith(("the card's", "name words 1.00")):
            out.append({"key": c["key"], "name": c["name"], "status": "existing card", "card": card, "how": how})
            continue
        if card:   # part of the name only (artfix Greenwich and Greenwich Market): a person decides
            out.append({"key": c["key"], "name": c["name"], "status": "ambiguous", "with": card,
                        "how": how + ": review against the card"})
            continue
        w = words(c["name"])
        dup, amb = None, None
        site = site_key(c.get("website"))
        for k in kept:
            # m376, run 2: one official page for two records close together is one place (Overture's other-language
            # copies of St James's Park share the Royal Parks page)
            if site and site == site_key(k.get("website")) and \
                    _km((c["lat"], c["lon"]), (k["lat"], k["lon"])) * 1000 <= CARD_FAR_M:
                dup = (k, jaccard(w, words(k["name"])), _km((c["lat"], c["lon"]), (k["lat"], k["lon"])) * 1000)
                break
            d = _km((c["lat"], c["lon"]), (k["lat"], k["lon"])) * 1000
            j = jaccard(w, words(k["name"]))
            if (j >= 0.6 and d <= SAME_M) or (j == 1.0 and d <= NEAR_M):
                dup = (k, j, d)
                break
            if (j >= 0.6 and d <= NEAR_M) or (d <= 15 and j < 0.6):
                amb = amb or (k, j, d)
        if dup:
            same = site and site == site_key(dup[0].get("website"))
            out.append({"key": c["key"], "name": c["name"], "status": "duplicate", "of": dup[0]["key"],
                        "how": (f"the same official page, {dup[2]:.0f} m apart" if same else
                                f"name words {dup[1]:.2f} alike, {dup[2]:.0f} m apart")})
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
