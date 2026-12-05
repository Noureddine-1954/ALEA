# Curriculum coverage audit through Stage 04.5

The [reference curriculum v0.1.0](reference-curriculum.json) records definitions,
formulas, application conditions, prerequisites and graphical needs. This
report updates the Stage 02.1 mapping with the Stage 04 combinatorics, events, discrete and continuous mathematics work and the composition checks. The existing
[Phase B matrix](course-coverage.md) retains historical exercise mappings.

## Source availability

`professor_ressources/` is empty. `knowledge/sources/`, `knowledge/course/`
and `knowledge/exercises/` contain only placeholders. The authorized official
ENSA course (syllabus, lecture notes or slides, and exercise sheets or
corrections) and the identified 42-page Aziz Ifzarne reference edition are
absent. Edition, page and slide references are therefore unavailable.
The inventory uses the four chapter groups recorded in the
[architecture audit](architecture-audit.md), the
[supplementary notes](../knowledge/supplementary/cours.md) and four foundational
entries from the provisional project specification. The standard laws in
the notes still require syllabus confirmation. References named in those
notes are retained as attributions. All official course reference arrays
are empty pending reconciliation.

## Counting method

Count each curriculum ID once in its assigned chapter. The denominator
includes theoretical entries and the four specification entries. The six
supporting arithmetic notes and tools are excluded. Some laws have separate
PMF, CDF, interval or moment concepts because the notes define them separately.
Percentages use **complete ÷ total**, with no partial credit. The status labels
describe the audited mathematical capability; source provenance, graphical
readiness and model accuracy are separate.

- **Complete** means the stated operation has an authorized implementation
  and targeted or representative test evidence within documented domains and
  resource bounds.
- **Partial** means there is a usable implementation for part of the stated
  task or a restricted input representation.
- **Missing** means no implementation computes the stated operation.
- **Theoretical only** means a definition or modeling rule has no dedicated
  computation requirement in this inventory.

| Chapter | Concepts | Complete | Partial | Missing | Theoretical only | Complete % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Combinatorics | 11 | 11 | 0 | 0 | 0 | 100.0% |
| Events and conditioning | 14 | 14 | 0 | 0 | 0 | 100.0% |
| Discrete variables and laws | 18 | 18 | 0 | 0 | 0 | 100.0% |
| Continuous variables and laws | 16 | 16 | 0 | 0 | 0 | 100.0% |
| Total | 59 | 59 | 0 | 0 | 0 | 100.0% |

Official course coverage is undetermined because the verified syllabus
denominator is unavailable. The live inventory contains 65 provisional
knowledge chunks and 88 authorized tools. The four chapters account for 59
of those chunks and 82 of the tools.

## Concept mappings

The curriculum supplies section names and graphical requirements. RAG cells
list actual indexed IDs. When a row has no same-ID RAG chunk, any listed ID
is related reading only. A qualified function such as
`events.union_probability` is in `src/alea/mathematics/events.py` and registered
as `union_probability`. The tests column uses these evidence keys. Shared
tests exercise representative inputs and authored plans.

- **C** [test_combinatorics.py](../tests/test_combinatorics.py).

- **P** [test_probability.py](../tests/test_probability.py).

- **E** [test_math_m5.py](../tests/test_math_m5.py), `test_event_identities_by_enumeration`.

- **K** [test_math_m5.py](../tests/test_math_m5.py), `test_combinatorial_identities`.

- **F** [test_math_m5.py](../tests/test_math_m5.py), `test_finite_discrete_endpoints`.

- **D** [test_math_m5.py](../tests/test_math_m5.py), `test_discrete_distribution_normalization`.

- **U** [test_math_m5.py](../tests/test_math_m5.py), `test_continuous_distributions_and_tails`.

- **N** [test_probability.py](../tests/test_probability.py), `test_die_bet_from_payouts_and_stake`.

- **R** [test_registry.py](../tests/test_registry.py), `test_catalog_contract`.

- **W** [test_agent_trace.py](../tests/test_agent_trace.py), `test_all_registry_signatures_accept_their_wire_examples`.

### Combinatorics

| Concept ID | RAG IDs | Math and authorized tools | Tests | Status | Scope or gap |
| --- | --- | --- | --- | --- | --- |
| `COMB-PRODUCT-001` | COMB-PRODUCT-001 | `combinatorics.count_product` | R, W, K | complete | — |
| `COMB-TUPLES-001` | COMB-TUPLES-001 | `combinatorics.ordered_with_replacement` | R, W, C | complete | — |
| `COMB-FACTORIAL-001` | COMB-FACTORIAL-001 | `combinatorics.factorial` | R, W, C | complete | — |
| `COMB-ARRANGEMENT-001` | COMB-ARRANGEMENT-001 | `combinatorics.arrangement` | R, W, C | complete | — |
| `COMB-MULTISET-001` | COMB-MULTISET-001 | `combinatorics.permutation_with_repetition` | R, W, C | complete | — |
| `COMB-COMBINATION-001` | COMB-COMBINATION-001 | `combinatorics.combination` | R, W, C | complete | — |
| `COMB-REPETITION-001` | COMB-REPETITION-001 | `combinatorics.combination_with_repetition` | R, W, K, C | complete | Count limits apply to the two actual inputs. |
| `COMB-POWERSET-001` | COMB-POWERSET-001 | `combinatorics.power_set_size` | R, W, C | complete | Cardinality only, as defined here. |
| `COMB-BINOMIAL-001` | COMB-BINOMIAL-001 | `combinatorics.binomial_expansion`, `combinatorics.binomial_evaluate` | R, W, K, C | complete | Exact coefficient row and rational evaluation. Python callers can also obtain explicit formal terms using `binomial_terms`. |
| `COMB-MULTINOMIAL-001` | COMB-MULTINOMIAL-001 | `combinatorics.multinomial_coefficient` | R, W, K | complete | — |
| `COMB-STIRLING-001` | COMB-STIRLING-001 | `combinatorics.stirling_approximation` | R, W, C | complete | Leading approximation in binary64 within representable range. |

Stage 04.1 raises combinatorics coverage from 10/11 to 11/11 within the
reference scope. The binomial row recurrence gives
C(n,k) = C(n,k−1)(n−k+1)/k. Formal terms pair each coefficient with exponents
(n−k,k). Generating the terms takes O(n) integer operations and O(n) stored
terms, with integer sizes growing with the degree. Exact numeric evaluation
uses the identity (a+b)ⁿ and exponentiation by squaring. It uses O(log n)
rational multiplications for n > 0 and O(1) rational accumulators. Arithmetic
cost depends on operand size. The evaluator applies the configured exact
rational limits and does not allocate a coefficient row.

Stars and bars uses C(n+k−1,k) for n ≥ 1 and treats the empty alphabet
explicitly. The two public inputs are bounded individually, and the derived
binomial argument can reach twice the input bound minus one. Without
replacement, the existing selection APIs require 0 ≤ k ≤ n. A caller modeling
an impossible event can determine a zero count from k > n before calling
them. Complementary and disjoint counting can compose with exact subtraction
and summation when the caller establishes containment or disjointness.
Cartesian products and power sets are supported through their cardinalities.
Stirling approximation remains limited to the binary64 range.

- **H** [test_finite_events.py](../tests/test_finite_events.py).

### Events and conditioning

| Concept ID | RAG IDs | Math and authorized tools | Tests | Status | Scope or gap |
| --- | --- | --- | --- | --- | --- |
| `PROB-SPACE-001` | PROB-SPACE-001, PROB-UNIFORM-001 | `finite_space.finite_event_probability` | R, W, H | complete | Explicit normalized finite mass vector. The definition of a sample space remains theoretical. |
| `PROB-SET-OPS-001` | PROB-SET-OPS-001 | `event_sets.event_union`, `event_intersection`, `event_difference`, `event_complement`, `event_cardinality` | R, W, H | complete | An empty intersection establishes disjointness. |
| `PROB-UNIFORM-001` | PROB-UNIFORM-001 | `probability.uniform_probability` | R, W, P | complete | — |
| `PROB-COMPLEMENT-001` | PROB-COMPLEMENT-001 | `probability.complement_probability` | R, W, P | complete | — |
| `PROB-UNION-001` | PROB-UNION-001 | `events.union_probability` | R, W, E | complete | — |
| `PROB-INCLUSION-001` | PROB-INCLUSION-001 | `events.inclusion_exclusion` | R, W, E | complete | — |
| `COND-CONDITIONAL-001` | COND-CONDITIONAL-001 | `events.conditional_probability` | R, W, E | complete | — |
| `COND-INTERSECTION-001` | COND-INTERSECTION-001 | `events.conditional_intersection` | R, W, E | complete | — |
| `COND-INDEPENDENCE-001` | COND-INDEPENDENCE-001 | `events.is_independent`, `finite_space.finite_event_independence` | R, W, H | complete | Pairwise or mutual testing on a supplied exact finite measure. |
| `COND-PRODUCT-001` | COND-PRODUCT-001 | `events.independent_intersection` | R, W, E | complete | — |
| `COND-TOTAL-001` | COND-TOTAL-001 | `events.total_probability`, `finite_space.partition_event_probability` | R, W, H | complete | Explicit cells check disjointness and exhaustion. Scalar form relies on stated membership premises. |
| `COND-BAYES-001` | COND-BAYES-001 | `events.bayes`, `finite_space.partition_posterior` | R, W, H | complete | Positive evidence required. Explicit cells check disjointness and exhaustion. |
| `COND-PATH-001` | COND-PATH-001 | `events.tree_path_probability` | R, W, E | complete | — |
| `COND-TREE-001` | COND-TREE-001 | `events.tree_event_probability`, `events.rooted_tree_event_probability` | R, W, H | complete | Explicit topology checks parent order, terminal membership, uniqueness and sibling normalization. |

Stage 04.2 raises events and conditioning coverage from 11/14 to 14/14.
The explicit finite tools require indexed outcome masses summing exactly to
one. They accept null outcomes and reject duplicate or out-of-range event
labels. Explicit partition validation visits each valid cell member once,
including zero-mass outcomes. The total sums joint masses P(E ∩ Cᵢ), and
the posterior divides the selected joint mass by that total.

Set operations use hashing and canonical sorted output. A result with r
members costs O(r log r) to sort. A probability tree with m edges takes
O(m) traversal and O(m) storage, plus the selected leaf sum. Node 0 is the
root and parent indices precede child indices. Conditional weights and
joint leaf probabilities remain distinct. With detailed traces enabled,
the recorded tool inputs can be projected to the existing tree specification.

On a space with N outcomes and k supplied events, pairwise checking uses
up to O(k²N) operations. Mutual checking groups the observed indicator
patterns and compares their masses with products of marginals or
complements. After validation it uses O(kN) pattern work, without
generating all subsets of events. Constant indicators may be omitted.
These bounds count set and arithmetic operations separately from integer
bit costs. All new calculations use exact input and arithmetic, so
there is no approximation tolerance or implicit normalization.

- **L** [test_discrete_laws.py](../tests/test_discrete_laws.py).

- **M** [test_mathematical_composition.py](../tests/test_mathematical_composition.py).

### Discrete variables and laws

| Concept ID | RAG IDs | Math and authorized tools | Tests | Status | Scope or gap |
| --- | --- | --- | --- | --- | --- |
| `RV-LAW-001` | RV-LAW-001 | `probability.induced_distribution`, `affine_distribution` | R, W, L | complete | Exact aggregation with zero-mass image points retained. |
| `RV-PMF-001` | RV-PMF-001 | `probability.discrete_pmf` | R, W, F | complete | — |
| `RV-CDF-001` | RV-CDF-001 | `probability.discrete_cdf` | R, W, F | complete | — |
| `RV-INTERVAL-001` | RV-INTERVAL-001 | `probability.discrete_interval` | R, W, F | complete | — |
| `RV-MOMENT-001` | RV-MOMENT-001 | `probability.discrete_moment`, `discrete_centered_moment` | R, W, F, L | complete | Raw moments about zero and centered moments about the mean. |
| `RV-EXPECTATION-001` | RV-EXPECTATION-001 | `probability.expectation` | R, W, P | complete | — |
| `RV-VARIANCE-001` | RV-VARIANCE-001 | `probability.variance` | R, W, P | complete | — |
| `RV-STDDEV-001` | RV-STDDEV-001 | `probability.standard_deviation` | R, W, P | complete | — |
| `RV-NET-GAIN-001` | RV-NET-GAIN-001 | composition: `subtract`, `induced_distribution`, `affine_distribution`, `expectation`, `variance` | N, M | complete | Exact composition for fixed fees and outcome-specific costs when payoffs and masses are supplied. |
| `DIST-BERNOULLI-001` | DIST-BERNOULLI-001 | `discrete.bernoulli_pmf` | R, W, D | complete | — |
| `DIST-BINOMIAL-001` | DIST-BINOMIAL-001 | `discrete.binomial_pmf` | R, W, D | complete | — |
| `DIST-BINOMIAL-RANGE-001` | DIST-BINOMIAL-RANGE-001 | `discrete.binomial_interval` | R, W, D | complete | — |
| `DIST-GEOMETRIC-001` | DIST-GEOMETRIC-001 | `discrete.geometric_pmf` | R, W, D | complete | — |
| `DIST-GEOMETRIC-CDF-001` | DIST-GEOMETRIC-CDF-001 | `discrete.geometric_cdf` | R, W, D | complete | — |
| `DIST-HYPERGEOMETRIC-001` | DIST-HYPERGEOMETRIC-001 | `discrete.hypergeometric_pmf` | R, W, D | complete | — |
| `DIST-HYPERGEOMETRIC-RANGE-001` | DIST-HYPERGEOMETRIC-RANGE-001 | `discrete.hypergeometric_interval` | R, W, D | complete | — |
| `DIST-POISSON-001` | DIST-POISSON-001 | `discrete.poisson_pmf` | R, W, D | complete | Binary64 approximation, subject to underflow at extreme parameters. |
| `DIST-POISSON-RANGE-001` | DIST-POISSON-RANGE-001 | `discrete.poisson_interval`, `poisson_cdf`, `poisson_survival` | R, W, D, L | complete | Finite inclusive intervals, inclusive CDF and strict survival. Small tails use direct bounded binary64 summation. |

Stage 04.3 raised discrete coverage from 15/18 to 17/18. Stage 04.5
raises it to 18/18 by verifying general net-gain compositions. A fixed
fee and reward scaling use the affine law. Outcome-specific costs use
per-outcome subtraction, followed by induction from the resulting
payoffs and their masses. Tests check exact means and variances for
negative, repeated and zero-probability payouts, a zero scale, and
different costs per outcome. Correctly modeling those inputs from
natural language is still an interpretation task.
Inducing or transforming a law takes O(n) exact grouping operations and
O(s log s) sorting for n inputs and s distinct image points. Zero-mass
image points are retained. The positive-mass support is the subset with
mass greater than zero. Affine laws compose directly with the PMF, CDF,
interval and moment tools. Arbitrary finite transformations can supply
their mapped values as inputs to induction. Computing an order-r
centered moment uses O(n log(r+1)) rational multiplications for r ≥ 1,
plus the mean and sum. Integer and rational bit costs depend on the data.

#### Standard discrete laws

In this table CDF means P(X ≤ k), and survival means P(X > k).
For integer-valued X, P(X ≥ k) uses the survival threshold k−1. Finite
interval tools for named laws take inclusive integer endpoints. The general
finite-law interval supports independently open or closed rational bounds.

| Law | Domain and support | PMF, CDF, tails and intervals | Mean and variance |
| --- | --- | --- | --- |
| Finite discrete uniform | Explicit finite nonempty equiprobable set. The consecutive-integer case is a special case. | General finite-law tools with supplied equal masses and explicit values. | General finite-law moments. On m consecutive integers starting at a, mean a+(m−1)/2 and variance (m²−1)/12. |
| Bernoulli | One indicator, 0 ≤ p ≤ 1. Image {0,1}, with zero-mass points omitted from positive support. | Dedicated PMF. CDF, tails and intervals from the two-point law. | p and p(1−p), via exact arithmetic or finite-law moments. |
| Binomial | n ≥ 0 independent trials with common p in [0,1]. Image 0 to n. Degenerate at 0 for n=0 or p=0, and n for p=1. | Dedicated exact PMF and intervals. CDF uses [0,k] and survival [k+1,n] after checking support boundaries. | np and np(1−p), via exact arithmetic. |
| Geometric | Independent trials with constant 0 < p ≤ 1. Counts trials up to and including the first success. Support starts at 1, or is {1} for p=1. | Dedicated exact PMF and CDF. Survival is (1−p)^max(0,k). Intervals follow from exact CDF differences. | 1/p and (1−p)/p², via exact arithmetic. |
| Hypergeometric | Uniform sampling without replacement, N>0, successes S and draws d both in [0,N]. Support max(0,d−(N−S)) to min(S,d). | Dedicated exact PMF and intervals. CDF and survival use intervals clipped to support, handling empty intervals at the boundaries. | dS/N and d(S/N)(1−S/N)(N−d)/(N−1) for N>1. Variance is zero for N=1. |
| Poisson | Exact rate λ≥0. Nonnegative integer support for λ>0 and {0} at λ=0. | Dedicated approximate PMF, intervals, CDF and survival. Tails return deterministic boundary values where applicable. | λ and λ, via exact arithmetic. |

Standard deviations are the nonnegative square roots of the listed
variances. The finite-law tool returns an exact square root when rational
and a scaled binary64 approximation otherwise. The named laws have no
separate standard-deviation endpoints. Named moment formulas are available
through arithmetic composition or finite-law moments where a complete
finite law is supplied.

Poisson tail summation takes O(t) operations and O(t) storage for t evaluated
terms. It starts at the threshold on the side away from the mode. Successive
term ratios decrease, so for next-term ratio r<1 the omitted mass is bounded
by the next term divided by 1−r in exact arithmetic. The configured relative
tolerance controls the truncation criterion. Binary64 rounding is additional,
including error in the log-domain seed. A direct positive tail below float
range or a tail that exceeds the term budget raises a resource error.
The existing PMF and finite interval can underflow to zero. Exact sums are
subject to the configured input, term and rational bit limits.

Finite-law results serialize with the existing distribution variant, with
the sorted points available for PMFs, CDF steps and comparisons. The
infinite-support tools return scalar queries. They produce no finite
surrogate for a complete law. Joint random-variable laws, marginalization
and variable independence are outside the pinned discrete chapter.
Finite-event independence remains available in the events chapter.

- **T** [test_continuous_completion.py](../tests/test_continuous_completion.py).

### Continuous variables and laws

| Concept ID | RAG IDs | Math and authorized tools | Tests | Status | Scope or gap |
| --- | --- | --- | --- | --- | --- |
| `RV-CONTINUOUS-DENSITY-001` | RV-CONTINUOUS-DENSITY-001 | `density.density_normalization_constant`, `piecewise_density_pdf`, `piecewise_density_cdf`, `piecewise_density_interval`, `piecewise_density_moment` | R, W, T | complete | Exact for the supported compact piecewise polynomial family. |
| `DIST-UNIFORM-PDF-001` | DIST-UNIFORM-PDF-001 | `continuous.uniform_pdf` | R, W, U | complete | — |
| `DIST-UNIFORM-CDF-001` | DIST-UNIFORM-CDF-001 | `continuous.uniform_cdf`, `uniform_quantile` | R, W, U, T | complete | Exact inverse on the finite support. |
| `DIST-UNIFORM-INTERVAL-001` | DIST-UNIFORM-INTERVAL-001 | `continuous.uniform_interval`, `uniform_survival` | R, W, U, T | complete | Exact interval and upper-tail probability. |
| `DIST-UNIFORM-MEAN-001` | DIST-UNIFORM-MEAN-001 | `continuous.uniform_mean` | R, W, U | complete | — |
| `DIST-UNIFORM-VAR-001` | DIST-UNIFORM-VAR-001 | `continuous.uniform_variance` | R, W, U | complete | — |
| `DIST-EXP-PDF-001` | DIST-EXP-PDF-001 | `continuous.exponential_pdf` | R, W, U | complete | — |
| `DIST-EXP-CDF-001` | DIST-EXP-CDF-001 | `continuous.exponential_cdf`, `exponential_quantile` | R, W, U, T | complete | Stable inversion over finite quantiles. |
| `DIST-EXP-INTERVAL-001` | DIST-EXP-INTERVAL-001 | `continuous.exponential_interval`, `exponential_survival` | R, W, U, T | complete | Finite intervals and direct upper tail. |
| `DIST-EXP-MEAN-001` | DIST-EXP-MEAN-001 | `continuous.exponential_mean` | R, W, U | complete | — |
| `DIST-EXP-VAR-001` | DIST-EXP-VAR-001 | `continuous.exponential_variance` | R, W, U | complete | — |
| `DIST-NORMAL-PDF-001` | DIST-NORMAL-PDF-001 | `continuous.normal_pdf` | R, W, U | complete | — |
| `DIST-NORMAL-CDF-001` | DIST-NORMAL-CDF-001 | `continuous.normal_cdf`, `normal_quantile`, `normal_standardize` | R, W, U, T | complete | Exact standardization and approximate inverse. |
| `DIST-NORMAL-INTERVAL-001` | DIST-NORMAL-INTERVAL-001 | `continuous.normal_interval`, `normal_survival` | R, W, U, T | complete | Finite intervals and direct upper tail. |
| `DIST-NORMAL-MEAN-001` | DIST-NORMAL-MEAN-001 | `continuous.normal_mean` | R, W, U | complete | — |
| `DIST-NORMAL-VAR-001` | DIST-NORMAL-VAR-001 | `continuous.normal_variance` | R, W, U | complete | — |

Stage 04.4 raises continuous coverage from 13/16 to 16/16 within the named
laws and the bounded declarative density family.

| Law | Parameters and support | Probability and inverse | Exact moments |
| --- | --- | --- | --- |
| Continuous uniform | Rational a<b, support [a,b]. | Exact PDF, CDF, survival, finite intervals and Q(p)=a+(b−a)p. The limiting quantiles at 0 and 1 are the support endpoints. | Mean (a+b)/2 and variance (b−a)²/12. Standard deviation is (b−a)/√12. |
| Exponential | Positive rate λ, reciprocal of scale. Support [0,∞). | PDF and CDF use exp and expm1. The direct survival is exp(−λx) for x≥0. The inverse uses −log(1−p)/λ and accepts p=0. p=1 has infinite upper limit. | Mean and standard deviation 1/λ, variance 1/λ². |
| Normal and standard normal | Rational location μ and positive standard deviation σ. Support ℝ. Standard normal is μ=0, σ=1. | Exact z=(x−μ)/σ. Approximate PDF, CDF, survival, intervals and inverse standard normal quantiles. CDF and survival use erfc. Quantile evaluates the smaller rational tail using symmetry. Endpoints have signed infinite limits. | Mean μ, variance σ², standard deviation σ. |

The infinite-endpoint quantile requests raise an explicit domain error for
the finite result API. New direct survival calls raise a resource error
if the positive tail underflows. Existing PDF, CDF and finite interval
calls retain their binary64 rounding behavior, including zero for tails
that underflow. A normal inverse requires its smaller tail to fit a
normal binary64 number. Transcendental evaluations use standard-library
approximations and carry no rigorous floating-point error bound. Close
exponential intervals use expm1. Normal intervals use same-tail
differences or a local midpoint approximation for very narrow intervals.

A general supported shape uses rows [a,b,c₀,…,c_d] with finite rational
endpoints and Bernstein coefficients. Nonnegative coefficients certify
pointwise nonnegativity. This certificate does not accept every
nonnegative polynomial. Rows must be ordered and nonoverlapping. The
shape is zero outside the listed pieces. Each piece has area
(b−a)Σcᵢ/(d+1). The normalization tool returns the reciprocal of the
total area. PDF, CDF, interval and moment tools require exactly unit
area. Piece values include the left endpoint and exclude the right
endpoint. Gaps and finite jumps need no continuity assumption.

Bernstein antiderivatives and integer-order moments are integrated
analytically. For degree d, de Casteljau evaluation uses O(d²)
rational operations and O(d) working space. Exact moments of order r
use O((r+1)Σ(d+1)) rational operations, ignoring operand bit costs.
Coefficient count, evaluation work, moment order and rational bit
size are bounded by existing settings. Exhausting a budget raises
a resource error. No adaptive quadrature or convergence estimate is
needed for this family. Singularities, arbitrary improper densities,
general density quantiles and arbitrary nonlinear transformations
are outside its domain. The named exponential and normal formulas
handle their improper tails directly.

The exact piece parameters remain available in detailed execution records.
PDF/CDF samples and exact interval endpoints can supply the existing v1.0
curve and shaded-region data types. Piece boundaries give a future
renderer the locations of density jumps.

## Graphical capabilities

The entries below describe the mathematical data requirements for mapped
concepts. The instructor’s required graph scope still depends on the
authorized course. The current visualization layer can export rooted
probability trees, discrete masses and cumulative steps, and supported
continuous density, cumulative and interval plots from typed solution data
or bounded sampling through authorized tools. The table also records
educational requirements beyond the current graphical exports.

| Family | Required data and semantics |
| --- | --- |
| `counting_tree` | Rooted outcome branches with labels and branch cardinalities, bounded before expansion. |
| `event_regions` | Sample space and event regions with explicit memberships or consistent atom masses. |
| `contingency_table` | Labeled row and column events, joint cells, marginals and conditioning denominator. |
| `probability_tree` | Rooted topology with conditional branch masses, path products and highlighted disjoint leaves. |
| `pmf_bars` | Labeled support points and probability masses, with selected outcomes highlighted and omitted tail mass disclosed. |
| `cdf_steps` | Right-continuous staircase with open and closed endpoints at jumps and labeled thresholds. |
| `density_area` | Density on its support with selected area or tail shaded and probability reported separately from height. |
| `cdf_curve` | Monotone CDF with support and marked endpoint values, using a bounded domain and sample grid. |
| `moment_markers` | Mean and spread markers on the distribution's horizontal scale, with units. |
## Unresolved scope

- Obtain the exact authorized Ifzarne edition and the official ENSA materials.
  Reconcile the inventory and preserve distinct provenance for each source.
- Joint distributions, covariance, family independence, general continuous
  moments, quantiles and approximation relationships need syllabus
  confirmation before they enter the counts. No audit claim is made about
  chapters absent from the local evidence.
- Finite arithmetic is exact within limits. Transcendental functions and
  Poisson calculations use binary64 and can underflow. Representation and
  applicability limits do not establish errors on real exercises.
