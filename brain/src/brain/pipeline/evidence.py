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


# ---- m376 (batch 13): a quote on the page isn't enough; it must support the exact claim ----------------------------
# Batch 12's independent review: every quote was real, yet the Frameless family-bundle price became "from £21.50",
# and Ranger's House's "open on select dates in 2027" became "not open now". These checks are deterministic.

WHO = re.compile(r"\b(family|families|bundle|group|groups|concession|concessions|child|children|student|students|"
                 r"senior|seniors|under[- ]?\d+s?|over[- ]?\d+s?|member|members|carer|carers)\b", re.I)
CLOSED = re.compile(r"\b(closed|closure|closes|not open|shut|temporarily unavailable)\b", re.I)
UNCERTAIN = re.compile(r"\b(select dates|selected dates|dates (?:to be )?released|tbc|to be confirmed|coming soon|"
                       r"reopen\w*)\b", re.I)
MARKETING = re.compile(r"\b(oasis|hidden gem|must[- ]see|world[- ]class|unmissable|perfect|iconic|stunning|"
                       r"breathtaking|unique)\b", re.I)
PRICE_KINDS = ("free", "ticketed", "donation", "unknown")
APPLIES = ("adult", "child", "family", "group", "concession", "all")


def _times(s: str) -> set[str]:
    """Clock times in a text as HH:MM ("11am" → 11:00, "5pm" → 17:00, "10.30" → 10:30, "17:00" → 17:00)."""
    out = set()
    # m380: a stored page can run a time into the next word ("8amClosing times"); am/pm then counts when what follows
    # isn't a lowercase letter, so "10 amendments" never reads as 10am
    for h, m, ap in re.findall(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|AM|PM|Am|Pm)?(?![a-z])", s):
        ap = ap.lower()
        hh, mm = int(h), int(m or 0)
        if ap == "pm" and hh < 12:
            hh += 12
        if ap == "am" and hh == 12:
            hh = 0
        if (ap or m) and 0 <= hh < 24 and mm < 60:
            out.add(f"{hh:02d}:{mm:02d}")
    # a bare range, the galleries' shorthand ("11–6"): morning to afternoon
    for a, b in re.findall(r"(?<![\d:.£])\b(\d{1,2})\s*[–—-]\s*(\d{1,2})\b(?![:.]\d|\s*(?:am|pm))", s.lower()):
        ha, hb = int(a), int(b)
        if 6 <= ha <= 12 and 1 <= hb <= 12:
            out.update({f"{ha:02d}:00", f"{hb + 12 if hb <= ha or hb < 8 else hb:02d}:00"})
    return out


def semantic_problems(c: dict) -> list[str]:
    """What's wrong between a claim and its own quote (raw record dict). Empty means the quote supports it."""
    claim, quote, ft = c.get("claim") or "", c.get("quote") or "", c.get("fact_type")
    out = []
    if ft == "price":
        nums = re.findall(r"£\s?(\d+(?:\.\d{1,2})?)", claim)
        qnums = {float(x) for x in re.findall(r"£\s?(\d+(?:\.\d{1,2})?)", quote)}
        if any(float(n) not in qnums for n in nums):
            out.append("a price in the claim isn't in the quote")
        kind = c.get("price_kind")
        if kind not in PRICE_KINDS:
            out.append("price_kind missing (free, ticketed, donation or unknown)")
        if kind == "free" and not re.search(r"\bfree\b|no charge|no admission charge", quote, re.I):
            out.append("claimed free, but the quote doesn't say free")
        who = c.get("applies_to")
        if kind == "ticketed" and who not in APPLIES:
            out.append("applies_to missing (adult, child, family, group, concession or all)")
        if nums and re.search(r"\bfrom\s*£", quote, re.I) and who not in ("family", "group", "concession", "child"):
            out.append("a 'from' price is the lowest of several tickets, not necessarily an adult's")
        hits = {w.lower().rstrip("s") for w in WHO.findall(quote)}
        if nums and who in ("adult", "all", None) and hits & {"family", "bundle", "group", "concession"} and \
                not re.search(r"\badult", quote, re.I):
            out.append(f"the quote's price may apply to {', '.join(sorted(hits))}, not an adult")
    # a closure claim (not an hours claim listing its closed weekdays: "Tue-Sat 11:00-17:00, closed Monday")
    if ft == "closure" or re.search(r"\bnot open\b|\bclosed (?:until|from|for|now|temporarily)\b", claim, re.I):
        if UNCERTAIN.search(quote) and not CLOSED.search(quote):
            out.append("the quote gives uncertain dates, not a closure: record it as unknown hours")
        elif not CLOSED.search(quote):
            out.append("the claim says closed; the quote doesn't")
    if ft == "hours":
        missing = _times(claim) - _times(quote)
        if missing:
            out.append(f"times in the claim not in the quote: {', '.join(sorted(missing))}")
    if c.get("kind") == "interpretation" and MARKETING.search(quote):
        out.append("an interpretation resting on marketing words")
    return out


# m378 (batch 14): a claim can quote a real sentence and still say more than it (run 3: "the park holds memorials,
# including the Pankhurst statue…" on a quote naming one sculpture). A hint for the reviewer, deterministic: the
# claim's own content words that its quote never uses. Paraphrase also shows up, so it never blocks a record alone.
_COMMON = set("there their which where about these those with from that this have does into only also than other "
              "visitor visitors people place places space open opens daily public stated mentioned".split())


def unquoted_words(c: dict) -> list[str]:
    """Content words (5+ letters) in a claim that its quote doesn't contain."""
    quote = norm(c.get("quote") or "")
    words = re.findall(r"[a-z]{5,}", norm(c.get("claim") or ""))
    return [w for w in dict.fromkeys(words) if w not in _COMMON and w not in quote and w.rstrip("s") not in quote]


def missed_facts(record: dict, texts: list[str]) -> list[str]:
    """Prices and opening times a stored page states that no claim quotes: a hint the research skipped a hard fact
    (batch 12: the Hamiltons hours, the Fan Museum's family ticket)."""
    quotes = " ".join(norm(c.get("quote") or "") for c in _claims(record))
    out = []
    for text in texts:
        for m in re.finditer(r"£\s?\d+(?:\.\d{2})?", text):
            price = norm(m.group(0)).replace(" ", "")
            if price not in quotes.replace(" ", ""):
                out.append(f"price {m.group(0).strip()} on the page, quoted by no claim")
        for m in re.finditer(r"\b\d{1,2}(?:[:.]\d{2})?\s?(?:am|pm)\s?[-–—to]+\s?\d{1,2}(?:[:.]\d{2})?\s?(?:am|pm)\b",
                             text, re.I):
            if norm(m.group(0)) not in quotes:
                out.append(f"opening times '{m.group(0)}' on the page, quoted by no claim")
    return sorted(set(out))


def load_record(path) -> dict:
    """A place record, refusing duplicate keys (m378: a claim with two `dates:` keys kept only the last, so a 12-day
    closure read as its two end dates)."""
    import yaml

    class Strict(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
        dup = sorted({k for k in keys if keys.count(k) > 1}, key=str)
        if dup:
            raise ValueError(f"{path}: duplicate keys {dup} (line {node.start_mark.line + 1})")
        return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)

    Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    with open(path, encoding="utf-8") as f:
        return yaml.load(f, Loader=Strict)


def _claims(record: dict) -> list[dict]:
    return list(record.get("facts") or []) + [c for e in record.get("experiences") or [] for c in e.get("claims") or []]


def planner_hours(c: dict) -> dict | None:
    """An hours claim as the planner reads it (`catalogue.parse_hours`), or None."""
    from ..catalogue import parse_hours
    return parse_hours(c.get("claim") or "")


def closure_dates(c: dict) -> list[str]:
    """A closure claim's `dates` as ISO days: "2026-12-05", or a range "2026-12-24..2027-01-04" (inclusive).
    Empty if there are none or one isn't a date (a person adds them; the claim's text alone isn't read)."""
    from datetime import date, timedelta
    out = []
    for d in c.get("dates") or []:
        try:
            a, _, b = str(d).partition("..")
            lo, hi = date.fromisoformat(a), date.fromisoformat(b or a)
        except ValueError:
            return []
        if hi < lo or (hi - lo).days > 366:
            return []
        out += [(lo + timedelta(days=i)).isoformat() for i in range((hi - lo).days + 1)]
    return out


def planner_safe(record: dict, quote_ok: dict[str, bool]) -> tuple[bool, list[str]]:
    """Stage 3 (Abram, batch 13): can this experience be scheduled? It needs:
    - a location;
    - opening hours quoted, supported and machine-readable, with no conflict between official pages left open
      (`conflicts_with`), and every confirmed closure with its `dates`;
    - a known price: free (quoted) or ticketed with an adult or all-visitor price quoted, or donation. An unknown
      price never counts as free;
    - no semantic problem in a hard fact.
    `quote_ok` maps claim id → whether its quote was found in the stored page."""
    why = []
    loc = record.get("location") or {}
    if loc.get("lat") is None:
        why.append("no location")
    good = [c for c in _claims(record) if quote_ok.get(c["id"]) and not semantic_problems(c)]
    hours = [c for c in good if c.get("fact_type") == "hours"]
    if not hours:
        why.append("no supported opening hours")
    elif not any(planner_hours(c) for c in hours):
        why.append("hours not machine-readable: a person writes them as days and times, quoted")
    if clash := sorted({c["id"] for c in hours if c.get("conflicts_with")}):
        why.append(f"the official pages disagree on hours ({', '.join(clash)}): a person decides which is right")
    undated = [c["id"] for c in good if c.get("fact_type") == "closure" and not closure_dates(c)]
    if undated:
        why.append(f"a closure without machine-readable dates ({', '.join(undated)})")
    prices = [c for c in good if c.get("fact_type") == "price"]
    if not any(c.get("price_kind") in ("free", "donation") or
               (c.get("price_kind") == "ticketed" and c.get("applies_to") in ("adult", "all")) for c in prices):
        why.append("no known price (free, donation, or an adult ticket): unknown is never free")
    hard_bad = [c["id"] for c in _claims(record) if c.get("fact_type") in HARD and semantic_problems(c)]
    if hard_bad:
        why.append(f"hard facts the quote doesn't support: {', '.join(hard_bad)}")
    return not why, why
