"""The person × place model (m396, Abram: "Ensure explicit positive feedback contributes to that particular experience's
predicted appeal, separately from journey burden and general taste"; built in Batch 21, m401). Experiments only:
`loved_value` and `level_free`, both off by default. With neither named, nothing here runs.

What a swipe or a rating says today. One answer about one place moves only the person's shared weights δ, so "I loved
the boat" lifts every card with the boat's tags and says nothing about the boat itself, and "didn't enjoy" sinks a whole
family of places. The family's loved boat scored -0.05 (validation/planner-experiments/loved-value-b19.md).

1. A place effect (`loved_value`). Today's fit explains an answer about place j by the person's shared weights and
   leaves the rest, r, to chance: U_j = x_j · (b_pop + δ) + r, r logistic. Part of that rest is not chance: it is
   this person's own liking of that place, and it would be there again on the next visit. So r is split,
       r = α_j + e,      Var(α_j) = PLACE_SHARE × Var(r),
   a crossed random effect: person × place, beside person × kind-of-place. α_j appears in every answer this person
   gave about place j (the swipe, and each rating of one of its cards) and nowhere else. The split keeps Var(r) as
   it was fitted (priors.yaml: the swipe cutpoints come from real answers), so the model's chances of "loved",
   "fine" and "didn't enjoy" are unchanged; only how the rest is read changes. It is fitted as a random effect is:
   δ first, from the answers with the place effects integrated out, which is today's fit exactly; then each α_j
   given δ̂, from that place's own answers. Properties, each pinned by a test:
     - bounded: one answer moves α_j by less than `one_answer_bound()` (1.7 at the share used), and `PLACE_CAP`
       clips it however many answers there are;
     - surprise, not a constant: α_j is close to PLACE_SHARE × what the answer said beyond the tags. A loved place
       the shared weights already predict gets almost nothing; one they predict against (dear, crowded) gets more;
     - no double count: the shared weights take from the answer exactly what they take today (a card at a place
       never answered about scores as before, to the last digit), and the place takes a share of what they left
       unexplained, never the same evidence twice. In the linear case this is exactly E[appeal | the answers].
   The card's price and every journey to it are still charged in full; α is appeal only.

2. Level-free tastes (`level_free`). Every tag is 0 or more, so today a person who answers generously raises every tag
   weight, and every card ("loved" on the six places 3, 14, 7, 4, 6, 13: +0.75 on the average card, and 65 of the 74
   cards clear the extra-place bar, a 0.65 chance of Good; one "didn't enjoy" of the British Museum: 69 of 74 under
   the planner's floor). Answers about a place are instead read against the average card: δ acts on x − x̄ (x̄ the
   ready catalogue's mean of each tag), both in the answer and in the prediction. A uniform shift then goes to the
   person's answering level (`swipe_level`, and `rating_level` for ratings), and tastes only re-order the cards. The
   population part of the score is unchanged, so a person with no answers scores exactly as before. For a swipe this
   is the same model with a different prior (the level and the tastes independent). Two things to know:
     - the plan never reads `rating_level`, so appeal is "for this person, against their own usual rating". The chance
       of Good or better is of the rating itself, so each stop keeps the level beside its prediction
       (`predicted_level`) and the calibration check adds it back (evaluation.predictions_from_plans);
     - a visitor's "would you like to try it?" has no level term of its own, so a uniform yes or no to every kind is
       dropped under `level_free` rather than moved into a level.

Sizes are GUESSES until real ratings exist, and say so. PLACE_SHARE = 0.4 is anchored on the one place-specific size
Abram has approved: at 0.4 a "didn't enjoy" gives the gate's travellers an α between -1.0 and -1.5 (mean -1.3), the
size of the match engine's DISLIKE_PLACE (1.5, m369). A "loved" then gives +0.2 to +0.6 (it is the common answer, 55%
on the swipe page, so it carries less surprise) and a "fine" 0 to -0.5. The share is what a refit estimates first once
people rate places they swiped: it is the correlation between what the swipe and the rating each said beyond the tags.

A known limit, the same as today's: several answers about one place are each still read by the shared weights as
separate evidence about its tags (step 1 is today's fit). With one answer a place, which is nearly every case now, the
two steps are the model's own answer; a refit that treats a place's answers together is the later, fuller version.

numpy only, no database: the same code can run on the phone beside `personal.py` (Area 17).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
import math

import numpy as np

from .features import moment_features
from .moments import Moment
from .personal import DeltaPosterior, Observation, apply_delta, fit_delta, loglik_terms
from .population import PopulationModel

PLACE_SHARE = 0.4       # GUESS (see the note above): the share of an answer's unexplained part that is the place's own
PLACE_CAP = 1.5         # a place effect never counts for more than this, either way (match.DISLIKE_PLACE's size)
LOGISTIC_VAR = math.pi ** 2 / 3   # the variance of the fitted error of one answer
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


def place_sd(pop: PopulationModel, share: float) -> float:
    """The prior sd of a place effect, in appeal units, that is `share` of a swipe's fitted error variance."""
    return math.sqrt(share * LOGISTIC_VAR) / pop.scales["swipe"]


def one_answer_bound(pop: PopulationModel, share: float = PLACE_SHARE) -> float:
    """The most one answer can move its place: prior variance × the answer's scale (an ordered logit's score is
    below 1 in size). 1.7 at a share of 0.4; `PLACE_CAP` (1.5) is the bound that holds for any number of answers."""
    return place_sd(pop, share) ** 2 * pop.scales["swipe"] / math.sqrt(1.0 - share)


def fit_person(pop: PopulationModel, tagged: list[Tagged], *, place_share: float | None = None,
               centre: np.ndarray | None = None, cap: float = PLACE_CAP) -> PersonFit:
    """The person's shared weights δ, then each answered place's own effect given them. `place_share` None leaves the
    place effects out; `centre` (x̄ from `tag_means`) None leaves the tags uncentred. With both None this is
    `scoring.update_person` exactly.

    Two steps, as a random effect is fitted: the shared weights from the answers with the place effects integrated
    out, then each place effect given those weights.
    1. δ. An answer's fitted error already holds the place effect (it was fitted without one), so the model for δ
       is today's, unchanged, and with `place_share` alone δ is today's δ to the last digit. Under `centre` the
       design gains a fixed column carrying x̄ · b_pop (so the population part of an answer about a place is unchanged
       by the centring) and a personal column for the rating level; `personal.fit_delta` is used as it is.
    2. α_j for each place answered about, given δ̂: the mode of its own answers' likelihood under the split error
       (the answer's scale and cutpoints divided by √(1 − share), the place's prior variance share × the fitted
       variance). One concave problem in one unknown per place, solved by Newton's method."""
    if place_share is not None and not 0.0 < place_share < 1.0:
        raise ValueError("place_share is a share of the fitted variance: between 0 and 1")
    K = len(pop.names)
    use_level = centre is not None and any(t.rating for t in tagged)
    c_off, c_lvl, n_cols = K, K + 1, K + 2      # a fixed weight 1 carrying x̄ · b_pop; the person's rating level
    b_pop = np.concatenate([pop.b_pop, [1.0, 0.0]])
    extra_idx = [c_lvl] if use_level else []
    pidx = np.concatenate([pop.personal_idx, np.array(extra_idx, dtype=int)])
    prior_sd = np.concatenate([pop.delta_prior_sd, np.array([RATING_LEVEL_SD] * len(extra_idx), dtype=float)])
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
        design.append(Observation(x=x, y=t.obs.y, scale=t.obs.scale, cutpoints=t.obs.cutpoints))

    joint = fit_delta(b_pop, pidx, prior_sd, design, log_mask=log_mask)
    P = len(pop.personal_idx)
    mean, prec = joint.mean, joint.precision
    if extra_idx:   # δ's own posterior with the rating level integrated out: the Schur complement
        A, B, C = prec[:P, :P], prec[:P, P:], prec[P:, P:]
        prec = A - B @ np.linalg.solve(C, B.T)
    posterior = DeltaPosterior(mean[:P].copy(), prec, joint.iterations, joint.n_obs)
    level = float(centre @ (pop.b_person(posterior.mean) - pop.b_pop)) if centre is not None else 0.0

    place: dict[str, float] = {}
    sds: dict[str, float] = {}
    if place_share:
        b = apply_delta(b_pop, pidx, mean, log_mask)
        sharpen = 1.0 / math.sqrt(1.0 - place_share)
        prior_var = place_sd(pop, place_share) ** 2
        by_place: dict[str, list[tuple[float, Observation]]] = {}
        for t, o in zip(tagged, design):
            if t.place is not None and o.cutpoints is not None:
                split = Observation(o.x, o.y, o.scale * sharpen, tuple(c * sharpen for c in o.cutpoints))
                by_place.setdefault(t.place, []).append((float(o.x @ b), split))
        for key in sorted(by_place):
            a, curv = 0.0, -1.0 / prior_var
            for _ in range(50):   # concave in α: the ordered logit is log-concave and the prior is Gaussian
                g, curv = -a / prior_var, -1.0 / prior_var
                for eta, o in by_place[key]:
                    _, d1, d2 = loglik_terms(o.scale * (eta + a), o)
                    g += o.scale * d1
                    curv += o.scale ** 2 * d2
                step = -g / curv
                a += step
                if abs(step) < 1e-10:
                    break
            place[key] = float(np.clip(a, -cap, cap))
            sds[key] = float(math.sqrt(-1.0 / curv))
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
