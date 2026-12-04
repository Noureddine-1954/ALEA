"""Exact compactly supported piecewise Bernstein polynomial densities."""

from collections.abc import Sequence
from fractions import Fraction
from typing import NamedTuple

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.tooling import LimitName, authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    check_count,
    check_size,
    ordered_bounds,
    rational,
)
from alea.settings import MathSettings

Rows = Sequence[Sequence[Exact]]
_BOUNDS: tuple[LimitName, ...] = (
    "max_count_input",
    "max_enumerated_outcomes",
    "max_rational_bits",
)
_RULE = (
    "Sorted, disjoint finite [a,b,c0,...,cd] rows with nonnegative Bernstein weights."
)
_SOURCE = "RV-CONTINUOUS-DENSITY-001"


class _Piece(NamedTuple):
    lower: Fraction
    upper: Fraction
    coefficients: tuple[Fraction, ...]


def _pieces(rows: Rows, limits: MathSettings) -> tuple[tuple[_Piece, ...], Fraction]:
    check_size(rows, limits)
    pieces: list[_Piece] = []
    area = Fraction()
    count = 0
    for row in rows:
        check_size(row, limits)
        if len(row) < 3:
            raise ValueError("A density piece needs two endpoints and coefficients")
        lower, upper = ordered_bounds(row[0], row[1], limits)
        if upper == lower or (pieces and lower < pieces[-1].upper):
            raise ValueError(
                "Density pieces must be ordered, nonoverlapping and nonempty"
            )
        check_count(len(row) - 3, limits)
        count += len(row) - 2
        if count > limits.max_enumerated_outcomes:
            raise MathLimitError("Density coefficient budget exceeded")
        coefficients = tuple(rational(x, limits) for x in row[2:])
        if any(x < 0 for x in coefficients):
            raise ValueError("Bernstein coefficients must be nonnegative")
        pieces.append(_Piece(lower, upper, coefficients))
        area = rational(
            area
            + (upper - lower)
            * sum_exact(coefficients, limits=limits)
            / len(coefficients),
            limits,
        )
    if area <= 0:
        raise ValueError("Density must have positive area")
    return tuple(pieces), area


def _normalized(rows: Rows, limits: MathSettings) -> tuple[_Piece, ...]:
    pieces, area = _pieces(rows, limits)
    if area != 1:
        raise ValueError("Density integral must equal one")
    return pieces


def _budget(work: int, limits: MathSettings) -> int:
    if work > limits.max_enumerated_outcomes:
        raise MathLimitError("Density polynomial operation budget exceeded")
    return work


def _bernstein(
    coefficients: Sequence[Fraction], t: Fraction, limits: MathSettings
) -> Fraction:
    """Evaluate a Bernstein polynomial by convex interpolation."""
    if t == 0:
        return coefficients[0]
    if t == 1:
        return coefficients[-1]
    _budget(len(coefficients) * (len(coefficients) - 1) // 2, limits)
    row = list(coefficients)
    while len(row) > 1:
        row = [
            rational((1 - t) * left + t * right, limits)
            for left, right in zip(row, row[1:], strict=False)
        ]
    return row[0]


def _antiderivative(piece: _Piece, limits: MathSettings) -> tuple[Fraction, ...]:
    row = [Fraction()]
    width = (piece.upper - piece.lower) / len(piece.coefficients)
    for coefficient in piece.coefficients:
        row.append(rational(row[-1] + width * coefficient, limits))
    return tuple(row)


@authorized_tool(
    description="Exact normalization constant for a piecewise density.",
    formula="c = 1 / Σ_j (b_j−a_j) Σ_i c_{ji}/(d_j+1)",
    applicability=_RULE + " Positive integral.",
    bounds=_BOUNDS,
    source=_SOURCE,
    example_result=Fraction(1, 3),
    pieces=((0, 3, 1),),
)
def density_normalization_constant(
    pieces: Rows, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the multiplier that makes the supplied nonnegative shape a density."""
    _, area = _pieces(pieces, limits)
    return rational(1 / area, limits)


@authorized_tool(
    description="Evaluate a normalized piecewise Bernstein probability density.",
    formula="f(x) = Σ_i c_i B_{i,d}((x−a)/(b−a)) on each piece",
    applicability=_RULE + " Exact integral one. Pieces include left endpoints only.",
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="density",
    example_result=Fraction(2),
    pieces=((0, Fraction(1, 2), 2),),
    x=Fraction(1, 4),
)
def piecewise_density_pdf(
    pieces: Rows, x: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Evaluate the right-continuous density, zero outside its half-open pieces."""
    point = rational(x, limits)
    for piece in _normalized(pieces, limits):
        if piece.lower <= point < piece.upper:
            return _bernstein(
                piece.coefficients,
                (point - piece.lower) / (piece.upper - piece.lower),
                limits,
            )
    return Fraction()


@authorized_tool(
    description="Integrate a normalized piecewise Bernstein density over an interval.",
    formula="P(l≤X≤u) = Σ ∫_{[l,u]∩[a,b]} f(t) dt",
    applicability=_RULE + " Exact integral one and ordered rational interval bounds.",
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="probability",
    example_result=Fraction(1, 4),
    pieces=((0, 1, 0, 2),),
    lower=0,
    upper=Fraction(1, 2),
)
def piecewise_density_interval(
    pieces: Rows, lower: Exact, upper: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Integrate exactly using Bernstein antiderivatives and clipped bounds."""
    lo, hi = ordered_bounds(lower, upper, limits)
    return _integral(_normalized(pieces, limits), lo, hi, limits)


def _integral(
    pieces: tuple[_Piece, ...], lo: Fraction, hi: Fraction, limits: MathSettings
) -> Fraction:
    area = Fraction()
    work = 0
    for piece in pieces:
        start, end = max(lo, piece.lower), min(hi, piece.upper)
        if end <= start:
            continue
        width = piece.upper - piece.lower
        primitive = _antiderivative(piece, limits)
        a, b = (start - piece.lower) / width, (end - piece.lower) / width
        degree = len(primitive) - 1
        work = _budget(
            work + sum(0 < t < 1 for t in (a, b)) * degree * (degree + 1) // 2, limits
        )
        area = rational(
            area + _bernstein(primitive, b, limits) - _bernstein(primitive, a, limits),
            limits,
        )
    return area


@authorized_tool(
    description="Cumulative probability of a normalized piecewise Bernstein density.",
    formula="F(x) = ∫_{−∞}^x f(t) dt",
    applicability=_RULE + " Exact integral one.",
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="probability",
    example_result=Fraction(1, 4),
    pieces=((0, 1, 0, 2),),
    x=Fraction(1, 2),
)
def piecewise_density_cdf(
    pieces: Rows, x: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Integrate from the beginning of compact support up to x."""
    point = rational(x, limits)
    support = _normalized(pieces, limits)
    return _integral(support, min(point, support[0].lower), point, limits)


def _moment(
    pieces: tuple[_Piece, ...], order: int, center: Fraction, limits: MathSettings
) -> Fraction:
    # Integral of t^j B_{i,d}(t) is (i+1)…(i+j) / ((d+1)…(d+j+1)).
    result = Fraction()
    _budget(sum(len(p.coefficients) for p in pieces) * (order + 1), limits)
    for piece in pieces:
        width = piece.upper - piece.lower
        left = piece.lower - center
        left_powers, width_powers = [Fraction(1)], [Fraction(1)]
        for _ in range(order):
            left_powers.append(rational(left_powers[-1] * left, limits))
            width_powers.append(rational(width_powers[-1] * width, limits))
        powers: list[Fraction] = []
        choose = 1
        for j in range(order + 1):
            powers.append(
                rational(choose * left_powers[order - j] * width_powers[j], limits)
            )
            choose = choose * (order - j) // (j + 1)
        count = len(piece.coefficients)
        for i, coefficient in enumerate(piece.coefficients):
            if not coefficient:
                continue
            integral = Fraction(1, count)
            for j, factor in enumerate(powers):
                result = rational(
                    result + width * coefficient * factor * integral, limits
                )
                if j < order:
                    integral = rational(
                        integral * Fraction(i + j + 1, count + j + 1), limits
                    )
    return result


@authorized_tool(
    description="Exact raw or centered moment of a piecewise Bernstein density.",
    formula="∫ (x−c)^r f(x) dx, c = 0 or E[X]",
    applicability=_RULE + " Exact integral one and nonnegative integer order.",
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="moment",
    example_result=Fraction(2, 3),
    pieces=((0, 1, 0, 2),),
    order=1,
    centered=False,
)
def piecewise_density_moment(
    pieces: Rows, order: int, centered: bool, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return a raw moment or a moment about the exact mean."""
    check_count(order, limits)
    if type(centered) is not bool:
        raise TypeError("Centered flag must be boolean")
    density = _normalized(pieces, limits)
    mean = _moment(density, 1, Fraction(), limits) if centered and order else Fraction()
    return _moment(density, order, mean, limits)
