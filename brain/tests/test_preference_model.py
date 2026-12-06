"""m396 (Abram, Batch 20) and m401 (Batch 21): the person × place model (preference.py), experiments `loved_value`,
`level_free` and `loved_choice`, all off by default.

Abram's named cases, each a test below: loved but expensive; loved but distant; loved with low category preference;
must-go against loved; conflicting history; current explicit exclusions. And his three conditions on the place term:
bounded, apart from general taste (no double count), journeys and money still charged in full."""
import sys
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from brain import dayplan, preference as pf, reasons
from brain import experiments as xp
from brain.aspiration import load_aspiration
from brain.config import DATA_DIR, Settings
from brain.features import moment_features
from brain.moments import Point, load_moments
from brain.personal import prior_only
from brain.population import load_population
from brain.scoring import rating_observation, score_moment, swipe_observation, update_person
from brain.travel import LondonEstimate

from conftest import make_moment

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

POP = load_population(DATA_DIR / "priors.yaml")
ITEMS = dayplan.load_swipe_items(DATA_DIR / "swipe_items.yaml")
SWIPE_CARDS = dayplan.load_swipe_cards(DATA_DIR / "swipe_items.yaml")
AMAP = load_aspiration(DATA_DIR / "aspiration.yaml")
CARDS = load_moments(DATA_DIR / "moments")
READY = [m for m in CARDS if m.status == "ready"]
BY_ID = {m.id: m for m in CARDS}
XBAR = pf.tag_means(POP, CARDS)
KEY_OF, CARDS_OF = pf.place_keys(SWIPE_CARDS, CARDS)
FLOOR = POP.cutpoints["rating"][1]
BOAT, HILL, PARK, MUSEUM = 2, 11, 6, 4          # swipe places: the Uber Boat, Greenwich's hill, Hyde Park, the British Museum
BOAT_DAY, BOAT_NIGHT = "m_uber_boat_west_day", "m_uber_boat_west_night"


def swipes(answers: dict[int, str]) -> list[pf.Tagged]:
    return [pf.Tagged(o, f"item:{i}", about_place=True) for i, r in answers.items()
            if (o := swipe_observation(POP, ITEMS[i], r))]


def rated(card: str, stars: int) -> pf.Tagged:
    return pf.Tagged(rating_observation(POP, BY_ID[card], stars, None, None), KEY_OF[card], about_place=True, rating=True)


def appeal(fit: pf.PersonFit, place: bool = True) -> dict[str, float]:
    """Each ready card's appeal as the planner scores it under the experiments (no weather, no journey)."""
    b = POP.b_person(fit.posterior.mean)
    raw = {m.id: float(POP.vector(moment_features(m)) @ b) for m in READY}
    return pf.adjust(raw, place=fit.cards(CARDS_OF) if place else None, level=fit.level)


FAMILY = {PARK: "loved", BOAT: "loved", HILL: "loved", MUSEUM: "fine", 7: "didnt_enjoy"}


# ---- the fit itself -------------------------------------------------------------------------------------------------

def test_with_both_experiments_off_the_fit_is_todays_exactly():
    tagged = swipes(FAMILY) + [pf.Tagged(reasons.feeling_observation(POP, "restored"))]
    fit, today = pf.fit_person(POP, tagged), update_person(POP, [t.obs for t in tagged])
    assert np.array_equal(fit.posterior.mean, today.mean) and np.array_equal(fit.posterior.precision, today.precision)
    assert fit.place == {} and fit.level == 0.0 and fit.rating_level == 0.0


def test_a_loved_place_gets_its_own_bounded_positive_effect_and_only_its_own_cards_carry_it():
    fit = pf.fit_person(POP, swipes(FAMILY), place_share=pf.PLACE_SHARE)
    assert 0.2 < fit.place[f"item:{BOAT}"] <= pf.PLACE_CAP                      # positive, and bounded
    assert all(abs(a) <= pf.PLACE_CAP for a in fit.place.values())
    assert fit.place["item:7"] < 0 < fit.place[f"item:{PARK}"]                   # didn't enjoy below, loved above
    on_cards = fit.cards(CARDS_OF)
    assert on_cards[BOAT_DAY] == on_cards[BOAT_NIGHT] == fit.place[f"item:{BOAT}"]   # the place's day and night cards
    answered = {c for i in FAMILY for c in SWIPE_CARDS[i][1]}
    assert set(on_cards) <= answered                                             # no card of a place never answered about
    assert "m_tate_modern" not in on_cards


def test_one_answer_can_never_move_a_place_by_more_than_the_prior_allows():
    """Bounded by construction: one answer's pull on its place is below `one_answer_bound` (the place's prior variance
    × the answer's scale); the cap is a second, explicit bound for the day there are many answers."""
    assert 1.5 < pf.one_answer_bound(POP) < 1.75
    for reaction in ("loved", "fine", "didnt_enjoy"):
        a = pf.fit_person(POP, swipes({BOAT: reaction}), place_share=pf.PLACE_SHARE, cap=99.0).place[f"item:{BOAT}"]
        assert abs(a) < pf.one_answer_bound(POP)
    many = swipes({BOAT: "loved"}) + [rated(BOAT_DAY, 5)] * 6                   # six five-star boat trips
    free = pf.fit_person(POP, many, place_share=pf.PLACE_SHARE, cap=99.0).place[f"item:{BOAT}"]
    assert 0 < free and pf.fit_person(POP, many, place_share=pf.PLACE_SHARE).place[f"item:{BOAT}"] == min(free, pf.PLACE_CAP)
    assert pf.fit_person(POP, many, place_share=pf.PLACE_SHARE, cap=0.25).place[f"item:{BOAT}"] == 0.25   # the cap clips
    harsh = [rated(BOAT_DAY, 1)] * 6                                            # and six one-star trips, the other way
    assert pf.fit_person(POP, harsh, place_share=pf.PLACE_SHARE).place[f"item:{BOAT}"] >= -pf.PLACE_CAP
    with pytest.raises(ValueError):
        pf.fit_person(POP, many, place_share=1.0)


def test_no_double_count_the_shared_weights_are_todays_and_the_place_takes_a_share_of_what_they_left():
    """m396: "don't double-count the swipe through both the place term and the general weights". The shared weights
    are fitted as today (the answer's fitted error already held the place effect), so general taste is untouched: a
    card at a place never answered about scores exactly as before. The place then takes a share of what the weights
    left unexplained in its own answers: never the same evidence twice."""
    today = update_person(POP, [t.obs for t in swipes(FAMILY)])
    fit = pf.fit_person(POP, swipes(FAMILY), place_share=pf.PLACE_SHARE)
    assert np.array_equal(fit.posterior.mean, today.mean) and np.array_equal(fit.posterior.precision, today.precision)
    u0, u1 = appeal(pf.fit_person(POP, swipes(FAMILY))), appeal(fit)
    answered = {c for i in FAMILY for c in SWIPE_CARDS[i][1]}
    assert all(u1[c] == u0[c] for c in u0 if c not in answered)                 # general taste: untouched
    assert all(u1[c] != u0[c] for c in answered if c in u0)                     # only the places they answered about
    assert u1["m_burlington_arcade"] == u0["m_burlington_arcade"]               # loved-value-b19, Q1's example
    # a share of what was left unexplained: the place effect is that share of the answer's surprise, so a larger share
    # gives a larger effect, and no share at all gives none
    by_share = [pf.fit_person(POP, swipes(FAMILY), place_share=sh, cap=99.0).place[f"item:{BOAT}"] for sh in (0.1, 0.4, 0.7)]
    assert 0 < by_share[0] < by_share[1] < by_share[2]
    # and what the shared weights already explain is not paid again: the better they predict "loved", the less is added
    from brain.personal import loglik_terms
    b = POP.b_person(fit.posterior.mean)
    surprise = {t.place: loglik_terms(float(t.obs.x @ b), t.obs)[1] for t in swipes(FAMILY) if t.obs.y == 2}
    loved = sorted(surprise, key=surprise.get)
    assert [fit.place[k] for k in loved] == sorted(fit.place[k] for k in loved)


def test_the_models_own_chances_of_each_answer_are_unchanged_by_the_split():
    """The swipe cutpoints were fitted on real answers with no place effect, so the fitted error already holds it. The
    split keeps that error's variance: averaged over the place effect, the chance of each answer stays within a
    couple of points of the fitted model's."""
    F = lambda z: 1.0 / (1.0 + np.exp(-z))  # noqa: E731
    c = POP.cutpoints["swipe"]
    g = np.random.default_rng(3).normal(0.0, pf.place_sd(POP, pf.PLACE_SHARE), 200_000)
    k = 1.0 / np.sqrt(1.0 - pf.PLACE_SHARE)
    for eta in (-0.5, 0.0, 0.7):
        fitted = np.array([F(c[0] - eta), F(c[1] - eta) - F(c[0] - eta), 1 - F(c[1] - eta)])
        split = np.array([F(k * (c[0] - eta - g)).mean(), (F(k * (c[1] - eta - g)) - F(k * (c[0] - eta - g))).mean(),
                          (1 - F(k * (c[1] - eta - g))).mean()])
        assert np.max(np.abs(split - fitted)) < 0.02


def test_loved_with_low_category_preference_counts_for_more_than_a_love_the_tastes_already_explain():
    """The place term is the surprise in the answer, not a constant: a loved museum from a person whose other answers
    run against museums says more about that museum than the same answer from a museum lover."""
    against = {MUSEUM: "loved", 1: "didnt_enjoy", 12: "didnt_enjoy", 8: "fine"}       # other history: not for them
    typical = {MUSEUM: "loved", 1: "loved", 12: "loved", 8: "loved"}                  # other history: loved too
    a_against = pf.fit_person(POP, swipes(against), place_share=pf.PLACE_SHARE).place[f"item:{MUSEUM}"]
    a_typical = pf.fit_person(POP, swipes(typical), place_share=pf.PLACE_SHARE).place[f"item:{MUSEUM}"]
    assert a_against > a_typical > 0
    # and the loved museum now outranks, for the person who is against museums, a museum they never answered about
    u = appeal(pf.fit_person(POP, swipes(against), place_share=pf.PLACE_SHARE))
    assert u["m_bm_great_court"] > u["m_national_gallery"]


def test_conflicting_history_a_loved_place_later_rated_low_loses_its_bonus_and_one_rated_high_keeps_it_bounded():
    loved = swipes(FAMILY)
    alone = pf.fit_person(POP, loved, place_share=pf.PLACE_SHARE).place[f"item:{BOAT}"]
    soured = pf.fit_person(POP, loved + [rated(BOAT_DAY, 1)], place_share=pf.PLACE_SHARE).place[f"item:{BOAT}"]
    again = pf.fit_person(POP, loved + [rated(BOAT_DAY, 5)], place_share=pf.PLACE_SHARE).place[f"item:{BOAT}"]
    assert soured < 0 < alone < again <= pf.PLACE_CAP
    # the night boat is the same place: a low rating of the day boat reaches it too
    assert pf.fit_person(POP, loved + [rated(BOAT_DAY, 1)], place_share=pf.PLACE_SHARE).cards(CARDS_OF)[BOAT_NIGHT] == soured


def test_loved_but_expensive_the_price_is_still_charged_in_full():
    """The place term is appeal only. The card's price term is exactly the cost weight × its price, as before, and a
    place dear enough stays under the planner's floor however much it was loved."""
    fit = pf.fit_person(POP, swipes(FAMILY), place_share=pf.PLACE_SHARE)
    b = POP.b_person(fit.posterior.mean)
    boat = BY_ID[BOAT_DAY]
    u = appeal(fit)[BOAT_DAY]
    assert u == pytest.approx(score_moment(POP, b, boat) + fit.place[f"item:{BOAT}"])
    cost_w = float(b[POP.names.index("cost_per_10gbp")])
    dear = boat.model_copy(update={"cost_gbp": 150.0})                           # the same boat at £150
    u_dear = score_moment(POP, b, dear) + fit.place[f"item:{BOAT}"]
    assert u_dear == pytest.approx(u + cost_w * (150.0 - boat.cost_gbp) / 10.0)   # every extra pound counted
    assert u_dear < FLOOR and score_moment(POP, b, dear) + pf.PLACE_CAP < FLOOR   # even at the cap, not planned on appeal


def test_place_keys_tie_a_swipe_place_to_its_cards_and_variants_to_each_other():
    assert KEY_OF[BOAT_DAY] == KEY_OF[BOAT_NIGHT] == f"item:{BOAT}"
    assert KEY_OF["m_bm_great_court"] == f"item:{MUSEUM}" and KEY_OF["m_garden_at_120"] == "card:m_garden_at_120"
    assert sorted(CARDS_OF[f"item:{BOAT}"]) == [BOAT_DAY, BOAT_NIGHT]
    assert set(KEY_OF) == {m.id for m in CARDS}


# ---- level-free tastes ----------------------------------------------------------------------------------------------

def under_floor(u: dict[str, float]) -> int:
    return sum(v <= FLOOR for v in u.values())


def test_level_free_changes_nothing_for_a_person_with_no_answers():
    none = pf.fit_person(POP, [], centre=XBAR)
    assert none.level == 0.0
    assert appeal(none) == appeal(pf.fit_person(POP, []))


def test_answering_generously_or_harshly_no_longer_lifts_or_sinks_every_card():
    """Today "loved" on six places lifts the average ready card by about 0.8 and one "didn't enjoy" puts nearly every
    card under the planner's floor. Read against the average card, the catalogue's mean appeal stays where it is for a
    person with no answers, and tastes only re-order the cards."""
    six = [3, 14, 7, 4, 6, 13]
    base = float(np.mean(list(appeal(pf.fit_person(POP, [])).values())))
    for answers in ({i: "loved" for i in six}, {i: "fine" for i in six}, {MUSEUM: "didnt_enjoy"}):
        today = appeal(pf.fit_person(POP, swipes(answers)))
        free = appeal(pf.fit_person(POP, swipes(answers), centre=XBAR))
        assert abs(float(np.mean(list(free.values()))) - base) < 0.02
        assert abs(float(np.mean(list(today.values()))) - base) > 0.35
    harsh_today = appeal(pf.fit_person(POP, swipes({MUSEUM: "didnt_enjoy"})))
    harsh_free = appeal(pf.fit_person(POP, swipes({MUSEUM: "didnt_enjoy"}), centre=XBAR))
    assert under_floor(harsh_today) > 60 and under_floor(harsh_free) < 25


def test_level_free_keeps_a_real_persons_order_of_cards_nearly_as_it_was():
    """It removes the level, not the tastes: the gate's family rank their cards almost as before."""
    u0 = appeal(pf.fit_person(POP, swipes(FAMILY)))
    u1 = appeal(pf.fit_person(POP, swipes(FAMILY), centre=XBAR))
    ids = sorted(u0)
    r0, r1 = (np.argsort(np.argsort([u[c] for c in ids])) for u in (u0, u1))
    assert np.corrcoef(r0, r1)[0, 1] > 0.95


def test_a_persons_rating_level_is_its_own_term_and_never_reaches_the_plan():
    """Five 5-star ratings: under level_free most of that is how this person rates, held in `rating_level`, which the
    planner's appeal doesn't read; today the same ratings lift every card."""
    cards = ["m_tate_modern", "m_bm_great_court", "m_park_break_hyde", "m_sky_garden", "m_borough_market_graze"]
    tagged = [rated(c, 5) for c in cards]
    fit = pf.fit_person(POP, tagged, centre=XBAR)
    assert fit.rating_level > 0.5
    base = float(np.mean(list(appeal(pf.fit_person(POP, [])).values())))
    assert abs(float(np.mean(list(appeal(fit).values()))) - base) < 0.02
    assert float(np.mean(list(appeal(pf.fit_person(POP, tagged)).values()))) - base > 0.5


# ---- in the day planner ---------------------------------------------------------------------------------------------

START = Point(lat=51.5074, lon=-0.1278)


def _cards():
    near = [make_moment(f"t_near{i}", 51.5074 + 0.004 * i, -0.1278 + 0.004 * i) for i in (1, 2, 3)]   # neutral, close by
    busy = make_moment("t_busy", 51.5090, -0.1320, tags=dict(crowds=2), cost=15)    # crowded and paid: just under the floor
    far = make_moment("t_far", 51.4780, 0.1500)                                     # about 20 km east
    dear = make_moment("t_dear", 51.5060, -0.1250, cost=30)
    return near + [busy, far, dear]


def _plan(brief_kw=None, **kw):
    brief = dayplan.Brief("Start", START, "10:00", "16:00", 3, time_limit_s=0.3, pace="medium", lunch=False,
                          fast_search=True, travel_v2=True, **(brief_kw or {}))
    plan, stops, _, notes = dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief,
                                                  LondonEstimate(), **kw)
    return [s.moment_id for s in plan.stops], stops


def test_the_place_term_changes_which_place_is_chosen_only_with_the_experiment_on():
    place = {"t_busy": 1.2}
    assert "t_busy" not in _plan()[0]                                             # today: under the floor
    assert "t_busy" not in _plan(place=place)[0]                                  # the term given, the flag off: ignored
    ids, stops = _plan(dict(loved_value=True), place=place, loved=[("Busy", ["t_busy"])])
    assert "t_busy" in ids
    st = next(s for s in stops if s["moment_id"] == "t_busy")
    raw = score_moment(POP, POP.b_pop, next(m for m in _cards() if m.id == "t_busy"))
    assert st["predicted"] == pytest.approx(raw + 1.2, abs=1e-3) and st["predicted_place"] == 1.2
    assert "predicted_place" not in next(s for s in stops if s["moment_id"] != "t_busy")
    assert all("predicted_place" not in s and "predicted_level" not in s for s in _plan()[1])   # no experiment: as before


def test_loved_but_distant_the_journey_is_charged_in_full_so_the_place_term_alone_does_not_force_it():
    kw = dict(place={"t_far": pf.PLACE_CAP}, loved=[("Far", ["t_far"])])
    assert "t_far" not in _plan(dict(loved_value=True), **kw)[0]                  # loved, valued, still too far to earn it
    assert "t_far" in _plan(dict(loved_value=True), must_do="t_far", **kw)[0]     # asked for by name: planned


def test_with_loved_value_a_loved_places_journey_is_charged_in_full_whatever_else_is_named(monkeypatch):
    """m396: "journeys and money stay fully charged". The older rule charged a loved place's journey at the base
    cost only (m331); with the place term carrying the love, that discount would count the same answer twice, so
    `loved_value` turns it off on its own, as `travel_budget_v2` does."""
    seen = []
    real = dayplan.LegWeights

    def spy(*a, **k):
        seen.append(k.get("loved_free"))
        return real(*a, **k)
    monkeypatch.setattr(dayplan, "LegWeights", spy)

    def solver_legs(**brief_kw):
        seen.clear()
        brief = dayplan.Brief("Start", START, "10:00", "16:00", 3, time_limit_s=0.2, pace="gentle", lunch=False, **brief_kw)
        dayplan.personal_plan(POP, prior_only(POP.delta_prior_sd), _cards(), brief, LondonEstimate(),
                              loved=[("Far", ["t_far"])], place={"t_far": 0.5})
        return seen[0]
    assert solver_legs() is True                                     # today's planner: the discount, unchanged
    assert solver_legs(loved_value=True) is False                    # the place term on: every journey in full
    assert solver_legs(travel_v2=True) is False and solver_legs(loved_value=True, travel_v2=True) is False
    gentle = real(POP.b_pop[POP.names.index("transfer_15_30")], POP.b_pop[POP.names.index("transfer_30_plus")], 0.0,
                  *dayplan.PACE_TRAVEL["gentle"], loved_free=False)
    assert gentle.penalty(40, True) == gentle.penalty(40, False) > 1.0   # 40 min at a gentle pace: the same either way


def test_a_much_rated_place_never_scores_below_todays_model():
    """The cap bounds the place's own term; it never takes back what the shared weights already gave (they are
    today's, fitted first), so "loved counts for more" holds however many times a place is rated."""
    for n in (1, 3, 10):
        tagged = [rated("m_tate_modern", 5)] * n
        today = appeal(pf.fit_person(POP, tagged))["m_tate_modern"]
        with_place = appeal(pf.fit_person(POP, tagged, place_share=pf.PLACE_SHARE))["m_tate_modern"]
        assert today < with_place <= today + pf.PLACE_CAP


def test_level_free_keeps_the_rating_level_beside_each_prediction_and_the_calibration_check_adds_it_back():
    """The plan is chosen without the person's rating level; the chance of Good or better is of the rating itself.
    A harsh rater's stored prediction alone would promise far too much (the review's finding: 0.60 against 0.20)."""
    from brain import evaluation
    cards = ["m_tate_modern", "m_bm_great_court", "m_park_break_hyde", "m_sky_garden", "m_borough_market_graze",
             "m_national_gallery"]
    fit = pf.fit_person(POP, [rated(c, 1) for c in cards], centre=XBAR)
    assert fit.rating_level < -1.0
    _, stops = _plan(dict(level_free=True), level=fit.level, rating_level=fit.rating_level)
    assert all(s["predicted_level"] == round(fit.rating_level, 3) for s in stops)
    _, plain = _plan(level=fit.level, rating_level=fit.rating_level)             # the flag off: no such key
    assert all("predicted_level" not in s for s in plain)
    scale, cut = POP.scales["rating"], POP.cutpoints["rating"][evaluation.GOOD_CUT]
    st = stops[0]
    with_level = evaluation.predictions_from_plans([{"id": 1, "stops": [st]}], scale, cut)[0].p_good
    without = evaluation.predictions_from_plans([{"id": 1, "stops": [{k: v for k, v in st.items() if k != "predicted_level"}]}],
                                                scale, cut)[0].p_good
    assert with_level < without - 0.2


def test_loved_but_over_budget_is_never_planned_whatever_its_place_term():
    kw = dict(place={"t_dear": pf.PLACE_CAP}, loved=[("Dear", ["t_dear"])])
    assert "t_dear" in _plan(dict(loved_value=True), **kw)[0]                     # no budget: its value earns it
    assert "t_dear" not in _plan(dict(loved_value=True, budget_gbp=20.0), **kw)[0]


def test_explicit_exclusions_stand_a_disliked_or_excluded_place_is_never_planned_for_its_place_term():
    place = {"t_near1": pf.PLACE_CAP}
    assert "t_near1" in _plan(dict(loved_value=True), place=place)[0]
    assert "t_near1" not in _plan(dict(loved_value=True), place=place, exclude={"t_near1"})[0]
    assert "t_near1" not in _plan(dict(loved_value=True), place=place, disliked=[("Near", ["t_near1"])])[0]


def test_level_free_takes_the_same_amount_off_every_card_and_only_with_its_experiment_on():
    _, stops0 = _plan()
    _, stops1 = _plan(level=0.3)                                                  # given, the flag off: ignored
    _, stops2 = _plan(dict(level_free=True), level=0.3)
    by = lambda stops: {s["moment_id"]: s["predicted"] for s in stops}  # noqa: E731
    assert by(stops0) == by(stops1)
    assert by(stops2) == {k: pytest.approx(v - 0.3, abs=1e-3) for k, v in by(stops0).items()}


# ---- through the API, the gate's family ----------------------------------------------------------------------------

def _trip(tmp_path, flags, **extra):
    import london_gate as gate
    from brain.api import create_app
    p = next(x for x in gate.travellers() if x["key"] == "family")
    app = create_app(Settings(today=gate.ex.START, database_url=f"sqlite:///{tmp_path}/p.db", data_dir=DATA_DIR,
                              admin_token="x", alert_webhook_url=None, planner_time_limit_s=0.4,
                              planner_experiments=xp.parse(flags)))
    with TestClient(app) as c:
        r = c.post("/v1/installs", json={"channel": "stranger", "src": "gate", "consent": {
            "version": "2026-09", "research": True, "ai_processing": False}})
        h = {"Authorization": f"Bearer {r.json()['token']}"}
        c.put("/v1/me/profile", headers=h, json=p["profile"])
        c.post("/v1/me/swipes", headers=h, json={"items": [{"item": i, "reaction": x} for i, x in p["swipes"].items()]})
        out = c.post("/v1/me/trips/days", headers=h, json={"start_date": gate.ex.START.isoformat(), **p["trip"], **extra})
        assert out.status_code == 201, out.text
        return out.json()


def _ids(trip):
    return [st["moment_id"].split("#")[0] for d in trip["days"] for k in ("before", "plan") if d.get(k)
            for st in d[k]["stops"]]


def test_must_go_against_loved_a_place_asked_for_is_planned_and_the_model_terms_never_leave_the_brain(tmp_path):
    trip = _trip(tmp_path, "dev_candidate,loved_value,level_free,loved_choice", must_go=["m_tate_modern"])
    assert "m_tate_modern" in _ids(trip)                                          # must-go: unchanged, still kept
    text = str(trip)
    assert "predicted" not in text and "place effect" not in text                 # nothing of the model is sent


def test_the_experiment_names_are_known_and_off_by_default():
    assert {"loved_value", "level_free", "loved_choice", "det_search", "fill_fix"} <= xp.KNOWN
    assert xp.parse(None) == frozenset() and not {"loved_value", "level_free", "loved_choice"} & xp.parse("dev_candidate")
    assert not dayplan.Brief("s", START, "10:00", "16:00", 3).loved_value
    assert not dayplan.Brief("s", START, "10:00", "16:00", 3).level_free
