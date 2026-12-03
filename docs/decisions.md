# M0 decisions

- The initial checkout contained the specification and an existing Git repository with an unborn `main` branch. There was no code or course material to migrate. The architecture in AGENTS.md applies as written.
- Use Python 3.11+, a `src/alea` package, standard-library TOML and frozen typed settings. Both entry points call the same configuration check. Development tools live in the uv lockfile. The package has zero runtime dependencies.
- Use the French-first `mock` profile for development. Model identity, artifacts, inference endpoints and accelerator selection start empty. Reserved configuration values can be validated before their corresponding milestone implements execution.
- Keep the course in UTF-8 Markdown with one stable heading per concept. The heading and its provenance, conditions, formula and examples form a single unit. The initial file records the format. Verified citations require the maintainer's course and permissions.

## Remaining work

M1 introduces pure functions for combinatorics, equiprobability, complement,
discrete expectation and variance. It also adds the typed tool registry, source
metadata and exact-value and domain tests, including the die fixture.

M2 adds verified course material and retrieval. M3 integrates the mock planner,
validator, tool execution and renderer. M4 adds local inference, M5 extends
syllabus coverage, M6 covers authorized remote compute, M7 evaluates the systems,
and M8 prepares the presentation. AGENTS.md defines their acceptance criteria.
