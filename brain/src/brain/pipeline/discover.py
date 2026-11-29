"""Candidate places from Overture's places theme (batch 12, m374).

Each candidate keeps Overture's own id, its contributing datasets and their licences, the release and the fetch
date, so any fact can be traced and attributed. Overture's categories are a lead, never a fact: the batch 9 sample
found 12 of 45 visitor-category records wrong (`validation/place-knowledge/overture-sample.md`).
"""

from __future__ import annotations

import math
import re
from pathlib import Path
from urllib.parse import urlparse

OVERTURE_LICENCE = "CDLA-Permissive-2.0 (Overture places theme; per-dataset licences in `licences`)"
ATTRIBUTION = "© Overture Maps Foundation and its contributors"


def load_overture(parquet: Path) -> list[dict]:
    """Rows of an Overture places extract (`validation/place-knowledge/overture/pull.py`'s columns)."""
    import duckdb
    con = duckdb.connect()
    rows = con.execute(f"SELECT * FROM read_parquet('{parquet}')").fetchall()
    cols = [d[0] for d in con.description]
    return [dict(zip(cols, r)) for r in rows]


def normalise(row: dict, release: str, fetched: str) -> dict:
    """One candidate, in ODYS's words, with its provenance."""
    sites = [w for w in (row.get("websites") or []) if w]
    hier = list(row.get("hier") or [])
    return {
        "key": f"ovt:{row['id']}",
        "name": (row.get("name") or "").strip(),
        "lat": round(float(row["lat"]), 6), "lon": round(float(row["lon"]), 6),
        "category": row.get("cat"), "hierarchy": hier, "basic": row.get("basic"),
        "confidence": round(float(row.get("confidence") or 0.0), 3),
        "website": sites[0] if sites else None,
        "address": row.get("addr"), "postcode": row.get("postcode"),
        "operating_status": row.get("operating_status"),
        "provenance": {"source": "overture_places", "id": row["id"], "release": release, "fetched": fetched,
                       "datasets": list(row.get("datasets") or []), "licences": list(row.get("licenses") or []),
                       "licence": OVERTURE_LICENCE, "attribution": ATTRIBUTION},
    }


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    y = math.radians(b[0] - a[0])
    return 6371.0 * math.hypot(x, y)


# m376 (Abram, batch 13: "Filter out businesses that aren't visitor experiences before expensive AI research"). Taught
# by batch 12's labelled 48 (research/launch/pilot-data-review.md; tests/test_pipeline.py keeps them as examples):
# 21 weren't visitor places, mostly commercial art dealers, a block of serviced flats and a members' library.
LINK_IN_BIO = {"linktr.ee", "beacons.ai", "lnk.bio", "bio.link", "linkin.bio", "taplink.cc"}
NOT_VISITOR_CATS = {"residential_building", "apartment_building", "office", "coworking_space", "shared_office_space",
                    "b2b_marketing_consultant", "marketing_agency", "publisher", "public_relations", "music_production",
                    "real_estate", "hotel"}
NOT_VISITOR_NAMES = re.compile(r"\b(residences?|apartments?|serviced|offices?|ltd|limited|llp|consult\w*|agency|"
                               r"fine art|art dealers?)\b", re.I)


def non_visitor(c: dict) -> str | None:
    """Why a candidate is clearly not a visitor experience (dropped before research), or None. Deterministic; it
    drops only clear cases. A commercial gallery can't be told from a public one by its category (batch 12: the
    National Portrait Gallery and a dealer are both `art_gallery`), so that's `doubtful`, not dropped."""
    tags = {c.get("category"), c.get("basic"), *c.get("hierarchy", [])} - {None}
    if c.get("category") in NOT_VISITOR_CATS:
        return f"category {c['category']}"
    if NOT_VISITOR_NAMES.search(c.get("name") or ""):
        return "the name says a business, residence or dealer"
    if "library" in tags and re.search(r"\b(research|members?)\b", c.get("name") or "", re.I):
        return "a research or members' library"
    return None


def doubtful(c: dict) -> list[str]:
    """Reasons to research a candidate last, or to find its official site first (kept, never dropped)."""
    out = []
    if c.get("category") == "art_gallery":
        out.append("may be a commercial dealer (art_gallery covers both)")
    host = urlparse(c.get("website") or "").netloc.lower().removeprefix("www.")
    if host in LINK_IN_BIO:
        out.append("no official site yet (a link-in-bio page): find it before research")
    return out


def gap_score(c: dict, spec: dict) -> float:
    """Rank within a gap: the gap's own category order, then nearness to its points, then Overture's confidence."""
    order = list(spec.get("categories") or [])
    tags = [c.get("category"), c.get("basic"), *c.get("hierarchy", [])]
    rank = min((order.index(t) for t in tags if t in order), default=len(order))
    near = spec.get("near") or []
    km = min((_km((c["lat"], c["lon"]), (p["lat"], p["lon"])) for p in near), default=0.0)
    return rank * 10 + km - c["confidence"] + 100 * len(doubtful(c))   # doubtful candidates last


def select(cands: list[dict], spec: dict) -> list[dict]:
    """Candidates matching a gap's spec:
    - `categories`: any of them in the category, its hierarchy or the basic category;
    - `near`: within `km` of any of the points (the failing day's start, or its last stop);
    - `min_confidence` (Overture's own), open only, and a website (the research needs an official page).
    Sorted by confidence, at most `limit`."""
    cats = set(spec.get("categories") or [])
    near = spec.get("near") or []
    out = []
    for c in cands:
        tags = {c.get("category"), c.get("basic"), *c.get("hierarchy", [])} - {None}
        if cats and not (cats & tags):
            continue
        if c["confidence"] < spec.get("min_confidence", 0.8):
            continue
        if (c.get("operating_status") or "open") != "open":
            continue
        if spec.get("need_website", True) and not c.get("website"):
            continue
        if near and not any(_km((c["lat"], c["lon"]), (p["lat"], p["lon"])) <= p.get("km", 2.0) for p in near):
            continue
        if spec.get("drop_non_visitor", True) and non_visitor(c):
            continue
        out.append(c)
    return sorted(out, key=lambda c: gap_score(c, spec))[: spec.get("limit", 50)]
