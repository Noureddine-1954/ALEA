"""Check reasoning graph coordinates separately from the optional renderer."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

from alea.reasoning.plots import beta_density, loss_endpoints, reliability_points
from alea.reasoning.probability import Beta
from alea.reasoning.reliability import LossPolicy


def test_model_coordinates() -> None:
    assert beta_density(Beta(2, 2), 0.5) == pytest.approx(1.5)
    assert beta_density(Beta(1, 1), 0.01) == pytest.approx(1.0)
    with pytest.raises(ValueError, match="strictly inside"):
        beta_density(Beta(1, 1), 0.0)
    assert loss_endpoints(LossPolicy()) == (
        (Fraction(4), Fraction(0)),
        (Fraction(1), Fraction(1)),
    )


def test_calibration_points_check_scored_counts(tmp_path: Path) -> None:
    path = tmp_path / "report.json"
    report = {
        "scored": 3,
        "bins": [
            {
                "lower": "1/2",
                "upper": "1",
                "mean_forecast": "3/4",
                "observed_rate": "2/3",
                "observations": 3,
            }
        ],
    }
    path.write_text(json.dumps(report), encoding="utf-8")
    assert reliability_points(path) == [(Fraction(3, 4), Fraction(2, 3), 3)]
    report["scored"] = 4
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(ValueError, match="Bin counts"):
        reliability_points(path)
