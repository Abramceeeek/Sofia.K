"""Evidence checks for researched place records (batch 12, m374): AI may quote, never assert.

For every claim that rests on a web page:
- its `quote` must occur in the text ODYS stored for that page (normalised for case, spacing, quotes and dashes);
- a claim marked verified or researched without a quote found in its page is downgraded to inferred, and queued;
- hard facts (hours, closures, prices, access, age rules) that aren't quoted can't drive a rule (experiences.py
  already enforces that for unverified facts).
Then `experiences.problems()` runs on the record. Nothing is promoted: the review queue decides (D91).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import replace
from pathlib import Path

HARD = {"hours", "closure", "price", "access", "age", "booking"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "").lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[–—‑]", "-", s)
    return " ".join(s.split())


def page_for(url: str, manifest: dict[str, dict]) -> dict | None:
    """The stored page for a URL (its own, or the page it redirected to), trailing slashes ignored."""
    want = (url or "").rstrip("/")
    for m in manifest.values():
        if m.get("status") == "read" and want in {m["url"].rstrip("/"), (m.get("final_url") or "").rstrip("/")}:
            return m
    return None


def check_claims(place, manifest: dict[str, dict], cache_dir: Path) -> tuple[object, list[dict]]:
    """(the place with unsupported claims downgraded, one result per claim on a web page)."""
    from ..experiences import Experience
    results = []

    def one(c):
        if not (c.source or "").startswith("http"):
            return c
        page = page_for(c.source, manifest)
        text = (cache_dir / f"{page['sha256']}.txt").read_text(encoding="utf-8") if page else ""
        found = bool(c.quote) and norm(c.quote) in norm(text)
        res = {"claim": c.id, "fact_type": c.fact_type, "status": c.status, "source": c.source,
               "page_stored": page is not None, "quote": bool(c.quote), "quote_found": found,
               "hard": c.fact_type in HARD}
        if c.status in ("verified", "researched") and not found:
            res["downgraded"] = True
            c = replace(c, status="inferred", confidence="low",
                        note=((c.note or "") + " [pipeline: quote not found in the stored page; downgraded]").strip())
        results.append(res)
        return c
    facts = tuple(one(c) for c in place.facts)
    exps = tuple(replace(e, claims=tuple(one(c) for c in e.claims)) for e in place.experiences)
    assert all(isinstance(e, Experience) for e in exps)
    return replace(place, facts=facts, experiences=exps), results


def summary(results: list[dict]) -> dict:
    n = len(results)
    return {"claims_on_pages": n,
            "quoted_and_found": sum(r["quote_found"] for r in results),
            "downgraded": sum(bool(r.get("downgraded")) for r in results),
            "hard_found": sum(r["quote_found"] for r in results if r["hard"]),
            "hard_total": sum(r["hard"] for r in results),
            "share_found": round(sum(r["quote_found"] for r in results) / n, 3) if n else None}
