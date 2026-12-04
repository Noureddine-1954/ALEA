"""Explicit catalog of callable, versioned mathematical tools."""

from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from inspect import Parameter, signature
from types import MappingProxyType, ModuleType
from typing import cast

from alea.mathematics import (
    arithmetic,
    continuous,
    density,
    discrete,
    event_sets,
    events,
    finite_space,
)
from alea.mathematics import combinatorics as counts
from alea.mathematics import probability as prob
from alea.mathematics.tooling import AuthorizedToolSpec, LimitName, ResultKind
from alea.mathematics.validation import DEFAULT_LIMITS
from alea.settings import MathSettings

Result = bool | int | Fraction | float | tuple[int, ...] | prob.FiniteLaw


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
    result_kind: ResultKind = "value"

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


@dataclass(frozen=True)
class ToolRegistry(Mapping[str, Tool]):
    """Immutable catalog of tools available to one application run."""

    tools: Mapping[str, Tool]

    def __post_init__(self) -> None:
        object.__setattr__(self, "tools", MappingProxyType(dict(self.tools)))

    def __getitem__(self, key: str) -> Tool:
        return self.tools[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.tools)

    def __len__(self) -> int:
        return len(self.tools)

    def excluding(self, names: Sequence[str]) -> "ToolRegistry":
        unknown = set(names) - self.tools.keys()
        if unknown:
            raise ValueError(f"Unknown tool exclusion: {min(unknown)}")
        return ToolRegistry(
            MappingProxyType(
                {key: value for key, value in self.tools.items() if key not in names}
            )
        )


def discover_authorized_tools(modules: Sequence[ModuleType]) -> ToolRegistry:
    """Discover explicitly decorated callables from supplied trusted modules."""
    found: dict[str, Tool] = {}
    for module in modules:
        for value in vars(module).values():
            spec = getattr(value, "__alea_tool_spec__", None)
            if isinstance(spec, AuthorizedToolSpec) and callable(value):
                function = cast(Callable[..., Result], value)
                if function.__module__ != module.__name__:
                    continue
                tool = _entry(
                    function,
                    spec.description,
                    spec.formula,
                    spec.applicability,
                    spec.bounds,
                    spec.source,
                    cast(Result, spec.example_result),
                    result_kind=spec.result_kind,
                    **spec.example_arguments,
                )
                if tool.id in found:
                    raise ValueError(
                        f"Duplicate mathematical tool identifier: {tool.id}"
                    )
                found[tool.id] = tool
    return ToolRegistry(MappingProxyType(found))


def _entry(
    function: Callable[..., Result],
    description: str,
    formula: str,
    applicability: str,
    bounds: tuple[LimitName, ...],
    source: str,
    result: Result,
    *,
    result_kind: ResultKind = "value",
    **arguments: object,
) -> Tool:
    example = Example(MappingProxyType(arguments), result)
    return Tool(
        function,
        description,
        formula,
        applicability,
        bounds,
        (source,),
        (example,),
        result_kind=result_kind,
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
        "Compute probability from cardinalities, for example a fair die.",
        "|A|/|Ω|",
        "Finite nonempty equiprobable universe, event A ⊆ Ω.",
        ("max_count_input", "max_rational_bits"),
        "PROB-UNIFORM-001",
        Fraction(1, 2),
        result_kind="probability",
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
        result_kind="probability",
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
        result_kind="variance",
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
    _entry(
        counts.combination_with_repetition,
        "Unordered selection with replacement.",
        "C(n+k−1,k)",
        "Unordered choices with unlimited repeats. With no types only the "
        "empty choice exists.",
        ("max_count_input",),
        "COMB-REPETITION-001",
        6,
        n=3,
        k=2,
    ),
    _entry(
        counts.multinomial_coefficient,
        "Multinomial coefficient.",
        "(Σ mᵢ)! / ∏ mᵢ!",
        "Multiplicities are nonnegative exponents of a multinomial term.",
        ("max_count_input", "max_enumerated_outcomes"),
        "COMB-MULTINOMIAL-001",
        3,
        multiplicities=(2, 1),
    ),
    _entry(
        events.union_probability,
        "Two-event union.",
        "P(A)+P(B)−P(A∩B)",
        "Two events in one universe with a known feasible intersection.",
        ("max_rational_bits",),
        "PROB-UNION-001",
        Fraction(3, 4),
        result_kind="probability",
        p_a=Fraction(1, 2),
        p_b=Fraction(1, 2),
        p_ab=Fraction(1, 4),
    ),
    _entry(
        events.inclusion_exclusion,
        "Three-event inclusion-exclusion.",
        "Σ P(Aᵢ)−Σ P(Aᵢ∩Aⱼ)+P(A∩B∩C)",
        "Supply three marginals, all pairwise intersections and the triple "
        "intersection.",
        ("max_rational_bits",),
        "PROB-INCLUSION-001",
        Fraction(3, 4),
        result_kind="probability",
        p_a=Fraction(1, 4),
        p_b=Fraction(1, 4),
        p_c=Fraction(1, 4),
        p_ab=0,
        p_ac=0,
        p_bc=0,
        p_abc=0,
    ),
    _entry(
        events.conditional_probability,
        "Conditional probability.",
        "P(A∩B)/P(B)",
        "Use the joint event mass and positive mass of the conditioning event.",
        ("max_rational_bits",),
        "COND-CONDITIONAL-001",
        Fraction(1, 2),
        result_kind="probability",
        p_ab=Fraction(1, 4),
        p_b=Fraction(1, 2),
    ),
    _entry(
        events.conditional_intersection,
        "Conditional intersection product rule.",
        "P(A|B)P(B)",
        "Conditional likelihood given B and positive marginal P(B).",
        ("max_rational_bits",),
        "COND-INTERSECTION-001",
        Fraction(1, 8),
        result_kind="probability",
        p_a_given_b=Fraction(1, 4),
        p_b=Fraction(1, 2),
    ),
    _entry(
        events.independent_intersection,
        "Independent intersection.",
        "P(A)P(B)",
        "Event independence must be stated or justified.",
        ("max_rational_bits",),
        "COND-PRODUCT-001",
        Fraction(1, 4),
        result_kind="probability",
        p_a=Fraction(1, 2),
        p_b=Fraction(1, 2),
    ),
    _entry(
        events.is_independent,
        "Exact independence test.",
        "P(A∩B)=P(A)P(B)",
        "Supply exact feasible marginals and the joint event mass.",
        ("max_rational_bits",),
        "COND-INDEPENDENCE-001",
        True,
        result_kind="decision",
        p_a=Fraction(1, 2),
        p_b=Fraction(1, 2),
        p_ab=Fraction(1, 4),
    ),
    _entry(
        events.total_probability,
        "Law of total probability.",
        "Σ P(Aᵢ)P(B|Aᵢ)",
        "Cases are mutually exclusive and exhaustive. Each row is (prior, likelihood).",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "COND-TOTAL-001",
        Fraction(1, 2),
        result_kind="probability",
        partition=((Fraction(1, 2), 0), (Fraction(1, 2), 1)),
    ),
    _entry(
        events.bayes,
        "Bayes theorem posterior.",
        "P(Aᵢ)P(B|Aᵢ)/Σ P(Aⱼ)P(B|Aⱼ)",
        "Partition rows are (prior, likelihood). Index is zero-based and "
        "evidence mass positive.",
        ("max_rational_bits", "max_count_input", "max_enumerated_outcomes"),
        "COND-BAYES-001",
        Fraction(1),
        result_kind="probability",
        partition=((Fraction(1, 2), 1), (Fraction(1, 2), 0)),
        index=0,
    ),
    _entry(
        events.tree_path_probability,
        "Probability tree path.",
        "∏ P(branch|prefix)",
        "Use conditional branch probabilities given the earlier branches.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "COND-PATH-001",
        Fraction(1, 6),
        result_kind="probability",
        branches=(Fraction(1, 2), Fraction(1, 3)),
    ),
    _entry(
        events.tree_event_probability,
        "Probability tree event.",
        "Σ P(path)",
        "Path events must be pairwise disjoint.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "COND-TREE-001",
        Fraction(1, 2),
        result_kind="probability",
        paths=(Fraction(1, 6), Fraction(1, 3)),
    ),
    _entry(
        prob.discrete_pmf,
        "Finite discrete probability mass function pmf.",
        "P(X=x)",
        "Provide a normalized finite distribution of distinct (outcome, mass) pairs.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "RV-PMF-001",
        Fraction(1, 2),
        result_kind="probability",
        distribution=((0, Fraction(1, 2)), (1, Fraction(1, 2))),
        x=1,
    ),
    _entry(
        prob.discrete_cdf,
        "Finite discrete cumulative distribution function cdf.",
        "Σₓᵢ≤ₓ P(X=xᵢ)",
        "Normalized finite distribution. Include the mass at the threshold.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "RV-CDF-001",
        Fraction(1, 2),
        result_kind="probability",
        distribution=((0, Fraction(1, 2)), (1, Fraction(1, 2))),
        x=0,
    ),
    _entry(
        prob.discrete_interval,
        "Finite discrete interval probability.",
        "Σₓᵢ∈ᴵ P(X=xᵢ)",
        "Normalized finite distribution with explicit inclusion flags for "
        "both endpoints.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "RV-INTERVAL-001",
        Fraction(1, 2),
        result_kind="probability",
        distribution=((0, Fraction(1, 2)), (1, Fraction(1, 2))),
        lower=0,
        upper=1,
        include_lower=True,
        include_upper=False,
    ),
    _entry(
        prob.discrete_moment,
        "Raw discrete moment.",
        "Σ xᵢʳ P(X=xᵢ)",
        "Normalized finite distribution and integer moment order >= 0.",
        ("max_rational_bits", "max_count_input", "max_enumerated_outcomes"),
        "RV-MOMENT-001",
        Fraction(5),
        distribution=((1, Fraction(1, 2)), (3, Fraction(1, 2))),
        order=2,
    ),
    _entry(
        discrete.bernoulli_pmf,
        "Bernoulli mass.",
        "P(X=1)=p, P(X=0)=1−p",
        "Single binary trial. p is its success probability.",
        ("max_rational_bits", "max_count_input"),
        "DIST-BERNOULLI-001",
        Fraction(3, 4),
        result_kind="probability",
        k=0,
        p=Fraction(1, 4),
    ),
    _entry(
        discrete.binomial_pmf,
        "Binomial pmf exactly k successes.",
        "C(n,k)pᵏ(1−p)ⁿ⁻ᵏ",
        "n independent Bernoulli trials, all with success probability p.",
        ("max_rational_bits", "max_count_input"),
        "DIST-BINOMIAL-001",
        Fraction(1, 2),
        result_kind="probability",
        k=1,
        n=2,
        p=Fraction(1, 2),
    ),
    _entry(
        discrete.binomial_interval,
        "Binomial interval probability at least or at most.",
        "Σₗ≤ₖ≤ᵤ C(n,k)pᵏ(1−p)ⁿ⁻ᵏ",
        "Independent trials with constant p. Integer endpoints are inclusive "
        "and clipped to [0,n].",
        ("max_rational_bits", "max_count_input", "max_enumerated_outcomes"),
        "DIST-BINOMIAL-RANGE-001",
        Fraction(3, 4),
        result_kind="probability",
        lower=1,
        upper=2,
        n=2,
        p=Fraction(1, 2),
    ),
    _entry(
        discrete.geometric_pmf,
        "Geometric pmf first success.",
        "(1−p)ᵏ⁻¹p",
        "k is the trial index starting from one. Independent trials with "
        "constant 0 < p <= 1.",
        ("max_rational_bits", "max_count_input"),
        "DIST-GEOMETRIC-001",
        Fraction(1, 8),
        result_kind="probability",
        k=3,
        p=Fraction(1, 2),
    ),
    _entry(
        discrete.geometric_cdf,
        "Geometric cdf first success at most.",
        "1−(1−p)^max(0,k)",
        "Independent trials with constant positive p. The first trial has index one.",
        ("max_rational_bits", "max_count_input"),
        "DIST-GEOMETRIC-CDF-001",
        Fraction(7, 8),
        result_kind="probability",
        k=3,
        p=Fraction(1, 2),
    ),
    _entry(
        discrete.hypergeometric_pmf,
        "Hypergeometric pmf without replacement.",
        "C(S,k)C(N−S,d−k)/C(N,d)",
        "Uniform draws without replacement from a positive finite population.",
        ("max_rational_bits", "max_count_input"),
        "DIST-HYPERGEOMETRIC-001",
        Fraction(2, 3),
        result_kind="probability",
        population=4,
        successes=2,
        draws=2,
        k=1,
    ),
    _entry(
        discrete.poisson_pmf,
        "Poisson mass.",
        "e⁻λ λᵏ/k!",
        "Nonnegative rate for the specified exposure. k is an integer count.",
        ("max_rational_bits", "max_count_input"),
        "DIST-POISSON-001",
        0.36787944117144233,
        result_kind="probability",
        rate=1,
        k=0,
    ),
    _entry(
        discrete.hypergeometric_interval,
        "Hypergeometric interval without replacement.",
        "Σ C(S,k)C(N−S,d−k)/C(N,d)",
        "Uniform draws without replacement, integer closed interval.",
        ("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
        "DIST-HYPERGEOMETRIC-RANGE-001",
        Fraction(5, 6),
        result_kind="probability",
        lower=1,
        upper=2,
        population=4,
        successes=2,
        draws=2,
    ),
    _entry(
        discrete.poisson_interval,
        "Poisson interval for a count.",
        "Σ e⁻λ λᵏ/k!",
        "Nonnegative rate for the specified exposure, finite closed integer interval.",
        ("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
        "DIST-POISSON-RANGE-001",
        0.7357588823428847,
        result_kind="probability",
        lower=0,
        upper=1,
        rate=1,
    ),
    _entry(
        continuous.uniform_pdf,
        "Uniform pdf.",
        "1/(b−a) sur [a,b]",
        "Continuous support [a,b] with a < b.",
        ("max_rational_bits",),
        "DIST-UNIFORM-PDF-001",
        Fraction(1, 2),
        result_kind="density",
        x=1,
        a=0,
        b=2,
    ),
    _entry(
        continuous.uniform_cdf,
        "Uniform cdf.",
        "max(0,min(1,(x−a)/(b−a)))",
        "Continuous support [a,b] with a < b.",
        ("max_rational_bits",),
        "DIST-UNIFORM-CDF-001",
        Fraction(1, 4),
        result_kind="probability",
        x=1,
        a=0,
        b=4,
    ),
    _entry(
        continuous.uniform_interval,
        "Uniform interval.",
        "longueur([ℓ,u]∩[a,b])/(b−a)",
        "Continuous support [a,b] with a < b.",
        ("max_rational_bits",),
        "DIST-UNIFORM-INTERVAL-001",
        Fraction(1, 4),
        result_kind="probability",
        lower=-1,
        upper=1,
        a=0,
        b=4,
    ),
    _entry(
        continuous.uniform_mean,
        "Uniform mean.",
        "(a+b)/2",
        "Continuous support [a,b] with a < b.",
        ("max_rational_bits",),
        "DIST-UNIFORM-MEAN-001",
        Fraction(2),
        a=0,
        b=4,
    ),
    _entry(
        continuous.uniform_variance,
        "Uniform variance.",
        "(b−a)²/12",
        "Continuous support [a,b] with a < b.",
        ("max_rational_bits",),
        "DIST-UNIFORM-VAR-001",
        Fraction(3),
        result_kind="variance",
        a=0,
        b=6,
    ),
    _entry(
        continuous.exponential_pdf,
        "Exponential pdf.",
        "λe⁻λˣ pour x≥0",
        "The rate is positive and the support starts at zero.",
        ("max_rational_bits",),
        "DIST-EXP-PDF-001",
        2.0,
        result_kind="density",
        x=0,
        rate=2,
    ),
    _entry(
        continuous.exponential_cdf,
        "Exponential cdf.",
        "1−e⁻λˣ pour x≥0",
        "The rate is positive and the support starts at zero.",
        ("max_rational_bits",),
        "DIST-EXP-CDF-001",
        0.6321205588285577,
        result_kind="probability",
        x=1,
        rate=1,
    ),
    _entry(
        continuous.exponential_interval,
        "Exponential interval.",
        "e⁻λmax(0,ℓ)−e⁻λmax(0,u)",
        "The rate is positive and the support starts at zero.",
        ("max_rational_bits",),
        "DIST-EXP-INTERVAL-001",
        0.6321205588285577,
        result_kind="probability",
        lower=0,
        upper=1,
        rate=1,
    ),
    _entry(
        continuous.exponential_mean,
        "Exponential mean.",
        "1/λ",
        "The rate is positive and the support starts at zero.",
        ("max_rational_bits",),
        "DIST-EXP-MEAN-001",
        Fraction(1, 2),
        rate=2,
    ),
    _entry(
        continuous.exponential_variance,
        "Exponential variance.",
        "1/λ²",
        "The rate is positive and the support starts at zero.",
        ("max_rational_bits",),
        "DIST-EXP-VAR-001",
        Fraction(1, 4),
        result_kind="variance",
        rate=2,
    ),
    _entry(
        continuous.normal_pdf,
        "Normal pdf.",
        "e⁻ᶻ²/²/(σ√(2π)), z=(x−μ)/σ",
        "The mean is a location parameter and sigma is a positive standard deviation.",
        ("max_rational_bits",),
        "DIST-NORMAL-PDF-001",
        0.3989422804014327,
        result_kind="density",
        x=0,
        mean=0,
        sigma=1,
    ),
    _entry(
        continuous.normal_cdf,
        "Normal cdf.",
        "Φ((x−μ)/σ)",
        "The mean is a location parameter and sigma is a positive standard deviation.",
        ("max_rational_bits",),
        "DIST-NORMAL-CDF-001",
        0.5,
        result_kind="probability",
        x=0,
        mean=0,
        sigma=1,
    ),
    _entry(
        continuous.normal_interval,
        "Normal interval.",
        "Φ((u−μ)/σ)−Φ((ℓ−μ)/σ)",
        "The mean is a location parameter and sigma is a positive standard deviation.",
        ("max_rational_bits",),
        "DIST-NORMAL-INTERVAL-001",
        0.6826894921370859,
        result_kind="probability",
        lower=-1,
        upper=1,
        mean=0,
        sigma=1,
    ),
    _entry(
        continuous.normal_mean,
        "Normal mean.",
        "μ",
        "The mean is a location parameter and sigma is a positive standard deviation.",
        ("max_rational_bits",),
        "DIST-NORMAL-MEAN-001",
        Fraction(3),
        mean=3,
        sigma=2,
    ),
    _entry(
        continuous.normal_variance,
        "Normal variance.",
        "σ²",
        "The mean is a location parameter and sigma is a positive standard deviation.",
        ("max_rational_bits",),
        "DIST-NORMAL-VAR-001",
        Fraction(4),
        result_kind="variance",
        sigma=2,
    ),
    _entry(
        arithmetic.add,
        "Exact rational add.",
        "a+b",
        "Exact rational operands. Les quantités additionnées doivent être compatibles.",
        ("max_rational_bits",),
        "ARITH-ADD-001",
        Fraction(5, 6),
        a=Fraction(1, 2),
        b=Fraction(1, 3),
    ),
    _entry(
        arithmetic.subtract,
        "Exact rational subtract.",
        "a−b",
        "Exact rational operands. Use compatible units and preserve operand order.",
        ("max_rational_bits",),
        "ARITH-SUBTRACT-001",
        Fraction(1),
        a=2,
        b=1,
    ),
    _entry(
        arithmetic.multiply,
        "Exact rational multiply.",
        "ab",
        "Exact rational operands. Exact rational factors with an appropriate model.",
        ("max_rational_bits",),
        "ARITH-MULTIPLY-001",
        Fraction(1, 6),
        a=Fraction(1, 2),
        b=Fraction(1, 3),
    ),
    _entry(
        arithmetic.divide,
        "Exact rational divide.",
        "a/b",
        "Exact rational operands. The denominator is a nonzero rational.",
        ("max_rational_bits",),
        "ARITH-DIVIDE-001",
        Fraction(1, 4),
        a=1,
        b=4,
    ),
    _entry(
        arithmetic.power,
        "Exact rational power.",
        "aⁿ",
        "Exact rational operands. Integer exponent. Negative powers require a "
        "nonzero base.",
        ("max_rational_bits", "max_count_input"),
        "ARITH-POWER-001",
        Fraction(4),
        base=Fraction(1, 2),
        exponent=-2,
    ),
    _entry(
        arithmetic.sum_exact,
        "Exact rational sum_exact.",
        "Σ xᵢ",
        "Exact rational operands. Finite sequence of compatible exact "
        "rational quantities.",
        ("max_rational_bits", "max_enumerated_outcomes"),
        "ARITH-SUM-001",
        Fraction(1),
        values=(Fraction(1, 2), Fraction(1, 2)),
    ),
)

TRUSTED_MATH_MODULES = (
    arithmetic,
    continuous,
    density,
    discrete,
    event_sets,
    events,
    finite_space,
    counts,
    prob,
)
_default_tools = {tool.id: tool for tool in _entries}
_discovered = discover_authorized_tools(TRUSTED_MATH_MODULES)
for _name, _tool in _discovered.items():
    if _name in _default_tools:
        raise ValueError(f"Duplicate mathematical tool identifier: {_name}")
    _default_tools[_name] = _tool
TOOL_REGISTRY = ToolRegistry(MappingProxyType(_default_tools))
if len(TOOL_REGISTRY) != len(_default_tools):
    raise ValueError("Duplicate mathematical tool identifier")
