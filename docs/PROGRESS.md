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

## Real-use follow-up at base 68a572e

| Priority | Audit and acceptance evidence | Work remaining |
| --- | --- | --- |
| P0 · Offline verified | The existing web request accepts the two-turn urn input, and the current profile sends nonstreaming JSON-object requests. Fixed loss of provider error classification when the rejected generation makes the error envelope exceed 4 KiB. Unknown provider prose stays private, and a repeated JSON failure stops when the next correction would be identical. | Obtain authorized live evidence for the original HTTP 400. The original payload, response and precise settings are unavailable. |
| P0 · Offline verified | The Groq retrieval profile omitted required composition tools for the urn. Reserve authorized counting and arithmetic tools for explicit unordered sampling mechanisms within configured budgets. The exact solution gives 1/4 and 5/16 under that profile's retrieval settings using a synthetic plan. Tool exclusions and the existing Solution 1.0 and exercise artifacts are preserved. | Run the real replay and review both modeling and arithmetic for each part. |
| P0 · Offline verified | Numbered imperatives are validated as exercise parts. A numbered follow-up can carry prior context when it explicitly refers to the previous model. One-shot terminal text now uses the same checked derivation as the web and conversational terminal. Technical output remains available through trace controls. | Review presentation and assumptions against genuinely generated plans across all four chapters. |
| P0 · Blocked by live access | The public fixture replay and independent review keys cover the reported conversation, fresh prompt, individual parts, similar multicolor sampling, four chapters, a contextual follow-up and ambiguity. The metadata probe returned `authentication/missing_credential` with no upstream request. | Run the replay with fresh authorized credentials and quota, record operational and plan metrics and independently review mathematical correctness and derivations. |
| P1 · Blocked by live access and review | Existing Stage 06 reasoning, reference data, ablation, graph and academic deliverables remain in place. The new retrieval ordering applies to the targeted sample class, so historical retrieval measurements describe their recorded revisions. | Run the operational and matched A–E pilots, fit and validate reliability only from sufficient reviewed development families, freeze settings, run the held-out campaign and update the scientific figures and defense with genuine results. |
| P1 · Blocked by source access | The provisional curriculum, bibliography and course mapping are retained. | Reconcile against authorized ENSA material and the identified Ifzarne edition and revise course citations as needed. |

Resume with the [conversational replay protocol](benchmark.md#conversational-development-replay),
then the [scientific completion plan](COMPLETION_PLAN.md).

## Public release work · 2026-12-06

| Milestone | Implemented and checked | Remaining evidence |
| --- | --- | --- |
| R1 · Public commands | `make setup` installs the locked visualization and developer dependencies with local caches. Explicit profile selection is saved separately from the opt-in owner-only Groq credential. Public launches require a selection. The old key file was removed from the Git index, and the credential-shaped value in `.env.example` was removed. | The owners must revoke previously exposed keys. A fresh authorized credential is required for real authentication. |
| R2 · Documentation and isolated setup | English and French usage guides follow the same Make targets. An isolated Fedora 43 source tree with spaces in its path used a new environment and cache. After preserving the tracked course symlink, setup, repeated setup, configure, doctor, demo, benchmark audit, graphs, test, lint, remove-key, and data-preserving clean were exercised. | Remote clone availability and platforms beyond the recorded Linux environment remain unverified. |
| R3 · Interface | Preserved the ALEA design. Added keyboard focus to view headings, improved equation overflow and grouped the laboratory controls. Firefox exercised light desktop and dark mobile layouts, two subquestions, normal plots, and the preview. Captures are in the defense figures. The terminal PTY solved both parts and showed command help. | User visual approval remains open. |
| R4 · Verification | Loopback-only allowlisted verification uses real pytest hooks and serializes jobs. Firefox ran the mathematics group and reported 152 passes and exit 0. The full locked suite and quality gates passed separately. | No remaining offline acceptance blocker identified for the tested paths. |
| R5 · Scientific laboratory | The existing A–E runner emits trial updates after checkpoints, supports explicit budget previews and cooperative pause/resume, and supplies data-backed numerical, coverage, latency and token views. Firefox previewed ten scheduled trials without launching inference. The pause/resume integration test uses a synthetic transport result. | Genuine provider progress and complete campaign artifacts require fresh access and quota. |
| R6 · Analysis | Reviewed reports include exact empirical means and variances, conditional correctness, chapter breakdowns and family-paired contrasts. The local reliability view recomputes the labeled illustrative Beta update and expected loss. Figure exports were tested from Firefox. Calibration requires a separately generated reviewed development artifact. | Empirical fit, calibration and loss validation require genuine independent reviews. |
| R7 · Real evaluation | The hypergeometric reference was recomputed independently as 94/143. No saved outputs matching the new manual testing report were available for review. The metadata probe returned `authentication/missing_credential` before networking. | Run the operational pilot, paired development evaluation and frozen held-out protocol with authorized access and independent review. The 95% overall target remains unevaluated. |
| R8 · Defense and release | Updated French slides, report and demonstration guide around the same application, observed offline results and explicit evidence boundaries. The source tree has no project-level release license. | Confirm release licensing and citation scope, rehearse authorized live experiments, obtain visual approval, and obtain separate publication authorization. |

## Public inference gateway

- Implemented a Cloudflare Worker that exposes only the allowlisted model
  listing and Chat Completions routes. A single SQLite-backed Durable Object
  reserves per-client and global capacity before upstream calls. The Worker
  validates request size, structure, model and output budget, preserves
  JSON-object mode and SSE, and forwards only sanitized error details.
- `make run` now prepares the environment and launches the credential-free
  gateway profile by default. Existing provider choices and explicit
  overrides take precedence. The gateway profile sends neither personal
  provider credentials nor a distributed shared key.
- Verified `make run` from an isolated source tree with no existing virtual
  environment, local provider config or inference credentials. It installed
  locked packages from an isolated dependency cache and reported the missing
  deployment. The same client reached the local Worker bridge and executed
  a checked result of 165 through both JSON and SSE with a synthetic upstream.
- The deployed endpoint remains blocked on an authorized Cloudflare account,
  a fresh Groq deployment credential and allowed account quota. Keep the
  public profile fail-closed until the actual HTTPS endpoint is verified.
  After deployment, repeat the credential-free fresh-clone test against
  unfamiliar real exercises and verify the mathematical answers independently.
  [Operator workflow](gateway.md)

## Public repository finalization

- The [public release gate](FINAL_STATUS.md#public-release-gate) is the
  authoritative checklist. The local index and current publication
  candidate passed the targeted credential scan. History still contains
  both exposed locations on the local main and cached origin refs. No
  revocation confirmation or history rewrite was provided.
- CI now checks locked Python installs, pytest and subtests, strict
  typing and lint, a credential-free cold launcher smoke, a current-tree
  secret scan, a locked Node test run and a Wrangler dry build. The
  hosted workflow awaits an authorized push. It performs no live inference.
- Re-verified dependency advisories and updated the vendored KaTeX pair to
  0.18.2. A package security scan reported zero advisories for the scanned
  Python and gateway dependencies. The prior historical phase log was
  renamed to prevent a case-folding collision with this progress file.
- The draft release retains private and historical evidence outside the
  publication candidate except for selected genuine figures. The English and French materials use the same commands and release
  status. The repository license, course and asset permissions, authorized
  deployment, real smoke test, independent scientific review and
  publication authorization remain owner-dependent.

## Moulinette and feature freeze

Expanded the catalog to 75 scalar tool-task families and 16 independently
specified multi-step compositions. The 91-family matrix maps course concept
IDs, authorized tools, generator method, independent reference implementation,
difficulty, and composition status. Generated exact-reference corpora at all
five stages; complete coverage statistics and sample-42 artifacts are recorded
in [Moulinette](moulinette.md). The A–D runner and frozen curated held-out
benchmark are unchanged.

Offline Moulinette tests independently check every family at its canonical
case and across 64 parameter variants, and re-check every row in all five
staged datasets. Final verification: 600 tests and 96 subtests passed;
`make setup`, `make test lint benchmark`, `make moulinette-test`, the secret
scan, six Worker tests and the Wrangler dry build passed. Make now exposes
generation, guarded evaluation, resume and graph targets. The
seed-42 development corpora contain 91 represented families at 500/1,000/5,000
items, all 58 concepts at 500 items and above, and exactly balanced chapter
counts. Remote token/latency measurements and live-observation graphs still
require a fresh authorized inference credential and quota; no remote inference
was launched for this task.

## Inference efficiency

The archived 32-trial GPT-OSS 120B baseline is verified against the current
eight-case corpus fingerprint. Opt-in compact planning, direct Groq reasoning
effort, a native Ollama profile, conservative campaign reservations, and the
matched efficiency export are implemented. The credential-free gateway
listed the model but responded with a quota stop for completion. The next
operational step is an authorized matched candidate pilot. Run the 4B local
pilot when Ollama and weights are available, then screen compact 120B and
20B with direct Groq quota. See the [commands](moulinette.md#model-efficiency-protocol)
and [evidence](FINAL_STATUS.md#inference-efficiency-and-optional-local-execution).

## Tutor freeze and remaining release evidence

The shared tutor, scoped practice state, bilingual teaching, independent
practice checks, typed visualization path and offline conversation regressions
are implemented. The isolated launch check and the five Moulinette corpora
passed. Keep the paired solver protocol and the frozen curated benchmark
separate from the production tutor.

The remaining work is operational and scientific. Confirm hosted quota before a
single credential-free smoke. Use authorized direct access for the matched
compact GPT-OSS pilots. Use an installed loopback Ollama model for local
screening. Review the candidate answers and confirm the selected configuration
on 100 development exercises before authorizing the frozen held-out protocol.
Run the production tutor pilot separately. All commands are in the
[Moulinette runbook](moulinette.md#model-efficiency-protocol).

## Local-first acceptance plan

The audit found the mathematical engine, independent resources, solution 1.0,
the Stage 06 probability and reliability layers, the frozen reference corpus,
paired evaluation, deterministic plots, web and terminal applications, and
French defense materials already implemented. The official source folders
still contain only placeholders. The existing Ollama target selected a profile
but required a separately started Ollama service. The system daemon on this
machine had no models listed while the user cache held `qwen3.5:4b`.

| Priority | Remaining acceptance and evidence |
| --- | --- |
| P0 · Verified live | `make run-local` used the installed Qwen 3.5 4B model over HTTP and conversation, returned the checked result `1/3`, and stopped the managed daemon on exit. See [timings and settings](FINAL_STATUS.md#local-ollama-launcher-verification). |
| P0 · Clean checkout verified | A clean Fedora x86-64 source copy downloaded the tools and model from empty caches, then solved `1/3` with external HTTP blocked and `LOCAL_OFFLINE=1`. [Verification](FINAL_STATUS.md#clean-checkout-local-bootstrap) |
| P0 · Started | The seed-42 screen completed one A–D pair and paused at the four-request cap. A and B matched `1/2`. C and D were rejected for a nonempty-text validation error before execution. Capture those two raw responses on a bounded local replay to identify the failing fields. Then complete the full screen and the separate production tutor pilot before selecting a candidate. |
| P1 | Obtain independent mathematical review, evaluate the selected model on 100 development questions, and complete the curated A–E experiments. Measure resource ablation and family-aware uncertainty. Fit calibration only from sufficient reviewed development evidence and report empirical loss. Freeze settings before the held-out run. |
| P1 | Add reviewed numerical and modeling results to the scientific figures, application and French defense. Confirm official ENSA and Ifzarne references when authorized copies become available. |
| Release gates | Confirm gateway quota and real hosted inference, GitHub Actions and clean public clone after authorized publication, credential revocation and history remediation, and code and course redistribution permissions. Use the public release gate in `FINAL_STATUS.md` for the owner decisions. |

The original four-trial checkpoint is at `runs/eff-qwen-4b-local-pilot`.
It is bound to the code and Git state recorded by that run. Use a new output
directory for the next screen because the bootstrap changes its code hash.
Keep a fixed endpoint for the new checkpoint by starting Ollama on the same
loopback port each time.

```sh
OLLAMA_NO_CLOUD=1 OLLAMA_NOPRUNE=1 OLLAMA_NUM_PARALLEL=1 \
  OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_HOST=127.0.0.1:18766 ollama serve
```

```sh
make model-benchmark MOULINETTE_PROFILE=ollama \
  MOULINETTE_OUTPUT=runs/eff-qwen-4b-local-bootstrap \
  ARGS='--request-budget 32 --set model.base_url=http://127.0.0.1:18766'
```
