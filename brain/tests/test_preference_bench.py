"""The preference benchmark v2 stays independent of the engine (Abram, m369: "Keep hidden preferences independent of
the engine's input"; "Check that the benchmark does not reward the old category-ban behaviour")."""
import ast
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
DATA = Path(__file__).resolve().parents[1] / "data"
sys.path.insert(0, str(SCRIPTS))


def _imports(name: str) -> set[str]:
    tree = ast.parse((SCRIPTS / name).read_text())
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    return mods


def test_the_truth_imports_nothing_from_the_brain():
    mods = _imports("preference_truth.py")
    assert "brain" not in mods
    assert mods <= {"__future__", "hashlib", "re", "dataclasses", "pathlib", "numpy", "yaml", "hidden_truth"}
    assert "brain" not in _imports("hidden_truth.py")


def test_the_truth_reads_no_tags_records_or_aspiration_map():
    tree = ast.parse((SCRIPTS / "preference_truth.py").read_text())
    docs = {id(n.body[0].value) for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
               and id(n) not in docs}
    for banned in ("features", "place", "moment", "aspiration.yaml", "priors.yaml", "popularity.yaml", "places", "tags"):
        assert banned not in strings, banned


def test_travellers_include_the_unusual_and_answers_contradict_sometimes():
    import preference_truth as truth
    import hidden_truth as v1
    places = truth.load_places(DATA, "A")
    _, items, shown = v1.load_world(DATA)
    assert {"anti_famous", "crowd_lover", "no_food", "thrill", "slow"} <= set(truth.UNUSUAL)
    a = truth.make_traveller("anti_famous", 100, places, "A")
    assert a.taste["famous"] < 0          # unlike the average on purpose
    assert truth.make_traveller("anti_famous", 100, places, "A").taste == a.taste   # repeatable
    # over many travellers, some reactions go against their own taste (contradictions)
    contra = 0
    for n in range(30):
        h = truth.make_traveller("food", n, places, "A")
        obs = truth.observe(h, places, items, shown)
        for it, r in obs["swipes"].items():
            cards = [c for c in items.get(it, []) if c in places]
            if not cards or r == "havent_been":
                continue
            u = np.mean([h.enjoy(places[c]) for c in cards])
            us = sorted(h.enjoy(p) for p in places.values())
            if (r == "loved" and u < us[len(us) // 4]) or (r == "didnt_enjoy" and u > us[3 * len(us) // 4]):
                contra += 1
    assert contra > 0


def test_this_or_that_is_answered_from_the_hidden_taste():
    import preference_truth as truth
    places = truth.load_places(DATA, "A")
    cheap = {"A": "longest transfer 15 min; mild and dry at the outdoor stops; 3 stops, relaxed; mostly quiet; £20 per person; about 3 km walking",
             "B": "longest transfer 15 min; mild and dry at the outdoor stops; 3 stops, relaxed; mostly quiet; £90 per person; about 3 km walking"}
    h = truth.make_traveller("budget", 100, places, "A")
    picks = [truth.choose(h, cheap, np.random.default_rng(i)) for i in range(50)]
    assert picks.count("A") > 40          # a budget traveller picks the cheaper day, with noise
