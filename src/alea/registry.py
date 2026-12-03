"""Explicit catalog of callable, versioned mathematical tools."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from inspect import Parameter, signature
from types import MappingProxyType
from typing import Literal

from alea.mathematics import combinatorics as counts
from alea.mathematics import probability as prob
from alea.mathematics.validation import DEFAULT_LIMITS
from alea.settings import MathSettings

Result = int | Fraction | float | tuple[int, ...]
LimitName = Literal["max_count_input", "max_enumerated_outcomes", "max_rational_bits"]


@dataclass(frozen=True)
class Example:
    arguments: Mapping[str, object]
    result: Result


@dataclass(frozen=True)
class Tool:
    function: Callable[..., Result]
    description: str
    formula: str
    applicability: str
    bounds: tuple[LimitName, ...]
    source_ids: tuple[str, ...]
    examples: tuple[Example, ...]
    version: int = 1
    source_status: str = "provisional"

    @property
    def id(self) -> str:
        """The public function name is the stable tool identifier."""
        return self.function.__name__

    @property
    def parameter_schema(self) -> Mapping[str, Parameter]:
        """Named Python parameters, their types, kinds and defaults."""
        return MappingProxyType(
            {
                name: param
                for name, param in signature(self.function).parameters.items()
                if name != "limits"
            }
        )

    @property
    def return_type(self) -> object:
        return signature(self.function).return_annotation

    def call(
        self, arguments: Mapping[str, object], *, limits: MathSettings = DEFAULT_LIMITS
    ) -> Result:
        """Apply the registered function's own signature and domain checks."""
        return self.function(**arguments, limits=limits)


def _entry(
    function: Callable[..., Result],
    description: str,
    formula: str,
    applicability: str,
    bounds: tuple[LimitName, ...],
    source: str,
    result: Result,
    **arguments: object,
) -> Tool:
    example = Example(MappingProxyType(arguments), result)
    return Tool(
        function, description, formula, applicability, bounds, (source,), (example,)
    )


_entries = (
    _entry(
        counts.count_product,
        "Count successive choices.",
        "∏ nᵢ",
        "Each partial choice admits the same number of options at the next stage.",
        ("max_count_input", "max_enumerated_outcomes"),
        "COMB-PRODUCT-001",
        12,
        choices=(3, 4),
    ),
    _entry(
        counts.ordered_with_replacement,
        "Count ordered words with replacement.",
        "n^k",
        "Each of k positions admits the same n symbols, including repeated symbols.",
        ("max_count_input",),
        "COMB-TUPLES-001",
        8,
        n=2,
        k=3,
    ),
    _entry(
        counts.arrangement,
        "Count ordered samples without replacement.",
        "n!/(n-k)!",
        "Distinct objects, order matters, 0 ≤ k ≤ n.",
        ("max_count_input",),
        "COMB-ARRANGEMENT-001",
        12,
        n=4,
        k=2,
    ),
    _entry(
        counts.factorial,
        "Count permutations of distinct objects.",
        "n! = ∏ᵢ₌₁ⁿ i",
        "Arrange all n distinct objects, n ≥ 0.",
        ("max_count_input",),
        "COMB-FACTORIAL-001",
        24,
        n=4,
    ),
    _entry(
        counts.permutation_with_repetition,
        "Count distinct multiset orders.",
        "(Σ mᵢ)! / ∏ mᵢ!",
        "Nonnegative multiplicities of indistinguishable objects within each group.",
        ("max_count_input", "max_enumerated_outcomes"),
        "COMB-MULTISET-001",
        6,
        multiplicities=(2, 2),
    ),
    _entry(
        counts.combination,
        "Count unordered samples without replacement.",
        "n!/[k!(n-k)!]",
        "Distinct objects, order immaterial, 0 ≤ k ≤ n.",
        ("max_count_input",),
        "COMB-COMBINATION-001",
        6,
        n=4,
        k=2,
    ),
    _entry(
        counts.power_set_size,
        "Count all subsets.",
        "2^n",
        "A finite set of n distinct elements.",
        ("max_count_input",),
        "COMB-POWERSET-001",
        8,
        n=3,
    ),
    _entry(
        counts.binomial_expansion,
        "Return the binomial coefficient row.",
        "(a+b)^n = Σ C(n,k) a^(n-k) b^k",
        "Integer n ≥ 0, commutative factors.",
        ("max_count_input", "max_enumerated_outcomes"),
        "COMB-BINOMIAL-001",
        (1, 3, 3, 1),
        n=3,
    ),
    _entry(
        counts.stirling_approximation,
        "Estimate a factorial.",
        "n! ≈ √(2πn) (n/e)^n",
        "Integer n ≥ 1, leading asymptotic term, result within float range.",
        ("max_count_input",),
        "COMB-STIRLING-001",
        118.0191679575901,
        n=5,
    ),
    _entry(
        prob.uniform_probability,
        "Compute probability from cardinalities.",
        "|A|/|Ω|",
        "Finite nonempty equiprobable universe, event A ⊆ Ω.",
        ("max_count_input", "max_rational_bits"),
        "PROB-UNIFORM-001",
        Fraction(1, 2),
        favorable=2,
        total=4,
    ),
    _entry(
        prob.complement_probability,
        "Compute the probability outside an event.",
        "1 − P(A)",
        "Exact probability in [0, 1] in the same universe.",
        ("max_rational_bits",),
        "PROB-COMPLEMENT-001",
        Fraction(3, 4),
        p=Fraction(1, 4),
    ),
    _entry(
        prob.expectation,
        "Compute the population expectation.",
        "Σ xᵢ pᵢ",
        "Distinct rational outcomes with nonnegative masses summing to one.",
        ("max_enumerated_outcomes", "max_rational_bits"),
        "RV-EXPECTATION-001",
        Fraction(2),
        distribution=((1, Fraction(1, 2)), (3, Fraction(1, 2))),
    ),
    _entry(
        prob.variance,
        "Compute the population variance.",
        "Σ pᵢ(xᵢ − E[X])²",
        "A normalized finite distribution on distinct rational outcomes.",
        ("max_enumerated_outcomes", "max_rational_bits"),
        "RV-VARIANCE-001",
        Fraction(1),
        distribution=((1, Fraction(1, 2)), (3, Fraction(1, 2))),
    ),
    _entry(
        prob.standard_deviation,
        "Compute the population standard deviation.",
        "√Var(X)",
        "A normalized finite rational distribution. An irrational "
        "result is approximated within float range.",
        ("max_enumerated_outcomes", "max_rational_bits"),
        "RV-STDDEV-001",
        Fraction(1),
        distribution=((1, Fraction(1, 2)), (3, Fraction(1, 2))),
    ),
)

TOOL_REGISTRY: Mapping[str, Tool] = MappingProxyType(
    {tool.id: tool for tool in _entries}
)
if len(TOOL_REGISTRY) != len(_entries):
    raise ValueError("Duplicate mathematical tool identifier")
