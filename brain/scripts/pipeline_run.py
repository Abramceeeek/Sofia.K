"""The London data pipeline, end to end (batch 12, m374). Offline: nothing here reaches a plan.

Usage (from brain/):
  python scripts/pipeline_run.py discover --parquet OVERTURE.parquet --release 2026-11-18.0
  python scripts/pipeline_run.py dedup
  python scripts/pipeline_run.py fetch
  python scripts/pipeline_run.py validate
  python scripts/pipeline_run.py report

Files (`brain/data/pipeline/london/`):
  gaps.yaml          the gaps to fill, from scripts/gate_diagnose.py (categories, near points, limits)
  candidates.yaml    discovered candidates, each with its source id, licence and the gap it's for
  entities.yaml      duplicate matching: new, an existing card, a duplicate, or ambiguous (for review)
  pages.yaml         the official pages read or not read (text stored in brain/.cache/pipeline/pages, by hash)
  places/*.yaml      researched records (experiences schema), each claim quoted from a stored page
  review_queue.yaml  every record and claim waiting for a person (D91); nothing is promoted automatically
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
D = ROOT / "data" / "pipeline" / "london"
CACHE = ROOT / ".cache" / "pipeline" / "pages"
REPORT = ROOT.parent / "validation" / "pipeline"


def _y(path: Path):
    return yaml.safe_load(path.read_text()) if path.exists() else None


def _w(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))


def discover(parquet: Path, release: str) -> None:
    from brain.pipeline import discover as disc
    gaps = _y(D / "gaps.yaml")["gaps"]
    rows = disc.load_overture(parquet)
    today = date.today().isoformat()
    allc = [disc.normalise(r, release, today) for r in rows if r.get("name") and r.get("lat") is not None]
    out: dict[str, dict] = {}
    for g in gaps:
        for c in disc.select(allc, g):
            out.setdefault(c["key"], {**c, "gaps": []})["gaps"].append(g["id"])
    _w(D / "candidates.yaml", {"source": "overture_places", "release": release, "extract_rows": len(rows),
                               "discovered": today, "candidates": list(out.values())})
    print(f"{len(rows)} Overture rows; {len(out)} candidates for {len(gaps)} gaps")


def dedup() -> None:
    from brain.moments import load_moments
    from brain.pipeline import dedup as dd
    cands = _y(D / "candidates.yaml")["candidates"]
    cards = [m for m in load_moments(ROOT / "data" / "moments")]
    res = dd.run(cands, cards)
    _w(D / "entities.yaml", res)
    print(res["counts"], "duplicate rate", res["duplicate_rate"])


def fetch() -> None:
    from brain.pipeline.fetch import fetch_site
    cands = {c["key"]: c for c in _y(D / "candidates.yaml")["candidates"]}
    ents = _y(D / "entities.yaml")["entities"]
    pages = _y(D / "pages.yaml") or {"sites": {}}
    robots: dict = {}
    for e in ents:
        if e["status"] not in ("new", "ambiguous") or e["key"] in pages["sites"]:
            continue
        url = cands[e["key"]].get("website")
        if not url:
            continue
        pages["sites"][e["key"]] = {"name": e["name"], "website": url, "pages": fetch_site(url, CACHE, robots)}
        _w(D / "pages.yaml", pages)
    n = sum(1 for s in pages["sites"].values() for p in s["pages"] if p["status"] == "read")
    print(f"{len(pages['sites'])} sites; {n} pages read")


def manifest() -> dict[str, dict]:
    pages = _y(D / "pages.yaml") or {"sites": {}}
    return {p["url"]: p for s in pages["sites"].values() for p in s["pages"]}


def validate() -> None:
    from brain.experiences import parse_place, problems
    from brain.moments import load_moments
    from brain.pipeline.evidence import check_claims, summary
    man = manifest()
    card_ids = {m.id for m in load_moments(ROOT / "data" / "moments")}
    results, queue = [], []
    qc = _y(D / "qc.yaml") or {}   # the independent reviewer's verdicts, carried into the queue (a person decides)
    for path in sorted((D / "places").glob("*.yaml")):
        raw = yaml.safe_load(path.read_text())
        place = parse_place(raw, str(path))
        checked, claims = check_claims(place, man, CACHE)
        probs = problems(checked, card_ids=card_ids)
        s = summary(claims)
        results.append({"record": place.id, "name": place.name, "key": raw.get("pipeline", {}).get("key"),
                        "experiences": len(place.experiences), "problems": probs, "evidence": s, "claims": claims})
        queue.append({"record": place.id, "name": place.name, "decision": "pending",
                      "qc": qc.get(place.id, "not reviewed"),
                      "for_gaps": raw.get("pipeline", {}).get("gaps", []),
                      "hard_facts_quoted": f"{s['hard_found']} of {s['hard_total']}",
                      "downgraded": [c["claim"] for c in claims if c.get("downgraded")],
                      "problems": probs,
                      "review": "Check each quoted claim against its page; mark ready only by D91."})
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "evidence.json").write_text(json.dumps(results, indent=1, default=str))
    _w(D / "review_queue.yaml", {"generated": date.today().isoformat(), "items": queue})
    tot = summary([c for r in results for c in r["claims"]])
    print(f"{len(results)} records; claims on pages {tot['claims_on_pages']}, quoted and found {tot['quoted_and_found']}, "
          f"downgraded {tot['downgraded']}; problems in {sum(1 for r in results if r['problems'])} records")


def report() -> None:
    cands = _y(D / "candidates.yaml") or {"candidates": []}
    ents = _y(D / "entities.yaml") or {"counts": {}, "duplicate_rate": None}
    pages = _y(D / "pages.yaml") or {"sites": {}}
    ev = json.loads((REPORT / "evidence.json").read_text()) if (REPORT / "evidence.json").exists() else []
    from brain.pipeline.evidence import summary
    st = [p["status"] for s in pages["sites"].values() for p in s["pages"]]
    tot = summary([c for r in ev for c in r["claims"]])
    L = ["# The London data pipeline: the first run (batch 12, m374)", "",
         "Generated by `brain/scripts/pipeline_run.py report`. Offline: no record reaches a plan; every record waits in "
         "`brain/data/pipeline/london/review_queue.yaml`.", "",
         "| Stage | Count |", "|---|---|",
         f"| Overture rows in the extract (release {cands.get('release')}) | {cands.get('extract_rows')} |",
         f"| Candidates for the gaps | {len(cands['candidates'])} |",
         *[f"| Matching: {k} | {v} |" for k, v in ents["counts"].items()],
         f"| Duplicate rate (duplicates and places ODYS already has) | {ents['duplicate_rate']} |",
         f"| Official sites tried | {len(pages['sites'])} |",
         f"| Pages read / not read | {st.count('read')} / {len(st) - st.count('read')} |",
         f"| Records researched | {len(ev)} |",
         f"| Claims resting on a page | {tot['claims_on_pages']} |",
         f"| Quoted, and the quote found in the stored page | {tot['quoted_and_found']} ({tot['share_found']}) |",
         f"| Hard facts (hours, closures, prices, access, age, booking) quoted and found | {tot['hard_found']} of {tot['hard_total']} |",
         f"| Claims downgraded (quote missing or not in the page) | {tot['downgraded']} |",
         f"| Records with schema problems (`experiences.problems`) | {sum(1 for r in ev if r['problems'])} |", ""]
    nr = [f"- {s['name']}: {p['url']} ({p['status']})" for s in pages["sites"].values() for p in s["pages"]
          if p["status"] != "read"]
    if nr:
        L += ["**Not read** (never filled from elsewhere):", ""] + nr[:30] + [""]
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "pilot-report.md").write_text("\n".join(L) + "\n")
    print(f"written {REPORT / 'pilot-report.md'}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover")
    d.add_argument("--parquet", required=True)
    d.add_argument("--release", required=True)
    for c in ("dedup", "fetch", "validate", "report"):
        sub.add_parser(c)
    a = ap.parse_args()
    if a.cmd == "discover":
        discover(Path(a.parquet), a.release)
    else:
        {"dedup": dedup, "fetch": fetch, "validate": validate, "report": report}[a.cmd]()


if __name__ == "__main__":
    main()
