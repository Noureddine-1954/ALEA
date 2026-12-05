# ALEA completion progress

The operational roadmap is [COMPLETION_PLAN.md](COMPLETION_PLAN.md).
The entries below retain evidence from earlier milestones. Read
[FINAL_STATUS.md](FINAL_STATUS.md) for the latest verification and blockers.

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

## Final development and handoff

- Rechecked the local mathematical inventory at revision `09e0f1c`. It
  contains 88 authorized tools and 65 knowledge chunks. The provisional
  audit maps 59 concepts across the four chapters. The official-source
  folders contain only placeholders.
- Added the bounded five-trial E operational pilot to the existing
  evaluator. The offline audit found four scalar keys and one rubric.
  The 24-question A–E selection contains 12 multi-step questions and two
  direct computations. Prepared the single-arm held-out scope of 82
  primary questions and verified its selection and reviewer packet offline.
- Completed the reviewed analysis with descriptive Bernoulli moments,
  interpretation-conditioned counts and family-level contrasts. The
  calibration report now compares out-of-fold realized losses with always
  answering. It records fallbacks and abstentions. Tests use synthetic
  annotations. An empirical fit still requires enough independent reviews.
- Connected the solver, measured retrieval comparison and probabilistic
  reasoning in the existing bilingual web interface. The application can
  load an explicitly supplied reviewed report. Its illustrative Beta
  example uses specified counts and losses and leaves solver decisions
  under the existing policy.
- Updated the French report, demonstration guide and nine-slide deck.
  Reproduced the four examples and rendered the normal density and CDF
  through the existing solver and graph layer.
- A valid, authorized Groq credential and confirmed quota remain the
  immediate external dependencies. Start with the authentication-only
  check and five-trial operational pilot, then the 120-trial A–E experiment.
  No provider pacing, prompt tuning or reliability deployment was added.

## Pre-experiment freeze

- Exported and collected four Git revisions independently of the working
  tree. Counts were 530 at `9751b93` and `c8e2db8`, 556 at `010b505`,
  and 562 at `09e0f1c` and in the current working tree. Each later
  collection contains all cases from the earlier one when the same
  Pytest ID strategy is used.
- Matched every one of the 25 cache-only node IDs to a current test case
  using Pytest's legacy long-string ID strategy. Six genuine cases were
  added between the 556- and 562-case collections. The resulting cache
  arithmetic can yield 581 labels, but the historical 581-passing claim
  has no matching original execution report in the available evidence.
- Reproduced the 69.54% Balanced BM25 result with byte-for-byte matched
  reports from HEAD, the working tree, and the previous saved run.
  Reproduced the standard BM25 and both Naive Bayes variants on the same
  development dataset. The 76.09% run's implementation, settings and
  raw report were unavailable. No retrieval behavior was changed.
- Verified that the current authentication probe fails locally without
  `GROQ_API_KEY`. Revision `09e0f1c` contains a tracked credential-shaped
  value in `.grok_api_key`. It was never printed or sent. Rotation by its
  owner is required before supplying a fresh credential.
- Feature development is frozen. See the [acceptance findings](FINAL_STATUS.md#pre-experiment-freeze)
  and [experiment commands](benchmark.md#stage-071-pilot).

## Conversational experience upgrade

- Preserved the localhost Python app, authorized tools, solution 1.0 and the
  single-turn evaluation protocol. Added shared conversation limits of six
  previous turns and 4,800 characters. Previous turns are untrusted evidence
  and browser and terminal stores are local.
- Implemented light and dark chat layouts, searchable conversations,
  editing and regeneration, resource and profile controls, offline KaTeX,
  math tables, inline graphs and exact downloads. Chromium exercised the
  two-turn dice demo, history after reload, editing, regeneration, deletion,
  language switching, settings and 390px mobile layout. Ten captures are
  under `runs/conversation-preview/`. Visual approval has been requested.
- Added actual NDJSON execution stages and an opt-in SSE transport for
  conversation-capable profiles. Transport tests verify that a complete
  private plan is reconstructed before validation and incomplete streams
  fail closed. No authorized real-provider streaming claim is made.
- Verified the interactive terminal in a real PTY. The offline dice
  follow-up returned 8/9, and the normal demo exported graphs. The terminal
  provides prompt completion where Readline is present, multiline input,
  local resume, resource switches and factual progress.
- The locked suite passed 565 tests and 96 subtests. Strict mypy, Flake8,
  Ruff lint and formatting, and whitespace validation passed. Python
  dependencies stayed unchanged. KaTeX 0.16.25 is bundled for offline web
  math with its MIT license. The downloaded npm archive SHA-256 is
  `02d90b1189affc2db16cda01dda5c9fbb7a9fc3767dae0ef542560a7f16c642f`.
- The Groq metadata probe still stops locally for missing `GROQ_API_KEY`.
  No real trial was launched, the mathematical performance targets remain
  unmeasured, and any model, prompt or retrieval optimization awaits
  independently reviewed development failures.

## Real-use response quality

- A local malformed request and an upstream rejection now have separate
  diagnostics. Provider diagnostics record the category, HTTP status, known
  type and code, a safe message, and request-size/settings metadata.
  Arbitrary provider prose and failed generations are never returned.
  Permanent request rejections stop after one attempt. A known JSON
  generation error can trigger a bounded, changed correction request.
- Added explicit plan outcomes for multiple subquestions. Each verified
  result references its checked step in the new `exercise-1.0` artifact.
  Shared calculation steps are reused. A failed subquestion can coexist
  with an independently checked answer. Single-answer and legacy tools
  keep the strict solution 1.0 projection.
- The web and interactive terminal share derivations built from executed
  operations and operands. The web renders their formulas in LaTeX and
  keeps implementation details in the existing disclosure. The prompt
  asks for material assumptions, such as the number of trials, and the
  conversational clients only attach history for recognizable follow-ups.
- Development fixtures use synthetic plans. Independent enumeration of
  the supplied urn verified 30 of 120 draws for the first result and
  20 of 64 qualifying draws for the conditional result. Tests also checked
  partial success, exact artifact validation, and both single-toss coin
  outcomes. Chromium confirmed the offline explanatory response.
- The authorization probe still reports a missing fresh Groq credential.
  No upstream replay of the reported HTTP 400 or review of unfamiliar
  live responses could be performed. Existing rate-limit evidence comes
  from a different request. See the [acceptance record](FINAL_STATUS.md).
