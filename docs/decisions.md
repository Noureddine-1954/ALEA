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
  terms. Index section titles, bodies and registered tool descriptions. Exclude
  provenance, verification and related-ID metadata from the search terms.
  Bilingual phrase aliases are editable independently of code and course notes.
- Rebuild on each retrieval. Hash length-prefixed relative filenames and their
  exact bytes in sorted order. This fingerprint identifies the corpus; ranking
  also depends on the vocabulary, configuration and registry at the chosen revision.
- Pack whole excerpts followed by their candidate schemas in rank order,
  skipping records that exceed the remaining budget. Count compact JSON words
  and punctuation deterministically. This keeps formulas and conditions together.
- Evaluate the returned, budgeted source list on bilingual development queries.
  Scores express lexical relevance. The M3 caller owns semantic validation.

## M3 decisions

- Keep provider generation behind a synchronous typed protocol. The included
  mock has an exact-question demonstration mode and an injectable sequence of
  raw JSON responses for testing corrections. Benchmarking natural-language
  understanding requires a real provider and independent exercise families.
- Validate all step schemas, types, source links and backward references before
  dispatch. Use the M1 signature as the argument contract and M2 candidates
  as the per-question allowlist. The JSON representation of a fraction requires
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
