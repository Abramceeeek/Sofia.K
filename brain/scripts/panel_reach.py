"""m404 (step 4; after-9-Nov #123): what could explain a traveller's hidden ratings beyond today's tag and price columns?

The panel report says a fit on today's 16 columns explains a median 30% of a traveller's hidden ratings when each card
is left out of its own fit. Before any new tag is written, this asks where the other 70% could come from, from what
is already on file:

  1. the catalogue's own category and type of each card, as columns beside the tags;
  2. two columns made by hand from facts already on file, chosen after reading the errors in 3 (so optimistic): the
     cards their own text says are made for children, and the cards listed under "Finance & tech";
  3. a card's own general appeal (what every other traveller rates it), and what the travellers most like this one
     rate it: neither is a tag, both would have to be learned from ratings; and the cards everyone rates above or
     below what their tags say;
  4. the planned cards that the travellers given them rate lowest (a stored panel run).

Per traveller least squares on the 74 ready cards, R² with each card left out of its own fit (the hat-matrix
identity), the median over the 160 travellers. With shrinkage: ridge on standardised columns, the level unpenalised,
which is closer to how the Brain learns a person (a prior pulls every weight to the population's).

    python scripts/panel_reach.py            # from brain/; writes validation/planner-experiments/b23/reach.md

SYNTHETIC PEOPLE, diagnostic only (m396): the hidden ratings are one model's judgement of invented people, and its
idea of a place overlaps with the tags' author's. Nothing here is evidence about real travellers."""
import collections
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import panel_bench as pb  # noqa: E402

VALID = HERE.parents[1] / "validation" / "planner-experiments"
OUT = VALID / "b23" / "reach.md"
RUN = VALID / "data" / "b23-panel-base.json.gz"
STRENGTHS = (0.5, 1, 2, 5, 10, 20, 40, 80)
AT = 20.0            # the shrinkage used where one strength is needed: the best for today's columns (section 1)
MIN_CARDS = 3        # a catalogue category or type becomes a column only with this many cards
MIN_GIVEN = 5        # section 4 lists a card only when this many travellers were given it


def left_out(X: np.ndarray, Y: np.ndarray, lam: float | None = None) -> np.ndarray:
    """R² of each row of Y (a traveller's ratings of the cards) on the columns X, each card left out of its own fit.
    lam None: least squares with a level. Otherwise ridge on standardised columns, the level unpenalised."""
    n = len(X)
    if lam is None:
        X1 = np.column_stack([np.ones(n), X])
        H = X1 @ np.linalg.pinv(X1.T @ X1) @ X1.T
    else:
        Z = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1.0)
        H = Z @ np.linalg.inv(Z.T @ Z + lam * np.eye(Z.shape[1])) @ Z.T + np.ones((n, n)) / n
    out = []
    for y in Y:
        ss = float(((y - y.mean()) ** 2).sum())
        r = (y - H @ y) / np.clip(1 - np.diag(H), 1e-9, None)
        out.append(1 - float((r ** 2).sum()) / ss if ss > 0 else np.nan)
    return np.array(out)


def interval(a: np.ndarray, b: np.ndarray, groups: list[str], draws: int = 2000, seed: int = 20261206) -> tuple:
    """A 95% interval for median(b) - median(a), the scenarios drawn with replacement, each keeping its travellers."""
    rng = np.random.default_rng(seed)
    names = sorted(set(groups))
    where = {g: np.array([i for i, x in enumerate(groups) if x == g]) for g in names}
    got = []
    for _ in range(draws):
        idx = np.concatenate([where[g] for g in rng.choice(names, size=len(names))])
        got.append(float(np.nanmedian(b[idx]) - np.nanmedian(a[idx])))
    return float(np.percentile(got, 2.5)), float(np.percentile(got, 97.5))


def main() -> None:
    from brain.config import DATA_DIR
    from brain.features import moment_features
    from brain.moments import load_moments
    from brain.population import load_population
    people, _ = pb.load_panel()
    pop = load_population(DATA_DIR / "priors.yaml")
    cards = {m.id: m for m in load_moments(DATA_DIR / "moments") if m.status == "ready" and m.plannable()}
    ids = sorted(cards)
    cols = [i for i, f in enumerate(pop.features) if f.group in ("place", "moment", "cost")]
    X = np.array([[pop.vector(moment_features(cards[c]))[i] for i in cols] for c in ids])
    Y = np.array([[t["truth"][c] for c in ids] for t in people], dtype=float)
    cat = yaml.safe_load((DATA_DIR / "catalogue" / "london.yaml").read_text(encoding="utf-8"))["experiences"]
    med = lambda v: float(np.nanmedian(v))  # noqa: E731

    def dummies(key: str) -> dict[str, np.ndarray]:
        n = collections.Counter((cat.get(c) or {}).get(key) for c in ids)
        return {v: np.array([float((cat.get(c) or {}).get(key) == v) for c in ids]) for v, k in n.items()
                if v and k >= MIN_CARDS}
    cats, types = dummies("category"), dummies("type")
    ols = med(left_out(X, Y))
    by_strength = {lam: med(left_out(X, Y, lam)) for lam in STRENGTHS}
    best = max(by_strength, key=by_strength.get)
    L = ["# What could explain a traveller's ratings beyond today's tags (m404, step 4)", "",
         "**SYNTHETIC PEOPLE, diagnostic only (m396).** Written by `brain/scripts/panel_reach.py` from the panel's hidden "
         f"ratings: {len(people)} invented travellers, each with a rating of the {len(ids)} ready cards. The assessors "
         "never saw a tag, but their idea of a place overlaps with the tags' author's, so every number here flatters "
         "the tags. R² is the share of one traveller's ratings explained with each card left out of its own fit; the "
         "median over the travellers.", "",
         "## 1. Today's columns", "",
         f"The {len(cols)} tag and price columns: {ols:.3f} by least squares (the panel report's 30%), and "
         f"{by_strength[best]:.3f} with shrinkage (best at strength {best:g}; "
         + ", ".join(f"{lam:g}: {v:.3f}" for lam, v in by_strength.items()) + "). "
         "Shrinkage is the fairer line: 16 weights from 74 cards overfit without it, and the Brain's own prior shrinks.",
         "", "## 2. The catalogue's own category and type, as columns beside the tags", "",
         f"One column added at a time (least squares, change in the left-out median R²). A category or type is a "
         f"column when {MIN_CARDS} or more cards carry it.", "",
         "| Column added | Cards | Left-out R² | Change |", "|---|---|---|---|"]
    one = sorted(((med(left_out(np.column_stack([X, v]), Y)) - ols, f"{kind}: {k}", int(v.sum()))
                  for kind, d in (("category", cats), ("type", types)) for k, v in d.items()), reverse=True)
    for d, label, n in one[:6] + one[-3:]:
        L.append(f"| {label} | {n} | {ols + d:.3f} | {d:+.3f} |")
    sets = {"today's columns": X, "+ the best single column": np.column_stack([X, (cats | types)[one[0][1].split(': ')[1]]]),
            f"+ every category ({len(cats)})": np.column_stack([X, *cats.values()]),
            f"+ every category and type ({len(cats) + len(types)})": np.column_stack([X, *cats.values(), *types.values()])}
    L += ["", f"The table shows the six largest and the three smallest of {len(one)} columns. With shrinkage, the best "
          "strength for each set:", "", "| Columns | Left-out R² | at strength |", "|---|---|---|"]
    for name, Xa in sets.items():
        v = {lam: med(left_out(Xa, Y, lam)) for lam in STRENGTHS}
        b = max(v, key=v.get)
        L.append(f"| {name} | {v[b]:.3f} | {b:g} |")
    top = (cats | types)[one[0][1].split(": ")[1]]
    gain = left_out(np.column_stack([X, top]), Y, AT) - left_out(X, Y, AT)
    by_seg = collections.defaultdict(list)
    for t, d in zip(people, gain):
        by_seg[t["segment"]].append(d)
    seg = sorted(((float(np.nanmean(v)), k) for k, v in by_seg.items()), reverse=True)
    L += ["", f"The best single column (`{one[0][1]}`) at strength {AT:g}: {int((gain > 0.02).sum())} travellers gain more "
          f"than 0.02 and {int((gain < -0.02).sum())} lose more than 0.02. By scenario (a mean of five travellers), the "
          "largest: " + ", ".join(f"{k} {v:+.3f}" for v, k in seg[:3]) + "; the smallest: "
          + ", ".join(f"{k} {v:+.3f}" for v, k in seg[-2:]) + ".",
          ]
    # 2b. two columns made by hand from facts on file, after reading the errors of section 3 (the review's point)
    segm = [t["segment"] for t in people]
    text = lambda m: f"{m.experience.what_happens} {m.experience.why_it_works}".lower()  # noqa: E731
    for_children = np.array([float("built for children" in text(cards[c]) or "made for children" in text(cards[c]))
                             for c in ids])
    asp = yaml.safe_load((DATA_DIR / "aspiration.yaml").read_text(encoding="utf-8"))["fields"]["finance_tech"]["moments"]
    finance = np.array([float(c in asp) for c in ids])
    base_r2 = left_out(X, Y, AT)
    hand = {"made for children, by the card's own text": for_children, "listed under \"Finance & tech\"": finance}
    both_cols = np.column_stack([X, for_children, finance])
    L += ["", "## 2b. Two columns made by hand from facts already on file", "",
          "**Chosen after reading the errors in section 3, on the same data, so these gains are optimistic.** A column "
          f"is 1 for the cards named and 0 for the rest; shrinkage at strength {AT:g}; the interval is for the change "
          "in the median, scenarios drawn with replacement.", "",
          "| Column added | Cards | Left-out R² | Change (95% interval) | Travellers who gain over 0.02 | who lose over 0.02 |",
          "|---|---|---|---|---|---|"]
    for name, cols_ in (*((k, np.column_stack([X, v])) for k, v in hand.items()), ("both", both_cols)):
        r2 = left_out(cols_, Y, AT)
        lo, hi = interval(base_r2, r2, segm)
        cards_in = ", ".join(c for c, v in zip(ids, cols_[:, len(cols):].sum(1)) if v) if name != "both" else "the two above"
        L.append(f"| {name} | {cards_in} | {med(r2):.3f} | {med(r2) - med(base_r2):+.3f} ({lo:+.3f} to {hi:+.3f}) | "
                 f"{int((r2 - base_r2 > 0.02).sum())} | {int((r2 - base_r2 < -0.02).sum())} |")
    means = Y.mean(0)[None, :]
    picked = [i for i, t in enumerate(people) if "finance_tech" in (t.get("fields") or [])]
    not_picked = [i for i in range(len(people)) if i not in set(picked)]
    fin_ids = [j for j, c in enumerate(ids) if c in asp]
    fin_mean = lambda who: Y[np.ix_(who, fin_ids)].mean(0)  # noqa: E731
    low_two = sorted(zip(fin_mean(not_picked), [ids[j] for j in fin_ids]))[:2]
    L += ["", "How much of the cards' own mean rating (their general appeal, section 3) these columns describe, each "
          f"card left out: today's columns {left_out(X, means, AT)[0]:.2f}; with the two columns "
          f"{left_out(both_cols, means, AT)[0]:.2f}.", "",
          "Neither is a taste. \"Made for children\" is a fact about who a card is for: a rule (plan it for families "
          "only), not a weight. For \"Finance & tech\", the " + f"{len(picked)} travellers who picked that interest "
          f"rate its cards {fin_mean(picked).min():.1f} to {fin_mean(picked).max():.1f}; the {len(people) - len(picked)} "
          "who did not rate " + " and ".join(f"`{c}` {v:.1f}" for v, c in low_two) + f" (the average card: "
          f"{Y.mean():.1f}). Today's model adds for those who picked the interest and takes nothing from those who "
          "did not.",
          "", "## 3. A card's own general appeal, and travellers like this one", "",
          "Neither is a tag. The first is the mean rating every other traveller gives the card; the second, the mean "
          "of the four other travellers in the same scenario (the panel's own grouping: an upper bound on what "
          "\"people like you\" could find, since real groups are not given). Each is one more column beside today's, "
          f"with shrinkage at strength {AT:g}.", ""]
    rows = {"tags": [], "appeal": [], "far": [], "both": [], "hand": [], "hand_appeal": []}
    for i, y in enumerate(Y):
        others = np.delete(Y, i, axis=0).mean(0)
        same = np.array([Y[j] for j in range(len(Y)) if j != i and segm[j] == segm[i]]).mean(0)
        far = np.array([Y[j] for j in range(len(Y)) if segm[j] != segm[i]]).mean(0)
        rows["tags"].append(left_out(X, y[None, :], AT)[0])
        rows["appeal"].append(left_out(np.column_stack([X, others]), y[None, :], AT)[0])
        rows["far"].append(left_out(np.column_stack([X, far]), y[None, :], AT)[0])
        rows["both"].append(left_out(np.column_stack([X, others, same]), y[None, :], AT)[0])
        rows["hand"].append(left_out(both_cols, y[None, :], AT)[0])
        rows["hand_appeal"].append(left_out(np.column_stack([both_cols, others]), y[None, :], AT)[0])
    L += ["| Columns | Left-out R² (median) |", "|---|---|",
          f"| Today's {len(cols)} | {med(rows['tags']):.3f} |",
          f"| + what everyone else rates the card | {med(rows['appeal']):.3f} |",
          f"| + what the travellers of the other scenarios rate it (none of their own) | {med(rows['far']):.3f} |",
          f"| + what everyone else rates it, and also what the four others like them rate it | {med(rows['both']):.3f} |",
          f"| Today's {len(cols)} and the two hand-made columns of 2b | {med(rows['hand']):.3f} |",
          f"| + what everyone else rates the card | {med(rows['hand_appeal']):.3f} |", "",
          "The left-out card's own rating by the other travellers is used: that is the point (a card's appeal is "
          "learned from other people's ratings of that card), and it is why no tag can stand in for it.", "",
          "**This is an upper bound.** The column is a noise-free mean from 159 raters who rated every card, all "
          "written by one language model, so they share its view of each place. Real ratings of a card will be few "
          "and uneven, and real people may agree less; an effect learned from them recovers less than this. The "
          "third row shows the gain is not the four near-copies in the traveller's own scenario.", "",
          "### The cards everyone rates above or below what their tags say", "",
          f"The mean left-out error over the {len(people)} travellers (their rating minus the fit on today's columns, "
          f"strength {AT:g}); the mean hidden rating of a card runs from {Y.mean(0).min():.2f} to {Y.mean(0).max():.2f}.", "",
          "| Rated higher than the tags say | by | Rated lower than the tags say | by |", "|---|---|---|---|"]
    Z = (X - X.mean(0)) / np.where(X.std(0) > 0, X.std(0), 1.0)
    n = len(ids)
    H = Z @ np.linalg.inv(Z.T @ Z + AT * np.eye(Z.shape[1])) @ Z.T + np.ones((n, n)) / n
    err = np.array([(y - H @ y) / np.clip(1 - np.diag(H), 1e-9, None) for y in Y]).mean(0)
    order = np.argsort(err)
    for hi, lo in zip(order[::-1][:8], order[:8]):
        L.append(f"| {ids[hi]} | {err[hi]:+.2f} | {ids[lo]} | {err[lo]:+.2f} |")
    # 4. the planned cards the travellers given them rate lowest
    with gzip.open(RUN, "rt", encoding="utf-8") as f:
        run = json.load(f)
    truth = {t["key"]: t["truth"] for t in people}
    party = {r["key"]: (r.get("trip") or {}).get("party") or {} for r in run["travellers"]}
    given: dict[str, list[tuple[int, str]]] = collections.defaultdict(list)
    for r in run["travellers"]:
        for c in {st["id"] for d in r["days"] for st in d["stops"]}:
            if c in truth[r["key"]]:
                given[c].append((truth[r["key"]][c], r["key"]))
    def kids(g: list) -> str:
        with_child = [party[k]["children"] for _, k in g if party[k].get("children")]
        return f"{len(with_child)}" + (f" ({'; '.join(', '.join(map(str, c)) for c in with_child)})" if with_child else "")
    low = sorted((float(np.mean([v for v, _ in g])), c) for c, g in given.items() if len(g) >= MIN_GIVEN)[:6]
    L += ["", "## 4. The planned cards that the travellers given them rate lowest", "",
          f"The development planner's stored run (`{RUN.name}`, commit {run['manifest']['commit']}); cards given to "
          f"{MIN_GIVEN} or more travellers.", "",
          "| Card | Travellers given it | Their mean hidden rating | Fine or worse | Its mean rating over all travellers | "
          "Of them, parties with a child (ages) |", "|---|---|---|---|---|---|"]
    for m, c in low:
        g = given[c]
        L.append(f"| {c} | {len(g)} | {m:.2f} | {sum(v <= 2 for v, _ in g)} | {Y[:, ids.index(c)].mean():.2f} | "
                 f"{kids(g)} |")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
