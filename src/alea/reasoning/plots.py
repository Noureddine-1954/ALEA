"""Export scientific graphs for calibration and probabilistic decision models."""

import argparse
import math
from fractions import Fraction
from importlib import import_module
from pathlib import Path
from typing import cast

from alea.agent.plans import decode_json
from alea.reasoning.probability import Beta
from alea.reasoning.reliability import LossPolicy
from alea.settings import Language


def beta_density(model: Beta, x: float) -> float:
    """Evaluate a Beta density in the open unit interval with log arithmetic."""
    if not 0 < x < 1:
        raise ValueError("Evaluate Beta density strictly inside (0, 1)")
    a, b = float(model.alpha), float(model.beta)
    exponent = (
        (a - 1) * math.log(x)
        + (b - 1) * math.log1p(-x)
        + math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
    )
    density = math.exp(exponent)
    if not math.isfinite(density):
        raise ValueError("Beta density is outside the plotting range")
    return density


def loss_endpoints(policy: LossPolicy) -> tuple[tuple[Fraction, Fraction], ...]:
    """Linear expectation endpoints in order p=0, p=1."""
    return (policy.incorrect, policy.correct), (policy.abstain, policy.abstain)


def reliability_points(path: Path) -> list[tuple[Fraction, Fraction, int]]:
    """Read occupied out-of-fold bins, preserving exact coordinates and counts."""
    with path.open("rb") as stream:
        raw = stream.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError("Calibration report exceeds size limit")
    data = decode_json(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Expected a calibration report")
    rows, scored = data.get("bins"), data.get("scored")
    if not isinstance(rows, list) or type(scored) is not int or scored <= 0:
        raise ValueError("No scored calibration observations")
    points = []
    previous = Fraction()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid calibration bin")
        count = row.get("observations")
        fields = [
            row.get(key) for key in ("lower", "upper", "mean_forecast", "observed_rate")
        ]
        if (
            type(count) is not int
            or count <= 0
            or any(not isinstance(value, str) or len(value) > 100 for value in fields)
        ):
            raise ValueError("Invalid calibration coordinates or observation count")
        lower, upper, forecast, observed = map(Fraction, cast("list[str]", fields))
        if not (
            previous <= lower < upper <= 1
            and lower <= forecast <= upper
            and 0 <= observed <= 1
            and (observed * count).denominator == 1
        ):
            raise ValueError("Invalid calibration probability bin")
        previous = upper
        points.append((forecast, observed, count))
    if sum(count for _, _, count in points) != scored:
        raise ValueError("Bin counts do not sum to the scored observations")
    return points


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--language", choices=list(Language), default=Language.FR, type=Language
    )
    parser.add_argument("output", type=Path)
    commands = parser.add_subparsers(dest="plot", required=True)
    calibration = commands.add_parser("calibration")
    calibration.add_argument("report", type=Path)
    beta = commands.add_parser("beta")
    beta.add_argument("alpha", type=Fraction)
    beta.add_argument("beta", type=Fraction)
    losses = commands.add_parser("loss")
    losses.add_argument("correct", type=Fraction)
    losses.add_argument("incorrect", type=Fraction)
    losses.add_argument("abstain", type=Fraction)
    args = parser.parse_args()
    french = args.language == Language.FR
    try:
        if args.output.suffix not in {".png", ".svg", ".pdf"}:
            raise ValueError("Choose PNG, SVG or PDF output")
        if args.plot == "calibration":
            points = reliability_points(args.report)
        elif args.plot == "beta":
            model = Beta(args.alpha, args.beta)
            x = [i / 1000 for i in range(1, 1000)]
            y = [beta_density(model, value) for value in x]
        else:
            policy = LossPolicy(args.correct, args.incorrect, args.abstain)
            reply, abstain = loss_endpoints(policy)

        figure = import_module("matplotlib.figure").Figure(figsize=(7.2, 4.8))
        axes = figure.subplots()
        axes.grid(alpha=0.2)
        axes.set(xlim=(0, 1))
        if args.plot == "calibration":
            axes.plot([0, 1], [0, 1], linestyle="--", color="#536579")
            for forecast, observed, count in points:
                axes.scatter(float(forecast), float(observed), color="#087F8C")
                axes.annotate(
                    f"n={count}",
                    (float(forecast), float(observed)),
                    xytext=(4, 5),
                    textcoords="offset points",
                    clip_on=True,
                )
            axes.set(
                ylim=(-0.05, 1.08),
                title="Calibration hors pli" if french else "Out-of-fold calibration",
                xlabel="Prévision moyenne" if french else "Mean forecast",
                ylabel="Fréquence observée" if french else "Observed rate",
            )
        elif args.plot == "beta":
            axes.plot(x, y, color="#087F8C")
            axes.set(
                title=f"Beta({model.alpha}, {model.beta})",
                xlabel="p",
                ylabel="Densité du modèle" if french else "Model density",
            )
        else:
            axes.plot(
                [0, 1], reply, color="#087F8C", label="Répondre" if french else "Answer"
            )
            axes.plot(
                [0, 1],
                abstain,
                color="#AD5515",
                label="S’abstenir" if french else "Abstain",
            )
            axes.set(
                title="Pertes du modèle" if french else "Model losses",
                xlabel="Probabilité d’une réponse correcte" if french else "P(correct)",
                ylabel="Perte attendue" if french else "Expected loss",
            )
            axes.legend()
        figure.tight_layout()
        with args.output.open("xb") as stream:
            try:
                figure.savefig(stream, format=args.output.suffix[1:])
            except Exception:
                args.output.unlink()
                raise
    except ImportError:
        parser.error("Install the optional visualization extra to export graphs")
    except (OSError, ValueError, OverflowError, ZeroDivisionError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
