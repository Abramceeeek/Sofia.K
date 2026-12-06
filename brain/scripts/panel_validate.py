"""m402 (Batch 21): checks one cast segment of the synthetic panel (benchmarks/panel/raw/<key>.json), and merges the
checked segments into benchmarks/panel/panel.json. Run from brain/:

    python scripts/panel_validate.py <segment key>     # prints OK, or each problem to fix
    python scripts/panel_validate.py --merge           # every segment checked, then panel.json written
    python scripts/panel_validate.py --merge --partial # the segments that pass so far (a smoke test, never a result)

The file for a segment is a JSON list of 5 travellers. Each traveller:
    who          one line: who they are (no name needed; never a nationality or other protected characteristic)
    home_city    a UK town or city
    chronotype   morning | night | neither
    fields       0-2 of the interests offered
    why_travel   1-2 of the feelings offered
    swipes       {"1".."16": loved | fine | didnt_enjoy | havent_been}   what they'd answer in onboarding
    choices      {"1".."10": A | B | N}                                   the this-or-that days
    truth        {card id: 1-5} for every card in cards.json              the hidden truth: how they'd rate it on this trip
    place_truth  {"1".."16": 1-5}                                         the same, for the 16 onboarding places
    must_go      card ids they ask for by name (1-2 if the segment says so, else none)
    note         one line: what makes this one different from the other four

SYNTHETIC PEOPLE, diagnostic only (m396)."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

PANEL = Path(__file__).resolve().parents[1] / "benchmarks" / "panel"
VISITED = {"none": (0, 0), "sparse": (2, 4), "typical": (5, 8), "strong": (10, 14)}
REACTIONS = ("loved", "fine", "didnt_enjoy", "havent_been")
PER_SEGMENT = 5


def _load(name: str):
    return json.loads((PANEL / name).read_text(encoding="utf-8"))


def problems(key: str) -> list[str]:
    seg = next((s for s in _load("segments.json")["segments"] if s["key"] == key), None)
    if seg is None:
        return [f"no segment called {key}"]
    path = PANEL / "raw" / f"{key}.json"
    if not path.exists():
        return [f"{path} doesn't exist"]
    try:
        people = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"not valid JSON: {e}"]
    ids = [c["id"] for c in _load("cards.json")]
    ins = _load("instrument.json")
    out: list[str] = []
    if not isinstance(people, list) or len(people) != PER_SEGMENT:
        return [f"expected a list of {PER_SEGMENT} travellers"]
    lo, hi = VISITED[seg["history"]]
    for n, p in enumerate(people, 1):
        tag = f"traveller {n}"
        if not isinstance(p, dict):
            out.append(f"{tag}: not an object")
            continue
        for k in ("who", "home_city", "note"):
            if not isinstance(p.get(k), str) or not p[k].strip():
                out.append(f"{tag}: {k} is missing")
        if p.get("chronotype") not in ins["about_you"]["chronotype"]:
            out.append(f"{tag}: chronotype must be one of {ins['about_you']['chronotype']}")
        fields = p.get("fields")
        if not isinstance(fields, list) or len(fields) > 2 or set(fields) - set(ins["interests"]["options"]):
            out.append(f"{tag}: fields must be 0-2 of {ins['interests']['options']}")
        why = p.get("why_travel")
        if not isinstance(why, list) or not 1 <= len(why) <= 2 or set(why) - set(ins["feelings"]["options"]):
            out.append(f"{tag}: why_travel must be 1-2 of {ins['feelings']['options']}")
        sw = p.get("swipes") or {}
        if sorted(sw, key=lambda k: int(k) if str(k).isdigit() else 0) != [str(i) for i in range(1, 17)]:
            out.append(f"{tag}: swipes needs exactly the keys \"1\" to \"16\"")
        elif set(sw.values()) - set(REACTIONS):
            out.append(f"{tag}: swipes must be one of {list(REACTIONS)}")
        else:
            been = sum(v != "havent_been" for v in sw.values())
            if not lo <= been <= hi:
                out.append(f"{tag}: a '{seg['history']}' history has been to {lo}-{hi} of the 16 places, not {been}")
        ch = p.get("choices") or {}
        if sorted(ch, key=lambda k: int(k) if str(k).isdigit() else 0) != [str(i) for i in range(1, 11)] \
                or set(ch.values()) - {"A", "B", "N"}:
            out.append(f"{tag}: choices needs the keys \"1\" to \"10\", each A, B or N")
        tr = p.get("truth") or {}
        if set(tr) != set(ids):
            miss, extra = sorted(set(ids) - set(tr)), sorted(set(tr) - set(ids))
            out.append(f"{tag}: truth must rate exactly the {len(ids)} cards (missing {miss[:5]}, unknown {extra[:5]})")
        elif any(not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 5 for v in tr.values()):
            out.append(f"{tag}: every truth rating is a whole number from 1 to 5")
        else:
            vals = list(tr.values())
            if vals.count(5) > 6:
                out.append(f"{tag}: {vals.count(5)} cards rated 5; Unforgettable is rare (6 at most)")
            if not any(v <= 2 for v in vals) or not any(v >= 4 for v in vals):
                out.append(f"{tag}: the ratings should hold both things they'd rate low (1-2) and high (4-5)")
        pt = p.get("place_truth") or {}
        if sorted(pt, key=lambda k: int(k) if str(k).isdigit() else 0) != [str(i) for i in range(1, 17)] \
                or any(not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= 5 for v in pt.values()):
            out.append(f"{tag}: place_truth needs the keys \"1\" to \"16\", each a whole number from 1 to 5")
        mg = p.get("must_go")
        if not isinstance(mg, list) or set(mg) - set(ids):
            out.append(f"{tag}: must_go is a list of card ids from cards.json")
        elif seg.get("must_go") and not 1 <= len(mg) <= 2:
            out.append(f"{tag}: this segment's travellers each name 1-2 must_go cards")
        elif not seg.get("must_go") and mg:
            out.append(f"{tag}: must_go stays empty in this segment")
    if not out:   # five different people, not one person five times
        for a in range(PER_SEGMENT):
            for b in range(a + 1, PER_SEGMENT):
                ta, tb = people[a]["truth"], people[b]["truth"]
                same = sum(ta[i] == tb[i] for i in ids) / len(ids)
                if same > 0.75:
                    out.append(f"travellers {a + 1} and {b + 1} give the same rating to {same:.0%} of the cards; "
                               f"they should be different people (75% at most)")
    return out


def merge(partial: bool = False) -> int:
    segs = _load("segments.json")["segments"]
    bad = {s["key"]: p for s in segs if (p := problems(s["key"]))}
    if bad:
        for k, p in bad.items():
            print(f"{k}: {len(p)} problem(s); first: {p[0]}")
        if not partial:
            return 1
        segs = [s for s in segs if s["key"] not in bad]   # a smoke test on the segments cast so far; never a result
    people = []
    for s in segs:
        for n, p in enumerate(json.loads((PANEL / "raw" / f"{s['key']}.json").read_text(encoding="utf-8")), 1):
            people.append({"key": f"{s['key']}-{n}", "segment": s["key"], **p})
    inputs = hashlib.sha256(((PANEL / "cards.json").read_text(encoding="utf-8")
                             + (PANEL / "instrument.json").read_text(encoding="utf-8")
                             + (PANEL / "segments.json").read_text(encoding="utf-8")).encode()).hexdigest()[:12]
    body = {"about": "m402: the synthetic panel. SYNTHETIC PEOPLE, diagnostic only; never evidence about real "
                     "travellers (m396). Truth was cast from scenarios and plain card facts, never ODYS's tags or scores.",
            "inputs": inputs, "travellers": people}
    (PANEL / "panel.json").write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"panel.json: {len(people)} travellers in {len(segs)} segments; inputs {inputs}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--merge":
        raise SystemExit(merge(partial="--partial" in sys.argv))
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    found = problems(sys.argv[1])
    print("OK" if not found else "\n".join(found))
    raise SystemExit(1 if found else 0)
