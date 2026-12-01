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
sys.path.insert(0, str(HERE))
D = ROOT / "data" / "pipeline" / "london"
CACHE = ROOT / ".cache" / "pipeline" / "pages"
REPORT = ROOT.parent / "validation" / "pipeline"


def _y(path: Path):
    return yaml.safe_load(path.read_text()) if path.exists() else None


def _w(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=120))


def discover(parquet: Path, release: str, gaps_file: str = "gaps.yaml") -> None:
    from brain.pipeline import discover as disc
    gaps = _y(D / gaps_file)["gaps"]
    rows = disc.load_overture(parquet)
    today = date.today().isoformat()
    allc = [disc.normalise(r, release, today) for r in rows if r.get("name") and r.get("lat") is not None]
    # m376: a later run adds to the candidates, never replaces them (each keeps the gaps and the run it came from)
    prev = _y(D / "candidates.yaml") or {"candidates": [], "runs": []}
    # re-running a gaps file replaces that run's own candidates; other runs' stay (batch 12's had no `run`)
    prev["candidates"] = [c for c in prev["candidates"] if c.get("run", "gaps.yaml") != gaps_file]
    prev["runs"] = [r for r in prev.get("runs") or [] if r.get("gaps") != gaps_file]
    seen = {t for c in allc for t in (c.get("category"), c.get("basic"), *c.get("hierarchy", [])) if t}
    for g in gaps:
        if missing := [x for x in g.get("categories") or [] if x not in seen]:
            print(f"warning: gap {g['id']} names categories this extract never uses: {', '.join(missing)}")
    out: dict[str, dict] = {c["key"]: c for c in prev["candidates"]}
    added = 0
    for g in gaps:
        for c in disc.select(allc, g):
            if c["key"] not in out:
                out[c["key"]] = {**c, "gaps": [], "run": gaps_file}
                added += 1
            if g["id"] not in out[c["key"]]["gaps"]:
                out[c["key"]]["gaps"].append(g["id"])
    runs = list(prev["runs"] or ([{"gaps": "gaps.yaml", "discovered": prev.get("discovered"),
                                   "candidates": len(prev["candidates"])}] if prev["candidates"] else []))
    runs.append({"gaps": gaps_file, "discovered": today, "candidates": added})
    _w(D / "candidates.yaml", {"source": "overture_places", "release": release, "extract_rows": len(rows),
                               "discovered": today, "runs": runs, "candidates": list(out.values())})
    print(f"{len(rows)} Overture rows; {added} new candidates for {len(gaps)} gaps ({len(out)} in all)")


def dedup() -> None:
    from brain.moments import load_moments
    from brain.pipeline import dedup as dd
    cands = _y(D / "candidates.yaml")["candidates"]
    cards = [m for m in load_moments(ROOT / "data" / "moments")]
    res = dd.run(cands, cards)
    _w(D / "entities.yaml", res)
    print(res["counts"], "duplicate rate", res["duplicate_rate"])


def fetch(triage: str | None = None) -> None:
    from brain.pipeline.discover import doubtful
    from brain.pipeline.fetch import fetch_site
    cands = {c["key"]: c for c in _y(D / "candidates.yaml")["candidates"]}
    ents = _y(D / "entities.yaml")["entities"]
    if triage:   # m378: only what a recorded triage sent to research (Overture's noisy rows are never crawled)
        keep = {x["key"] for x in (_y(D / triage) or {}).get("research", [])}
        ents = [e for e in ents if e["key"] in keep]
    pages = _y(D / "pages.yaml") or {"sites": {}}
    robots: dict = {}
    for e in ents:
        if e["status"] not in ("new", "ambiguous") or e["key"] in pages["sites"]:
            continue
        url = cands[e["key"]].get("website")
        if not url or any("site" in why or "another language" in why for why in doubtful(cands[e["key"]])):
            continue   # m376: no official site to read yet (a directory or link-in-bio page), or a likely copy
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
    from brain.pipeline.evidence import (_claims, check_claims, missed_facts, planner_safe, semantic_problems, summary,
                                         unquoted_words)
    man = manifest()
    sites = (_y(D / "pages.yaml") or {"sites": {}})["sites"]
    card_ids = {m.id for m in load_moments(ROOT / "data" / "moments")}
    results, queue = [], []
    qc = _y(D / "qc.yaml") or {}   # the independent reviewer's verdicts, carried into the queue (a person decides)
    from brain.pipeline.evidence import load_record
    for path in sorted((D / "places").glob("*.yaml")):
        raw = load_record(path)   # m378: duplicate keys are an error, never silently the last one
        place = parse_place(raw, str(path))
        checked, claims = check_claims(place, man, CACHE)
        probs = problems(checked, card_ids=card_ids)
        s = summary(claims)
        # m376: the quote must support the exact claim; facts a page states that no claim quotes; the three stages
        sem = {c["id"]: semantic_problems(c) for c in _claims(raw)}
        sem = {k: v for k, v in sem.items() if v}
        key = raw.get("pipeline", {}).get("key")
        texts = [(CACHE / f"{pg['sha256']}.txt").read_text(encoding="utf-8")
                 for pg in (sites.get(key) or {}).get("pages", []) if pg.get("status") == "read"
                 and (CACHE / f"{pg['sha256']}.txt").exists()]
        missed = missed_facts(raw, texts)
        # m378: claims using two or more content words their quote doesn't (a hint: the claim may say more than it)
        stretched = {c["id"]: w for c in _claims(raw) if len(w := unquoted_words(c)) >= 2}
        safe, why_not = planner_safe(raw, {c["claim"]: c["quote_found"] for c in claims})
        stage = "planner-safe" if safe and not probs else "research-ready" if place.experiences else "discovery"
        results.append({"record": place.id, "name": place.name, "key": key, "stage": stage,
                        "experiences": len(place.experiences), "problems": probs, "evidence": s, "claims": claims,
                        "semantic": sem, "missed_facts": missed, "not_planner_safe": why_not, "stretched": stretched})
        queue.append({"record": place.id, "name": place.name, "decision": "pending",
                      "qc": qc.get(place.id, "not reviewed"), "stage": stage,
                      "semantic_problems": sem, "missed_facts": missed[:8], "not_planner_safe": why_not,
                      "claim_words_not_in_quote": stretched,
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
    L = ["# The London data pipeline: runs 1 and 2 (batch 12, m374; batch 13, m376)", "",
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
         f"| Records with schema problems (`experiences.problems`) | {sum(1 for r in ev if r['problems'])} |",
         f"| Records with a claim its quote doesn't support (m376) | {sum(1 for r in ev if r.get('semantic'))} |",
         f"| Records with page facts no claim quotes (a hint) | {sum(1 for r in ev if r.get('missed_facts'))} |",
         f"| Claims using words their quote doesn't (a hint, m378) | {sum(len(r.get('stretched') or {}) for r in ev)} |",
         f"| Stage: research-ready / planner-safe | {sum(1 for r in ev if r.get('stage') == 'research-ready')} / "
         f"{sum(1 for r in ev if r.get('stage') == 'planner-safe')} |", ""]
    nr = [f"- {s['name']}: {p['url']} ({p['status']})" for s in pages["sites"].values() for p in s["pages"]
          if p["status"] != "read"]
    if nr:
        L += ["**Not read** (never filled from elsewhere):", ""] + nr[:30] + [""]
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / "pilot-report.md").write_text("\n".join(L) + "\n")
    print(f"written {REPORT / 'pilot-report.md'}")


def sheet(records: list[str], out: str | None = None) -> None:
    """m378 (Abram: "a compact evidence sheet for each record, including exact source quotations and the fields that
    would enter the planner"): one review sheet per record, for a person to approve or reject. Nothing is marked
    ready here (D91)."""
    import pipeline_shadow as ps
    import re
    from brain.pipeline.evidence import (_claims, check_claims, closure_dates, missed_facts, norm, planner_safe,
                                         semantic_problems, unquoted_words)
    from brain.experiences import parse_place
    man = manifest()
    sites = (_y(D / "pages.yaml") or {"sites": {}})["sites"]
    cards = {c["id"]: c for c in ps.shadow_cards()[0]}
    L = ["# Records for human review (batch 14, m378; batch 16, m382)", "",
         "Generated by `brain/scripts/pipeline_run.py sheet`. Each quote below was found in the official page ODYS "
         "stored (`brain/.cache/pipeline/pages`); nothing is marked ready until a person approves it (D91).",
         "Mark each record **approve**, **reject** or **change** in `brain/data/pipeline/london/review_queue.yaml`.", ""]
    for rid in records:
        raw = _y(D / "places" / f"{rid}.yaml")
        _, res = check_claims(parse_place(raw, rid), man, CACHE)
        found = {r["claim"]: r["quote_found"] for r in res}
        safe, why = planner_safe(raw, found)
        key = (raw.get("pipeline") or {}).get("key")
        texts = [(CACHE / f"{pg['sha256']}.txt").read_text(encoding="utf-8") for pg in
                 (sites.get(key) or {}).get("pages", []) if pg.get("status") == "read"
                 and (CACHE / f"{pg['sha256']}.txt").exists()]
        L += [f"## {raw['name']} (`{rid}`)", "",
              f"- **Where:** {raw['location']['lat']}, {raw['location']['lon']} · official site "
              f"{raw.get('official_url')} · Overture `{key}`",
              f"- **Stage:** {'planner-safe' if safe else 'research-ready'}"
              + ("" if safe else f" ({'; '.join(why)})"), ""]
        L += ["| Fact | Claim | Exact quote | Source | Checked |", "|---|---|---|---|---|"]
        for c in _claims(raw):
            if c.get("fact_type") not in ("hours", "closure", "price", "booking", "access", "age"):
                continue
            extra = []
            if c.get("price_kind"):
                extra.append(f"price: {c['price_kind']}" + (f", {c['applies_to']}" if c.get("applies_to") else ""))
            if c.get("fact_type") == "closure":
                extra.append(f"dates: {', '.join(closure_dates(c)) or 'none'}")
            if c.get("conflicts_with"):
                extra.append(f"conflicts with {c['conflicts_with']}")
            if not found.get(c["id"]):
                extra.append("QUOTE NOT FOUND")
            if semantic_problems(c):
                extra.append("; ".join(semantic_problems(c)))
            claim = c["claim"] + (f" ({'; '.join(extra)})" if extra else "")
            L.append(f"| {c['fact_type']} | {claim} | “{(c.get('quote') or '').replace('|', '/')}” | "
                     f"{c.get('source')} | {c.get('checked')} |")
        # m380 (Abram): the four checks, against the planner's fields
        checks = []
        bk = [c for c in _claims(raw) if c.get("fact_type") == "booking"]
        for c in bk:
            extra = unquoted_words(c)
            checks.append(f"**Booking scope** `{c['id']}`: " + (f"the claim uses words its quote doesn't ({', '.join(extra)}): "
                          "check it isn't broader than the source" if len(extra) >= 2 else "the claim keeps to its quote"))
        if not bk:
            checks.append("**Booking scope:** no booking claim; the planner would say nothing about booking")
        quoted = " ".join(norm(c.get("quote") or "") for c in _claims(raw))
        aud = sorted({m.group(0).strip() for t in texts for m in re.finditer(
            r"[^.]{0,60}\b(under[- ]\d{1,2}s?\b(?! years)|aged? \d{1,2}\b|must be accompanied|accompanied by an adult|"
            r"adults? only|only (?:with|admitted with) a child|members? only|over[- ]1[2-8]s?\b|(?:no|not) suitable for|"
            r"age (?:limit|restriction))[^.]{0,60}", t, re.I)
            if norm(m.group(1)) not in quoted})   # the rule itself, quoted somewhere, is covered
        checks.append("**Audience:** " + ("; ".join(f"“{x[:120]}”" for x in aud[:4]) + " on the pages, quoted by no claim: "
                      "check who may enter" if aud else "nothing on the pages about who may enter that the record leaves out"))
        for c in [c for c in _claims(raw) if c.get("fact_type") == "price"]:
            checks.append(f"**Price** `{c['id']}`: {c.get('price_kind') or 'NO KIND'}"
                          + (f", applies to {c['applies_to']}" if c.get("applies_to") else
                             (" (needs who it applies to)" if c.get("price_kind") == "ticketed" else "")))
        unknown = []
        if not [c for c in _claims(raw) if c.get("fact_type") == "price"]:
            unknown.append("price (unknown, never free)")
        if not [c for c in _claims(raw) if c.get("fact_type") == "closure"]:
            unknown.append("closures (none recorded: unknown, not confirmed open)")
        if not [c for c in _claims(raw) if c.get("fact_type") == "access"]:
            unknown.append("step-free access")
        checks.append("**Unknown, not verified:** " + (", ".join(unknown) or "nothing among price, closures and access")
                      + f". Claim status: {', '.join(sorted({c.get('status', '?') for c in _claims(raw)}))}")
        L += ["**Checks against the planner's fields (m380):**", "", *[f"- {x}" for x in checks], ""]
        hints = {c["id"]: w for c in _claims(raw) if len(w := unquoted_words(c)) >= 2}
        miss = missed_facts(raw, texts)
        L += ["", "**Uncertainty, for the reviewer:**", ""]
        if raw.get("notes"):
            L.append(f"- Researcher's notes: {raw['notes']}")
        L.append(f"- Claims using words their quote doesn't (often paraphrase; check): "
                 f"{', '.join(f'`{k}` ({chr(44).join(v[:4])})' for k, v in hints.items()) or 'none'}")
        L.append(f"- Prices or times on the pages that no claim quotes: {'; '.join(miss[:6]) or 'none'}")
        card = cards.get(f"pl_{rid.removeprefix('p_')}")
        L += ["", "**What would enter the planner** (the shadow card; a draft, never live):", ""]
        if card:
            bt = card["best_time"]
            L += [f"- Title: {card['title']}",
                  f"- {'Access hours (the gates)' if bt.get('daylight') else 'Hours as planned'}: {bt['time_of_day']} on "
                  f"{', '.join(bt['days']) or 'every day'}"
                  + (f"; other days {bt['time_of_day_days']}" if bt.get("time_of_day_days") else ""),
                  *([("- Visit window (m382, the `daylight` experiment): an ordinary outdoor walk, planned between "
                      "the date's sunrise and sunset inside the access hours (4 Dec 2026: 07:48–15:54). The park "
                      "isn't said to close at sunset.")] if bt.get("daylight") else []),
                  f"- Closed on: {', '.join(bt.get('time_of_day_dates') or {}) or 'none recorded (the stored pages give none: unknown, not confirmed open)'}",
                  f"- Price used: £{card['cost_gbp']:.2f}" if card["cost_gbp"] is not None else "- Price used: none",
                  f"- Booking said on the stop: {bt.get('book_ahead') or 'nothing'}",
                  f"- Visit length: {card['experience']['duration_min']} min"
                  + (" (a default guess: the record gives none)" if card.get("_default_duration") else ""),
                  "- Feature tags (from the record's scored claims; unknown as 0): " + (
                      ", ".join(f"{k} {v}" for k, v in card["features"]["place"].items() if v) or
                      "**none**: every tag is 0, so the model sees the visit as neutral and would choose it only "
                      "for its price, place and timing (the record's scores of 1 don't reach a tag of 2)")]
        else:
            L.append("- None: not planner-safe.")
        L += ["", "**Decision:** approve / reject / change: ______", ""]
    path = Path(out) if out else REPORT / "review-sheets.md"
    path.write_text("\n".join(L) + "\n")
    print(f"written {path}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("discover")
    d.add_argument("--parquet", required=True)
    d.add_argument("--release", required=True)
    d.add_argument("--gaps", default="gaps.yaml")
    for c in ("dedup", "validate", "report"):
        sub.add_parser(c)
    sh = sub.add_parser("sheet")
    sh.add_argument("records", nargs="+")
    f = sub.add_parser("fetch")
    f.add_argument("--triage", help="m378: a triage file; fetch only the candidates it sends to research")
    a = ap.parse_args()
    if a.cmd == "discover":
        discover(Path(a.parquet), a.release, a.gaps)
    else:
        if a.cmd == "sheet":
            sheet(a.records)
        else:
            fetch(a.triage) if a.cmd == "fetch" else {"dedup": dedup, "validate": validate, "report": report}[a.cmd]()


if __name__ == "__main__":
    main()
