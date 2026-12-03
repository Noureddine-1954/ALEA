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

## Remaining work

M2 adds verified course material and retrieval. M3 integrates the mock planner,
validator, tool execution and renderer. M4 adds local inference, M5 extends
syllabus coverage, M6 covers authorized remote compute, M7 evaluates the systems,
and M8 prepares the presentation. AGENTS.md defines their acceptance criteria.
