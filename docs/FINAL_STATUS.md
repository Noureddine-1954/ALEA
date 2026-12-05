# ALEA acceptance status

This is a working acceptance register. Completion requires evidence for
every mandatory deliverable in the development contract.

| Deliverable | Current evidence | Outstanding |
| --- | --- | --- |
| Deterministic math and solution contract | Registered tools and strict solution 1.0, exercised by offline regression tests | Recheck under final application integration |
| Independent resources and reference evaluation | Runtime resource tests, frozen dataset validation, reference-v1 evaluator and family folds | Genuine paired inference on approved resources |
| Probabilistic reasoning | Exact primitives, frozen experimental ranker with a verified mock solve, reviewed-family fitting and observational loss policy | Genuine reviewed calibration and decision validation |
| Scientific evaluation | A–E runner, local audits, ranking diagnostic and paired family contrasts | Reviewed correctness labels and genuine frozen-run results |
| Mathematical visualization | Solution graphs and commands for calibration, Beta density and expected-loss figures. Mathematical coordinates tested offline | Render verification with Matplotlib and genuinely reviewed calibration data |
| Interactive application | CLI and localhost graphical interface with HTTP handler tests and parsed browser script | Live browser-flow and graph-rendering verification |
| Academic deliverables | French report, offline HTML slide deck and verified scripted CLI demo | Visual rehearsal and integration of any genuine results |
| Official curriculum | Versioned provisional curriculum | Authorized official material and identified reference edition |

See [progress](PROGRESS.md) and the [benchmark protocol](benchmark.md)
for current test and experiment evidence.

## Latest offline verification

- `UV_CACHE_DIR=/tmp/alea-uv-cache uv run --locked --offline pytest -q -rs`
  reported 553 passed, 96 passed subtests and three skipped Matplotlib tests.
- `UV_CACHE_DIR=/tmp/alea-uv-cache PYTHON_CPU_COUNT=1 make lint-strict`
  passed strict mypy and Flake8.
- `UV_CACHE_DIR=/tmp/alea-uv-cache uv run --locked --offline ruff check .`
  passed. `git diff --check -- src tests docs` reported no whitespace errors.
- The 122-question ranking diagnostic used only development data. The
  calibration tests used synthetic review labels. No inference provider
  was contacted and no claim about model correctness or calibration follows
  from those tests.

- In-memory HTTP tests verified the application’s static shell, local-origin
  enforcement, exact solve and resource controls. GJS parsed the client
  script. Live preview could not bind a loopback socket in the managed
  sandbox.
- The offline demo reproduced exact values 1/3 and 8/9 and returned
  `needs_clarification` for the biased die. All eight slide sections and
  their local image references were checked structurally.

- The experimental ranker artifact contained aggregated counts for 122
  primary development questions and 38 fitted concept classes. The mock
  solve accepted the artifact and returned the exact result 1/3. A
  tampered split label triggered deterministic BM25 fallback in tests.
- Reasoning figure checks covered Beta density, expected-loss endpoints
  and calibration-bin observation counts. Matplotlib is still unavailable
  for export verification.
