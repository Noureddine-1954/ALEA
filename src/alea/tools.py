"""Public Python interface for ALEA's deterministic mathematical tools."""

from alea.mathematics.combinatorics import (
    arrangement,
    binomial_expansion,
    combination,
    count_product,
    factorial,
    ordered_with_replacement,
    permutation_with_repetition,
    power_set_size,
    stirling_approximation,
)
from alea.mathematics.probability import (
    Distribution,
    complement_probability,
    expectation,
    standard_deviation,
    uniform_probability,
    variance,
)
from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Tool

__all__ = [
    "TOOL_REGISTRY",
    "Distribution",
    "MathLimitError",
    "Tool",
    "arrangement",
    "binomial_expansion",
    "combination",
    "complement_probability",
    "count_product",
    "expectation",
    "factorial",
    "ordered_with_replacement",
    "permutation_with_repetition",
    "power_set_size",
    "standard_deviation",
    "stirling_approximation",
    "uniform_probability",
    "variance",
]
