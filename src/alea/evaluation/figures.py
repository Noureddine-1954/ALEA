"""Render measured evaluation rates using the optional visualization extra."""

from collections.abc import Mapping
from importlib import import_module
from pathlib import Path


def plot_rates(
    path: Path, title: str, series: Mapping[str, Mapping[str, object]]
) -> None:
    if path.suffix not in {".svg", ".png", ".pdf"}:
        raise ValueError("Use an SVG, PNG or PDF figure destination")
    try:
        figure = import_module("matplotlib.figure").Figure(
            figsize=(8, 4.5), layout="constrained"
        )
    except ImportError as error:
        raise ValueError("Install the visualization extra to export figures") from error
    axis = figure.subplots()
    categories = list(
        dict.fromkeys(key for values in series.values() for key in values)
    )
    width = 0.8 / len(series)
    for index, (label, values) in enumerate(series.items()):
        positions, rates = [], []
        for position, category in enumerate(categories):
            value = values.get(category)
            if (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and 0 <= value <= 1
            ):
                positions.append(position - 0.4 + width * (index + 0.5))
                rates.append(value)
        axis.bar(positions, rates, width=width, label=label)
    axis.set(title=title, ylabel="Rate", ylim=(0, 1))
    axis.set_xticks(range(len(categories)), categories)
    axis.legend()
    with path.open("wb") as output:
        figure.savefig(output, format=path.suffix[1:])
