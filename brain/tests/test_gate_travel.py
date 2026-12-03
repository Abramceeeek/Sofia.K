"""m386 (Abram, Batch 18): the gate tells a hard travel-limit violation from a soft-target overrun and from an accepted
must-go exception, and reports each on its own."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import london_gate as gate  # noqa: E402


def checks(*a, **k):
    return [g for g, _ in gate.travel_outcome(*a, **k)]


def test_within_the_target_and_its_slack_passes():
    assert checks(80, 60, {}) == []                       # gentle: 60 + 20
    assert checks(81, 60, {}) == ["G11"]


def test_a_loved_place_is_no_exception():
    """'A loved place does not make its journey free': only places the traveller explicitly asked for can be one."""
    assert checks(96, 60, {"to_loved_min": 58, "exception": None}) == ["G11"]


def test_a_must_go_exception_is_listed_not_hidden_and_not_a_violation():
    rec = {"exception": "must_go", "to_must_go_min": 40}
    assert checks(100, 60, rec) == ["G11x"]
    # the rest of the day still has to keep within the target and its slack
    assert checks(130, 60, rec) == ["G11"]
    assert checks(100, 60, {"exception": "must_go", "to_must_go_min": 0}) == ["G11"]


def test_a_hard_limit_is_never_excused():
    assert checks(70, 60, {"hard_max": 65}) == ["G11h"]
    assert checks(100, 60, {"hard_max": 90, "exception": "must_go", "to_must_go_min": 40}) == ["G11h", "G11x"]
    assert checks(70, 60, {}, trip_max=65) == ["G11h"]     # the trip's own setting when the plan doesn't carry one
    assert checks(65, 60, {"hard_max": 65}) == []


def test_g11h_blocks_and_g11x_does_not():
    assert "G11h" in gate.GATES and "G11" in gate.GATES and "G11x" not in gate.GATES
