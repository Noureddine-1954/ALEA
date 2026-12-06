# Early phase history

Historical record. Use [PROGRESS.md](PROGRESS.md) for current status and
[the release gate](FINAL_STATUS.md#public-release-gate) for acceptance.

## M2 course knowledge and retrieval

M0 configuration and the M1 math library remain the foundation. M2 adds the
offline retrieval API, CLI diagnostics, generated coverage map and a development
evaluation. All 15 indexed notes are provisional project explanations.
Fourteen map to the 14 registered M1 tools. The remaining note,
`RV-NET-GAIN-001`, describes how to model the payout and stake. It has no
dedicated implementation. Run `alea coverage --format json` to inspect each
mapping as the corpus changes. Full syllabus coverage awaits the authorized course.

## Development measurements

Using the repository configuration, 16 bilingual questions and its 1,600-unit
context budget, mean source recall was 87.50% at k=1 and 93.75% at k=4.
Both betting questions retrieved equiprobability and net gain at k=4.
The English repeated-letter exercise about BANANA missed the multiset concept
at both cutoffs. Recognizing implicit repetition from the letters in a word
requires more than matching the vocabulary currently indexed.

Reproduce from the repository root after installing the locked environment:

```sh
ALEA_RAG__TOP_K=1 uv run --locked --offline python -m alea.retrieval.evaluate
uv run --locked --offline python -m alea.retrieval.evaluate
```

These figures measure source recall on authored development queries. Weak
matches can still enter the context. The evaluation does not measure tool-plan
validity, exercise-solving accuracy or performance on held-out families.

## M3 controlled pipeline

The mock provider, strict JSON plan parser, registry executor and deterministic
renderer are implemented in `src/alea/agent/`. The `solve` CLI accepts a quoted
question or stdin. Integration tests cover invalid plans, bounded correction,
attempt isolation, nested references, source authorization, terminal outcomes
and resource limits. The M1 registry and M2 retrieval API are unchanged.

| Scripted target | Computed result | Executed calls |
| --- | --- | --- |
| Win $1 net | 1/3 | Uniform probability |
| Lose the stake | 2/3 | Uniform probability, complement |
| Expected net gain | −1/3 dollar | Two uniform probabilities, expectation |
| Variance of net gain | 8/9 dollar² | Two uniform probabilities, variance |

The biased-die fixture requests face probabilities. The README contains exact
demo commands. Scripted results demonstrate orchestration and exact arithmetic.
Course notes remain provisional. M4 can implement the provider protocol and
measure local inference, grounding, schema compliance and latency. No inference
performance or natural-language accuracy has been measured in M3.

The four named CLI demos go through the same question-based retrieval as
stdin. Each links a passage about the bet to the retrieved net-gain note.
The calculation trace retains the registry version and the origin of each
nested reference, including when resolved arguments are hidden. When retrieval
omits a required demo concept or tool, the mock abstains.

### Offline verification of the M3 checkout

The nine integration tests in `tests/test_agent_trace.py` passed with
Python 3.11.11. They exercise all 14 registry signatures, correction after
partial execution, reference paths, rational masses beyond binary64 precision,
modeling citations, partial retrieval, provider timeout and CLI entry points.
They can run with either pytest or the standard library:

```sh
PYTHONPATH=src python3.11 -m unittest discover -s tests -p test_agent_trace.py
```

Direct API checks also passed for 13 terminal or invalid-response cases, nine
resource limits and a deliberately incorrect registry result. Flake8 7.3.0
with the project plugins and Ruff passed. The available offline interpreter
lacked pytest and mypy. Full regression and strict type-check sign-off remain
pending in the locked development environment:

```sh
uv run --locked --offline pytest
make lint-strict
```

## Phase A integration

An isolated check of the starting commit passed 188 pytest tests, 22 subtests,
strict mypy and Flake8 in the restored uv environment. This verifies the M3
mock slice and the existing M0–M2 implementation. Course-source verification
still depends on obtaining authorized course material.

The real-provider path now uses the existing plan protocol over Chat
Completions. Local and remote profiles share validation and execution.
The interactive CLI accepts independent questions and preserves citations in
both compact output and trace mode.

Final verification on Python 3.11.15 with the locked dependencies passed
203 pytest tests and 22 subtests, strict mypy, Flake8 and Ruff. The wheel
includes the editable default prompt as package data. Scripted CLI examples
returned 1/3 for a win, 2/3 for a loss, −1/3 for expectation, 8/9 for
variance, 56 combinations and 336 arrangements. The biased-die script
requested clarification and the normal-density script abstained.

Local and remote Chat Completions were exercised with simulated responses.
No authorized running model endpoint was available for a live smoke test.
M4 model quality, schema behavior on actual servers, CPU latency and memory
remain unmeasured. The interactive part of M6 is implemented and awaits
live endpoint verification. Batch execution and scientific evaluation
remain future milestones.

## Phase B mathematical coverage

The Phase A working tree passed 203 tests, 22 subtests, strict mypy and Flake8
before Phase B changes. Both HTTP profiles remain covered with simulated
responses. No authorized endpoint was available for a live test.

M5 now exposes 60 mathematical functions through the registry and public
facade. The 61 concept notes are all provisional, including one modeling
note on net gain. The coverage matrix lists the implementation, tests,
exercises and gaps by chapter. No original course document was available in
the checkout. [Coverage matrix](course-coverage.md)

The extended retrieval development set contains 28 bilingual questions.
Macro source recall was 94.64% at k=1 and 100% at k=4 with the default
1,600-unit context budget. At k=1, each of the two die questions and the
two-step counting/probability urn question missed its second required source.
Both repeated-letter questions retrieved the multiset concept at rank one.
These are retrieval measurements on authored development questions.

The 14 development exercises include exact and approximate results, a
clarification for contradictory sampling statements and abstention on joint
covariance. An exercise supplies its scripted plan so this checks the
pipeline and reference results. The actual model’s interpretation remains
unmeasured. The locked offline verification passed 317 tests, 68 subtests,
strict mypy, Flake8 and Ruff.

## Phase C implementation checkpoint

The incoming Phase B tree passed 317 tests and 68 subtests, strict mypy,
Flake8 and Ruff. The registry still has 60 tools. The 61 notes remain
provisional and now live in the supplementary directory. The corpus
supports recursive course and exercise ingestion and fingerprints edits.
No original professor material was present for reconciliation.

The provider diagnostic ran successfully for the offline mock. The local
profile could not connect to its configured endpoint. No alternate real
endpoint or authorized local model was available. Model prediction, schema
support on the actual server, token throughput and remote cost remain
unverified.

The initial Phase C development retrieval check found the union question
missed at k=4. A general bilingual alias for "at least one of" resolved the
miss. All seven source-annotated development cases now have their required
sources in the default top four. Held-out cases were used for split and
provenance audits. No real-model benchmark was run.

The paired evaluator, deterministic scoring, split audit, checkpoint and
report generation are covered by tests using simulated responses. The
Kaggle staging test builds a private job and checks the package contents
offline. Actual submission, GPU execution and verified download await an
authorized account and attached runtime assets.

The terminal now has the ALEA ASCII wordmark, configurable color and
plain-text fallback. The repository includes an original SVG mark and French
soutenance documentation with a tested mock demonstration.

Final offline verification passed 324 pytest tests and 68 subtests, strict
mypy, Flake8, Ruff and the Git diff check. Coverage reports 61 indexed
concept IDs and all 60 tools. Both benchmark split audits passed. They
contain 9 development and 10 held-out cases. The 28-query Phase B retrieval
check still reports 100% macro source recall at k=4. Simulated responses and
the Kaggle preparation test are infrastructure checks.

## Stage 01 — independent resources

The audited baseline coupled executable tool candidates to retrieved concepts:
retrieval only exposed tools referenced by matched notes, plan validation used
that subset as its allowlist, every step required a cited source, and `solve`
returned before provider inference when retrieval had no hits. The corpus loader
also rejected empty directories. These constraints made A (LLM only), B (LLM +
RAG) and C (LLM + tools) incomplete as runtime resource configurations.

The run API now takes an immutable selected tool catalog and independent
knowledge controls. The catalog remains the authority for dispatch. Candidate
tools are ranked from their registered metadata, with related retrieved
concepts adding a relevance signal. Step sources are optional; supplied
citations and modeling grounding still have to validate against actual
retrieval. Empty and missing directory corpora are valid, and no-RAG runs skip
corpus loading. A decorator plus trusted-module discovery supports adding and
removing independently defined authorized functions without editing the
orchestrator. Existing 60 registry tools and public `alea.tools` API remain.

`solve` and `interactive` share `--no-rag`, `--no-tools`, repeatable
`--exclude-tool`, repeatable `--exclude-source`, and `--policy`. The new
`inspect` command reports actual tool and source inventory. Verified policy
allows cited theoretical direct answers with no uncomputed numeric claims;
experimental policy allows direct model prose but marks it computationally
unverified. Neither policy proves semantic interpretation. The `MockProvider`
is still limited to scripts or injected response fixtures and is not a genuine
language-understanding evaluation.

The previous mandatory-source assertions were revised because they encoded the
superseded architecture. Offline tests now exercise all four populated/empty
resource combinations, source-free exact execution, dynamic tool discovery and
removal, knowledge file add/remove and fingerprint changes, empty/missing
directories, direct-answer policies, citations, clarifications and abstention.
Final Stage 01 checks: 343 tests passed, 68 subtests passed, strict mypy passed
for 46 Python files, Flake8 passed, Ruff passed, and `git diff --check` passed.
These results verify code paths with authored/mocked responses, not genuine
LLM behavior.

## Stage 02.1 — reference curriculum and coverage audit

The [provisional curriculum v0.1.0](reference-curriculum.json) captures 59
concepts across four chapters. The [coverage report](curriculum-audit.md)
maps them to the existing RAG IDs, authorized math functions and tests.
It records 49 complete, seven partial, one missing and two theoretical
concepts. The percentage of complete concepts is 83.1% for this inventory.
The six supporting arithmetic entries are outside the denominator.

No official ENSA material or exact Ifzarne reference edition was available.
Chapter and page reconciliation and official syllabus coverage remain open.
The audit records graph data requirements by concept. Stage 01 behavior and
resources are preserved.

Verification used the locked Python 3.11.15 environment. The full suite
passed (343 tests and 68 subtests), as did strict mypy (46 files), Flake8,
Ruff and `git diff --check`. The offline `inspect` and `coverage` commands
reported 60 authorized tools and 61 provisional knowledge chunks. A local
integrity check validated curriculum IDs, source and tool links, test
references, graphical requirement IDs and the acyclic dependency graph.
The existing retrieval check returned recall@4 of 1.0 across 28 development
queries. This measures source retrieval on authored queries.

## Stage 02.2 — reference evaluation dataset

The [v1.0.0 reference dataset](../data/evaluation/reference-v1/README.md) maps
204 primary exercises to all 59 provisional concepts. It contains 56
primary families, eight linked paraphrases and 16 challenge cases in
separate families. Development has 134 records (122 primary) and held-out
has 94 (82 primary). The Stage 02.1 inventory passed reconciliation checks.
Official source verification awaits the course materials.

Question and key streams are stored separately outside retrieval. Each key
has an independent derivation or rubric. Numerical keys are replayed using
test-only exact arithmetic and standard-library formulas. Additional checks
enumerate small sample spaces and integrate a Gaussian density independently.
The frozen manifest pins the curriculum and data file hashes.

The reference data, integrity tests and documentation preserve Stage 01
resource independence. The legacy evaluator's two offline split audits
still pass. No reference inference experiment has been run. The held-out
split is repository-visible and the annotations await external review.

Final checks passed in the locked Python 3.11.15 environment. The full
pytest suite reported 350 tests and 68 subtests. Strict mypy checked 48
files, and Flake8, Ruff and `git diff --check` passed.

## Stage 03 — mathematical solution contract 1.0

The solver projects its actual attempts, resources and results into a typed
mathematical record through `Answer.solution()`. CLI JSON includes this record
under `solution`. The schema, codec, example and status mapping are documented
in the [solution contract](solution-contract.md). Final values preserve exact
fractions and distinguish approximations and model-generated prose. The
contract supports declarative mathematical graph data and reserves a versioned
extension point for uncertainty.

Offline verification passed 378 tests and 68 subtests, including deterministic
A/B/C/D runs, partial execution, untrusted response rejection, source-free
calculation, numerical boundaries, graph validation, wire round trips and the
published schema. Strict mypy passed on 51 files. Flake8, Ruff and
`git diff --check` passed. The CLI die demo produced a checked probability of
1/3 in both the text and JSON views. Course interpretation remains unverified.

## Stage 04.1 — combinatorial mathematics

Combinatorics coverage rose from 10/11 to 11/11 concepts in the provisional
reference curriculum. Python callers can obtain formal binomial terms.
The discovered `binomial_evaluate` tool evaluates signed rational inputs
exactly, using bounded exponentiation by squaring. Stars and bars now
applies the configured input bound to the original inputs. The live
registry contains 61 authorized tools and the corpus contains 61 concepts.
[Updated coverage audit](curriculum-audit.md)

The full suite passed 398 tests and 69 subtests. Strict mypy checked 51
files. Flake8, Ruff and `git diff --check` passed. Independent enumeration
and Pascal recurrence checks validate the binomial additions. A mock
plan composed the discovered evaluator with factorial and round-tripped
the exact fraction through the Stage 03 contract without RAG.

## Stage 04.2 — events and conditional probability

Events and conditioning coverage rose from 11/14 to 14/14 in the provisional
curriculum. Ten discovered tools add explicit set operations, finite
weighted probabilities, verified partition membership, finite independence
tests and validated probability trees. The default registry contains 71
authorized tools. Two notes explain explicit spaces and event operations.
The revised explanations distinguish disjointness, pairwise and mutual
independence, conditional branch weights and joint path probabilities.
[Updated audit](curriculum-audit.md)

The full offline suite passed 440 tests and 79 subtests. Strict mypy
checked 54 files. Flake8, Ruff and `git diff --check` passed. The new
tests compare set and probability operations with finite enumeration,
distinguish pairwise and mutual independence, reject invalid partitions
and trees, and round-trip exact probabilities and sets through mock plans
with RAG disabled.

## Stage 04.3 — discrete random variables and probability laws

Discrete chapter coverage rose from 15/18 to 17/18 concepts. Net gain
remains a modeling concept with supporting arithmetic. Five tools add
finite-law induction, affine transformation, centered moments and
Poisson CDF and survival. The live registry contains 76 authorized tools.
The [coverage audit](curriculum-audit.md) records domain conventions and
the available computations for each discrete law.

The finite-law tools reuse normalized outcome masses and preserve zero-mass
image points. They compose through existing finite-law functions and
serialize through the Stage 03 distribution variant. Poisson tails use
binary64 with a bounded series remainder and an explicit resource error
for a direct tail below range.

The full offline suite passed 465 tests and 84 subtests. Strict mypy checked
55 files. Flake8, Ruff and `git diff --check` passed. Independent checks used
finite enumeration and high-precision Decimal sums. A mock plan with RAG
disabled composed induction, an affine law and a centered moment, then
round-tripped the exact result and distribution through the v1.0 codec.

## Stage 04.4 — continuous random variables and probability laws

Continuous coverage rose from 13/16 to 16/16 in the bounded reference
scope. Overall coverage is 58/59. The remaining net-gain concept is
theoretical. Twelve discovered tools add exact piecewise Bernstein
density operations, direct survival, named quantiles and normal
standardization. The live registry contains 88 authorized tools.
The [coverage audit](curriculum-audit.md) documents supported families,
endpoint conventions, resource bounds and floating-point limitations.

The full offline suite passed 490 tests and 96 subtests. Strict mypy checked
57 files. Flake8, Ruff and `git diff --check` passed. Polynomial
antiderivatives and independent midpoint integration checked the new
calculations. A mock run with RAG disabled composed normalization and
integration, and a second composed standardization and survival.
Both round-tripped through the v1.0 codec.

## Stage 04.5 — mathematical composition and semantic validation

Added typed tuple projections, explicit approximation bridges and model
conditions to the plan parser and provider schema. The execution path still
uses the authorized registry and tracks approximation provenance. Typed
conditions and direct quantity checks reject detectable inconsistencies
without requiring the knowledge corpus. The canonical solution schema
remains v1.0.

Composed tests cover hypergeometric counting, tree paths and Bayes, induced
and transformed laws, net gain, piecewise density queries and normal
quantile round trips. The discrete chapter now has 18/18 computationally
supported concepts, bringing provisional mathematical coverage to 59/59.
Net-gain modeling is tested with supplied structures. The registry count
remains 88. [Coverage audit](curriculum-audit.md)

Full offline verification passed 512 tests and 96 subtests. Strict mypy
checked 59 files. Flake8, Ruff and `git diff --check` passed. The existing
four resource configurations and simulated HTTP request budgets passed.
The Stage 04 mathematical foundation is ready for Stage 05 development.
These results are deterministic execution evidence.

## Stage 05 — deterministic mathematical visualization

Added headless PNG and SVG export for the v1.0 graph types. Finite laws
produce PMFs and right-continuous CDFs. Checked rooted-tree records
preserve conditional and joint weights and the selected leaves.
Continuous sampling is explicit and limited to the stored authorization
list. Existing solutions can be rendered offline. The live registry
still has 88 authorized tools and the solution schema remains v1.0.
[Visualization guide](visualization.md)

Verification passed 518 tests and 96 subtests with the visualization
extra installed. Strict mypy checked 62 files. Flake8, Ruff,
`git diff --check` and the offline lock check passed. All graph kinds
exported to PNG and SVG, and duplicate exports matched byte for byte
within the locked environment. The mock normal demo produced a finite
window with approximate omitted mass of 0.000063342.

## Stage 06.1–06.2 — offline reasoning foundations and reference evaluator

Implemented exact probability utilities, stable log normalization,
reference-v1 runner integration, scalar scoring with explicit exclusions,
and development-only grouped folds. Both release splits were audited
offline. Stage 06.3–06.6 remain planned. See
[Stage 06 probabilistic reasoning](probabilistic-reasoning.md).
