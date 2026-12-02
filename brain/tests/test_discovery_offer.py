"""m386 (Abram, Batch 18): a Full day's good discovery is included only when the whole day with it is worth clearly
more to the person than ending earlier; otherwise it is offered, labelled, never added on their behalf."""
from brain import dayplan
from brain import experiments as xp


def test_only_good_discoveries_among_the_places_count():
    stops = [{"moment_id": "m_a", "rateable": True}, {"moment_id": "m_b#lunch", "rateable": True},
             {"moment_id": "lunch@m_c", "rateable": False}, {"moment_id": "m_d", "rateable": True}]
    classes = {"m_a": "strong_match", "m_b": "good_discovery", "m_c": "good_discovery", "m_d": "low_confidence"}
    assert dayplan.discoveries_in(stops, classes) == ["m_b"]


def test_included_only_when_clearly_worth_more_than_ending_earlier():
    assert dayplan.discovery_worthwhile(1.30, 1.10)                  # +0.20: worth it
    assert not dayplan.discovery_worthwhile(1.15, 1.10)              # +0.05: a near-tie, so end earlier
    assert not dayplan.discovery_worthwhile(0.80, 1.10)              # worse for them: never
    assert not dayplan.discovery_worthwhile(2.0, None)               # nothing to compare with: never
    assert dayplan.DISCOVERY_MIN_GAIN == 0.1


def test_it_is_an_experiment_off_by_default():
    assert "discovery_offer" in xp.KNOWN and "discovery_offer" not in xp.parse(None)
