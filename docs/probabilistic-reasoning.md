# Stage 06 probabilistic reasoning

## Repository audit

At `c8e2db8`, the agent already records plan attempts, corrections, candidate
tools, retrieved sources, checked calculations and assumptions. Knowledge and
tool eligibility can be configured independently through the existing runtime
resources. BM25 remains the retrieval method. The Groq profile uses 12
candidates and 2,400 context units. The shared HTTP adapter reports HTTP 429
as a provider failure. A permanent bounded `Retry-After` implementation is
separate work. The strict solution 1.0 codec requires empty extensions.

The legacy evaluator already supported A–E, seeded pairing, checkpoints and
descriptive scoring. Reference-v1 used a separate frozen release and a
test-only numerical oracle. Its scalar keys, qualitative rubrics and
curriculum IDs have different semantics from the canonical tool and source
annotations in the legacy dataset. The reference evaluator does not convert
curriculum annotations into required plans or course citations.

## 06.1 implemented mathematics

`alea.reasoning.probability` is a deterministic library. Its functions take
explicit data and never load observations, query a provider or authorize tools.

| Quantity | Formula and interpretation |
| --- | --- |
| Empirical frequency | $s/n$ for $n>0$. It describes the sample. |
| Bernoulli moments | $E[X]=p$, $\operatorname{Var}(X)=p(1-p)$ for a specified $p$. |
| Binomial count | $P(K=k)={n\choose k}p^k(1-p)^{n-k}$ for independent trials with a common fixed $p$. Interval probabilities sum these masses. |
| Conditional probability and Bayes | $P(A\mid B)=P(A\cap B)/P(B)$ and $P(H_i\mid E)=P(H_i)P(E\mid H_i)/\sum_j P(H_j)P(E\mid H_j)$ for a partition and positive evidence mass. |
| Laplace smoothing | $(c+1)/(n+K)$ for one of $K$ mutually exclusive categories. Applying it to all consistent category counts gives total mass one. |
| Log normalization | $e^{\ell_i-m}/\sum_j e^{\ell_j-m}$, with $m=\max_j \ell_j$. Negative infinity represents zero weight. At least one finite weight is required. |
| Expected loss | $\sum_i p_i L_i$ with a complete outcome distribution and nonnegative losses. |
| Binary Brier score | $n^{-1}\sum_i(p_i-y_i)^2$ for verified binary observations $y_i$. |

Binomial and event formulas reuse the existing mathematical implementations.
Their course notes are indexed under `DIST-BINOMIAL-001`,
`COND-CONDITIONAL-001` and `COND-BAYES-001`.

### Supplementary Beta–Bernoulli model

Beta–Bernoulli estimation supplements the provisional curriculum. For a
prior density proportional to $p^{\alpha-1}(1-p)^{\beta-1}$ with positive
shapes, a sequence of conditionally independent Bernoulli observations with
one shared rate supplies a likelihood proportional to $p^s(1-p)^f$.
Multiplication gives posterior shapes $a=\alpha+s$ and $b=\beta+f$.
The posterior mean is $m=a/(a+b)$ and the parameter variance is
$m(1-m)/(a+b+1)$. These moments follow from the Beta integral recurrence
$B(a+1,b)=aB(a,b)/(a+b)$, applied once and twice.

For one future trial with the same latent rate, integrating its conditional
success probability gives predictive probability $m$. The predictive
Bernoulli outcome variance is $m(1-m)$. Exercise paraphrases, repeated runs
and multiple results from one family do not automatically supply independent
Bernoulli evidence. Calibration requires comparing forecasts with verified
outcomes at the forecasted rates. Parameter variance measures uncertainty
under the assumed model and by itself says nothing about calibration.

## 06.2 implemented evaluation and provenance

`--dataset reference-v1` uses the shared runner and reports. The default
remains `legacy`. Both reference files for the requested split are checked
against the manifest before inference. The evaluator joins by stable ID and
passes a question-only record to inference. Providers see the question and
language and may receive authorized retrieval context for their mode. Labels,
families, rubrics, verification and numeric tolerances remain in the offline
evaluator. Development loading and fold assignment require no held-out
files. An explicit held-out audit verifies cross-split ID, family and question
isolation. Existing frozen data tests also screen for near duplicates and
context overlap. These checks cannot exclude all semantic leakage.

Scalar keys use rational equality or the authored absolute and relative
tolerances. The score compares the quantity, regardless of the sequence of
tools. A matching number measures numeric agreement. Full mathematical
correctness still requires checking the model, target and derivation. The
full strict solution 1.0 packet is retained when available, including typed
collections, intervals, tables, distributions and statements. These and
other non-scalar results can be reviewed against the original rubric.
A/B use a reference-specific direct prompt so they can provide qualitative
answers. Their answers remain unverified. The legacy prompt and the verified
planning prompt continue to serve their existing paths.

| Split | Records | Automatic primary targets | Mathematical rubric | Challenge rubric | Variants excluded from core |
| --- | ---: | ---: | ---: | ---: | ---: |
| Development | 134 | 84 | 38 | 8 | 4 |
| Held-out | 94 | 53 | 29 | 8 | 4 |

Reports distinguish static targets, actual scored trials, exclusions and
completion across well-posed questions. An unreadable or structured
response to a scalar target is sent to review with a null score. An unanswered
numeric case contributes no success to the benchmark. Its status remains
available to distinguish backend failures, validation failures and
abstentions. Bounds over the fixed scoring target denominator show how
unresolved numeric reviews could affect the overall rate. Review these
cases before comparing modes. All source labels remain provisional.
Manifest provenance includes both selected file hashes, dataset and
curriculum versions, curriculum hash and release manifest hash.

### Development protocol

Use `development_folds(directory, folds=5, seed=42)` to create a reproducible
starting assignment. Persist the split fingerprint, seed, fold count and
family IDs before fitting. Use four folds for training and the remaining
fold for out-of-fold assessment. Every member of a family shares its fold.
Use nested family grouping if tuning parameters and reporting out-of-fold
calibration on the same development release. Report per-fold family,
question and relevant label counts and flag labels missing in training.
Families are balanced in count across folds. Classes and exercise counts
may be imbalanced. Use primary roots for headline statistics and summarize
variants and challenges as separate stress tests. Reserve held-out evaluation
for a frozen specification. Never use its outputs to revise that run.

## Implementation plan for 06.3–06.6

1. **06.3 Ranking.** Add a development-only feature extractor next to
   `retrieval/vocabulary.py`. Normalize French and English text and emit
   generic features for conditional notation, interval bounds and inclusion,
   quantifiers, replacement, ordering, law type, density, expectation and
   variance. Fit one-vs-rest multinomial Naive Bayes for each concept using
   hashed fold manifests. Each model compares presence and absence using
   smoothed class and term probabilities in log space. The resulting
   marginal relevance scores are model estimates. Validate them separately
   from answer correctness. Treat concept-to-tool mappings derived from
   registry metadata as candidate relevance evidence. Use tool-specific
   labels for tool precision only after independent annotation that accepts
   alternative plans. Preserve a deterministic metadata BM25 fallback for
   unseen concepts/tools and no-evidence examples. Apply ranking only to
   authorized candidates and reuse the existing context packing budgets.
   Compare against BM25 on identical development folds and resource masks
   using recall and precision at $k$, average precision, query coverage,
   latency and context units. Report concept-map proxies as proxies.
2. **06.4 Reliability.** Introduce a runtime evidence type extracted from
   `Answer` and checked trace fields before any evaluator join. Begin with
   one predeclared stratification such as answer verification by repair
   status, with a minimum count of distinct families. Define reviewer labels
   for correct overall answer, modeling, computation and source grounding
   separately. Only independently reviewed attempted answers qualify for
   correctness fitting. Numeric agreement alone supports its own outcome.
   Track backend, rate limiting and auth failures in an operational table.
   Estimate frequencies and Beta posterior summaries only under justified
   sampling assumptions. For a first Beta model preselect at most one
   eligible observation per family in a stratum. Treat family resampling as
   a separate uncertainty analysis when including clustered rows. Allow
   insufficient-data outcomes. Compare out-of-fold Brier scores with a
   training-only base-rate forecast and publish reliability bins, counts,
   missing forecasts and family-aware uncertainty. Keep scorer-only labels,
   held-out information and model self-reports out of runtime evidence.
3. **06.5 Policy.** Add a pure policy function for answer/abstain and an
   observation hook after deterministic validation. For incorrect-answer
   loss $L_i$ greater than correct-answer loss $L_c$, answer beats
   abstention loss $L_a$ when $p>(L_i-L_a)/(L_i-L_c)$. Use abstention on
   exact ties and compare losses directly when costs coincide or a
   threshold lies outside the probability domain. Log the recommendation
   and the actual deterministic action. Preserve clarification for missing
   premises and preserve all execution and authorization limits. With no
   eligible estimate, record an explicit fallback in enabled diagnostics
   and retain the existing action. Defer retry policies until their
   conditional outcome distributions can be evaluated.
4. **06.6 Integration.** Extend typed config and CLI overrides with
   independent ranking, reliability and decision controls that default off,
   reusing the existing separate knowledge and tool controls. Define a
   versioned reasoning sidecar with evidence, model/fold provenance,
   available estimates, observation counts, uncertainty and loss decisions.
   Disabled reasoning emits no record. Enabled diagnostics distinguish a
   real estimate from a data-availability report. Add a separate experiment
   configuration for these arms and preserve A–E. Keep solution 1.0
   extensions empty. Use existing graph export conventions for optional
   reliability diagrams, Beta densities and loss curves with labeled
   empirical and model-derived quantities. Enable active decisions only
   after validating the estimator, policy and coverage tradeoff.

Stage 07 requires reviewed labels, pinned configurations, provider approval
where relevant and a preregistered family-level analysis. This session
produced offline integrity and test evidence. It did not measure inference
accuracy, calibration, ranking gains or expected operational costs.

## Running the experimental ranking policy

Build the count artifact locally with the frozen development release.

```sh
mkdir -p runs
uv run --locked --offline python -m alea.evaluation.fit_ranking > runs/ranking.json
uv run --locked --offline alea solve --demo win --format json --set reasoning.ranking_fit_path runs/ranking.json
```

The artifact contains aggregated features and class counts. The runtime
checks the vocabulary, feature implementation and internal counts. It
receives no answer keys or exercise rows. Experimental ranking keeps
the first BM25 candidate when one is available. JSON reports the
configured ranking path's method and any incompatible-artifact fallback.
The existing evaluator modes continue to supply their own declared ranking
contexts. A reliability fit for the BM25 policy cannot be applied when
experimental ranking is configured. The empty setting leaves BM25 in use.

## Exporting reasoning graphs

With the existing `visualization` extra, export figures using PNG, SVG or
PDF destinations. The calibration figure reads a completed, independently
reviewed report as produced by the calibration command. Empty reports and
inconsistent observation counts are rejected.

```sh
uv run --locked --offline --extra visualization python -m alea.reasoning.plots runs/reliability.svg calibration runs/calibration.json
uv run --locked --offline --extra visualization python -m alea.reasoning.plots runs/beta.svg beta 2 3
uv run --locked --offline --extra visualization python -m alea.reasoning.plots runs/loss.svg loss 0 4 1
```

The last two commands plot a specified Beta density and a specified loss
policy. They represent quantities derived from the model and supplied
parameters. The Beta density samples the interior of the probability
domain. The loss graph uses exact policy endpoints and straight lines.
