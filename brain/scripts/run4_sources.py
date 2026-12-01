"""Run 4 (batch 15, m380): central gardens from the organisations that manage them, not Overture.

Abram: "Run Run 4 using official Royal Parks and Westminster Council directories." This script records, for each
garden chosen from those directories, the official pages its research may quote (stored by `fetch_page`/`fetch_site`
in brain/.cache/pipeline/pages) and where it is:
- coordinates from the Overture extract when the garden is there by name (CDLA-Permissive-2.0);
- otherwise the centre of the postcode the council's page gives, from postcodes.io (Office for National Statistics
  postcode data), marked approximate. m382: traced to the ONS Postcode Directory under the Open Government Licence
  v3.0 (research/launch/source-register.md), Great Britain only (a Northern Ireland "BT" postcode is never used), with
  the OS, Royal Mail, National Statistics and ONS acknowledgements wherever a position is shown.
It writes data/pipeline/london/run4.yaml and adds the gardens' pages to pages.yaml. Nothing here is a venue fact
beyond the page and the position: the research quotes the pages.

Usage (from brain/): python scripts/run4_sources.py --parquet OVERTURE.parquet
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
D = ROOT / "data" / "pipeline" / "london"
CACHE = ROOT / ".cache" / "pipeline" / "pages"
W = "https://www.westminster.gov.uk/westminster-parks-and-open-spaces/"
WD = "https://www.westminster.gov.uk/parks-and-open-spaces/"
GENERAL = W + "additional-information"
# The gardens chosen for Jonas's gap (central, a garden or square, within about 2 km of Charing Cross), with the
# listing pages they appear on and their own page where the council has one. Overture's name where it has one.
GARDENS = [
    ("Soho Square Gardens", ["green-spaces-historic-interest"], WD + "soho-square-gardens", None),
    ("Leicester Square Gardens", ["green-spaces-historic-interest"], WD + "leicester-square-gardens", None),
    ("Golden Square Gardens", ["green-spaces-historic-interest"], None, "Golden Square"),
    ("St Anne's Churchyard", ["parks"], W + "st-annes-churchyard", None),
    ("Covent Garden/Inigo Jones Fountain", ["green-spaces-historic-interest", "pocket-parks"], None, "Inigo Jones Garden"),
    ("Drury Lane Gardens", ["pocket-parks"], None, None),
    ("Christchurch Gardens", ["square-gardens"], None, None),
    ("Hanover Square", ["square-gardens"], None, None),
    ("Berkeley Square Gardens", ["green-spaces-historic-interest", "square-gardens"], WD + "berkeley-square", None),
    ("Cavendish Square Gardens", ["square-gardens"], WD + "cavendish-square-gardens", None),
    ("Millbank Gardens", ["parks"], None, "Millbank Gardens"),
    ("Grosvenor Gardens", ["square-gardens"], None, "Grosvenor Gardens"),
]
ROYAL_PARKS = [("Kensington Gardens", "https://www.royalparks.org.uk/visit/parks/kensington-gardens", "Kensington Gardens")]


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _text(sha: str) -> str:
    return (CACHE / f"{sha}.txt").read_text(encoding="utf-8")


PC = r"[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}"


def _postcode(name: str, entries: list[dict], own: str | None) -> str | None:
    """The garden's own postcode: from its own page's address block, else from its own entry on a listing page (the
    first "Address:" after its name, before the next garden's). None when its entry can't be found: never another
    garden's."""
    if own:
        e = next(x for x in entries if x["url"] == own)
        if e.get("status") == "read":
            m = re.search(r"Address\s.{0,120}?(" + PC + r")", _text(e["sha256"]))
            if m:
                return m.group(1)
    names = [name.split("/")[0], name.replace(" Gardens", ""), name.replace(" Square Gardens", " Square")]
    for e in entries:
        if e.get("status") != "read" or e["url"] == own:
            continue
        t = _text(e["sha256"])
        # the listing as entries: each ends at its own "Address: …, POSTCODE"; an entry is the garden whose name
        # opens it (after any "More information about …" link of the one before)
        addrs = list(re.finditer(r"Address:\s*([^:]{0,120}?" + PC + r")", t))
        prev = 0
        for a in addrs:
            seg = t[prev:a.start()].strip()
            prev = a.end()
            head = seg[:140]

            def opens(n: str) -> bool:   # the name near the entry's start, and not inside the last one's link
                k = head.find(n)
                return 0 <= k <= 60 and not head[max(0, k - 24):k].endswith("More information about ")
            if any(opens(n) for n in names):
                print(f"  {name}: entry '{head[:40]}…' → Address: {a.group(1)}")
                return re.search(PC, a.group(1)).group(0)
    return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    a = ap.parse_args()
    from brain.pipeline.fetch import fetch_page, fetch_site
    import duckdb
    con = duckdb.connect()
    robots: dict = {}
    pages = yaml.safe_load((D / "pages.yaml").read_text())
    shared = {}
    for slug in {s for _, lists, _, _ in GARDENS for s in lists} | {"additional-information"}:
        e, _ = fetch_page(W + slug, CACHE, robots)
        shared[slug] = e
    out = []
    for name, lists, own, ovt in GARDENS:
        key = f"wcc:{_slug(name)}"
        entries = [shared[s] for s in lists] + [shared["additional-information"]]
        if own:
            e, _ = fetch_page(own, CACHE, robots)
            entries.append(e)
        postcode = _postcode(name, entries, own)
        where = None
        if ovt:
            r = con.execute(f"SELECT id, lat, lon FROM read_parquet('{a.parquet}') WHERE name = ? ORDER BY confidence "
                            "DESC LIMIT 1", [ovt]).fetchone()
            if r:
                where = {"lat": round(r[1], 6), "lon": round(r[2], 6), "from": f"Overture ovt:{r[0]} ('{ovt}')"}
        if postcode and postcode.upper().startswith("BT"):   # m382: Northern Ireland data needs a commercial licence
            print(f"{name}: a Northern Ireland postcode ({postcode}) is never used")
            postcode = None
        if where is None and postcode:
            try:
                with urllib.request.urlopen(f"https://api.postcodes.io/postcodes/{postcode.replace(' ', '')}",
                                            timeout=15) as resp:
                    res = json.loads(resp.read())["result"]
                where = {"lat": round(res["latitude"], 6), "lon": round(res["longitude"], 6),
                         "from": f"the centre of postcode {postcode} (postcodes.io: the ONS Postcode Directory, OGL v3.0, "
                                 "traced m382; GB only; Contains OS data © Crown copyright and database right; "
                                 "Contains Royal Mail data © Royal Mail copyright and database right; Contains "
                                 "National Statistics data © Crown copyright and database right; Source: Office for "
                                 "National Statistics licensed under the Open Government Licence v.3.0); "
                                 "approximate"}
            except Exception as e:  # noqa: BLE001  (a postcode no longer in use: no location, never a guess)
                where = None
                print(f"{name}: postcode {postcode} not found ({type(e).__name__})")
        pages["sites"][key] = {"name": name, "website": own or W + lists[0], "pages": entries}
        out.append({"key": key, "name": name, "postcode": postcode, "location": where,
                    "directory": "Westminster City Council", "pages": [e["url"] for e in entries]})
    for name, url, ovt in ROYAL_PARKS:
        key = f"rp:{_slug(name)}"
        entries = fetch_site(url, CACHE, robots)
        entries += [p for p in pages["sites"]["ovt:a6fac479-4658-4b1a-83f3-6e1ba355ef17"]["pages"]
                    if p["url"] == "https://www.royalparks.org.uk/visit/parks"]   # the free-entry statement
        r = con.execute(f"SELECT id, lat, lon FROM read_parquet('{a.parquet}') WHERE name = ? ORDER BY confidence "
                        "DESC LIMIT 1", [ovt]).fetchone()
        pages["sites"][key] = {"name": name, "website": url, "pages": entries}
        out.append({"key": key, "name": name, "postcode": None, "directory": "The Royal Parks",
                    "location": {"lat": round(r[1], 6), "lon": round(r[2], 6), "from": f"Overture ovt:{r[0]} ('{ovt}')"},
                    "pages": [e["url"] for e in entries]})
    (D / "pages.yaml").write_text(yaml.safe_dump(pages, sort_keys=False, allow_unicode=True, width=120))
    (D / "run4.yaml").write_text(yaml.safe_dump({"run": "run4", "built": date.today().isoformat(),
                                                  "why": "Jonas: central gardens from the directories of the "
                                                         "organisations that manage them (m380)",
                                                  "gardens": out}, sort_keys=False, allow_unicode=True, width=120))
    for g in out:
        print(g["key"], g["postcode"], (g["location"] or {}).get("from", "NO LOCATION")[:60])


if __name__ == "__main__":
    main()
