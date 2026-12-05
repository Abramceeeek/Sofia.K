"""The person × place model (m396, Abram: "Ensure explicit positive feedback contributes to that particular experience's
predicted appeal, separately from journey burden and general taste"; built in Batch 21, m401). Experiments only:
`loved_value` and `level_free`, both off by default. With neither named, nothing here runs.

What a swipe or a rating says today. One answer about one place moves only the person's shared weights δ, so "I loved
the boat" lifts every card with the boat's tags and says nothing about the boat itself, and "didn't enjoy" sinks a whole
family of places. The family's loved boat scored -0.05 (validation/planner-experiments/loved-value-b19.md).

1. A place effect (`loved_value`). The latent appeal of place j to this person is
       U_j = x_j · (b_pop + δ) + α_j + e,      α_j ~ N(0, PLACE_SD²),  e logistic,
   a crossed random effect: person × place, on top of person × kind-of-place. α_j appears in every answer this person
   gave about place j (the swipe, and each rating of one of its cards) and nowhere else. δ and every α are fitted
   together, by the same Newton step and the same priors as today (`personal.fit_delta`, on a design with one extra
   column per place), so each answer's evidence is split between "this place" and "this kind of place" by the model
   rather than counted in both. Three properties follow, and the tests pin them:
     - bounded: one answer moves α_j by at most PLACE_SD² × the answer's scale, and `PLACE_CAP` clips it regardless;
     - surprise, not a constant: a loved place the shared weights already predict gets almost nothing, and one they
       predict against (dear, crowded) gets more; the same holds, with the sign turned, for "fine";
     - no double count: with α in the model the same answer moves δ less than it does today, so similar cards move less.
   The card's price and every journey to it are still charged in full; α is appeal only.

2. Level-free tastes (`level_free`). Every tag is 0 or more, so today a person who answers generously raises every tag
   weight, and every card ("loved" on six places: +0.77 on the average card, 65 of 74 cards in the strong band; one
   "didn't enjoy": 69 of 74 under the planner's floor). Answers about a place are instead read against the average
   card: δ acts on x − x̄ (x̄ the ready catalogue's mean of each tag), both in the answer and in the prediction. A
   uniform shift then goes to the person's answering level (`swipe_level`, and `rating_level` for ratings, which the
   plan never reads), and tastes only re-order the cards. The population part of the score is unchanged, so a person
   with no answers scores exactly as before.

Sizes are GUESSES until real ratings exist, and say so. PLACE_SD = 1.5 is anchored on the one place-specific size Abram
has approved: at 1.5 a "didn't enjoy" gives α between -1.3 and -1.8 on the gate's travellers, the match engine's
DISLIKE_PLACE (1.5, m369). A "loved" then gives +0.4 to +0.9 (it is the common answer, 55% on the swipe page, so it
carries less surprise). The refit (decisions/after-9-nov.md) estimates it from people who swiped a place and later
rated it: the correlation of the two residuals is its share of the variance.

numpy only, no database: the same code can run on the phone beside `personal.py` (Area 17).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

import numpy as np

from .features import moment_features
from .moments import Moment
from .personal import DeltaPosterior, Observation, fit_delta
from .population import PopulationModel

PLACE_SD = 1.5          # GUESS (see the note above): the sd of a person's own liking of one place, beyond its tags
PLACE_CAP = 1.5         # a place effect never counts for more than this, either way (match.DISLIKE_PLACE's size)
RATING_LEVEL_SD = 1.0   # GUESS: how far one person's ratings sit above or below another's for the same appeal
TAG_GROUPS = ("place", "moment")   # the feature groups that describe a place (priors.yaml); these are centred


@dataclass(frozen=True)
class Tagged:
    """One answer, with what the person × place model needs to know about it."""
    obs: Observation
    place: str | None = None   # the place it is about (`place_keys`); None for an answer about no one place
    about_place: bool = False  # a reaction to a place or a kind of place: read against the average card (level_free)
    rating: bool = False       # a 1-5 rating after a stop (carries the person's rating level under level_free)


@dataclass(frozen=True)
class PersonFit:
    posterior: DeltaPosterior                               # δ on the population's personal features (α integrated out)
    place: dict[str, float] = field(default_factory=dict)   # place key -> α̂, clipped to ±PLACE_CAP
    place_sd: dict[str, float] = field(default_factory=dict)
    level: float = 0.0          # level_free: x̄ · δ, taken off every card's x · b so that tastes only re-order
    rating_level: float = 0.0   # level_free: the person's own rating level (a nuisance term; plans never read it)

    def cards(self, cards_of: Mapping[str, Iterable[str]]) -> dict[str, float]:
        """Card id -> its place's effect, for the cards of every place this person answered about."""
        return {cid: a for key, a in self.place.items() for cid in cards_of.get(key, ()) if a != 0.0}


def tag_means(pop: PopulationModel, moments: Iterable[Moment]) -> np.ndarray:
    """x̄: the mean of each place and moment tag over the ready cards, in model order; 0 on every other feature."""
    ready = [m for m in moments if m.status == "ready"]
    out = np.zeros(len(pop.names))
    if not ready:
        return out
    X = np.array([pop.vector(moment_features(m)) for m in ready])
    cols = [i for i, f in enumerate(pop.features) if f.group in TAG_GROUPS and f.personal and f.scale == "linear"]
    out[cols] = X[:, cols].mean(axis=0)
    return out


def place_keys(swipe_cards: Mapping, moments: Iterable[Moment]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """(card id -> place key, place key -> card ids). A swipe place and its cards are one place ("item:<n>"); the day
    and night variants of a card are one place ("card:<root>"); any other card is its own place."""
    key_of: dict[str, str] = {}
    cards_of: dict[str, list[str]] = {}
    for item in sorted(swipe_cards, key=str):
        entry = swipe_cards[item]
        ids = list(entry[1] if isinstance(entry, tuple) else entry)
        cards_of[f"item:{item}"] = ids
        for cid in ids:
            key_of.setdefault(cid, f"item:{item}")
    for m in sorted(moments, key=lambda m: m.id):
        if m.id in key_of:
            continue
        root = m.variant_of or m.id
        key = key_of.get(root, f"card:{root}")
        key_of[m.id] = key
        cards_of.setdefault(key, [])
        if m.id not in cards_of[key]:
            cards_of[key].append(m.id)
    return key_of, cards_of


def fit_person(pop: PopulationModel, tagged: list[Tagged], *, place_sd: float | None = None,
               centre: np.ndarray | None = None, cap: float = PLACE_CAP) -> PersonFit:
    """δ and the place effects, fitted together. `place_sd` None leaves the place effects out; `centre` (x̄ from
    `tag_means`) None leaves the tags uncentred. With both None this is `scoring.update_person` exactly.

    The design gains columns and `personal.fit_delta` is used as it is: one fixed column carrying x̄ · b_pop (so the
    population part of an answer about a place is unchanged by the centring), one personal column for the rating
    level, and one personal column per place answered about."""
    K = len(pop.names)
    places = sorted({t.place for t in tagged if t.place is not None}) if place_sd else []
    use_level = centre is not None and any(t.rating for t in tagged)
    c_off = K                                   # fixed weight 1: carries x̄ · b_pop
    c_lvl = K + 1                               # the person's rating level
    c_place = {key: K + 2 + j for j, key in enumerate(places)}
    n_cols = K + 2 + len(places)

    b_pop = np.concatenate([pop.b_pop, [1.0, 0.0], np.zeros(len(places))])
    extra_idx = ([c_lvl] if use_level else []) + [c_place[k] for k in places]
    extra_sd = ([RATING_LEVEL_SD] if use_level else []) + [float(place_sd or 0.0)] * len(places)
    pidx = np.concatenate([pop.personal_idx, np.array(extra_idx, dtype=int)])
    prior_sd = np.concatenate([pop.delta_prior_sd, np.array(extra_sd, dtype=float)])
    log_mask = np.concatenate([pop.log_mask, np.zeros(len(extra_idx), dtype=bool)])
    offset = float(centre @ pop.b_pop) if centre is not None else 0.0

    design = []
    for t in tagged:
        x = np.zeros(n_cols)
        x[:K] = t.obs.x
        if centre is not None and t.about_place:
            x[:K] -= centre
            x[c_off] = offset
        if use_level and t.rating:
            x[c_lvl] = 1.0
        if t.place is not None and t.place in c_place:
            x[c_place[t.place]] = 1.0
        design.append(Observation(x=x, y=t.obs.y, scale=t.obs.scale, cutpoints=t.obs.cutpoints))

    joint = fit_delta(b_pop, pidx, prior_sd, design, log_mask=log_mask)
    P = len(pop.personal_idx)
    mean, prec = joint.mean, joint.precision
    if len(extra_idx):
        # δ's own posterior with the extra terms integrated out: the Schur complement of the joint precision
        A, B, C = prec[:P, :P], prec[:P, P:], prec[P:, P:]
        marginal = A - B @ np.linalg.solve(C, B.T)
        cov_extra = np.linalg.inv(prec)[P:, P:]
    else:
        marginal, cov_extra = prec, np.zeros((0, 0))
    posterior = DeltaPosterior(mean[:P].copy(), marginal, joint.iterations, joint.n_obs)

    first_place = P + (1 if use_level else 0)
    place = {k: float(np.clip(mean[first_place + j], -cap, cap)) for j, k in enumerate(places)}
    sds = {k: float(np.sqrt(max(cov_extra[(1 if use_level else 0) + j, (1 if use_level else 0) + j], 0.0)))
           for j, k in enumerate(places)}
    level = 0.0
    if centre is not None:
        level = float(centre @ (pop.b_person(posterior.mean) - pop.b_pop))
    return PersonFit(posterior, place, sds, level, float(mean[P]) if use_level else 0.0)


def adjust(u_hat: Mapping[str, float], *, place: Mapping[str, float] | None = None,
           level: float = 0.0) -> dict[str, float]:
    """Each card's predicted appeal under the person × place model: x · b, less the person's level (level_free), plus
    the effect of the card's own place where the person answered about it (loved_value)."""
    place = place or {}
    return {cid: u - level + place.get(cid, 0.0) for cid, u in u_hat.items()}


def loved_adjust(u_hat: Mapping[str, float], loved_ids: set[str] | frozenset[str], **context) -> dict[str, float]:
    """Batch 20's hook, kept for callers that still name it: the place effects of `context["place"]` added."""
    return adjust(u_hat, place=context.get("place"), level=float(context.get("level") or 0.0))
