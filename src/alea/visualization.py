"""Prepare typed, provenance-labeled plots and export them without inference."""

import json
import os
from dataclasses import dataclass
from decimal import Context, Decimal, localcontext
from fractions import Fraction
from itertools import chain
from pathlib import Path
from typing import Literal, cast

from alea.agent.plans import decode_json
from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Result
from alea.solution import (
    Approximation,
    Branch,
    Comparison,
    Curve,
    Distribution,
    Finite,
    Graph,
    Histogram,
    Interval,
    MassPlot,
    Parameter,
    Point,
    Quantity,
    Rational,
    Region,
    Solution,
    Step,
    Tree,
    magnitude,
)

Format = Literal["png", "svg"]
Origin = Literal["recorded_tool", "authorized_sampling", "observations", "supplied"]
_MAX_INPUT = 2_000_000
_MAX_PLOTS = 16
_MAX_POINTS = 10_000


@dataclass(frozen=True)
class Plot:
    graph: Graph
    origin: Origin
    discrete_cdf: bool = False
    segments: tuple[tuple[Point, ...], ...] = ()
    selected: tuple[str, ...] = ()
    probability: Finite | None = None
    omitted: Finite | None = None
    windowed: bool = False
    parameters: str = ""
    tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class Artifact:
    path: str
    format: Format
    kind: str
    provenance: Origin
    tools: tuple[str, ...]
    finite_window: bool
    probability: str | None
    omitted_mass: str | None


def read_solution(path: Path) -> Solution:
    """Read a bounded canonical record or the solve JSON envelope."""
    with path.open("rb") as stream:
        raw = stream.read(_MAX_INPUT + 1)
    if len(raw) > _MAX_INPUT:
        raise ValueError("Solution file exceeds the visualization size limit")
    data = decode_json(raw.decode("utf-8"))
    if isinstance(data, dict) and "solution" in data:
        data = data["solution"]
    return Solution.loads(json.dumps(data, ensure_ascii=False, allow_nan=False))


def _value(parameter: Parameter) -> object:
    value = parameter.value
    if isinstance(value, tuple):
        return tuple(_value(item) for item in value)
    if isinstance(value, bool):
        return value
    exact = magnitude(value)
    return value if type(value) is int else exact


def _args(step: Step) -> dict[str, object]:
    return {p.name: _value(p) for p in step.parameters or ()}


def _number(value: Fraction) -> Finite:
    return (
        value.numerator
        if value.denominator == 1
        else Rational(value.numerator, value.denominator)
    )


def _finite(result: Result) -> Finite:
    if type(result) is int:
        return result
    if isinstance(result, Fraction):
        return _number(result)
    if isinstance(result, float):
        return Approximation(repr(result), "binary64-shortest")
    raise ValueError("Expected a finite scalar for plotting")


def _final(solution: Solution) -> Step | None:
    if (
        solution.origin != "authorized_tool"
        or solution.verification != "calculation_checked"
    ):
        return None
    return next(
        (
            step
            for step in solution.steps
            if step.attempt == solution.attempts
            and step.id == solution.answer_ref
            and step.checked
            and step.result == solution.result
        ),
        None,
    )


def _tree(step: Step) -> Plot:
    args = _args(step)
    parents = cast(tuple[int, ...], args["parents"])
    masses = cast(tuple[int | Fraction, ...], args["conditional_masses"])
    leaves = cast(tuple[int, ...], args["leaves"])
    graph = Tree(
        "probability_tree",
        "0",
        tuple(
            Branch(str(parent), str(child), _number(Fraction(mass)))
            for child, (parent, mass) in enumerate(zip(parents, masses, strict=True), 1)
        ),
    )
    selected = tuple(str(i) for i in leaves)
    if any(
        i not in {graph.root, *(b.child for b in graph.branches)}
        or i in {b.parent for b in graph.branches}
        for i in selected
    ):
        raise ValueError("Reported tree selection must contain only terminal nodes")
    return Plot(
        graph,
        "recorded_tool",
        selected=selected,
        probability=_probability(step),
        tools=(step.tool,),
    )


def _probability(step: Step) -> Finite | None:
    result = step.result
    if isinstance(result, Quantity) and result.kind == "probability":
        value = result.value
        if isinstance(value, (int, Rational, Approximation)):
            return value
    return None


def _parameter(q: object) -> Fraction:
    if type(q) is int or isinstance(q, Fraction):
        return Fraction(q)
    raise ValueError("Expected a rational distribution parameter")


def _sample(step: Step, authorized: tuple[str, ...]) -> list[Plot]:
    # No general dispatch: the caller explicitly opts in and both the source
    # step and each sampling function must belong to the run's selected catalog.
    source = step.tool
    if source not in authorized:
        return []
    family = next(
        (
            name
            for name in ("uniform", "exponential", "normal", "piecewise_density")
            if source.startswith(name + "_")
        ),
        "",
    )
    suffix = source.removeprefix(family + "_")
    if not family or suffix not in {"pdf", "cdf", "interval", "survival", "quantile"}:
        return []
    args = _args(step)
    parameters: dict[str, object]
    if family == "uniform":
        a, b = (_parameter(args[k]) for k in ("a", "b"))
        parameters = {"a": a, "b": b}
        domains = [(a, b)]
    elif family == "exponential":
        rate = _parameter(args["rate"])
        if rate <= 0:
            raise ValueError("Expected a positive rate")
        parameters = {"rate": rate}
        domains = [(Fraction(), 8 / rate)]
    elif family == "normal":
        mean, sigma = (_parameter(args[k]) for k in ("mean", "sigma"))
        if sigma <= 0:
            raise ValueError("Expected a positive standard deviation")
        parameters = {"mean": mean, "sigma": sigma}
        domains = [(mean - 4 * sigma, mean + 4 * sigma)]
    else:
        pieces = cast(tuple[tuple[object, ...], ...], args["pieces"])
        if not pieces or len(pieces) > 32:
            raise ValueError("Visualization requires 1 to 32 density pieces")
        domains = [(_parameter(row[0]), _parameter(row[1])) for row in pieces]
        parameters = {"pieces": pieces}
    lo, hi = domains[0][0], domains[-1][1]
    if lo >= hi:
        raise ValueError("Expected a positive plot range")

    interval: Interval | None = None
    if suffix == "interval":
        lower = _parameter(args["lower"])
        upper = _parameter(args["upper"])
        if family in {"exponential", "normal"}:
            if family == "exponential":
                lower, upper = max(Fraction(), lower), max(Fraction(), upper)
            lo, hi = min(lo, lower), max(hi, upper)
            domains = [(lo, hi)]
        if max(lo, lower) < min(hi, upper):
            interval = Interval(
                "interval", _number(max(lo, lower)), _number(min(hi, upper)), True, True
            )

    windowed = family in {"exponential", "normal"}
    totals_tool = family + "_interval"
    omitted: Finite | None = None
    mass_tools: tuple[str, ...] = ()
    cdf_tool, survival_tool = family + "_cdf", family + "_survival"
    if not windowed:
        omitted = 0
    elif cdf_tool in authorized and survival_tool in authorized:
        try:
            lower_tail = TOOL_REGISTRY[cdf_tool].call({"x": lo, **parameters})
            upper_tail = TOOL_REGISTRY[survival_tool].call({"x": hi, **parameters})
            if isinstance(lower_tail, float) and isinstance(upper_tail, float):
                omitted = _finite(lower_tail + upper_tail)
                mass_tools = (cdf_tool, survival_tool)
        except MathLimitError:
            # An omitted mass can be unrepresentable for a very wide window.
            pass
    elif totals_tool in authorized:
        area = TOOL_REGISTRY[totals_tool].call({"lower": lo, "upper": hi, **parameters})
        if not isinstance(area, (int, float, Fraction)):
            raise ValueError("Expected an interval probability")
        omitted = _finite(1 - area)
        mass_tools = (totals_tool,)

    names = {"mean": "μ", "sigma": "σ", "rate": "λ"}
    description = (
        f"{len(domains)} segments"
        if family == "piecewise_density"
        else ", ".join(
            f"{names.get(k, k)}={number_label(_number(_parameter(v)))}"
            for k, v in parameters.items()
        )
    )
    plots: list[Plot] = []
    # Fix the sample budget independently of inference and evaluation settings.
    for kind in ("pdf", "cdf"):
        tool = family + "_" + kind
        if tool not in authorized:
            continue
        segments: list[tuple[Point, ...]] = []
        ranges = domains if kind == "pdf" else [(lo, hi)]
        for a, b in ranges:
            n = max(8, 160 // len(ranges))
            endpoint = not (family == "piecewise_density" and kind == "pdf")
            xs = {a + (b - a) * Fraction(i, n) for i in range(n + int(endpoint))}
            if family == "piecewise_density" and kind == "cdf":
                xs.update(x for pair in domains for x in pair)
            if interval is not None:
                for bound in (interval.lower, interval.upper):
                    if bound is not None and a <= magnitude(bound) < b:
                        xs.add(magnitude(bound))
            segment = tuple(
                Point(
                    _number(x),
                    _finite(TOOL_REGISTRY[tool].call({"x": x, **parameters})),
                )
                for x in sorted(xs)
            )
            if not endpoint:
                rows = cast(tuple[tuple[object, ...], ...], parameters["pieces"])
                segment += (
                    Point(_number(b), _number(_parameter(rows[len(segments)][-1]))),
                )
            segments.append(segment)
        points = {magnitude(point.x): point for point in chain.from_iterable(segments)}
        curve = Curve("pdf" if kind == "pdf" else "cdf", tuple(points.values()))
        graph: Graph = (
            Region("shaded_region", curve, interval)
            if (
                kind == "pdf"
                and interval is not None
                and magnitude(cast(Finite, interval.upper))
                <= magnitude(curve.points[-1].x)
            )
            else curve
        )
        used = tuple(dict.fromkeys((step.tool, tool, *mass_tools)))
        plots.append(
            Plot(
                graph,
                "authorized_sampling",
                segments=tuple(segments),
                probability=_probability(step) if isinstance(graph, Region) else None,
                omitted=omitted,
                windowed=windowed,
                parameters=description,
                tools=used,
            )
        )
    return plots


def number_label(value: Finite) -> str:
    exact = magnitude(value)
    if (
        not isinstance(value, Approximation)
        and max(exact.numerator.bit_length(), exact.denominator.bit_length()) <= 35
    ):
        return str(exact)
    with localcontext(Context(prec=5)):
        rounded = Decimal(exact.numerator) / Decimal(exact.denominator)
    return f"≈{rounded:.5g}"


def _prepare(solution: Solution, sample: bool, observations: bool) -> list[Plot]:
    if len(solution.graphs) > _MAX_PLOTS:
        raise ValueError("Too many graph requests")
    plots: list[Plot] = []
    step = _final(solution)
    law = step.result if step and isinstance(step.result, Distribution) else None
    for graph in solution.graphs:
        origin: Origin = "supplied"
        if observations and (
            isinstance(graph, Histogram)
            or isinstance(graph, Curve)
            and graph.kind == "convergence"
        ):
            origin = "observations"
        if isinstance(graph, MassPlot):
            if graph.law == law:
                origin = "recorded_tool"
            plots.extend((Plot(graph, origin), Plot(graph, origin, discrete_cdf=True)))
        else:
            plots.append(Plot(graph, origin))
    if law is not None and not any(
        isinstance(p.graph, MassPlot) and p.graph.law == law for p in plots
    ):
        assert step is not None
        graph = MassPlot("pmf", law)
        plots.extend(
            (
                Plot(graph, "recorded_tool", tools=(step.tool,)),
                Plot(graph, "recorded_tool", discrete_cdf=True, tools=(step.tool,)),
            )
        )
    if step and step.parameters is not None:
        if step.tool == "rooted_tree_event_probability":
            plots.append(_tree(step))
        if sample:
            plots.extend(_sample(step, solution.resources.authorized_tools))
    if len(plots) > _MAX_PLOTS:
        raise ValueError("Too many rendered graphs")
    return plots


def _size(graph: Graph) -> int:
    if isinstance(graph, Curve):
        return len(graph.points)
    if isinstance(graph, MassPlot):
        return len(graph.law.masses)
    if isinstance(graph, Region):
        return len(graph.density.points)
    if isinstance(graph, Comparison):
        return sum(len(curve.points) for curve in graph.series)
    if isinstance(graph, Histogram):
        return len(graph.edges)
    if len(graph.branches) > 80:
        raise ValueError("Probability tree exceeds the 80-edge rendering limit")
    return len(graph.branches)


def export(
    solution: Solution,
    directory: Path,
    formats: tuple[Format, ...] = ("png",),
    *,
    sample: bool = False,
    observations: bool = False,
) -> tuple[Artifact, ...]:
    """Render immutable solution data and publish files exclusively."""
    if not formats or any(fmt not in ("png", "svg") for fmt in formats):
        raise ValueError("Use png or svg graph formats")
    solution.dumps()  # Validate even records constructed by Python callers.
    plots = _prepare(solution, sample, observations)
    if not plots:
        return ()
    if (
        sum(max(_size(plot.graph), sum(map(len, plot.segments))) for plot in plots)
        > _MAX_POINTS
    ):
        raise ValueError("Graph point budget exceeded")
    from alea._plot import render_plot

    outputs = []
    for i, plot in enumerate(plots, 1):
        kind = "discrete_cdf" if plot.discrete_cdf else plot.graph.kind
        for fmt in dict.fromkeys(formats):
            name = f"graph-{i:03d}-{kind}.{fmt}"
            artifact = Artifact(
                str(directory / name),
                fmt,
                kind,
                plot.origin,
                plot.tools,
                plot.windowed,
                number_label(plot.probability)
                if plot.probability is not None
                else None,
                number_label(plot.omitted) if plot.omitted is not None else None,
            )
            outputs.append((name, artifact, render_plot(plot, fmt, solution.language)))
    directory.mkdir(parents=True, exist_ok=True)
    fd = os.open(directory, os.O_DIRECTORY | os.O_NOFOLLOW)
    created = []
    try:
        for name, _, data in outputs:
            with os.fdopen(
                os.open(
                    name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o644,
                    dir_fd=fd,
                ),
                "wb",
            ) as stream:
                created.append(name)
                stream.write(data)
    except BaseException:
        for name in created:
            os.unlink(name, dir_fd=fd)
        raise
    finally:
        os.close(fd)
    return tuple(artifact for _, artifact, _ in outputs)
