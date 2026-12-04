# Phase B coverage audit

The repository contains one mathematical corpus, [the supplementary notes](../knowledge/supplementary/cours.md).
No original lecture notes, slides, scans or authorized course handouts were
found in the checkout. Chapter names below follow ALEA’s inventory. All
references are project-authored and provisional. The additional standard
laws are provisional extensions pending a match against the actual syllabus.
External references support general mathematical definitions.

| Chapter | Notes | Registered tools |
| --- | ---: | ---: |
| Combinatorics | 11 | 11 |
| Events and probability | 4 | 4 |
| Conditioning | 8 | 8 |
| Finite discrete variables | 8 | 7 |
| Standard distributions | 24 | 24 |
| Arithmetic | 6 | 6 |
| **Total** | **61** | **60** |

Each tool has a registry example tested directly by test_registry.py and
through retrieval, the scripted provider, the plan validator and execution
by test_agent_trace.py. The exercise column lists additional CLI demos or
development question cases. Catalog example indicates coverage by the
registry example.

| Chapter | Concept | Source ID and status | Implementation and registered tool | Unit tests | End-to-end exercise coverage | Missing capabilities |
| --- | --- | --- | --- | --- | --- | --- |
| Combinatorics | Principe multiplicatif | COMB-PRODUCT-001 / provisional | combinatorics.count_product | Registry + M5 domains/identities | Catalog example | Cartesian product cardinality. Explicit sets are outside the plan schema. |
| Combinatorics | Tirages ordonnés avec remise | COMB-TUPLES-001 / provisional | combinatorics.ordered_with_replacement | Registry + M1 math | Catalog example | — |
| Combinatorics | Arrangements et tirages ordonnés sans remise | COMB-ARRANGEMENT-001 / provisional | combinatorics.arrangement | Registry + M1 math | arrangements | — |
| Combinatorics | Permutations | COMB-FACTORIAL-001 / provisional | combinatorics.factorial | Registry + M1 math | Catalog example | — |
| Combinatorics | Permutations avec répétitions | COMB-MULTISET-001 / provisional | combinatorics.permutation_with_repetition | Registry + M1 math | en-anagram | — |
| Combinatorics | Combinaisons et tirages sans ordre sans remise | COMB-COMBINATION-001 / provisional | combinatorics.combination | Registry + M1 math | combinations, fr-urn, fr-urn | — |
| Combinatorics | Ensemble des parties | COMB-POWERSET-001 / provisional | combinatorics.power_set_size | Registry + M1 math | Catalog example | — |
| Combinatorics | Binôme de Newton | COMB-BINOMIAL-001 / provisional | combinatorics.binomial_expansion | Registry + M5 domains/identities | Catalog example | Coefficient row and identities. Symbolic polynomials are outside scope. |
| Combinatorics | Approximation de Stirling | COMB-STIRLING-001 / provisional | combinatorics.stirling_approximation | Registry + M1 math | Catalog example | — |
| Events and probability | Équiprobabilité | PROB-UNIFORM-001 / provisional | probability.uniform_probability | Registry + M1 math | win, loss, mean, variance, fr-urn | — |
| Events and probability | Événement complémentaire | PROB-COMPLEMENT-001 / provisional | probability.complement_probability | Registry + M1 math | loss | — |
| Finite discrete variables | Espérance discrète | RV-EXPECTATION-001 / provisional | probability.expectation | Registry + M1 math | mean | — |
| Finite discrete variables | Variance discrète | RV-VARIANCE-001 / provisional | probability.variance | Registry + M1 math | variance | — |
| Finite discrete variables | Écart type | RV-STDDEV-001 / provisional | probability.standard_deviation | Registry + M1 math | Catalog example | — |
| Finite discrete variables | Variable aléatoire de gain net | RV-NET-GAIN-001 / provisional | Modeling note. Use subtract for payout minus stake. | Dice and arithmetic | win, loss, mean, variance, en-net-exact | Natural-language interpretation remains unverified. |
| Combinatorics | Combinaisons avec répétition | COMB-REPETITION-001 / provisional | combinatorics.combination_with_repetition | Registry + M5 domains/identities | Catalog example | — |
| Combinatorics | Coefficient multinomial | COMB-MULTINOMIAL-001 / provisional | combinatorics.multinomial_coefficient | Registry + M5 domains/identities | Catalog example | — |
| Events and probability | Union de deux événements | PROB-UNION-001 / provisional | events.union_probability | Registry + M5 domains/identities | Catalog example | — |
| Events and probability | Inclusion-exclusion à trois événements | PROB-INCLUSION-001 / provisional | events.inclusion_exclusion | Registry + M5 domains/identities | Catalog example | Three events. Larger overlap tables require a separate method. |
| Conditioning | Probabilité conditionnelle | COND-CONDITIONAL-001 / provisional | events.conditional_probability | Registry + M5 domains/identities | Catalog example | — |
| Conditioning | Intersection par conditionnement | COND-INTERSECTION-001 / provisional | events.conditional_intersection | Registry + M5 domains/identities | Catalog example | — |
| Conditioning | Intersection d’événements indépendants | COND-PRODUCT-001 / provisional | events.independent_intersection | Registry + M5 domains/identities | Catalog example | Independence must be given or justified. |
| Conditioning | Test d’indépendance | COND-INDEPENDENCE-001 / provisional | events.is_independent | Registry + M5 domains/identities | Catalog example | — |
| Conditioning | Probabilités totales | COND-TOTAL-001 / provisional | events.total_probability | Registry + M5 domains/identities | Catalog example | Disjointness and exhaustion are modeling premises. |
| Conditioning | Théorème de Bayes | COND-BAYES-001 / provisional | events.bayes | Registry + M5 domains/identities | fr-bayes | Partition structure is a modeling premise. |
| Conditioning | Chemin d’un arbre de probabilités | COND-PATH-001 / provisional | events.tree_path_probability | Registry + M5 domains/identities | Catalog example | — |
| Conditioning | Événement dans un arbre de probabilités | COND-TREE-001 / provisional | events.tree_event_probability | Registry + M5 domains/identities | Catalog example | Path disjointness is a modeling premise. |
| Finite discrete variables | Masse d’une variable discrète | RV-PMF-001 / provisional | probability.discrete_pmf | Registry + M5 domains/identities | Catalog example | Finite rational tables only. |
| Finite discrete variables | Fonction de répartition discrète | RV-CDF-001 / provisional | probability.discrete_cdf | Registry + M5 domains/identities | Catalog example | — |
| Finite discrete variables | Intervalle d’une variable discrète | RV-INTERVAL-001 / provisional | probability.discrete_interval | Registry + M5 domains/identities | en-discrete-interval | Finite rational tables only. |
| Finite discrete variables | Moment brut discret | RV-MOMENT-001 / provisional | probability.discrete_moment | Registry + M5 domains/identities | fr-moment | Nonnegative integer raw moments. |
| Standard distributions | Loi de Bernoulli | DIST-BERNOULLI-001 / provisional | discrete.bernoulli_pmf | Registry + M5 domains/identities | Catalog example | PMF. General finite-law tools cover cumulative and interval queries. |
| Standard distributions | Loi binomiale | DIST-BINOMIAL-001 / provisional | discrete.binomial_pmf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle binomial au moins ou au plus | DIST-BINOMIAL-RANGE-001 / provisional | discrete.binomial_interval | Registry + M5 domains/identities | en-binomial | — |
| Standard distributions | Loi géométrique | DIST-GEOMETRIC-001 / provisional | discrete.geometric_pmf | Registry + M5 domains/identities | Catalog example | PMF and CDF. Exact interval probabilities can use CDF subtraction. |
| Standard distributions | Répartition géométrique | DIST-GEOMETRIC-CDF-001 / provisional | discrete.geometric_cdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Loi hypergéométrique | DIST-HYPERGEOMETRIC-001 / provisional | discrete.hypergeometric_pmf | Registry + M5 domains/identities | fr-hypergeometric | — |
| Standard distributions | Loi de Poisson | DIST-POISSON-001 / provisional | discrete.poisson_pmf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Densité uniforme | DIST-UNIFORM-PDF-001 / provisional | continuous.uniform_pdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Répartition uniforme | DIST-UNIFORM-CDF-001 / provisional | continuous.uniform_cdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle uniforme | DIST-UNIFORM-INTERVAL-001 / provisional | continuous.uniform_interval | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Espérance uniforme | DIST-UNIFORM-MEAN-001 / provisional | continuous.uniform_mean | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Variance uniforme | DIST-UNIFORM-VAR-001 / provisional | continuous.uniform_variance | Registry + M5 domains/identities | en-uniform | — |
| Standard distributions | Densité exponentielle | DIST-EXP-PDF-001 / provisional | continuous.exponential_pdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Répartition exponentielle | DIST-EXP-CDF-001 / provisional | continuous.exponential_cdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle exponentielle | DIST-EXP-INTERVAL-001 / provisional | continuous.exponential_interval | Registry + M5 domains/identities | en-exp | Finite rational endpoints. Extreme tails may underflow. |
| Standard distributions | Espérance exponentielle | DIST-EXP-MEAN-001 / provisional | continuous.exponential_mean | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Variance exponentielle | DIST-EXP-VAR-001 / provisional | continuous.exponential_variance | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Densité normale | DIST-NORMAL-PDF-001 / provisional | continuous.normal_pdf | Registry + M5 domains/identities | normal, fr-normal | — |
| Standard distributions | Répartition normale | DIST-NORMAL-CDF-001 / provisional | continuous.normal_cdf | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle normale | DIST-NORMAL-INTERVAL-001 / provisional | continuous.normal_interval | Registry + M5 domains/identities | Catalog example | Finite rational endpoints and approximate tails. |
| Standard distributions | Espérance normale | DIST-NORMAL-MEAN-001 / provisional | continuous.normal_mean | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Variance normale | DIST-NORMAL-VAR-001 / provisional | continuous.normal_variance | Registry + M5 domains/identities | Catalog example | — |
| Arithmetic | Somme de deux quantités | ARITH-ADD-001 / provisional | arithmetic.add | Registry + M5 domains/identities | Catalog example | — |
| Arithmetic | Différence de deux quantités | ARITH-SUBTRACT-001 / provisional | arithmetic.subtract | Registry + M5 domains/identities | en-net-exact | — |
| Arithmetic | Produit de deux quantités | ARITH-MULTIPLY-001 / provisional | arithmetic.multiply | Registry + M5 domains/identities | Catalog example | — |
| Arithmetic | Quotient de deux quantités | ARITH-DIVIDE-001 / provisional | arithmetic.divide | Registry + M5 domains/identities | Catalog example | — |
| Arithmetic | Puissance entière | ARITH-POWER-001 / provisional | arithmetic.power | Registry + M5 domains/identities | Catalog example | — |
| Arithmetic | Sommation rationnelle | ARITH-SUM-001 / provisional | arithmetic.sum_exact | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle hypergéométrique au moins ou au plus | DIST-HYPERGEOMETRIC-RANGE-001 / provisional | discrete.hypergeometric_interval | Registry + M5 domains/identities | Catalog example | — |
| Standard distributions | Intervalle de Poisson au moins ou au plus | DIST-POISSON-RANGE-001 / provisional | discrete.poisson_interval | Registry + M5 domains/identities | en-poisson | Finite integer interval. Infinite upper tails have no dedicated tool. |

## Open coverage

- Joint laws, covariance and correlation await syllabus confirmation. The
  joint diagnostic and fr-joint development exercise abstain.
- Continuous laws are limited to the listed families. Arbitrary densities,
  integration, symbolic expressions and quantiles are outside this phase.
- Poisson and normal tails can round to zero in binary64. Exact count and
  rational computations can hit configured count, size, or bit limits.
- The planner must establish sampling assumptions, endpoint meanings and
  payout interpretation from the question. The validator checks the stated
  numeric constraints and preserves the interpretation as unverified.

General references used to cross-check distribution formulas are the
[NIST/SEMATECH distribution gallery](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366.htm),
[Penn State STAT 414 on discrete variables](https://online.stat.psu.edu/stat414/Lesson07)
and [Penn State STAT 414 on the geometric law](https://online.stat.psu.edu/stat414/Lesson11).
