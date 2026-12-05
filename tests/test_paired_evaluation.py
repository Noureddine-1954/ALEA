"""Family-cluster contrast behavior with synthetic evaluator trials."""

import pytest

from alea.evaluation.paired import contrasts
from alea.evaluation.run import Mode, Prediction


def test_macro_contrasts_weight_families_equally() -> None:
    rows = []
    for identifier, family, old, new in (
        ("a", "first", False, True),
        ("b", "first", False, True),
        ("c", "second", True, False),
        ("d", "second", None, True),
    ):
        for mode, correct in zip(("A", "E"), (old, new), strict=True):
            arm: Mode = "A" if mode == "A" else "E"
            rows.append(
                Prediction(
                    identifier, family, "PROB", "fr", arm, 0, "solved", correct=correct
                )
            )
    [report] = contrasts(rows, seed=42)
    assert report["paired_trials"] == 3
    assert report["excluded_pairs"] == 1
    assert report["wins"] == 2
    assert report["losses"] == 1
    assert report["family_macro_delta"] == 0
    assert report["descriptive_interval95"] == (-1, 1)
    assert contrasts(rows[::-1], seed=42) == [report]
    with pytest.raises(ValueError, match="identical paired trials"):
        contrasts(rows[:-1], seed=42)
