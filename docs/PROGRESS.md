# ALEA completion progress

The current AGENTS.md requests the complete project. The referenced
PROJECT_SPEC.md and the stated final checklist were absent from the working
tree at audit. The preceding specification is available in Git at
`c8e2db8:AGENTS.md`. Use its mathematical and authorization constraints
with the explicit deliverables in the current contract.

| Priority | Work and evidence required |
| --- | --- |
| 1 | Finish Stage 06 ranking, runtime evidence, calibration workflow, expected loss and independent controls. Verify leakage, authorization and deterministic fallback tests. |
| 2 | Complete scientific evaluation and paired resource ablations with frozen manifests, offline validation and genuine observations from authorized runs. |
| 3 | Finish graph coverage and the interactive application. Verify actual user flows, resource controls, saved solutions and rendering. |
| 4 | Prepare academic report, slides and reproducible demo. Reconcile the provisional curriculum with authorized original sources when supplied. |
| 5 | Audit every deliverable and record verified, pending and externally blocked items in FINAL_STATUS.md. |

Stages 06.1–06.2 are present in the working tree with offline regression
evidence. Earlier milestones supply the registered math engine, solution 1.0,
reference dataset, resource flags and optional graph renderer. Genuine
benchmark results, official course reconciliation and active calibrated
decisions still require evidence.

## Verified Stage 06 work

- Implemented a bilingual, one-vs-rest multinomial Bayes ranker and an
  injected ranking arm using the same eligibility and context limits as BM25.
- Measured 122 primary development questions from 33 families in five
  grouped folds. With four concepts, six tools and 1,600 context units, BM25
  achieved 0.7459 macro concept recall and 0.5260 tool-proxy recall. The
  experimental ranker achieved 0 on both measures. Across the folds,
  113 target annotations had no fitted class. Trained classes could also
  fill all candidate slots before the fallback was reached. BM25 remains
  the default. Next test a declared slot reservation for BM25 fallback
  while retaining both original results as development baselines.
- Added reliability evidence extraction, a reviewed-family fitting API,
  minimum-support checks and pure expected-loss comparison. Runtime
  observation, serialization, fit provenance validation and calibration
  experiments are still pending. Synthetic unit fixtures are test evidence
  only. No real correctness observations have been supplied.

The additional fixed-head arm reserves the first concept and tool slot for
BM25, then fills the remaining slots from the Naive Bayes order. It achieved
0.4658 concept recall and 0.3347 tool-proxy recall. BM25 still led on both.
The solve CLI now supports `--set reasoning.observe true`, which reports
the observation and missing-fit reason separately from solution 1.0. The
CLI cannot yet load a reviewed calibration artifact.

Added an offline calibration API for independently reviewed primary
development answers. It uses the existing family folds, compares Brier
score with a training-only smoothed base rate on the same scored answers,
and produces exact bin summaries with observation counts. Tests use
synthetic labels. Genuine review records and measured calibration remain
pending.

The A–E evaluator now records that knowledge is disabled in C's canonical
solution and supplies an empty tool registry to B's retrieval step. Offline
paired-mode regressions assert this distinction. The development calibration
API is available through a JSONL review command. Genuine paired inference
and human-reviewed calibration still require authorized runs and reviewers.

## Reviewed artifact and graphical interface

- Added a reviewed-fit builder for a completed reference-development mode E
  run. The result fingerprint, development provenance, language, evidence
  and runtime settings are checked. The CLI can load compatible fits as
  observations with exact configurable loss values. The integration is
  tested with synthetic run and review records. Real reviewed fits remain
  unavailable.
- Added a dependency-free localhost graphical interface using the current
  solver, resource flags and canonical JSON codec. It supports bilingual
  exercise input, mock examples, transparent trace output, exact JSON
  download and the existing optional graph backend. In-memory HTTP tests
  cover asset delivery, same-origin enforcement, an exact mock result
  and independent resource disabling. Full browser QA remains pending.

## Acceptance work

- Restored the referenced PROJECT_SPEC.md as a traceable snapshot of the
  previous root specification. The current AGENTS.md still takes precedence.
- Added family-cluster paired contrasts to evaluation outputs.
- Wrote a French academic report and an offline slide deck with documented
  experimental limitations. Verified the mock dice demo, exact 8/9 variance
  and clarification behavior against actual CLI output.
- The localhost web app serves static assets and runs verified solves in
  in-memory HTTP tests. The managed sandbox denied a live socket bind.
  No live browser session or live plot export has been verified.

Added opt-in, deadline-bounded HTTP 429 handling for numeric Retry-After
values. The provider and evaluation reports distinguish transport attempts
from planning corrections. The default remains a single transport attempt.
Tests use simulated provider responses.

## Frozen ranker and reasoning figures

The experimental solver can now load frozen aggregate counts fitted on
primary development exercises. Artifact integrity checks cover feature and
vocabulary identity, count bounds, totals and development provenance.
BM25 remains the default and covers incompatible-artifact fallback. The
new calibration, Beta-density and expected-loss figure command checks
mathematical inputs and uses the existing optional visualization extra.
Offline tests cover plot coordinates and observation-count validation.
Render verification still requires Matplotlib.

## Stage 07.1 checkpoint

- Audited revision `010b505`. The Groq profile defaults to network disabled.
  The adapter already limits numeric Retry-After to the configured retry count,
  per-delay cap and remaining request deadline. No account quota or live usage
  was available to justify a token pacing policy.
- The authentication-only CLI probe stops on a missing, invalid or rejected
  credential. The local Groq probe found no credential and sent no HTTP
  request. No previous campaign directory was present in this checkout.
- Frozen the seed-42 pilot as six primary roots from distinct families in
  each chapter. Its offline audit found 18 scalar targets and six mathematical
  rubrics. Simulated execution verified the 144-trial schedule with the
  optional sixth arm, the authentication pause, fragment preservation,
  mismatched-selection rejection and resume of the pending row.
- Measured matched retrieval at the original six-tool, 1,600-unit budget.
  The pilot linked-tool proxy rose from 49.31% to 65.97% and concept recall
  fell from 70.83% to 61.11%. At the Groq profile ceilings the 24-question
  results were identical across packing policies. The full development
  run measured 52.60% versus 69.54% linked-tool recall. The original 76.09%
  result could not be reproduced from the available checkout.
- Added an independent-review packet with result-byte binding, reviewed
  metrics and paired contrasts. The script was exercised with synthetic
  responses and labels. Exported the actual offline retrieval SVG to
  `runs/stage07-local/pilot-retrieval.svg`. No live correctness chart exists.
- The complete suite passed using the available workstation environment.
  Ruff lint, changed-file formatting, Flake8 and the whitespace check passed.
  The locked environment and strict mypy gate could not run because the
  locked dependency wheels were missing and network installation was
  interrupted. Repository-wide formatting with the installed Ruff flagged
  two pre-existing signatures in `tests/test_resource_independence.py`.
- Priorities after the pilot are independent mathematical review, matched
  retrieval and correctness contrasts, then the larger development campaign.
  Reliability fitting and Stage 07.2 depend on genuinely reviewed outcomes.
  The immediate blocker is a valid, authorized Groq credential and quota.
  Exact commands are in [the pilot protocol](benchmark.md#stage-071-pilot).
