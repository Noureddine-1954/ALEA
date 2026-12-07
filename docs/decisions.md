# M0 decisions

- The initial checkout contained the specification and an existing Git repository with an unborn `main` branch. There was no code or course material to migrate. The architecture in AGENTS.md applies as written.
- Use Python 3.11+, a `src/alea` package, standard-library TOML and frozen typed settings. Both entry points call the same configuration check. Development tools live in the uv lockfile. The package has zero runtime dependencies.
- Use the French-first `mock` profile for development. Model identity, artifacts, inference endpoints and accelerator selection start empty. Reserved configuration values can be validated before their corresponding milestone implements execution.
- Keep the course in UTF-8 Markdown with one stable heading per concept. The heading and its provenance, conditions, formula and examples form a single unit. The initial file records the format. Verified citations require the maintainer's course and permissions.

## M1 decisions

- Keep the public library in `alea.tools`, with pure implementations under
  `alea.mathematics`. Direct and registered calls use the same functions.
  Callers can supply the existing `MathSettings` object without filesystem access.
- Use the standard library's integer factorial, permutation and combination
  algorithms. Construct a whole binomial row by its exact recurrence. Evaluate
  Stirling's leading term in the log domain.
- Represent a finite probability law as a sequence of distinct (value, mass)
  tuples. Exact normalization and centered population variance use rational
  arithmetic. Take integer square roots of the reduced numerator and
  denominator before using a scaled floating-point square root when needed.
- Bound count and sequence size with the M0 settings. The additional
  `max_rational_bits` setting bounds the precision of exact inputs, accumulators
  and results. This also bounds the growth of sums with unrelated denominators.
- Version 1 of each registry entry uses the public function name as its stable
  ID. Generate the Python parameter schema and return type from the function
  signature. Reserve the keyword-only `limits` argument for the caller's
  resource policy. All M1 source IDs refer to project-authored provisional
  notes pending verification against permitted course material.

## M2 decisions

- Use the existing provisional ALEA notes and carry provenance and verification
  inside every concept. The additional net-gain note derives from AGENTS.md § 7.
  Keep a concept retrievable even when no registry entry cites its ID.
- Use standard-library BM25 with positive log-IDF and unique normalized query
  terms. Index section titles and bodies. Exclude
  provenance, verification and related-ID metadata from the search terms.
  Bilingual phrase aliases are editable independently of code and course notes.
- Rebuild on each retrieval. Hash length-prefixed relative filenames and their
  exact bytes in sorted order. This fingerprint identifies the corpus; ranking
  also depends on the vocabulary, configuration and registry at the chosen revision.
- Rank tool metadata independently using the same normalized lexical query;
  matching course concepts may improve the candidate rank but are not a source
  of execution permission. Pack whole excerpts followed by candidate schemas,
  skipping records that exceed the remaining budget. Count compact JSON words
  and punctuation deterministically. This keeps formulas and conditions together.
- Evaluate the returned, budgeted source list on bilingual development queries.
  Scores express lexical relevance. The M3 caller owns semantic validation.

## M3 decisions

- Keep provider generation behind a synchronous typed protocol. The included
  mock has an exact-question demonstration mode and an injectable sequence of
  raw JSON responses for testing corrections. Benchmarking natural-language
  understanding requires a real provider and independent exercise families.
- Validate all step schemas, types, optional source references and backward
  references before dispatch. Use the M1 signature as the argument contract.
  Source citations are evidence metadata and do not authorize execution. The
  JSON representation of a fraction requires
  an integer numerator and a positive integer denominator.
- Run mathematical domain checks on resolved arguments through the registry.
  Keep Fraction values in memory through nested calls and serialize at the
  output boundary. Verify cardinality and complement identities, probability
  ranges, nonnegative dispersion, floating-point finiteness and output limits
  where applicable.
- Retry malformed plans and mathematical domain failures with specific feedback.
  Keep failed calls in the trace, reset intermediate values for each attempt
  and enforce cumulative budgets. A failed result invariant terminates execution.
  A cooperative deadline permits the current synchronous operation to finish.
- Track the modeling citation separately from the source of each formula. The
  optional plan evidence must occur verbatim in the question and its concept
  must be present in the retrieved context. These checks establish provenance.
  The interpretation remains unverified even when the numerical checks pass.
- Retain the tool version and argument-to-step references in both trace modes.
  A correction starts with an empty result table. Step IDs are local to an
  attempt, so the attempt number disambiguates repeated IDs in the trace.
- Expose fixed demo names as CLI shortcuts to the original questions. Raw
  text, stdin and shortcuts share retrieval, authorization and execution.

## Remaining work

Course verification awaits authorized material. M4 adds local inference, M5 extends
syllabus coverage, M6 covers authorized remote compute, M7 evaluates the systems,
and M8 prepares the presentation. AGENTS.md defines their acceptance criteria.

## Phase A decisions

- Use one standard-library Chat Completions adapter for both local llama.cpp
  and authorized OpenAI-compatible inference. Model serving owns the
  artifact, hardware configuration and token context. ALEA owns retrieval,
  plan validation, calculation and rendering.
- Derive per-tool decoding constraints from registry signatures and keep the
  strict M3 parser authoritative. Wrap the plan union in an object in
  schema mode. Select text, JSON object or JSON Schema explicitly, with
  no automatic format downgrade or transport retry.
- Allow local llama.cpp over loopback. Require explicit permission for remote
  inference and billed usage. Use HTTPS off loopback. Keep credentials in
  the environment and omit server error bodies from user diagnostics.
- Make each interactive line an independent question. Keep citations when
  the execution trace is hidden and send prompts to stderr.

## Phase B decisions

- Keep canonical mathematical operations in the registry and reuse the exact
  argument and step-reference contract. Accept booleans only for boolean
  parameters, including endpoint flags. A registered result kind distinguishes
  probabilities, densities, decisions and variance.
- Use exact fractions for finite event algebra, finite discrete laws and
  moments, and rational continuous uniform calculations. Use recurrence for
  bounded ranges of binomial, hypergeometric and Poisson masses. Use erfc for
  normal same-tail intervals and expm1 for short exponential intervals.
- Validate coherent event masses, normalized inputs and parameter domains at
  dispatch. Treat applicability conditions such as independence and disjoint
  paths as modeling premises. An optional evidence-backed label and unit
  explain the requested quantity while the registry supplies the value.
- Treat all new material as provisional extensions of the inventory until
  the authorized course is available. Defer joint distributions and
  covariance. Keep authored development exercises separate from future
  held-out evaluation.

## Phase C decisions

- Reuse the Chat Completions transport for model discovery, capability
  diagnostics and evaluation. Preserve the configured provider on failure.
  Collect request duration and reported token counts without storing hidden
  reasoning or credentials.
- Index reviewed Markdown recursively and exclude the preserved originals.
  Retain stable source IDs and require explicit document and page provenance
  for verified material. Favor verified material only after a relevance match.
- Use a paired A–E runner with deterministic mathematical scoring and
  reproducibility manifests. All executable tool modes use the same safe
  validator. Only mode E permits corrections. The development and held-out
  fixtures are auditable and live evaluation requires an explicit real profile.
- Stage only allowlisted source, provisional notes and benchmark inputs for
  Kaggle. Use an independently supplied runtime binary and GGUF from a
  private dataset, pinned by hash. Keep uploading, submitting and retrieving
  explicit. Validate the completed run against its receipt and manifest.

## Stage 01 — independent run resources

- Keep the probability domain and trusted math modules fixed. Expose an
  immutable per-run `ToolRegistry`; callers may disable tools or exclude named
  tools without mutating the default catalog. New explicitly authorized
  functions can use `@authorized_tool` inside a trusted module and are found by
  `discover_authorized_tools`. No user-controlled Python path is imported.
- Rank candidate schemas directly from registered IDs, descriptions, formulas
  and applicability. Retrieved concepts can boost candidates, but tool
  permission is checked against the selected run registry. A tool does not
  need a source note to execute.
- Allow an empty or missing knowledge directory and no-match corpus. In a
  no-RAG run, do not read or parse the configured corpus. A missing explicit
  `.md` file remains a configuration error. Source references remain optional
  on steps and, when present, must validate against the retrieved concepts and
  the selected tool's declared source IDs.
- Use the same structured provider response for validated plans and direct
  answers. Verified direct prose needs retrieved citations and is rejected if
  it contains a numeric claim without deterministic execution. Experimental
  direct prose can pass through, with calculation status marked unverified.
  This is a policy guardrail, not semantic proof or an accuracy estimate.
- CLI solve and interactive modes share `--no-rag`, `--no-tools`, repeatable
  `--exclude-tool`, repeatable `--exclude-source`, and `--policy`. `inspect`
  reports the selected runtime inventory. Existing global `TOOL_REGISTRY` and
  public `alea.tools` exports remain compatibility interfaces.

## Stage 02.1 — curriculum provenance and scope

- Store mathematical definitions and prerequisites in a versioned JSON
  document outside the runtime corpus. Keep repository evidence and
  implementation statuses in the coverage report, linked by stable concept
  ID. Stage 01 continues to select executable tools and retrieval resources
  independently of the audit.
- Use the four chapter groups from the architecture audit. Treat ALEA notes
  and specification entries as provisional evidence. Keep official ENSA
  citations and the Ifzarne edition distinct, and add page references only
  after checking the authorized originals.
- Count complete concepts over the entire provisional inventory, including
  theoretical entries. Exclude supporting arithmetic from that denominator.
  Record graphical requirements per concept independently of mathematical
  coverage.

## Stage 02.2 — frozen reference dataset

- Pin the provisional curriculum hash and keep question-only JSONL streams
  separate from evaluator keys. Treat legacy smoke fixtures as a separate
  dataset. Use the same mathematical target across the four future arms,
  regardless of the solver's resource policy or tool availability.
- Freeze at the family level. Keep paraphrases in the parent's split and
  report them apart from primary exercises. Treat ambiguity, invalid input,
  missing information and scope as challenge behavior, with separate counts.
- Use independent analytical checks for numeric keys and human-readable
  rubrics for theory, graphics and challenge behavior. The test oracle is
  outside application code. Repository-visible holdout and unfinished
  official syllabus verification limit the interpretation of later scores.

## Stage 03 — mathematical solution contract

Use frozen standard-library dataclasses and a strict versioned codec over the
existing solver records. Generate structural JSON Schema from those types and
apply mathematical and cross-reference validation in Python. Keep provider
proposals separate from the application-produced contract. Preserve the CLI
JSON envelope and add its canonical solution member. Store the configured
response language and actual selected resources for all four ablation modes.
Use the existing curriculum IDs as a pinned vocabulary. Reserve extensions
for a future schema revision. [Contract](solution-contract.md)

## Stage 04.1 — combinatorial mathematics

Reuse the binomial coefficient row to expose formal exponent pairs to Python
callers. Authorize exact rational evaluation through trusted module discovery.
Evaluate the sum first and use bounded exponentiation by squaring. The
existing rational result type preserves signed and fractional outputs. Apply
the count limit to the actual stars-and-bars inputs. The derived binomial
argument is bounded by twice the input limit minus one. Keep the reference
curriculum snapshot and dataset hashes pinned as the live RAG explanations
evolve.

## Stage 04.2 — explicit events and conditional probability

Encode finite event sets as distinct nonnegative integer labels. Weighted
spaces use positions in an exact normalized mass vector. Keep scalar
probability functions for cases with stated modeling premises. Validate
actual membership when a plan supplies explicit partition cells and use
joint masses to handle cells of zero prior probability. For mutual
independence, compare the observed indicator law to its product law after
removing constant indicators. This avoids enumerating event subsets.
Record parent indices and conditional weights in detailed tree steps.
Results use the existing set, count, decision and exact probability variants.

## Stage 04.3 — finite laws and Poisson tails

Use the finite-space mass validator for induced laws. Group by exact mapped
value and retain zero-mass image points. The positive-mass support can be
read from those rows. Represent finite laws as exact tuples of value and mass
pairs so the solver can pass them to existing math tools and serialize them
as the v1.0 distribution variant. Implement affine transformation and
centered moments in the finite-law module. Keep other named-law moments
available through formulas and arithmetic composition.

Evaluate Poisson tails on the side away from the mode. Sum terms relative
to the first mass and bound the omitted series by a geometric remainder.
Apply a term budget and make direct tail underflow explicit. Preserve
the existing count conventions and keep infinite support represented by
point and range queries.

## Stage 04.4 — continuous laws

Represent bounded piecewise densities by nonnegative Bernstein
coefficients on finite rational intervals. This gives an algebraic
nonnegativity certificate and exact normalization and integration
without runtime quadrature. Require exact unit area for density queries
and expose the normalization multiplier separately. Use direct
upper-tail formulas and standard-library normal inversion for named
laws. Keep exact probability inputs through tail selection and report
finite-range limits explicitly. The v1.0 contract already carries
scalar results, exact piece parameters and sampled graph data.

## Stage 04.5 — mathematical composition and validation

Keep ordered registry execution and add tuple index paths and an explicit
binary64-to-dyadic bridge for approximate scalar dependencies. Keep the
canonical v1.0 schema. Propagate approximation provenance and record
projection and conversion details in existing limitations. Validate
typed condition declarations against the selected tool and reject known
direct quantity mismatches. These checks establish agreement inside the
plan. They cannot attest that its inputs or declared premises came from
the question. Record conditions only for completed application checks.
Use mock composition to establish computational net-gain coverage while
retaining its interpretation as a modeling task.

## Stage 05 — deterministic graph export

Keep the v1.0 graph types and publish artifact metadata alongside the
canonical solution. Isolate Matplotlib behind an optional headless
backend. Derive discrete plots and tree selections from recorded tool
results. Label supplied data and observations distinctly. Separate
continuous sampling behind an explicit option that respects the run's
stored tool permissions. Use fixed sampling ranges and exclusive output
filenames. [Visualization guide](visualization.md)

## Stage 06.1–06.2 — probability primitives and reference evaluation

- Keep probability primitives offline and separate from orchestration. Reuse
  existing binomial and event math. Treat Beta–Bernoulli as supplementary
  and require a common latent rate with conditional independence.
- Select the frozen reference release explicitly. Keep answer keys in the
  evaluator, preserve release hashes and provisional verification, and
  score scalar results independently of the solution method. Retain the
  solution 1.0 packet and explicit exclusions for rubric review.
- Assign development folds by family. Reserve held-out data for integrity
  checks and frozen offline evaluation. The implementation plan and
  evidence requirements for ranking, reliability and loss-based decisions
  are in [Stage 06 probabilistic reasoning](probabilistic-reasoning.md).
- Normalize the HTTP provider's name to a plain string where it enters the
  strict v1.0 solution codec. The provider ID value and wire protocol stay
  compatible with existing profiles.

## Local CPU launch

- Use the installed Ollama model on loopback. When the configured daemon lacks
  the tag, start a session-owned daemon from the user's cache with one active
  model, one concurrent generation and cloud features disabled. Keep the
  startup check metadata-only so the model loads on the first inference.
- Use a short Ollama-specific planner prompt and compact formula evidence.
  Retain six tool candidates and two notes after the development retrieval
  comparison. Keep full provenance in solution 1.0 and keep resource masks
  in the independent evaluator.
- The explicit counting parser produces one plan attempt and zero inference
  requests. Its verified trace remains a valid solution 1.0 artifact.

## Clean-checkout local setup

- Make provisions a missing uv, Python 3.14 and the locked Python
  environment before starting the existing Ollama launcher. The selected
  Python provides Zstandard decoding for the Linux release archive. Tools
  installed by ALEA stay under `.cache/local`.
- Verify pinned upstream release checksums before installing uv or unpacking
  Ollama. Reuse an available loopback model and ask the managed daemon to
  fetch the selected tag only if it is missing. `LOCAL_OFFLINE=1` disables
  first-run downloads.
