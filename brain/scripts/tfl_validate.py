"""m388 (Batch 18, worker B): compare ODYS's journey estimates (`travel.LondonEstimate`) with the TfL Journey Planner,
on about 40 legs taken from the London gate's own plans. The same legs, the same days.

Three steps; only `run` touches the network, and only when YOU run it with your own key:

  python scripts/tfl_validate.py build                    # writes validation/transport/journey-sample.csv (offline)
  TFL_APP_KEY=... python scripts/tfl_validate.py run      # asks TfL for each leg (about 45 requests a minute at most)
  python scripts/tfl_validate.py report                   # writes journey-validation-b18.md and journey-results-b18.csv

Rules kept here: the key is read from the environment only (never a file, never printed or logged); at most 45
requests a minute (TfL's anonymous limit is 50 and the registered product 500, api-portal.tfl.gov.uk/products, read
2 Dec 2026); each answer is cached outside the repo (default: the system temp folder, or TFL_VALIDATE_CACHE), so a
re-run asks for nothing twice, and only the reduced answer is kept (durations and modes, no TfL text) so that
nothing of TfL's data is stored in the repository except the minutes of the comparison. Whether that comparison may
be kept is in validation/transport/tfl-licence.md. This script does not register, accept terms or create accounts.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import statistics as st
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE)]

OUT = ROOT / "validation" / "transport"
SAMPLE = OUT / "journey-sample.csv"
RESULTS = OUT / "journey-results-b18.csv"
REPORT = OUT / "journey-validation-b18.md"
EVAL = ROOT / "validation" / "planner-experiments" / "data" / "b17-final-eval-base.json.gz"
URL = "https://api.tfl.gov.uk/Journey/JourneyResults/{a}/to/{b}"
MAX_PER_MIN = 45
CHARING_CROSS = (51.507819, -0.126137)
SLACK = 20                                        # G11: minutes over the pace's target a day may run
TARGET = 40                                       # legs in the sample
WEEKDAY_SLOTS = ["0830", "1200", "1800"]
WEEKEND_SLOTS = ["1000", "1500"]
FIELDS = ["id", "day_key", "idx", "kind", "from_id", "to_id", "a_lat", "a_lon", "b_lat", "b_lon", "date", "time",
          "slot", "modes", "odys_min", "odys_mode", "day_travel_min", "day_legs", "limit"]


def cache_dir() -> Path:
    p = Path(os.environ.get("TFL_VALIDATE_CACHE") or Path(tempfile.gettempdir()) / "odys_tfl_validate")
    p.mkdir(parents=True, exist_ok=True)
    return p


def base_id(s: str) -> str:
    return s.split("#")[0].split("@")[-1]


# ---------------------------------------------------------------------------------------------------------------- build

def build() -> None:
    import london_gate as gate
    from brain.config import DATA_DIR
    from brain.moments import Point, load_moments
    from brain.travel import LondonEstimate
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments")}
    est = LondonEstimate()
    cc = Point(lat=CHARING_CROSS[0], lon=CHARING_CROSS[1])
    act = {p["key"].split("+")[0]: p["profile"].get("activity") for p in gate.travellers()}
    data = json.load(gzip.open(EVAL))
    days = []
    seen = set()
    for r in data["rows"]:
        if r["repeat"] != 0:
            continue
        for d in r["days"]:
            k = (d["date"], tuple(d["stops"]))
            if k in seen:
                continue
            seen.add(k)
            budget = gate.TRAVEL_BUDGET.get(act.get(r["key"].split("+")[0]), 90)
            days.append((r["key"], d, budget))
    # days nearest to the G11 limit first: those are the days an estimate error can flip
    # the family's Saturday (Batch 17's question) first, then the days nearest the limit
    days.sort(key=lambda x: (not (x[0] == "family" and x[1]["date"] == "2026-12-05"), abs(x[1]["travel_min"] - (x[2] + SLACK))))
    rows = []
    for key, d, budget in days:
        prev, legs = cc, []
        for s in d["stops"]:
            if "@" in s:        # lunch@card: eaten where the card ended, no journey of its own
                continue
            c = cards.get(base_id(s))
            if c is None or c.start() is None:
                legs = []
                break
            legs.append((("Charing Cross" if prev is cc else None), prev, c.start(), base_id(s), c))
            prev = c.end()
        if not legs:
            continue
        weekend = d["date"] >= "2026-12-05"
        slots = WEEKEND_SLOTS if weekend else WEEKDAY_SLOTS
        if len(rows) + len(legs) > TARGET - 3:
            continue
        prev_id = "charing_cross"
        for i, (_, a, b, to_id, c) in enumerate(legs):
            if True:
                slot = slots[i % len(slots)]
                m = est.minutes(a, b)
                mode = est.mode(a, b)
                kind = "walk" if mode == "walk" else ("transit_long" if m >= 35 else "transit")
                rows.append(dict(id=f"L{len(rows) + 1:02d}", day_key=f"{key}|{d['date']}", idx=i, kind=kind,
                                 from_id=prev_id, to_id=to_id, a_lat=a.lat, a_lon=a.lon, b_lat=b.lat, b_lon=b.lon,
                                 date=d["date"].replace("-", ""), time=slot, slot=f"{'wkend' if weekend else 'wkday'} {slot[:2]}:{slot[2:]}",
                                 modes="", odys_min=round(m, 1), odys_mode=mode, day_travel_min=d["travel_min"],
                                 day_legs=len(legs), limit=budget + SLACK))
            prev_id = to_id
    # boat legs: the card's own journey (pier to pier), ODYS's number is the card's stated duration
    for cid, slot, date in (("m_uber_boat_west_day", "1000", "20261205"), ("m_uber_boat_west_day", "1500", "20261205"),
                            ("m_uber_boat_west_day", "1200", "20261204")):
        c = cards.get(cid)
        if c and len(rows) < TARGET:
            a, b = c.start(), c.end()
            rows.append(dict(id=f"L{len(rows) + 1:02d}", day_key="boat", idx=0, kind="boat", from_id=cid + ":start",
                             to_id=cid + ":end", a_lat=a.lat, a_lon=a.lon, b_lat=b.lat, b_lon=b.lon, date=date, time=slot,
                             slot=f"{'wkend' if date >= '20261205' else 'wkday'} {slot[:2]}:{slot[2:]}",
                             modes="river-bus,walking", odys_min=float(c.experience.duration_min), odys_mode="boat",
                             day_travel_min="", day_legs="", limit=""))
    OUT.mkdir(parents=True, exist_ok=True)
    with SAMPLE.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} legs -> {SAMPLE}")


# -------------------------------------------------------------------------------------------------------------------- run

def _reduce(payload: dict) -> dict:
    js = []
    for j in payload.get("journeys") or []:
        if isinstance(j.get("duration"), (int, float)):
            legs = j.get("legs") or []
            js.append({"min": j["duration"], "modes": [((l.get("mode") or {}).get("id") or "") for l in legs]})
    return {"journeys": js}


def run() -> None:
    key = os.environ.get("TFL_APP_KEY")
    if not key:
        sys.exit("TFL_APP_KEY is not set. Register on api-portal.tfl.gov.uk yourself, accept TfL's terms, subscribe to the "
                 "'500 requests per min' product, and export the key. This script never registers or accepts terms.")
    import httpx
    rows = list(csv.DictReader(SAMPLE.open(encoding="utf-8")))
    cache = cache_dir()
    stamps: list[float] = []
    for r in rows:
        f = cache / (hashlib.sha1(f"{r['a_lat']},{r['a_lon']},{r['b_lat']},{r['b_lon']},{r['date']},{r['time']},{r['modes']}"
                                  .encode()).hexdigest() + ".json")
        if f.exists():
            continue
        now = time.monotonic()
        stamps = [t for t in stamps if now - t < 60]
        if len(stamps) >= MAX_PER_MIN:
            time.sleep(max(0.0, 60 - (now - stamps[0])) + 0.5)
        stamps.append(time.monotonic())
        params = {"app_key": key, "date": r["date"], "time": r["time"], "timeIs": "Departing"}
        if r["modes"]:
            params["mode"] = r["modes"]
        url = URL.format(a=f"{float(r['a_lat']):.5f},{float(r['a_lon']):.5f}", b=f"{float(r['b_lat']):.5f},{float(r['b_lon']):.5f}")
        try:
            resp = httpx.get(url, params=params, timeout=20.0)
            resp.raise_for_status()
            f.write_text(json.dumps(_reduce(resp.json())), encoding="utf-8")
            print(r["id"], "ok", flush=True)
        except Exception as e:  # noqa: BLE001 - the key is in the params: never print the URL
            print(r["id"], "failed:", type(e).__name__, flush=True)
    print(f"cache: {cache}")


# ----------------------------------------------------------------------------------------------------------------- report

def _stats(errs: list[float]) -> str:
    if not errs:
        return "n/a"
    ae = [abs(e) for e in errs]
    return (f"n={len(errs)}, mean {st.mean(errs):+.1f}, median {st.median(errs):+.1f}, mean abs {st.mean(ae):.1f}, "
            f"within 5 min {sum(a <= 5 for a in ae)}/{len(ae)}")


def report() -> None:
    rows = list(csv.DictReader(SAMPLE.open(encoding="utf-8")))
    cache = cache_dir()
    res = []
    for r in rows:
        f = cache / (hashlib.sha1(f"{r['a_lat']},{r['a_lon']},{r['b_lat']},{r['b_lon']},{r['date']},{r['time']},{r['modes']}"
                                  .encode()).hexdigest() + ".json")
        if not f.exists():
            continue
        js = json.loads(f.read_text(encoding="utf-8"))["journeys"]
        if not js:
            continue
        mins = sorted(j["min"] for j in js)
        res.append({**r, "tfl_fastest": mins[0], "tfl_typical": st.median(mins), "n_journeys": len(mins),
                    "tfl_first_modes": "+".join(m for m in js[0]["modes"] if m != "walking") or "walking"})
    if not res:
        sys.exit("no cached answers: run the `run` step first")
    for r in res:
        r["err_fast"] = float(r["odys_min"]) - r["tfl_fastest"]
        r["err_typ"] = float(r["odys_min"]) - r["tfl_typical"]
    with RESULTS.open("w", newline="", encoding="utf-8") as f:
        cols = ["id", "day_key", "kind", "slot", "odys_mode", "odys_min", "tfl_fastest", "tfl_typical", "err_fast", "err_typ",
                "tfl_first_modes", "n_journeys"]
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(res)

    def length(r):
        m = r["tfl_fastest"]
        return "under 15 min" if m < 15 else ("15-30 min" if m < 30 else "30 min or more")

    def group(label, key):
        g = defaultdict(list)
        for r in res:
            g[key(r)].append(r["err_fast"])
        return [f"| {k} | {_stats(v)} |" for k, v in sorted(g.items())]
    L = ["# ODYS journey estimates against the TfL Journey Planner (batch 18, m388)", "",
         f"Generated by `brain/scripts/tfl_validate.py report` from {len(res)} of {len(rows)} sampled legs "
         f"(`journey-sample.csv`, from the gate's plans `{EVAL.name}`). Error = ODYS minus TfL, so a positive number means "
         f"ODYS says longer than TfL. TfL fastest = the shortest journey returned; typical = the median of those returned. "
         f"Times are the sampling grid's slots, not the plan's own clock times.", "",
         f"**Overall, against TfL fastest:** {_stats([r['err_fast'] for r in res])}.  ",
         f"**Overall, against TfL typical:** {_stats([r['err_typ'] for r in res])}.", "",
         "| By ODYS mode | Against fastest |", "|---|---|", *group("mode", lambda r: r["odys_mode"]), "",
         "| By TfL length | Against fastest |", "|---|---|", *group("len", length), "",
         "| By slot | Against fastest |", "|---|---|", *group("slot", lambda r: r["slot"]), ""]
    # G11: days whose every leg is in the sample
    by_day = defaultdict(list)
    for r in res:
        by_day[r["day_key"]].append(r)
    L += ["## Gate days (G11)", "", "A day is re-scored only where every leg of it was sampled; the day's stored travel is "
          "moved by the sum of (TfL fastest minus ODYS) over its legs.", "",
          "| Day | Stored travel | Limit | Legs sampled | With TfL fastest | G11 now | G11 with TfL |", "|---|---|---|---|---|---|---|"]
    for k, v in by_day.items():
        if k == "boat" or not v[0]["day_legs"]:
            continue
        n = int(v[0]["day_legs"])
        if len(v) != n:
            continue
        tr, lim = int(v[0]["day_travel_min"]), int(v[0]["limit"])
        adj = tr + sum(r["tfl_fastest"] - float(r["odys_min"]) for r in v)
        L.append(f"| {k} | {tr} | {lim} | {len(v)} of {n} | {adj:.0f} | {'pass' if tr <= lim else 'FAIL'} | "
                 f"{'pass' if adj <= lim else 'FAIL'} |")
    L += ["", "## Legs", "", "| Leg | Kind | Slot | ODYS | TfL fastest | TfL typical | TfL's first journey |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['id']} | {r['kind']} | {r['slot']} | {float(r['odys_min']):.0f} | {r['tfl_fastest']:.0f} | "
          f"{r['tfl_typical']:.0f} | {r['tfl_first_modes']} |" for r in res]
    REPORT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:14]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "run", "report"])
    {"build": build, "run": run, "report": report}[ap.parse_args().step]()


if __name__ == "__main__":
    main()
