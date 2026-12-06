# ALEA completion plan

The [public release gate](FINAL_STATUS.md#public-release-gate) is the
authoritative checklist. This document records development milestones. [PROGRESS.md](PROGRESS.md) records execution
and [FINAL_STATUS.md](FINAL_STATUS.md) records acceptance evidence. The
[benchmark protocol](benchmark.md) owns commands and experiment design.

## Conversational upgrade

The offline baseline is preserved. The experimental settings remain frozen
until genuine development evidence justifies a change.

| Phase | Scope and acceptance gate |
| --- | --- |
| 1 · Architecture | Retain the Python solver, authorized registry, solution 1.0, localhost server and evaluator. Add a bounded conversation boundary shared by the browser and terminal. Keep single-turn benchmark requests unchanged. |
| 2 · Web | Implemented and verified against the local Chromium preview. Chat, experiments, reliability and library are separate views. All requested screens are captured. Visual approval is pending. |
| 3 · Terminal | Implemented with the existing Python solver and bounded history. TTY checks covered launch, scripted follow-up, trace, JSON and graph exports and saved history. Explicit subcommands and piped JSON remain part of the locked regression suite. |
| 4 · Operational and paired experiments | Require a fresh authorized credential, data permission and quota. Complete the five-trial smoke test and obtain independent labels for the 120-trial paired development experiment. |
| 5–6 · Mathematical and model selection | Classify observed development failures, test minimal corrections and remeasure. Compare authorized configurations under matched budgets before selecting a model or retrieval policy. |
| 7 · Reliability | Use reviewed development families to compare empirical forecasts with the pooled base rate and replay loss policies. Keep active decisions disabled until supported. |
| 8 · Scientific acceptance | Freeze an authorized configuration and run the predeclared held-out scope once. Evaluate 95% overall correctness, 98% selective accuracy and 97% coverage as targets, with family uncertainty and documented exclusions. |
| 9 · Defense | Update French materials with verified UI and terminal workflows, four mathematical chapters, genuine results and explicit limitations. |

## Historical pre-experiment checkpoint

Feature development is frozen at base revision
`09e0f1cf20a0b8d147298a16a708f2af89b8335b` plus the existing working-tree
changes. The collection and retrieval comparisons found no confirmed
software regression. The source-recorded suite has 562 test cases, and the
documented full-development Balanced BM25 result is 69.54% linked-tool
recall. The provenance limits of the earlier figures are recorded in
[FINAL_STATUS.md](FINAL_STATUS.md#pre-experiment-freeze).

The next authorized work is a metadata-only probe with a fresh credential
after rotation of the tracked credential-shaped value, followed by the
five-trial pilot and the paired campaign once the quota and access are
confirmed. Preserve the freeze settings, campaign manifests and prior
failures. Keep the reliability policy in observation mode and defer tuning
until genuine, independently reviewed evidence exists.

| Priority and status | Objective and current evidence | Missing evidence and dependency | Acceptance and next action |
| --- | --- | --- | --- |
| P0 · VERIFIED | Preserve the deterministic engine, explicit tool authorization, resource independence and solution 1.0. The provisional curriculum maps 11 combinatorics, 14 probability, 18 discrete and 16 continuous concepts to definitions, tools, tests and sources. | Official equivalence is a separate task. | Recheck representative computations and exported traces under the final application. Add math only for a documented gap. |
| P0 · BLOCKED | Restore real Groq inference. The metadata-only probe and permanent error handling are already tested. | An authorized credential, allowed transmitted data and quota. | A successful metadata probe followed by the five-trial operational pilot. Preserve prior failures and inspect plan validity, timing, tokens and resume. |
| P0 · BLOCKED | Run the exploratory 120-trial A–E development experiment and matched D/D-balanced retrieval comparison. Frozen family selection, schedules, reports and mathematical review already exist. | Operational pilot and independent mathematical review. | Record reviewed correctness, answerability, interpretation, arithmetic, operational errors and paired contrasts. Investigate actual failures before tuning. |
| P0 · VERIFIED | Complete the local application and probability-based analysis. Browser verification covered exact export, independent resources, both languages, plots and mobile layout. Offline tests exercised family-aware analysis and loss replay. | Genuine reviewed evidence for empirical estimates. | The application shows measured retrieval and illustrative decisions with an explicit missing-fit fallback. Import the first genuine reviewed report when available. |
| P1 · BLOCKED | Validate reliability and freeze a final model and held-out configuration. Beta–Bernoulli, Brier, evidence extraction and fit provenance are implemented. | Sufficient independently reviewed development families and authorized inference. | Report supported out-of-fold forecasts and realized losses versus always answering. Keep F inactive unless the evidence warrants it. Freeze settings and report one separately reviewed held-out run without test-set tuning. |
| P1 · VERIFIED | Finish the French report, slides and offline demo across four chapters. The four scripted computations and normal density/CDF were reproduced. Chromium rendered all nine slides and exported the PDF. | Genuine comparative correctness results and official sources remain external. | The report presents actual retrieval measurements, deterministic examples and an illustrative loss calculation. Insert real results after independent review. |
| P1 · BLOCKED | Confirm official syllabus and course citations. The provisional curriculum and references are complete within their declared scope. | Authorized ENSA and identified Ifzarne materials. | Reconcile each affected curriculum entry on receipt and retain provenance. |
| P1 · VERIFIED | Run locked quality gates and verify the final browser workflow. Locked dependencies, pytest, strict mypy, Flake8 and Ruff were verified in the project environment. | Both reviewed live inference and official-source reconciliation are separate external checks. | Preserve the locked environment and rerun affected gates after evidence-driven changes. |
| P2 · OPTIONAL | Additional providers, automatic pacing, further Naive Bayes tuning, large campaigns and new deployment infrastructure. | A demonstrated requirement and, where relevant, explicit authorization. | Keep them out of the completion path. Preserve the measured unsuccessful Naive Bayes comparison and current provider defaults. |

The runtime CLI, localhost app and evaluator share the mathematical engine.
Reuse the observation and evaluation code. A second solver, second benchmark
framework and automatic deployment would duplicate working components.

## Public release milestones

| Milestone | Acceptance evidence required |
| --- | --- |
| R1 · Installation | A clean Linux checkout can run setup, select a provider explicitly and launch the configured web or terminal app. Locked dependencies include plotting. Verify environment overrides, key permissions, removal, authentication diagnostics and an audit-only benchmark command. Remove the legacy credential from the current Git index without rewriting history. |
| R2 · Documentation | Verify English and French quick starts, configuration, commands, examples and links in an isolated checkout. Record platform, dependency resolution and recovery. Cite only measured results and verified attribution. |
| R3 · Visual refinement | Inspect the existing interface at desktop and mobile sizes in a browser, in light and dark themes. Preserve branding, check keyboard access, equations, graphs, conversation navigation and errors, then capture actual views. |
| R4 · Software verification | Launch allowlisted real test groups and lint from the local app. Verify collection, structured results, timing, failures, subtests, cancellation and concurrency. Distinguish software tests from scientific review. |
| R5 · Scientific laboratory | Reuse the checkpointed runner and A–E semantics for bounded presets and authorized model runs. Preview scope, request and token ceilings, support cancellation and resume, and render actual artifact-backed metrics with review status and export. |
| R6 · Probability analysis | Integrate reviewed Bernoulli statistics, family uncertainty, paired effects, calibration, Beta–Bernoulli and expected loss. Keep teaching examples and empirical observations distinct and keep automatic abstention inactive. |
| R7 · External evidence | Validate authorized live access and quota, complete operational and independently reviewed paired campaigns, freeze settings and evaluate held-out data without tuning. Report observed correctness against the 95% overall target. Manual success reports are exploratory. |
| R8 · Defense and release | Rehearse the bilingual application and French defense with software tests, representative mathematics and defensible experiment evidence. Record blockers, verify Git hygiene and prepare a release checklist before any publication. |

## Zero-configuration remote inference

| Gate | Status |
| --- | --- |
| Local launcher | `make run` prepares the environment, opens the web workspace and selects the public gateway on a new installation. The direct-provider and explicit mock paths remain available. |
| Gateway package | Worker implementation and local tests exercise request validation, credential isolation, quotas, shutdown, upstream error handling and both transports. |
| Live release | Deploy to an authorized account with a fresh upstream secret and verified cost constraints, then record the actual public URL in the gateway profile. |
| Acceptance | From a public clone with no local inference credentials, run `make run` and independently verify unfamiliar real-model answers. The synthetic loopback test establishes transport compatibility only. |
