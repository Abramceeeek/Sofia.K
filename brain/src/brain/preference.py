"""m396 (Abram, Batch 20: "Ensure explicit positive feedback contributes to that particular experience's predicted
appeal, separately from journey burden and general taste"): the place-specific value of a place the traveller said they
loved. Experiment `loved_value`, off by default. Worker A designs and builds it; until then it changes nothing."""

from __future__ import annotations

from collections.abc import Mapping


def loved_adjust(u_hat: Mapping[str, float], loved_ids: set[str] | frozenset[str], **context) -> dict[str, float]:
    """Each card's predicted appeal with a loved place's own contribution added (bounded). Placeholder: unchanged."""
    return dict(u_hat)
