"""m260: the evaluation framework keeps predictions and observations apart, imputes nothing, and labels synthetic data."""
import numpy as np

from brain.evaluation import DayOutcome, Outcome, Prediction, evaluate, predictions_from_plans
from test_api import client  # noqa: F401  (the client fixture)


def _synthetic(n=400, seed=1, informative=True):
    rng = np.random.default_rng(seed)
    preds, outs = [], []
    for i in range(n):
        p = float(rng.uniform(0.2, 0.95))
        good = rng.random() < (p if informative else 0.6)
        preds.append(Prediction(i, f"m{i}", p, "A good match for you" if p >= 0.5 else "Worth a try"))
        if rng.random() < 0.7:                                            # not every stop gets rated
            outs.append(Outcome(i, f"m{i}", 5 if good else 2, would_bring=bool(good)))
    return preds, outs


def test_a_calibrated_model_beats_the_base_rate_and_ranks_well():
    r = evaluate(*_synthetic(), [DayOutcome(1, "about_right", True)], synthetic=True)
    assert r["label"].startswith("SYNTHETIC") and r["synthetic"]
    assert r["brier"] < r["base_rate_brier"] and r["auc"] > 0.65
    assert 0.6 < r["rated_share"] < 0.8                                   # unrated stops are counted, not guessed
    assert {b["band"] for b in r["calibration"]} and r["day_again"] == 1.0


def test_an_uninformative_model_is_caught():
    r = evaluate(*_synthetic(informative=False), synthetic=True)
    assert abs(r["auc"] - 0.5) < 0.1


def test_no_ratings_means_nothing_is_claimed():
    preds, _ = _synthetic(10)
    r = evaluate(preds, [], synthetic=False)
    assert r["rated"] == 0 and "nothing can be said" in r["note"] and "brier" not in r


def test_stored_plans_give_predictions_and_lunch_slots_are_skipped():
    plans = [{"id": 7, "kind": "personal", "stops": [{"moment_id": "m_a", "predicted": 0.4, "match": "A good match for you"},
                                                    {"moment_id": "lunch@1", "predicted": None}]}]
    ps = predictions_from_plans(plans, scale=1.0, cut=0.0)
    assert [p.moment_id for p in ps] == ["m_a"] and 0.5 < ps[0].p_good < 1


def test_the_export_read_out_pairs_ratings_with_stored_predictions_and_says_when_it_is_too_few():   # m264
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("ev", Path(__file__).parents[1] / "scripts" / "evaluate_export.py")
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    export = {"users": [{"id": "u1"}, {"id": "v1"}], "cohorts": {"u1": "london", "v1": "visitor"},
              "plans": [{"id": 1, "user_id": "u1", "kind": "personal",
                         "stops": [{"moment_id": "m_a", "predicted": 0.5, "match": "A good match for you"},
                                   {"moment_id": "lunch@1", "predicted": None}]},
                        {"id": 2, "user_id": "v1", "kind": "personal", "stops": [{"moment_id": "m_b", "predicted": 0.1}]}],
              "ratings": [{"user_id": "u1", "plan_id": 1, "moment_id": "m_a", "rating": 5, "would_bring": True},
                          {"user_id": "v1", "plan_id": 2, "moment_id": "m_b", "rating": 1}],
              "day_feedback": [{"user_id": "u1", "plan_id": 1, "worth": "more", "again": True}]}
    text = "\n".join(ev.read_out(export))
    assert "real ratings" in text and "rated: 1 (100%)" in text and "Exploratory only" in text
    assert "Would do the day again: 100%" in text                          # visitors left out (D116)


def test_ratings_are_split_by_whether_the_stops_facts_had_an_open_question():   # m268 (Abram, m260, priority C)
    preds = [Prediction(1, "a", 0.7), Prediction(1, "b", 0.7), Prediction(1, "c", 0.7), Prediction(2, "a", 0.7)]
    outs = [Outcome(1, "a", 5), Outcome(1, "b", 2), Outcome(1, "c", 4), Outcome(2, "a", 2)]
    r = evaluate(preds, outs, synthetic=True,
                 open_questions={(1, "a"): (), (1, "b"): ("hours",), (2, "a"): ("hours", "season")})
    oq = r["open_questions"]
    assert oq["none"] == {"n": 1, "observed_good": 1.0} and oq["some"] == {"n": 2, "observed_good": 0.0}
    assert oq["by_fact"]["hours"]["n"] == 2 and oq["by_fact"]["season"]["n"] == 1
    assert oq["not_in_catalogue"] == 1                                     # counted apart, never guessed
    assert "open_questions" not in evaluate(preds, outs, synthetic=True)   # only when asked for


def test_the_read_out_judges_each_stop_for_its_own_planned_day():         # m268
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("ev", Path(__file__).parents[1] / "scripts" / "evaluate_export.py")
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)
    plans = [{"id": 1, "date": "2026-11-21", "stops": [{"moment_id": "m_bm_great_court"},     # hours checked
                                                       {"moment_id": "a_covent_garden_soho"},  # hours as text
                                                       {"moment_id": "m_not_a_card"}]},
             {"id": 2, "date": None, "created_at": "2026-11-20T10:00:00+00:00",
              "stops": [{"moment_id": "a_covent_garden_soho"}]}]
    oq = ev.open_questions(plans)
    assert oq[(1, "m_bm_great_court")] == () and "hours" in oq[(1, "a_covent_garden_soho")]
    assert (1, "m_not_a_card") not in oq and (2, "a_covent_garden_soho") in oq   # created_at when no date


def test_the_internal_bands_are_checked_on_ratings_and_use_the_planners_own_lines():
    """m275 (Abram, 12 Nov): no match words or chances are shown; the bands behind the old words are what real ratings
    must support before any wording of a chance comes back."""
    from brain import dayplan, evaluation
    assert (evaluation.STRONG_LINE, evaluation.GOOD_LINE) == (dayplan.MATCH_STRONG, dayplan.MATCH_GOOD)
    r = evaluate(*_synthetic(), synthetic=True)
    bands = r["match_bands"]
    assert set(bands) == {"strong", "good", "other"} and sum(v["n"] for v in bands.values()) == r["rated"]
    assert bands["strong"]["observed_good"] > bands["other"]["observed_good"]   # an informative (synthetic) model


def test_ratings_from_plans_that_kept_no_prediction_are_counted_and_checked_by_their_words():
    """m276: plans made before m276 (the frozen round's included) kept no prediction. Their ratings are never reported
    as "no rated stops": they're counted, and checked by the words shown with them (D127's bands)."""
    from brain.evaluation import shown_from_plans
    plans = [{"id": 1, "kind": "personal", "stops": [{"moment_id": "a", "match": "A strong match for you"},
                                                    {"moment_id": "b", "match": "Worth a try"},
                                                    {"moment_id": "lunch@1", "match": None}]}]
    outs = [Outcome(1, "a", 5), Outcome(1, "b", 2), Outcome(1, "lunch@1", 4)]
    r = evaluate(predictions_from_plans(plans, 1.0, 0.0), outs, synthetic=False, shown=shown_from_plans(plans))
    assert r["rated"] == 0 and r["rated_without_prediction"] == 3 and "kept no prediction" in r["note"]
    assert r["match_words"] == {"A strong match for you": {"n": 1, "observed_good": 1.0},
                                "Worth a try": {"n": 1, "observed_good": 0.0}}
    assert "brier" not in r                                               # nothing is imputed
    assert evaluate([], [], synthetic=False)["note"].startswith("No rated stops yet")


def test_the_milestone_is_how_much_the_person_had_told_us_when_the_plan_was_made():
    """Abram, 12 Nov (part 3B): after onboarding, the first rating, 2 days out, 5 days out, 20 ratings."""
    from brain.evaluation import MILESTONES, milestone
    assert milestone(0, 0) == MILESTONES[0] and milestone(1, 1) == MILESTONES[1] and milestone(7, 1) == MILESTONES[1]
    assert milestone(3, 2) == MILESTONES[2] and milestone(9, 5) == MILESTONES[3]
    assert milestone(20, 3) == MILESTONES[4]                       # twenty ratings before five days out: the further


def test_learning_by_milestone_judges_each_rating_by_its_own_plans_prediction():
    """SYNTHETIC timings and predictions, to test the bookkeeping only: never evidence about real people."""
    from brain.evaluation import PlanMade, learning_by_milestone
    made = {1: PlanMade("u", "2026-11-01T09:00:00+00:00"),    # before any rating: after onboarding
            2: PlanMade("u", "2026-11-03T09:00:00+00:00"),    # after ratings on 1 and 2 Nov: 2 days out
            3: PlanMade("w", "2026-11-03T09:00:00+00:00")}    # w rated once, the same morning: the first rating
    rated_at = {"u": ["2026-11-01T15:00:00+00:00", "2026-11-02T23:30:00+00:00", "2026-11-03T15:00:00+00:00"],
                "w": ["2026-11-03T08:00:00+00:00"]}           # 23:30 UTC on 2 Nov is still 2 Nov in London (GMT)
    preds = [Prediction(1, "a", 0.8), Prediction(2, "b", 0.6), Prediction(3, "c", 0.3)]
    outs = [Outcome(1, "a", 5), Outcome(2, "b", 2), Outcome(3, "c", 2), Outcome(9, "z", 4)]
    r = learning_by_milestone(preds, outs, made, rated_at, {(1, "a"): 0.6, (2, "b"): 0.6}, synthetic=True)
    rows = {x["milestone"]: x for x in r["rows"]}
    assert r["label"].startswith("SYNTHETIC") and r["rated_without_prediction"] == 1   # plan 9: counted, not guessed
    assert rows["after onboarding"]["n"] == 1 and rows["after onboarding"]["gain"] == round(0.16 - 0.04, 4)
    assert rows["after 2 days out"]["n"] == 1 and rows["after 2 days out"]["gain"] == 0.0
    assert rows["after the first rating"]["n"] == 1 and "gain" not in rows["after the first rating"]   # no baseline
    assert rows["after 20 ratings"] == {"milestone": "after 20 ratings", "n": 0, "people": 0}
    assert all(x["exploratory"] for x in r["rows"] if x["n"])


def test_the_milestone_read_out_runs_on_a_real_export_and_says_how_little_it_can_claim(client):
    """End to end on the Brain: a plan after onboarding, a rating, then a plan after the first rating."""
    import importlib.util
    from pathlib import Path
    from test_api import ADMIN, install
    spec = importlib.util.spec_from_file_location("lm", Path(__file__).parents[1] / "scripts" / "learning_milestones.py")
    lm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lm)
    h, _ = install(client)
    day = {"start": {"lat": 51.507819, "lon": -0.126137}, "start_name": "Charing Cross station", "date": "2026-10-31"}
    first = client.post("/v1/me/plans", headers=h, json=day).json()
    stop = next(s for s in first["stops"] if s["rateable"])
    assert client.post("/v1/me/ratings", headers=h, json={"plan_id": first["id"], "moment_id": stop["moment_id"],
                                                          "rating": 5}).status_code == 201
    second = client.post("/v1/me/plans", headers=h, json=day).json()
    stop2 = next(s for s in second["stops"] if s["rateable"])
    client.post("/v1/me/ratings", headers=h, json={"plan_id": second["id"], "moment_id": stop2["moment_id"], "rating": 2})
    text = "\n".join(lm.read_out(client.get("/v1/admin/export", headers=ADMIN).json()))
    assert "real ratings" in text and "exploratory" in text
    assert "after onboarding (exploratory): 1 rated stops from 1 person" in text
    assert "after the first rating (exploratory): 1 rated stops from 1 person" in text
    assert "after 20 ratings: no rated stops yet." in text and "gain" in text


def _six_people(better: float = 0.2):
    """SYNTHETIC: six people, four rated stops each; half the stops Good. The personal prediction leans the right way
    by `better`, the population's is 0.6 for every stop."""
    from brain.evaluation import PlanMade
    preds, outs, made, base = [], [], {}, {}
    for u in range(6):
        made[u] = PlanMade(f"u{u}", "2026-11-01T09:00:00+00:00")
        for i in range(4):
            good = i % 2 == 0
            preds.append(Prediction(u, f"m{i}", 0.6 + (better if good else -better)))
            outs.append(Outcome(u, f"m{i}", 4 if good else 2))
            base[(u, f"m{i}")] = 0.6
    return preds, outs, made, base


def test_the_gain_over_the_populations_weights_comes_with_an_interval_over_people():
    """m404: SYNTHETIC numbers, to test the arithmetic only."""
    from brain.evaluation import MIN_PEOPLE_FOR_INTERVAL, gain_overall
    preds, outs, made, base = _six_people()
    g = gain_overall(preds, outs, made, base)
    assert (g["n"], g["people"]) == (24, 6)
    assert g["brier"] == round((0.2 ** 2 + 0.4 ** 2) / 2, 4)                     # 0.8 for a Good stop, 0.4 for one that wasn't
    assert g["brier_baseline"] == round((0.4 ** 2 + 0.6 ** 2) / 2, 4)            # 0.6 for both
    assert g["gain"] == round(g["brier_baseline"] - g["brier"], 4) > 0
    # the six people are alike, so whichever of them are drawn the gain is the same: people are resampled, not stops
    assert g["interval"] == (g["gain"], g["gain"]) and (g["auc"], g["auc_baseline"]) == (1.0, 0.5)
    assert gain_overall(preds, outs, made, base) == g                            # the resampling repeats
    worse = gain_overall(*_six_people(better=-0.2))
    assert worse["gain"] < 0 and worse["interval"][1] < 0                        # answers that mislead show as a loss
    # a stop with no baseline, or a plan nobody is known to have made, is left out: never guessed
    few = gain_overall(preds, outs, {k: v for k, v in made.items() if k < MIN_PEOPLE_FOR_INTERVAL - 1},
                       {k: v for k, v in base.items() if k[1] != "m3"})
    assert (few["n"], few["people"]) == ((MIN_PEOPLE_FOR_INTERVAL - 1) * 3, MIN_PEOPLE_FOR_INTERVAL - 1)
    assert few["interval"] is None                                               # too few people to resample
    assert gain_overall(preds, outs, made, {}) is None and gain_overall([], [], {}, base) is None


def test_the_interval_is_the_middle_95_percent_of_people_drawn_with_replacement():
    """m404 (the reviews): nine people who differ, with two or six stops each, so the interval has a width, its ends
    can be wrong, and pooling the drawn people's stops is not the same as averaging the people. Checked against the
    same draws worked out person by person: a draw's gain is the drawn people's own gains weighted by their stops, a
    person drawn twice counted twice. SYNTHETIC numbers."""
    import random
    from brain.evaluation import MIN_PEOPLE_FOR_INTERVAL, PlanMade, gain_overall
    lift = [0.31, 0.23, 0.17, 0.11, 0.05, -0.02, -0.07, -0.13, -0.19]   # each person's prediction against 0.6
    stops = [2, 6, 2, 6, 6, 2, 6, 2, 6]                                # an even number, half of them Good
    preds, outs, made, base = [], [], {}, {}
    for u, x in enumerate(lift):
        made[u] = PlanMade(f"u{u}", "2026-12-01T10:00:00+00:00")
        for j in range(stops[u]):
            good = j % 2 == 0
            preds.append(Prediction(u, f"m{j}", 0.6 + x if good else 0.6 - x))
            outs.append(Outcome(u, f"m{j}", 4 if good else 2))
            base[(u, f"m{j}")] = 0.6
    own = [((0.4 ** 2 + 0.6 ** 2) / 2) - (((0.4 - x) ** 2 + (0.6 - x) ** 2) / 2) for x in lift]   # each person's gain
    g = gain_overall(preds, outs, made, base, draws=2000, seed=11)
    n = len(lift)
    pooled = lambda us: sum(own[u] * stops[u] for u in us) / sum(stops[u] for u in us)   # noqa: E731
    assert g["gain"] == round(pooled(range(n)), 4) != round(sum(own) / n, 4)       # stops pooled, not people averaged
    rng, people = random.Random(11), sorted(f"u{u}" for u in range(n))
    draws = sorted(pooled([int(u[1:]) for u in rng.choices(people, k=n)]) for _ in range(2000))
    assert round(draws[49], 4) < round(draws[50], 4) and round(draws[1949], 4) < round(draws[1950], 4)   # no tie here
    assert g["interval"] == (round(draws[50], 4), round(draws[1949], 4))          # 50 draws below, 50 above
    assert draws[0] < g["interval"][0] < g["gain"] < g["interval"][1] < draws[-1]  # not the least and the most
    lo, hi = np.percentile(draws, [2.5, 97.5])
    assert abs(g["interval"][0] - lo) < 0.002 and abs(g["interval"][1] - hi) < 0.002
    assert gain_overall(preds, outs, made, base, draws=2000, seed=12)["interval"] != g["interval"]   # the seed is used
    # exactly the least number of people still gets an interval; one fewer does not
    def first(k):
        return gain_overall(preds, outs, {u: v for u, v in made.items() if u < k}, base)
    assert first(MIN_PEOPLE_FOR_INTERVAL)["interval"] is not None
    assert first(MIN_PEOPLE_FOR_INTERVAL - 1)["interval"] is None


def test_ratings_of_days_planned_by_different_rules_are_read_apart():
    """m404 (after-9-Nov #117): the stamp each plan carries names its configuration."""
    from brain.evaluation import configuration, gain_by_configuration
    stamp = lambda commit, flags: {"intent": {"versions": {"brain": commit, "app": None, "experiments": flags}}}  # noqa: E731
    assert configuration(stamp("abc1234", [])) == "abc1234 · no experiments"
    assert configuration(stamp("abc1234", ["fill_fix", "value_choice"])) == "abc1234 · fill_fix+value_choice"
    with_pop = {"intent": {"versions": {"brain": "abc1234", "experiments": [], "population": "0.2"}}}
    assert configuration(with_pop) == "abc1234 · no experiments · population 0.2"   # the review: the version too
    assert configuration({"intent": {"versions": {"brain": "abc1234", "app": "ios-1"}}}) == \
        "abc1234 · experiments not recorded"                                     # a plan from before the stamp: said so
    assert configuration({}) == "unknown commit · experiments not recorded"
    preds, outs, made, base = _six_people()
    plans = [{"id": u, **stamp("abc1234", ["value_choice"] if u < 2 else [])} for u in range(6)]
    by = gain_by_configuration(plans, preds, outs, made, base)
    assert list(by) == ["abc1234 · value_choice", "abc1234 · no experiments"]
    assert (by["abc1234 · value_choice"]["n"], by["abc1234 · value_choice"]["people"]) == (8, 2)
    assert (by["abc1234 · no experiments"]["n"], by["abc1234 · no experiments"]["people"]) == (16, 4)
    assert by["abc1234 · value_choice"]["interval"] is None                      # two people: no interval


def test_the_read_out_dry_runs_on_a_stored_panel_run_and_says_it_is_synthetic():
    """m404: a panel run as an export. Hidden ratings stand in for ratings; a slot with no appeal is not a stop; the
    stretch before check-in is not a plan of its own."""
    import importlib.util
    from pathlib import Path
    from brain.config import DATA_DIR
    from brain.moments import load_moments
    spec = importlib.util.spec_from_file_location("lm", Path(__file__).parents[1] / "scripts" / "learning_milestones.py")
    lm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lm)
    a, b = sorted(m.id for m in load_moments(DATA_DIR / "moments") if m.status == "ready")[:2]
    stop = lambda i: {"id": i, "key": i, "rest": False, "arrive": "10:00", "depart": "11:00", "travel_min": 5}  # noqa: E731
    from brain.population import load_population
    version = load_population(DATA_DIR / "priors.yaml").version
    run = {"manifest": {"arm": "t", "experiments": "dev_candidate,det_search,value_choice", "commit": "abc1234",
                        "evaluation_date": "2026-12-04", "population": version},
           "travellers": [{"key": f"x-{n}", "profile": {"fields": ["food"]}, "appeal": {a: 0.5, b: -0.5},
                           "days": [{"date": "2026-12-04", "part": "before", "stops": [stop(a)]},
                                    {"date": "2026-12-04", "part": "plan",
                                     "stops": [stop(a), stop(f"lunch@{a}"), stop(b)]}]} for n in range(6)]}
    truth = {f"x-{n}": {a: 4, b: 2} for n in range(6)}
    export = lm.export_from_panel_run(run, truth)
    assert len(export["plans"]) == 6 and len(export["ratings"]) == 12
    assert [s["moment_id"] for s in export["plans"][0]["stops"]] == [a, b]
    # as a real plan's stamp holds them: the bundle expanded (the review), and the population version
    assert export["plans"][0]["intent"]["versions"] == {
        "brain": "abc1234", "experiments": ["det_search", "fast_search", "travel_budget_v2", "value_choice"],
        "population": version}
    one = f"abc1234 · det_search+fast_search+travel_budget_v2+value_choice · population {version}"
    out = lm.read_out(export, synthetic=True)
    text = "\n".join(out)
    assert "real ratings" not in text
    assert all("SYNTHETIC" in ln for ln in out if "for the population's weights" in ln or "configuration" in ln.lower())
    assert "SYNTHETIC · all plans (exploratory): 12 rated stops from 6 people" in text and "95% interval" in text
    assert f"SYNTHETIC · One configuration made every plan: {one}." in text

    # the review: plans from two configurations are read apart, and the line for all of them says so
    def versions(i, **v):
        return {**export, "plans": [{**p, "intent": {"versions": {**p["intent"]["versions"], **(v if n < i else {})}}}
                                    for n, p in enumerate(export["plans"])]}
    two = "\n".join(lm.read_out(versions(2, experiments=["det_search"])))
    assert "all plans together (several configurations: read the lines below, not this one)" in two
    assert f"  abc1234 · det_search · population {version} (exploratory): 4 rated stops from 2 people" in two
    assert f"  {one} (exploratory): 8 rated stops from 4 people" in two and "One configuration" not in two
    # a plan from before the stamp says so, even when it is the only kind there is
    bare = {**export, "plans": [{**p, "intent": {"versions": {"brain": "abc1234"}}} for p in export["plans"]]}
    old = "\n".join(lm.read_out(bare))
    assert "  abc1234 · experiments not recorded (exploratory): 12 rated stops from 6 people" in old
    assert "6 plan(s) record no population version" in old and "One configuration" not in old
    # a plan made with another population version is left out and counted, never read with this one's scale
    moved = "\n".join(lm.read_out(versions(1, population="0.1-old")))
    assert "Left out of every row above and below: 1 plan(s) made with another population version (0.1-old)" in moved
    assert "all plans (exploratory): 10 rated stops from 5 people" in moved
    assert "kept no prediction" not in moved                                       # their ratings go with them
    one_person = "\n".join(lm.read_out({**export, "plans": export["plans"][:1], "ratings": export["ratings"][:2]}))
    assert "2 rated stops from 1 person;" in one_person and "1 people" not in one_person
    # the second review. A run stored before the manifest kept the population version says so
    stored = lm.export_from_panel_run({**run, "manifest": {k: v for k, v in run["manifest"].items() if k != "population"}},
                                      truth)
    assert stored["plans"][0]["intent"]["versions"]["population"] is None
    assert "6 plan(s) record no population version" in "\n".join(lm.read_out(stored, synthetic=True))
    # a visitor's plan and ratings change nothing (D116: a separate cohort)
    guest = {**export, "cohorts": {"x-0": "visitor"}}
    assert "all plans (exploratory): 10 rated stops from 5 people" in "\n".join(lm.read_out(guest))
    # a rating of the generic plan of the Test B pair has no prediction: counted on its own line, never blamed on m276
    generic = {**export, "plans": [{**p, "kind": "generic"} if n == 0 else p for n, p in enumerate(export["plans"])]}
    said = "\n".join(lm.read_out(generic))
    assert "Ratings of plans that are not personal ones" in said and ": 2. They have no prediction" in said
    assert "kept no prediction" not in said and "all plans (exploratory): 10 rated stops from 5 people" in said
    # a plan made with an older population version is left out, but its ratings stay in the person's history: the
    # plan they were given afterwards was made by someone who had already rated
    later = {"id": 99, "user_id": "x-0", "kind": "personal", "date": "2026-12-08",
             "created_at": "2026-12-08T09:00:00+00:00", "stops": export["plans"][0]["stops"],
             "intent": export["plans"][0]["intent"]}
    again = [{"user_id": "x-0", "plan_id": 99, "moment_id": m, "rating": 4, "created_at": "2026-12-08T20:00:00+00:00"}
             for m in (a, b)]
    old_first = {**versions(1, population="0.1-old"), "ratings": export["ratings"] + again}
    old_first["plans"] = old_first["plans"] + [later]
    history = "\n".join(lm.read_out(old_first))
    same_version = "\n".join(lm.read_out({**export, "plans": export["plans"] + [later], "ratings": export["ratings"] + again}))
    row = next(ln for ln in same_version.splitlines() if "2 rated stops from 1 person" in ln)   # plan 99's milestone
    assert not row.strip().startswith("after onboarding") and row in history       # the same row with the old plan out
    assert "Their ratings still count in each person's history" in history


def test_the_scored_event_is_the_one_the_model_predicts():
    """m401: ratings drawn from the rating model itself must come out calibrated. "Good or better" is rating >= 3 (the
    app's scale: 1 Disappointing, 2 Fine, 3 Good, 4 Great, 5 Unforgettable), the event behind the model's chance, the
    planner's floor and the internal bands. Scored as rating >= 4 (as it was), the same ratings look over-confident by
    about 0.3."""
    from brain import evaluation, explain
    from brain.config import DATA_DIR
    from brain.population import load_population
    pop = load_population(DATA_DIR / "priors.yaml")
    scale, cuts = pop.scales["rating"], pop.cutpoints["rating"]
    assert evaluation.GOOD_RATING == 3 and cuts[evaluation.GOOD_CUT] == -0.75   # Fine | Good, the planner's floor
    rng = np.random.default_rng(7)
    preds, outs = [], []
    for i in range(4000):
        u = float(rng.normal(0.0, 1.2))
        latent = scale * u + float(rng.logistic())
        rating = 1 + sum(latent > c for c in cuts)                             # the ordered logit's own draw
        preds.append(Prediction(i, f"m{i}", explain.p_good(scale, cuts[evaluation.GOOD_CUT], u)))
        outs.append(Outcome(i, f"m{i}", rating))
    r = evaluate(preds, outs, synthetic=True)
    assert abs(r["mean_predicted"] - r["observed_good"]) < 0.03
    assert all(abs(b["predicted"] - b["observed"]) < 0.06 for b in r["calibration"] if b["n"] >= 200)
    great = sum(o.rating >= 4 for o in outs) / len(outs)                       # the event it used to be scored against
    assert r["mean_predicted"] - great > 0.2
