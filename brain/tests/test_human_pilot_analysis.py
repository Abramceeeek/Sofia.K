"""The human pilot's analysis, on SYNTHETIC FIXTURES (made up in this test, never participant data): the method fixed
in validation/human-pilot/methodology.md holds before any real answer exists. Revised after the independent review
(m372): these tests can fail. A clear signal must read "shown", noise "not shown", and bad data must stop the run."""
import csv
import random
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SRC = SCRIPTS.parent / "src"
sys.path.insert(0, str(SCRIPTS))
import human_pilot_analysis as hp  # noqa: E402

FOOD = {"a_greenwich_market", "m_dishoom_covent_garden", "a_portobello_saturday", "m_leadenhall_market",
        "a_soho_chinatown_evening"}
CULTURE = {"m_national_gallery", "m_va_south_kensington", "m_soane_museum", "m_science_museum", "m_cutty_sark",
           "m_evensong_st_pauls"}


def _write(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def _make(d: Path, mode: str, n: int = 24, seed: int = 3) -> Path:
    """SYNTHETIC. "signal": food people (food interest, loved Borough Market and Brick Lane) enjoy the food places, the
    others (history and culture, loved the British Museum and the Natural History Museum walk) the galleries, so a
    good personal ranking beats the crowd. "noise": the same people, with ratings that ignore them."""
    rnd = random.Random(seed)
    people, swipes, choices, ratings = [], [], [], []
    held = hp.places()
    for k in range(n):
        pid, food = f"SYN{k:02d}", k % 2 == 0
        people.append({"participant": pid, "based": "london" if k % 5 else "uk", "company": "friends",
                       "activity": "medium", "fields": "food" if food else "history_culture",
                       "why_travel": "curious" if k % 3 else "", "gap_days": str(7 + k % 3)})
        loved, disliked = ((3, 14), (4,)) if food else ((4, 12), (3, 14))
        swipes += [{"participant": pid, "item": i, "reaction": "loved"} for i in loved]
        swipes += [{"participant": pid, "item": i, "reaction": "didnt_enjoy"} for i in disliked]
        choices.append({"participant": pid, "task": 1, "choice": "A"})
        for i, place in enumerate(held):
            likes = place in (FOOD if food else CULTURE)
            y = (5 if likes else 2) if mode == "signal" else rnd.choice([1, 2, 3, 4, 5])
            if (i + k) % 5 == 0:      # not done: a stated appeal, never an experienced rating
                ratings.append({"participant": pid, "place": place, "done": "no", "when": "", "enjoyment": "",
                                "again": "", "appeal": "4" if likes else "1"})
            elif (i + k) % 11 == 0:   # done, but can't remember: missing, never low
                ratings.append({"participant": pid, "place": place, "done": "yes", "when": "dont_remember",
                                "enjoyment": "", "again": "", "appeal": ""})
            elif (i + k) % 13 == 0:   # only passed through: neither dataset
                ratings.append({"participant": pid, "place": place, "done": "passed_through", "when": "",
                                "enjoyment": "", "again": "", "appeal": ""})
            else:
                ratings.append({"participant": pid, "place": place, "done": "yes",
                                "when": "last_3_years" if (i + k) % 2 else "earlier", "enjoyment": str(y),
                                "again": "yes" if y >= 4 else "no", "appeal": ""})
    d.mkdir(parents=True, exist_ok=True)
    _write(d / "participants.csv", people)
    _write(d / "onboarding_swipes.csv", swipes)
    _write(d / "onboarding_choices.csv", choices)
    _write(d / "ratings.csv", ratings)
    return d


def _run(d: Path):
    data = hp.load(d, **hp.allowed_values(SRC))
    data["_scores"], data["_nobody"], data["_meta"] = hp.engine_scores(data, SRC)
    return data, hp.analyse(data)


@pytest.fixture(scope="module")
def signal(tmp_path_factory):
    return _run(_make(tmp_path_factory.mktemp("hp_signal"), "signal"))


@pytest.fixture(scope="module")
def noise(tmp_path_factory):
    return _run(_make(tmp_path_factory.mktemp("hp_noise"), "noise"))


def test_a_clear_signal_reads_shown(signal):
    _, res = signal
    exp = res["datasets"]["experienced"]
    assert exp["people"] >= hp.MIN_PEOPLE
    assert exp["vs"][hp.BASE]["lower"] > 0 and exp["vs"][hp.POP_ONLY]["lower"] > 0
    assert res["decision"] == "shown"


def test_noise_reads_not_shown(noise):
    _, res = noise
    assert res["decision"] == "not shown"


def test_too_few_people_is_never_read(tmp_path):
    _, res = _run(_make(tmp_path / "few", "signal", n=8))
    assert res["decision"].startswith("not read")


def test_only_done_places_with_a_rating_are_experienced(signal):
    d, _ = signal
    for pid in d["people"]:
        exp = {r["place"] for r in hp.evaluable(d, pid, "experienced")}
        stated = {r["place"] for r in hp.evaluable(d, pid, "stated")}
        for r in d["ratings"][pid]:
            if r["done"] != "yes" or r["enjoyment"] is None:
                assert r["place"] not in exp              # not done, missing, passed through: never experienced
            if r["done"] != "no":
                assert r["place"] not in stated           # stated appeal only for places not done
        assert not exp & stated


def test_stated_appeal_stays_apart_from_enjoyment(signal):
    d, _ = signal
    for pid in d["people"]:
        assert {r["y"] for r in hp.evaluable(d, pid, "stated")} <= {1.0, 4.0}         # appeal's values only
        assert {r["y"] for r in hp.evaluable(d, pid, "experienced")} <= {2.0, 5.0}     # enjoyment's only


def test_the_population_baseline_leaves_the_person_out(signal):
    d, _ = signal
    pid = "SYN00"
    rows = hp.evaluable(d, pid, "experienced")
    loo = hp.rankers(d, pid, rows, "experienced")[hp.BASE]
    for r, v in zip(rows, loo):
        others = [x["y"] for q in d["people"] if q != pid for x in hp.evaluable(d, q, "experienced")
                  if x["place"] == r["place"]]
        assert v == pytest.approx(sum(others) / len(others))


def test_odys_is_scored_without_the_price(signal):
    d, _ = signal
    pid = "SYN00"
    rows = hp.evaluable(d, pid, "experienced")
    r = hp.rankers(d, pid, rows, "experienced", sensitivity=True)
    for row, x in zip(rows, r[hp.MINE]):
        m = d["_scores"][pid][row["place"]]
        assert x == pytest.approx(m["score"] - m["cost"])
    karting = [k for k, row in enumerate(rows) if row["place"] == "m_go_karting_canary_wharf"]
    if karting:                                   # a paid place: the price lowers the full score, not this one
        k = karting[0]
        assert r[hp.MINE][k] > r["ODYS personalised, with the price"][k]


def test_every_ranking_covers_the_same_people(signal):
    _, res = signal
    per = res["datasets"]["experienced"]["per_person"]
    assert len({frozenset(v) for v in per.values()}) == 1


def test_the_report_has_both_datasets_co_primaries_and_a_fixed_decision(signal):
    _, res = signal
    assert set(res["datasets"]) == {"experienced", "stated"}
    assert set(res["datasets"]["experienced"]["vs"]) == set(hp.CO_PRIMARY)
    assert all(v["paired"] is None for v in res["types"].values() if v["n"] < hp.MIN_TYPE)   # no claim below 10
    assert res["leave_one_place_out"][hp.BASE] is not None
    text = hp.report(res)
    assert "Experienced (primary)" in text and "never decides" in text and "Leave one place out" in text


@pytest.mark.parametrize("file,field,bad", [
    ("participants.csv", "company", "alone"),          # the protocol's word, not the engine's ("solo")
    ("participants.csv", "based", "France"),
    ("participants.csv", "fields", "art"),
    ("onboarding_swipes.csv", "reaction", "liked"),
    ("onboarding_swipes.csv", "item", "8"),            # Tate Modern: not one of the app's 10 swipe places
    ("ratings.csv", "done", "not sure"),
    ("ratings.csv", "enjoyment", "6"),
    ("ratings.csv", "place", "m_tate_modern"),
])
def test_a_bad_value_stops_the_analysis(tmp_path, file, field, bad):
    d = _make(tmp_path / "bad", "signal", n=4)
    with open(d / file, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    rows[0][field] = bad
    _write(d / file, rows)
    with pytest.raises(hp.DataError):
        hp.load(d, **hp.allowed_values(SRC))


def test_a_refused_engine_call_stops_the_analysis(tmp_path):
    d = hp.load(_make(tmp_path / "ok", "signal", n=2), **hp.allowed_values(SRC))
    d["people"]["SYN00"]["company"] = "alone"          # gets past nothing: the engine refuses it, loudly
    with pytest.raises(hp.DataError):
        hp.engine_scores(d, SRC)


def test_measures_on_a_toy_case():
    assert hp.spearman([1, 2, 3, 4], [1, 2, 3, 4]) == pytest.approx(1.0)
    assert hp.spearman([1, 2, 3, 4], [2, 2, 2, 2]) is None             # all the same rating: not counted
    assert hp.spearman([2, 2, 2, 2], [1, 2, 3, 4]) == 0.0              # a ranking that orders nothing: 0
    assert hp.pairwise([1, 2, 3], [1, 2, 3]) == 1.0
    assert hp.pairwise([3, 2, 1], [1, 2, 3]) == 0.0
    assert hp.pairwise([1, 2, 3], [1, 2, 3], floor=2) == 1.0           # only the pair 2 points apart counts
    assert hp.t975(10) == pytest.approx(2.228, abs=0.003)
