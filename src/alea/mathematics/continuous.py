"""Continuous uniform, exponential and normal laws."""

import math
import sys
from fractions import Fraction
from statistics import NormalDist

from alea.mathematics.tooling import authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    ordered_bounds,
    probability,
    rational,
)
from alea.settings import MathSettings

LOG_NORMALIZER = math.log(2 * math.pi) / 2


def _positive(x: Exact, limits: MathSettings) -> Fraction:
    value = rational(x, limits)
    if value <= 0:
        raise ValueError("Scale or rate must be positive")
    return value


def _support(a: Exact, b: Exact, limits: MathSettings) -> tuple[Fraction, Fraction]:
    start, end = ordered_bounds(a, b, limits)
    if start == end:
        raise ValueError("Uniform support requires a < b")
    return start, end


def uniform_pdf(
    x: Exact, a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the density on [a,b] or zero outside its support."""
    start, end = _support(a, b, limits)
    point = rational(x, limits)
    return rational(1 / (end - start), limits) if start <= point <= end else Fraction(0)


def uniform_cdf(
    x: Exact, a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(X <= x) for a uniform continuous variable."""
    start, end = _support(a, b, limits)
    return rational(
        (min(end, max(rational(x, limits), start)) - start) / (end - start), limits
    )


def uniform_interval(
    lower: Exact,
    upper: Exact,
    a: Exact,
    b: Exact,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Return the interval mass using the length of its intersection with [a,b]."""
    start, end = _support(a, b, limits)
    lo, hi = ordered_bounds(lower, upper, limits)
    return rational(
        max(Fraction(0), min(hi, end) - max(lo, start)) / (end - start), limits
    )


def uniform_mean(
    a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the mean of a continuous uniform law."""
    start, end = _support(a, b, limits)
    return rational((start + end) / 2, limits)


def uniform_variance(
    a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the variance of a continuous uniform law."""
    start, end = _support(a, b, limits)
    return rational((end - start) ** 2 / 12, limits)


def _float(x: Fraction) -> float:
    try:
        return float(x)
    except OverflowError:
        return -math.inf if x < 0 else math.inf


def _log(x: Fraction) -> float:
    approximate = _float(x)
    if sys.float_info.min <= approximate < math.inf:
        return math.log(approximate)
    return math.log(x.numerator) - math.log(x.denominator)


def _exp(x: float) -> float:
    try:
        return math.exp(x)
    except OverflowError as error:
        raise MathLimitError("Density exceeds the floating-point range") from error


def exponential_pdf(
    x: Exact, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Return an approximate exponential density with positive rate."""
    lam, point = _positive(rate, limits), rational(x, limits)
    return _exp(_log(lam) - _float(lam * point)) if point >= 0 else 0.0


def exponential_cdf(
    x: Exact, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Return exponential cumulative mass, including a stable near-zero tail."""
    lam, point = _positive(rate, limits), rational(x, limits)
    return -math.expm1(-_float(lam * point)) if point > 0 else 0.0


def exponential_interval(
    lower: Exact, upper: Exact, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Return exponential interval mass without subtracting two rounded CDF values."""
    lam = _positive(rate, limits)
    lo, hi = ordered_bounds(lower, upper, limits)
    start, end = max(lo, Fraction(0)), max(hi, Fraction(0))
    return math.exp(-_float(lam * start)) * -math.expm1(-_float(lam * (end - start)))


def exponential_mean(rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Return the reciprocal of the positive exponential rate."""
    return rational(1 / _positive(rate, limits), limits)


def exponential_variance(
    rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the reciprocal squared rate of the exponential law."""
    return rational(exponential_mean(rate, limits=limits) ** 2, limits)


def normal_pdf(
    x: Exact, mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Return the approximate normal density for standard deviation sigma > 0."""
    scale = _positive(sigma, limits)
    z = _float((rational(x, limits) - rational(mean, limits)) / scale)
    return _exp(-0.5 * z * z - LOG_NORMALIZER - _log(scale))


def normal_cdf(
    x: Exact, mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Return normal cumulative mass with an erfc lower-tail evaluation."""
    scale = _positive(sigma, limits)
    z = _float((rational(x, limits) - rational(mean, limits)) / scale)
    return 0.5 * math.erfc(-z / math.sqrt(2))


def normal_interval(
    lower: Exact,
    upper: Exact,
    mean: Exact,
    sigma: Exact,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> float:
    """Return normal interval mass using same-tail differences or a central sum."""
    scale, location = _positive(sigma, limits), rational(mean, limits)
    lo, hi = ordered_bounds(lower, upper, limits)
    if lo == hi:
        return 0.0
    a, b = (_float((point - location) / scale) for point in (lo, hi))
    width = _float((hi - lo) / scale)
    magnitude = max(1.0, abs(a), abs(b))
    if width * magnitude < 1e-5:
        # The density changes little here. Compute the width before float
        # conversion of the endpoints, which can round to the same number.
        midpoint = a + width / 2
        return width * math.exp(-0.5 * midpoint * midpoint - LOG_NORMALIZER)
    root = math.sqrt(2)
    if a >= 0:
        return 0.5 * (math.erfc(a / root) - math.erfc(b / root))
    if b <= 0:
        return 0.5 * (math.erfc(-b / root) - math.erfc(-a / root))
    return 0.5 * (math.erf(b / root) - math.erf(a / root))


def normal_mean(
    mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the location of a valid normal distribution."""
    _positive(sigma, limits)
    return rational(mean, limits)


def normal_variance(sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Square the positive normal standard deviation."""
    return rational(_positive(sigma, limits) ** 2, limits)


@authorized_tool(
    description="Exact continuous uniform survival probability.",
    formula="P(X>x) = max(0,b−max(x,a))/(b−a)",
    applicability="Finite rational endpoints a<b and finite rational threshold x.",
    bounds=("max_rational_bits",),
    source="DIST-UNIFORM-INTERVAL-001",
    result_kind="probability",
    example_result=Fraction(1, 2),
    x=1,
    a=0,
    b=2,
)
def uniform_survival(
    x: Exact, a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the exact upper-tail probability."""
    return rational(1 - uniform_cdf(x, a, b, limits=limits), limits)


@authorized_tool(
    description="Exact quantile of a continuous uniform distribution.",
    formula="Q(p) = a + (b−a)p",
    applicability="Finite rational endpoints a<b, p∈[0,1], using endpoint limits.",
    bounds=("max_rational_bits",),
    source="DIST-UNIFORM-CDF-001",
    example_result=Fraction(1, 2),
    p=Fraction(1, 4),
    a=0,
    b=2,
)
def uniform_quantile(
    p: Exact, a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Invert the uniform CDF, using the support endpoints at p=0 and p=1."""
    start, end = _support(a, b, limits)
    mass = probability(p, limits)
    return rational(start + (end - start) * mass, limits)


@authorized_tool(
    description="Direct upper-tail probability for an exponential law.",
    formula="P(X>x) = exp(−rate·max(x,0))",
    applicability="Positive rate, inverse scale. Binary64 underflow raises an error.",
    bounds=("max_rational_bits",),
    source="DIST-EXP-INTERVAL-001",
    result_kind="probability",
    example_result=math.exp(-2),
    x=1,
    rate=2,
)
def exponential_survival(
    x: Exact, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Evaluate the exponential survival function directly."""
    z = _positive(rate, limits) * max(Fraction(), rational(x, limits))
    tail = math.exp(-_float(z))
    if not tail:
        raise MathLimitError("Exponential survival probability underflows binary64")
    return tail


def _finite_quantile(value: Fraction) -> float:
    result = _float(value)
    if not math.isfinite(result) or (result == 0 and value):
        raise MathLimitError("Quantile is outside the binary64 range")
    return result


@authorized_tool(
    description="Quantile of a continuous exponential distribution.",
    formula="Q(p) = −log(1−p)/rate",
    applicability="Positive rate. 0≤p<1 for a finite quantile. Q(1)=+∞ as a limit.",
    bounds=("max_rational_bits",),
    source="DIST-EXP-CDF-001",
    example_result=math.log(2) / 3,
    p=Fraction(1, 2),
    rate=3,
)
def exponential_quantile(
    p: Exact, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Invert the CDF without rounding a rational p near one to one."""
    lam, mass = _positive(rate, limits), probability(p, limits)
    if mass == 1:
        raise ValueError("Exponential quantile at one has infinite upper limit")
    if mass <= Fraction(1, 2):
        if mass < Fraction(1, 2**54):
            # Relative error of replacing -log1p(-p) by p is below binary64
            # epsilon here. Retaining p exactly permits rescaling tiny inputs.
            return _finite_quantile(mass / lam)
        log_survival = math.log1p(-float(mass))
    else:
        log_survival = _log(1 - mass)
    return _finite_quantile(Fraction.from_float(-log_survival) / lam)


@authorized_tool(
    description="Direct upper-tail survival probability for a continuous normal law.",
    formula="P(X>x) = erfc((x−mean)/(sigma√2))/2",
    applicability="Positive standard deviation. Binary64 underflow raises an error.",
    bounds=("max_rational_bits",),
    source="DIST-NORMAL-INTERVAL-001",
    result_kind="probability",
    example_result=0.5,
    x=2,
    mean=2,
    sigma=3,
)
def normal_survival(
    x: Exact, mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Evaluate a normal right tail using erfc instead of subtracting the CDF."""
    scale = _positive(sigma, limits)
    z = _float((rational(x, limits) - rational(mean, limits)) / scale)
    tail = 0.5 * math.erfc(z / math.sqrt(2))
    if not tail:
        raise MathLimitError("Normal survival probability underflows binary64")
    return tail


@authorized_tool(
    description="Standardize a normal value to a standard normal z-score.",
    formula="z = (x−mean)/sigma",
    applicability="Exact rational arguments and positive standard deviation sigma.",
    bounds=("max_rational_bits",),
    source="DIST-NORMAL-CDF-001",
    example_result=Fraction(2),
    x=7,
    mean=1,
    sigma=3,
)
def normal_standardize(
    x: Exact, mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Translate and scale exactly using the supplied standard deviation."""
    scale = _positive(sigma, limits)
    return rational((rational(x, limits) - rational(mean, limits)) / scale, limits)


@authorized_tool(
    description="Quantile from the inverse standard normal CDF.",
    formula="Q(p) = mean + sigma·Φ⁻¹(p)",
    applicability="sigma>0 and 0<p<1. Smaller tail must fit a normal binary64 value.",
    bounds=("max_rational_bits",),
    source="DIST-NORMAL-CDF-001",
    example_result=2.0,
    p=Fraction(1, 2),
    mean=2,
    sigma=3,
)
def normal_quantile(
    p: Exact, mean: Exact, sigma: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Invert the smaller tail with the standard-library normal quantile."""
    scale, location = _positive(sigma, limits), rational(mean, limits)
    mass = probability(p, limits)
    if mass in (0, 1):
        raise ValueError("Normal quantile endpoint has infinite limit")
    offset = mass - Fraction(1, 2)
    if abs(offset) < Fraction(1, 2**54):
        # First-order inverse near the median. Keep the exact probability
        # offset until after rescaling. The relative cubic correction is tiny.
        z = offset * Fraction.from_float(math.sqrt(2 * math.pi))
        return _finite_quantile(location + scale * z)
    smaller = min(mass, 1 - mass)
    if smaller < sys.float_info.min:
        raise MathLimitError("Normal quantile tail is below the normal binary64 range")
    z = Fraction.from_float(NormalDist().inv_cdf(float(smaller)))
    return _finite_quantile(location + scale * (z if mass <= Fraction(1, 2) else -z))
