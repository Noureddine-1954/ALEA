"""Isolated, headless Matplotlib renderer for already prepared plot data."""

import io
import math
import re
from collections.abc import Sequence
from fractions import Fraction
from importlib import import_module
from itertools import accumulate
from typing import Any

from alea.solution import (
    Approximation,
    Comparison,
    Finite,
    Histogram,
    MassPlot,
    Point,
    Rational,
    Region,
    Tree,
    magnitude,
)
from alea.visualization import Format, Plot, number_label

_BLUE = "#19618B"
_TEAL = "#087F8C"
_ORANGE = "#AD5515"


def _text(en: str, fr: str, french: bool) -> str:
    return fr if french else en


def _label(text: str) -> str:
    return re.sub(r"[^\S ]|[^\u0020-\u007e\u00a0-\u02ff\u0370-\u03ff]", " ", text)[:80]


def _float(value: Finite) -> float:
    try:
        exact = magnitude(value)
        converted = float(exact)
    except OverflowError as error:
        raise ValueError("Graph coordinate exceeds binary64 range") from error
    if (
        not math.isfinite(converted)
        or abs(converted) > 1e150
        or (not converted and exact)
    ):
        raise ValueError("Graph coordinate exceeds binary64 range")
    return converted


def _ordered(values: Sequence[Finite]) -> list[float]:
    result = [_float(value) for value in values]
    if any(a >= b for a, b in zip(result, result[1:], strict=False)):
        raise ValueError("Distinct graph positions collapse at rendering precision")
    return result


def _curve(
    ax: Any, points: tuple[Point, ...], *, sampled: bool, label: str = ""
) -> None:
    x = _ordered([point.x for point in points])
    y = [_float(point.y) for point in points]
    if sampled:
        ax.plot(x, y, linewidth=1.8, label=label or None)
    else:
        ax.scatter(x, y, s=18, label=label or None)


def _mass(ax: Any, graph: MassPlot, cdf: bool, french: bool) -> None:
    rows = sorted(graph.law.masses, key=lambda p: magnitude(p.x))
    x = _ordered([p.x for p in rows])
    y = [_float(p.y) for p in rows]
    if cdf:
        exact = [magnitude(p.y) for p in rows]
        totals = [0.0, *(min(1.0, value) for value in accumulate(y))]
        totals[-1] = 1.0
        pad = max(0.5 if len(x) == 1 else (x[-1] - x[0]) * 0.08, math.ulp(x[-1]))
        bounds = [x[0] - pad, *x, x[-1] + pad]
        if all(math.isfinite(t) for t in bounds):
            ax.step(bounds, [*totals, totals[-1]], where="post", color=_BLUE)
        else:
            ax.step(x, totals[1:], where="post", color=_BLUE)
        jumps = [i for i, mass in enumerate(exact) if mass > 0]
        ax.scatter(
            [x[i] for i in jumps],
            [totals[i] for i in jumps],
            facecolors="white",
            edgecolors=_BLUE,
            zorder=3,
        )
        ax.scatter(
            [x[i] for i in jumps], [totals[i + 1] for i in jumps], color=_BLUE, zorder=4
        )
        ax.set_ylabel("F(x) = P(X ≤ x)")
    else:
        positive = [i for i, p in enumerate(y) if p > 0]
        ax.vlines([x[i] for i in positive], 0, [y[i] for i in positive], color=_BLUE)
        ax.scatter([x[i] for i in positive], [y[i] for i in positive], color=_BLUE)
        if len(x) <= 12:
            for i in positive:
                ax.annotate(
                    number_label(rows[i].y),
                    (x[i], y[i]),
                    xytext=(0, 4),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                )
        ax.set_ylabel("P(X = x)")
    zeros = [i for i, mass in enumerate(y) if not mass]
    if zeros:
        ax.scatter(
            [x[i] for i in zeros],
            [totals[i] if cdf else 0 for i in zeros],
            marker="x",
            color=_ORANGE,
            label=_text("Zero-mass image point", "Valeur de masse nulle", french),
        )
        ax.legend()
    ax.set_ylim(-0.035, 1.06)


def _tree(ax: Any, tree: Tree, selected: tuple[str, ...], french: bool) -> None:
    children: dict[str, list[str]] = {tree.root: []}
    parent: dict[str, str] = {}
    depths = {tree.root: 0}
    joint = {tree.root: magnitude(1)}
    approximate: set[str] = set()
    for branch in tree.branches:
        children[branch.parent].append(branch.child)
        children[branch.child] = []
        parent[branch.child] = branch.parent
        depths[branch.child] = depths[branch.parent] + 1
        joint[branch.child] = joint[branch.parent] * magnitude(branch.conditional_mass)
        if branch.parent in approximate or isinstance(
            branch.conditional_mass, Approximation
        ):
            approximate.add(branch.child)
    highlighted = set(selected)
    for leaf in selected:
        node = leaf
        while node in parent:
            node = parent[node]
            highlighted.add(node)
    positions: dict[str, float] = {}
    cursor = 0

    def place(node: str) -> None:
        nonlocal cursor
        if not children[node]:
            positions[node] = float(cursor)
            cursor += 1
            return
        for child in children[node]:
            place(child)
        positions[node] = math.fsum(positions[c] for c in children[node]) / len(
            children[node]
        )

    place(tree.root)
    for branch in tree.branches:
        a, b = branch.parent, branch.child
        color = _TEAL if b in highlighted else "#667587"
        ax.plot([depths[a], depths[b]], [positions[a], positions[b]], color=color)
        ax.text(
            (depths[a] + depths[b]) / 2,
            (positions[a] + positions[b]) / 2,
            number_label(branch.conditional_mass),
            color=color,
            fontsize=8,
            ha="center",
            va="center",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.5},
        )
    for node, x in depths.items():
        y = positions[node]
        ax.scatter(
            [x], [y], color=_TEAL if node in highlighted else _BLUE, zorder=3, s=15
        )
        name = _label(node)
        if not children[node]:
            probability = number_label(_rational_joint(joint[node]))
            if node in approximate and not probability.startswith("≈"):
                probability = "≈" + probability
            name += f"  P = {probability}"
        ax.annotate(name, (x, y), xytext=(5, 5), textcoords="offset points", fontsize=8)
    ax.set_xlim(-0.2, max(depths.values()) + 1.2)
    ax.set_ylim(-0.6, max(positions.values()) + 0.9)
    ax.invert_yaxis()
    ax.set_axis_off()
    ax.set_xlabel(
        _text(
            "Edge: conditional · leaf: joint",
            "Branche : conditionnelle · feuille : conjointe",
            french,
        )
    )


def _rational_joint(value: Fraction) -> Finite:
    return Rational(value.numerator, value.denominator)


def render_plot(plot: Plot, fmt: Format, language: str) -> bytes:
    """Draw a fixed-size plot using an explicit backend and fixed metadata."""
    try:
        mpl = import_module("matplotlib")
        figure_class = import_module("matplotlib.figure").Figure
    except ImportError as error:
        raise ValueError(
            "Install the optional visualization extra to render graphs"
        ) from error

    french = language == "fr"
    titles = {
        "pmf": ("Probability mass function", "Loi de probabilité discrète"),
        "discrete_cdf": ("Discrete cumulative distribution", "Répartition discrète"),
        "pdf": ("Probability density", "Densité de probabilité"),
        "cdf": ("Cumulative distribution", "Fonction de répartition"),
        "convergence": (
            "Supplied convergence observations",
            "Observations de convergence",
        ),
        "histogram": (
            "Histogram of supplied counts",
            "Histogramme des effectifs fournis",
        ),
        "comparison": ("Distribution comparison", "Comparaison de lois"),
        "probability_tree": ("Probability tree", "Arbre de probabilités"),
        "shaded_region": (
            "Continuous probability region",
            "Zone de probabilité continue",
        ),
    }
    sources = {
        "recorded_tool": ("From recorded tool result", "Résultat d’outil enregistré"),
        "authorized_sampling": (
            "Sampled with authorized tools",
            "Échantillonné par outils autorisés",
        ),
        "observations": (
            "User-identified observations",
            "Observations déclarées par l’utilisateur",
        ),
        "supplied": (
            "Supplied graph data · unverified",
            "Données fournies · non vérifiées",
        ),
    }
    rc = dict(mpl.rcParamsDefault)
    rc.pop("backend", None)
    rc.update(
        {
            "svg.hashsalt": "alea-v1",
            "svg.fonttype": "path",
            "text.usetex": False,
            "text.parse_math": False,
            "font.family": ["DejaVu Sans"],
        }
    )
    with mpl.rc_context(rc):
        fig = figure_class(figsize=(8, 5), dpi=130)
        ax = fig.subplots()
        fig.subplots_adjust(left=0.13, right=0.94, bottom=0.20, top=0.84)
        graph = plot.graph
        title = "discrete_cdf" if plot.discrete_cdf else graph.kind
        fig.suptitle(
            _text(*titles[title], french),
            fontsize=15,
            fontweight="bold",
            color="#14243A",
        )
        ax.set_xlabel("x")
        ax.grid(alpha=0.22)
        extra = []
        if isinstance(graph, MassPlot):
            _mass(ax, graph, plot.discrete_cdf, french)
        elif isinstance(graph, Histogram):
            edges = _ordered(graph.edges)
            counts = [_float(count) for count in graph.counts]
            ax.stairs(counts, edges, fill=True, alpha=0.6, color=_BLUE)
            ax.set_ylabel(_text("Count per bin", "Effectif par classe", french))
            extra.append(f"n = {sum(graph.counts)}")
        elif isinstance(graph, Tree):
            _tree(ax, graph, plot.selected, french)
            extra.append(
                _text(
                    "Edges: conditional · leaves: joint",
                    "Branches : conditionnelles · feuilles : conjointes",
                    french,
                )
            )
        elif isinstance(graph, Comparison):
            for curve, label in zip(graph.series, graph.labels, strict=True):
                _curve(ax, curve.points, sampled=False, label=_label(label))
            ax.legend()
            ax.set_ylabel("f(x)" if graph.series[0].kind == "pdf" else "F(x)")
        else:
            curve = graph.density if isinstance(graph, Region) else graph
            for segment in plot.segments or (curve.points,):
                _curve(ax, segment, sampled=bool(plot.segments))
            ax.set_ylabel("f(x)" if curve.kind == "pdf" else "F(x)")
            if curve.kind == "cdf":
                ax.set_ylim(-0.035, 1.06)
            if curve.kind == "convergence":
                ax.set_xlabel(_text("Sample size", "Taille de l’échantillon", french))
                ax.set_ylabel(_text("Observed estimate", "Estimation observée", french))
            if isinstance(graph, Region):
                lo, hi = graph.interval.lower, graph.interval.upper
                assert lo is not None and hi is not None
                lower, upper = _float(lo), _float(hi)
                ax.axvspan(lower, upper, color=_TEAL, alpha=0.13)
                for segment in plot.segments:
                    xs = [_float(p.x) for p in segment]
                    ys = [_float(p.y) for p in segment]
                    ax.fill_between(
                        xs,
                        ys,
                        where=[lower <= x <= upper for x in xs],
                        color=_TEAL,
                        alpha=0.23,
                    )
        if plot.parameters:
            ax.set_title(plot.parameters, fontsize=10)
        if plot.probability is not None:
            extra.append(f"P = {number_label(plot.probability)}")
        if plot.windowed:
            extra.append(
                _text("Finite display range", "Fenêtre d’affichage finie", french)
            )
            if plot.omitted is not None:
                extra.append(
                    _text("Omitted mass ", "Masse hors fenêtre ", french)
                    + number_label(plot.omitted)
                )
            else:
                extra.append(
                    _text(
                        "Omitted mass unavailable",
                        "Masse hors fenêtre inconnue",
                        french,
                    )
                )
        if extra:
            fig.text(0.5, 0.075, "  ·  ".join(extra), ha="center", fontsize=9)
        fig.text(
            0.5,
            0.036,
            _text(*sources[plot.origin], french),
            ha="center",
            fontsize=9,
            color="#465365",
        )
        stream = io.BytesIO()
        metadata = (
            {"Date": None, "Creator": "ALEA"} if fmt == "svg" else {"Software": "ALEA"}
        )
        fig.savefig(
            stream,
            format=fmt,
            backend="svg" if fmt == "svg" else "agg",
            metadata=metadata,
        )
        return stream.getvalue()
