# ALEA technical and architectural audit

Historical audit. See [current architecture](architecture.md) for the public
entry points, gateway and evaluation laboratory.

## Executive finding and scope

ALEA is an ENSA Khouribga academic probability application. This audit uses
the clarified objectives: solve probability exercises, study probability-based
uncertainty and decisions within the pipeline, and measure the system's
reliability statistically. A fixed four-chapter taxonomy with optional tools
and knowledge is sufficient. General-purpose mathematics, universal plugin
loading, and automatic model switching are outside the immediate objective.

The checkout has a tested calculation and authored-plan path, but it does not
yet meet the functional skeleton contract. Missing knowledge blocks the planner,
the tool catalog is tightly coupled to retrieved notes, and solve does not write
a versioned solution file. There is no empirically validated correctness
estimator or real-model accuracy evidence.

Git HEAD is `7bb0f03373cde53e7b058035bb7e6df3528e5f54`. The starting working
tree contained 23 modified paths, one type change (the course symlink), and
38 untracked files using `git status --porcelain=v1 -uall`, including the
previous audit. HEAD alone does not describe the tested code. Only this report
was replaced. No dependencies, models, or remote experiments were installed
or launched.

## 1. Repository inventory

Line counts are physical lines including blanks and comments, measured before
this report. There are **31 application Python files, 5,179 lines**. The two
batch Python files add **427 lines**. **11 test files contain 1,855 lines**,
for **44 Python files** overall. The ten specification and documentation
Markdown files contain **1,635 lines**, excluding the course corpus, this
report, and configuration.

```text
.
├── AGENTS.md, README.md, Makefile, pyproject.toml, uv.lock
├── .env.example, .gitignore
├── assets/{logo.svg,logo-mono.svg}
├── config/{default.toml,vocabulary.toml}
│   └── profiles/{local,mock,remote}.toml
├── data/evaluation/
│   ├── benchmark-dev.jsonl, benchmark-test.jsonl
│   └── exercises-dev.jsonl, retrieval-dev.jsonl
├── docs/
│   ├── architecture-audit.md, benchmark.md, branding.md, course-coverage.md
│   ├── decisions.md, kaggle.md, knowledge.md, phase-history.md
│   └── soutenance/README.md
├── knowledge/
│   ├── course/.gitkeep, exercises/.gitkeep, sources/.gitkeep
│   ├── supplementary/cours.md
│   └── cours.md -> supplementary/cours.md
├── remote/kaggle/entrypoint.py
├── scripts/kaggle_batch.py
├── src/alea/
│   ├── __init__.py, __main__.py, py.typed
│   ├── cli.py, config.py, diagnostics.py, registry.py
│   ├── settings.py, terminal.py, tools.py
│   ├── agent/{__init__,http_provider,plans,provider,render,schema}.py
│   ├── evaluation/{__init__,dataset,run,scoring}.py
│   ├── mathematics/
│   │   ├── __init__.py, arithmetic.py, combinatorics.py, continuous.py
│   │   └── discrete.py, events.py, probability.py, validation.py
│   ├── prompts/{answer,plan}.txt
│   └── retrieval/{__init__,corpus,evaluate,vocabulary}.py
└── tests/
    ├── test_agent.py, test_agent_trace.py, test_combinatorics.py
    ├── test_config.py, test_exercises_dev.py, test_inference.py
    ├── test_math_m5.py, test_phase_c.py, test_probability.py
    └── test_registry.py, test_retrieval.py
```

| Module | Responsibility and interfaces | Dependencies, use and maturity |
| --- | --- | --- |
| `alea/__main__.py`, package markers | Module entry point, package initialization and typing marker | Delegates to CLI. Active and generic infrastructure. |
| `cli.py` | `main(argv)`, argument and stdin routing, output, exit codes | Config, retrieval, agent, renderer, diagnostics and terminal. Active, usable, probability-facing text. |
| `settings.py`, `config.py` | Frozen settings groups, enums and `load_settings()` | Standard-library TOML, paths, environment and dataclasses. Active and mostly reusable. Model/artifact, evaluation and remote settings mix client, server and experiment concerns. |
| `terminal.py` | `banner(settings)`, `prompt(settings)` | Theme and stream settings. Active presentation, bilingual. Independent of mathematics. |
| `tools.py` | Public facade and `__all__` | Imports mathematical functions and registry. Active, manual export surface. |
| `registry.py` | `Tool`, `Example`, `TOOL_REGISTRY`, `Tool.call`, signature metadata | Explicit imports of mathematical modules and 60 declarations. Active, mixed generic mechanism and probability content. Partial for dynamic discovery. |
| `mathematics/validation.py` | Exact values, numeric and sequence limits, `MathLimitError` | Fraction and math settings. Active. Generic numeric subset plus probability range helper. |
| `mathematics/arithmetic.py`, `combinatorics.py` | Rational operations, finite counts, factorial, multinomial and binomial coefficients | Shared math limits and standard library. Active and broadly reusable. |
| `mathematics/events.py`, `probability.py` | Event algebra, partitions, Bayes, tree paths, finite laws and moments | Exact validation and arithmetic. Active and probability-specific. |
| `mathematics/discrete.py`, `continuous.py` | PMFs, selected interval/CDF calculations and continuous densities/moments | Fractions, recurrence and standard-library transcendental math. Active and probability-specific. |
| `retrieval/corpus.py` | `Concept`, `parse_markdown()`, `load_corpus()` | Filesystem, regex and SHA-256. Active Markdown ingestion with a project-specific schema. |
| `retrieval/vocabulary.py` | `Vocabulary.tokens()` | TOML aliases, Unicode folding and hardcoded French die normalization. Active, partly domain-specific. |
| `retrieval/__init__.py` | `retrieve()`, `coverage()`, `evidence()`, `Hit`, `Candidate`, `RetrievalResult` | Corpus, vocabulary, central registry. Active BM25 with coupled candidate ranking. Metadata-only option used by evaluation. |
| `retrieval/evaluate.py` | Source recall over the annotated retrieval dataset | Config and retrieval. Active offline development diagnostic. |
| `agent/provider.py` | `Provider.generate(Request) -> str`, `MockProvider`, fixture questions | Retrieval data and registry. Useful small protocol, but contract and demos share a module. Fixture implementations are probability-specific. |
| `agent/http_provider.py` | `ChatProvider.generate()`, `complete()`, `list_models()`, `InferenceCall` | HTTP, configuration, prompt resources and schemas. Active implementation exercised with simulated responses. Live compatibility unverified. |
| `agent/schema.py`, `agent/plans.py` | Constrained-generation schema, strict parser, typed plan/stop, reference validation and resolution | Registry, retrieval and limited argument algebra. Active. Two interpretations of Python annotations must stay in sync. |
| `agent/__init__.py` | `solve()`, `Answer`, `Calculation`, `Citation`, execution and verification | Retrieval, providers, registry, parser and configured limits. Active. Generic ordered execution with probability-specific checks and mandatory evidence. |
| `agent/render.py` | `render(answer, structured, language, trace)` | Agent dataclasses, Decimal and Fraction. Active. JSON and bilingual text share a function. Presentations do not share a versioned artifact. |
| `diagnostics.py` | `diagnose(settings)` | HTTP model listing and dice-solving fixture. Active diagnostics. The fixture assumes the probability catalog and corpus. |
| `evaluation/{dataset,scoring,run}.py` | Case loading/split checks, mathematical scoring, A–E prediction, metrics, manifests and reports | Retrieval, provider, solver, renderer and standard library. Active in simulated tests; real evaluation is experimental. |
| `scripts/kaggle_batch.py`, `remote/kaggle/entrypoint.py` | Prepare/submit/status/fetch and finite remote runner | Official CLI, staged local artifacts, subprocess and evaluator. Packaging tested offline. Remote execution unverified. Outside the interactive critical path. |

`plan.txt` is the probability planner prompt. `answer.txt` is used by direct
evaluation modes A and B. `embedding_model` is a reserved setting without an
embedding implementation. `remote.max_cost_usd` is configuration metadata,
not an enforced ceiling. The `cours.md` symlink is compatibility infrastructure,
not a second indexed source.

## 2. Actual stdin-to-result workflow

1. The installed `alea` entry point calls `alea.cli.main`. So does
   `python -m alea`. A TTY defaults to interactive operation. A pipe defaults
   to one bounded read to EOF. Explicit interactive mode reads one question
   per line, supports `/quit`, and has no conversational memory.
2. `load_settings` merges defaults, base TOML, the selected optional profile,
   `ALEA_SECTION__KEY` overrides and explicit CLI overrides. It validates
   enums, paths, numeric ranges and URLs. Default mock operation requires no
   model credentials. `check-config` checks settings, not provider health.
3. Importing `registry.py` imports known math modules and constructs an
   immutable mapping from `_entries`. There is no startup scanning for tools.
4. `solve(question, settings, provider=None, *, context=None)` constructs the
   chosen provider, checks length and emptiness, and calls `retrieve` unless
   given a context. `load_corpus` discovers Markdown and parses the entire
   configured corpus. A malformed or empty corpus raises before planning.
5. Retrieval tokenizes the question, normalizes bilingual aliases, optionally
   detects repeated letters and ranks notes with BM25, title weight and a
   verified-source bonus. Tools are found by matching a retained note ID
   against declared `Tool.source_ids`. Top-k, candidate and context-unit limits
   bound the context. A no-match result short-circuits without asking a model.
6. Interpretation is delegated to the provider. There is no separate semantic
   analyzer. The HTTP provider reads the system prompt, sends the question,
   language, step limit, tool signatures and retrieved excerpts, and can
   include bounded previous output and correction feedback. The mock matches
   exact fixture strings or replays an injected response.
7. `ChatProvider.complete` posts to Chat Completions. The provider is asked
   for a plan rather than a final number. In schema mode the adapter requests
   a single `plan` wrapper with an allowlisted plan schema. It unwraps the
   content before passing it to the independent local parser.
8. `parse` accepts `ready` plans or typed terminal proposals
   `needs_clarification` and `unsupported`. It rejects duplicate JSON keys,
   wrong fields, unavailable tools and source links, incompatible or forward
   references, malformed exact literals, excess depth and excess steps. A
   grounding span must appear verbatim in the question.
9. `_execute` resolves references from a fresh per-attempt result map,
   preserving Fractions, then calls the allowlisted function with configured
   math limits. `_verify` checks return type and bounds, plus specific
   invariants. For example it independently checks the complement identity.
   Results, resolved arguments, formula and reference paths are recorded.
10. Structural and mathematical errors feed bounded corrections. By default
   there are at most three proposal attempts and ten cumulative tool calls.
   Backend errors and resource failures terminate. Failed-attempt calls
   remain in the trace. A setting can require confirmation of declared
   assumptions. It does not verify that omitted assumptions are justified.
11. `solve` selects the declared answer reference and returns `Answer`.
   `render` produces text or JSON. The CLI prints it and chooses an exit code.
   There is no independent solution-file persistence or visualization stage.

```mermaid
flowchart TD
    A[stdin or positional question] --> B[cli.main and load_settings]
    B --> C[agent.solve]
    C --> D[load_corpus plus BM25 retrieve]
    R[Imported central Tool registry] --> D
    D -->|no hit or invalid corpus| X[Terminal outcome or CLI error]
    D -->|hits and linked candidates| E[MockProvider or ChatProvider]
    E --> F[Plan parser and allowlist]
    F -->|clarification or unsupported| G[Answer]
    F -->|valid ordered plan| H[Resolve refs and Tool.call]
    H --> I[Verify and trace]
    I --> G
    F -->|recoverable validation failure| E
    H -->|recoverable domain failure| E
    G --> J[render text or JSON to stdout]
```

## 3. Tools and extensibility

The public facade exposes **60 mathematical functions** and the registry
contains **60 tools**. The registry contract includes a Python callable,
description, formula, applicability, bounds, source IDs, example, version
and result kind. `Tool.parameter_schema` derives parameters using
`inspect.signature` and excludes the reserved keyword-only `limits`.
`Tool.return_type` reads the annotation. Descriptions and argument schema
types come from explicit metadata and annotations. Docstrings are not parsed
and parameter descriptions do not automatically appear in JSON Schema.
There are no decorators, configurable plugin directories, recursive discovery,
registration entry points or automatic authorization.

The wire/execution types are deliberately limited. Inputs include exact
integers, booleans for boolean parameters, Fraction objects, supported sequences
and tuples, and references. The actual `Result` alias is
`bool | int | Fraction | float | tuple[int, ...]`. The verifier understands
the current annotation shapes, and the renderer special-cases Fraction into
integer numerator and denominator. Arbitrary objects, mappings, symbolic
expressions, nested return records, unit-bearing values and complex numbers
are outside the result contract. A computed float is not an acceptable
argument to an exact-rational tool merely because it is numeric. References
select whole prior results, not record fields or arbitrary expressions.

As a boundary test of the method, to add a non-probability tool today, for example
`gcd(a: int, b: int, *, limits: MathSettings = DEFAULT_LIMITS) -> int`:

1. Author a trusted function under `src/alea/mathematics/` with a docstring,
   explicit runtime domain checks and count/bit limits. Return an integer
   compatible with the existing verifier. Exact function and parameters are
   part of the contract.
2. Import the module/function in `registry.py` and add one `_entry` with
   description, mathematical definition, applicability, bounds, source ID
   and independently checked example such as `gcd(84, 30) = 6`.
3. Export the function from `tools.py` and add it to `__all__`. Add a formatted
   note such as `NUM-GCD-001` so retrieval can authorize the tool, and ensure
   the default-registry source test points at or includes that note.
4. Test direct results, registry metadata, retrieval by concept terms, valid
   and invalid plans, and exact multi-step output. A custom type would require
   coordinated parser, schema, verifier and serializer changes.

No example function was added during this audit. A developer can remove a
tool with coordinated cleanup. Deleting the underlying function or module
can break imports. Deleting only the registry entry can break public export
contracts, known demos or benchmark annotations, depending on the entry.
An explicit allowlist is worth keeping. Dynamic discovery should operate only
on trusted, explicitly selected modules or descriptors. Importing Python can
execute arbitrary module initialization even if the resulting functions are
never called.

## 4. Corpus and retrieval

The default `rag.course_path` is the `knowledge` directory. The indexed corpus
is **one document**, `supplementary/cours.md`, with **61 notes/concept IDs**,
**61 provisional**, **zero verified**. `course/` and `exercises/` contain
placeholders, and no professor source was available in this checkout.
`knowledge/cours.md` is a compatibility link. Recursive discovery skips
symlink files and excludes paths under `sources/`. An explicitly configured
Markdown file can also be read. PDFs, slides and arbitrary text have no
converter. The benchmark and retrieval JSONL datasets live outside the index.

Chunks are whole level-two sections headed `## STABLE-ID — Title`. Fenced
code is considered when locating delimiters. A level-two heading without this
pattern is an error. The loader expects contiguous metadata at the top,
including `Source`, `Verification`, and `Applicability`. Verified sections
must provide `Document` and `Page`. These fields record provenance supplied by
the author. They do not authenticate the document. `Formula`, `Related` and
`Tools` are supplemental metadata. Execution association comes from the
registry, not the Markdown `Tools` line. Related IDs are not graph-expanded
into retrieval context.

Lexical BM25 ranks the corpus using configured normalization, stop words and
longest matching TOML aliases. The system has a French die term rewrite and
a repeated-letter query heuristic, so the lexical layer is not domain-neutral
in its current composition. Relevant verified notes get a multiplicative
bonus. Selection then consumes a joint budget of whole note and candidate
records. The budget is a deterministic estimate, not model tokenization.
No embeddings or persistent index are used. Every query re-reads the notes,
rebuilds the index and hashes ordered relative paths and exact bytes. There
is no stale cache to invalidate. The fingerprint does not itself include
the vocabulary, config or tool source code.

To add knowledge, create a UTF-8 Markdown file in a configured directory,
choose globally unique IDs, follow the heading/metadata contract, include
definitions and examples, and inspect `alea retrieve` and `alea coverage`.
Use the same existing stable ID when replacing the old section, rather than
leaving both copies. A source can be added without changing code for retrieval.
Using it to authorize a tool requires an existing linked source ID or a
registry metadata change. Removing a source affects the tools reachable
through it and can invalidate benchmark annotations. An empty or
concept-free corpus is an error.

A theoretical question can retrieve notes and can elicit clarification or
abstention, but the live solver has no successful evidence-only outcome.
A ready plan must have steps and select an executed result. Evaluation mode B
can ask for a direct numerical answer with RAG. That is a benchmark baseline,
not a knowledge-only production route. Mode C ranks registry metadata without
sending course excerpts, but still starts from concepts in the corpus that
have tool mappings.

## 5. Providers and first real run

| Backend | Implementation | Evidence |
| --- | --- | --- |
| `mock` | Exact-string demos and injected responses | Offline CLI and plan integrations passed. No natural-language inference. |
| `local_llama` | Shared HTTP adapter, loopback and llama.cpp template options | Simulated HTTP tests passed. The built-in local profile points to `http://127.0.0.1:8080/v1`, alias `Qwen3-0.6B`, advertised Q4_K_M and schema mode. Audit diagnostic returned `backend_unavailable`, with model listing unavailable and no served model. |
| `openai_compatible` | Shared Chat Completions adapter with remote network and billing gates | Simulated HTTP tests passed. Shipped remote profile has no ID or endpoint configured. No authorized remote inference was established. |

**No genuine model or provider was verified.** The local model ID names a
candidate alias, not a loaded model. The protocol is small and useful for
testing. There is no architectural need to support further protocols or
universal model compatibility for the skeleton. One pinned llama.cpp build,
small GGUF and prompt variant would be a better first validation target.

Options include provider, served ID, revision, artifact, quantization,
endpoint, credential environment-variable name, context-window setting,
output-token and byte limits, temperature, optional seed, thinking option,
request timeout, prompt path, threads, GPU layers and structured-output
mode. Artifact, quantization, threads and GPU layers do not launch or
reconfigure a server from the normal client. Prompt override by profile
permits model-specific tuning. `text` uses prompt instructions,
`json_object` requests JSON, and `json_schema` actually sends a strict
`response_format` request with dynamically generated tool alternatives.
There is no local grammar decoder or proven compliance by an actual server.
The independent parser remains mandatory. Request-size, response-size,
time, note and output limits exist. Actual context tokenization and model
fit remain server concerns.

The adapter bounds responses, treats truncated content as a plan error,
checks the envelope, and maps transport/authentication failures to provider
errors. Invalid generated plans can be corrected within the agent budgets.
It does not silently downgrade format, switch model, or invoke mock on failure.
The diagnostic field `live: true` means a real adapter was selected. It did
not mean inference succeeded in the observed run.

First genuine experiment, once an authorized local GGUF and compatible
llama.cpp build are installed:

```sh
llama-server --model /absolute/path/to/approved-model.gguf --alias Qwen3-0.6B \
  --host 127.0.0.1 --port 8080 --ctx-size 4096 --threads 4 --gpu-layers 0
uv run --locked --offline alea diagnose --profile local --format json
printf '%s\n' 'Un dé équilibré est lancé. Quelle est la probabilité de faire 2 ou 3 ?' |
  uv run --locked --offline alea solve --profile local --format json
```

Use the actual alias in `model.id`, and pin the artifact hash and server
version for repeatability. A CPU build needs compatible hardware and enough
RAM for GGUF, context and inference buffers. The independently calculated
answer to the smoke question is `1/3`. Keep the trace and note observed format
behavior and latency. For an authorized nonbillable HTTPS endpoint, set
`model.id`, `model.base_url`, `model.billable=false`, and
`remote.allow_network=true` with the remote profile. Supply its key outside
the repository through the configured environment variable. For an approved
billable endpoint use the explicit paid-request permission. No such endpoint
was called in the audit.

## 6. Reasoning support and actual result format

| Capability | Evidence and limitation |
| --- | --- |
| Single-step, multi-step, nested args, previous results | Real deterministic executor supports these. Development plans and the CLI mock exercise them. Backward references and type checks are enforced. |
| Dynamic tool selection | Runtime ranking among linked registry tools is implemented. Discovery and authorization remain static. Plan choice by a genuine LLM is unverified. |
| Assumptions, missing information and scope | Plan can supply textual assumptions. Provider can propose clarification or abstention. Empty input, no match and several hard limits have deterministic outcomes. Recognizing mathematical ambiguity independently is generally not implemented. |
| Structure and numeric verification | Strong supported type, field, allowlist and domain checks. Some probability results get dedicated invariants. Mathematical interpretation is always reported unverified. |
| Knowledge-only and tool-only | No successful knowledge-only response in `solve`. Normal tool authorization requires retrieved concept mappings. Combined operation is demonstrated with authored plans. |
| Corrections | Correctable feedback exists and fresh intermediate state is used on each retry. This behavior is tested with scripted invalid/corrected responses, not with live-model learning or reasoning. |

`Answer` is a dataclass. `render(..., structured=True)` builds a dictionary
from it, encodes fractions, and writes JSON via stdout through the CLI.
Interactive JSON produces one record per answer. **Normal solve writes no
result file.** Consequently there is no output path setting, atomic publish
for solve, or explicit result schema version. Shell redirection is possible
but is not an application persistence contract. The atomic final JSON used by
the evaluation runner is an experiment report, not a versioned solution
artifact. `--no-trace` removes calculation trace and corrections.
`agent.detailed_trace=false` hides resolved arguments even when trace is
enabled.

Observed JSON excerpt from a piped `alea solve --format json` on the exact
scripted loss question. Fields omitted here appeared in the application
output. The values and field names below are from that output.

```json
{
  "status": "solved",
  "provider": "mock",
  "model": "",
  "attempts": 1,
  "answer_ref": "loss",
  "result": {"numerator": 2, "denominator": 3},
  "decimal": "0.6666666667",
  "percentage": "66.66666667",
  "result_precision": "exact",
  "scripted": true,
  "verification": {"calculation": "passed", "interpretation": "unverified"}
}
```

The actual trace recorded the version-1 `uniform_probability` call with
`{"favorable":2,"total":6}`, then version-1 `complement_probability`
with `{"p":{"numerator":1,"denominator":3}}` and dependency
`{"/p":"win"}` (decoded key `/p`). The first call cited `PROB-UNIFORM-001`
and the second `PROB-COMPLEMENT-001`. The modeling source was
`RV-NET-GAIN-001` with evidence “perdre si 5 et 6 gagnent”. All were provisional.

The full successful trace plus the same tool implementations is sufficient
to replay this calculation. It does not include source excerpts, actual
model metadata such as served revision and inference settings, complete
mathematical entities, or derivations beyond formulas, arguments and results.
The free-text target, units and assumptions are optional. Future consumers
can draw a limited dependency graph from step IDs and references. Probability
trees, event diagrams and symbolic graphs need typed entities and
relationships. For any independent consumer, the near-term missing piece is
a documented versioned contract with complete trace, explicit exact versus
approximate value variants, outcome variants, and reproducibility identifiers.

## 7. Tests and measured reliability

| Check | Audit result |
| --- | --- |
| Locked offline pytest | **324 passed, 68 subtests passed** |
| `make lint-strict` | Strict mypy passed on **44 Python files**. Flake8 passed. |
| Ruff and `git diff --check` | Passed |
| Registry and corpus | 60 tools, 61 concepts, one indexed file |
| Retrieval development set | **100% macro source recall at k=4**, 28 authored queries |
| Observed CLI mock | Piped two-step dice plan computed **2/3** exactly |
| Empty corpus probe | `ValueError: No concept headings…` before provider call |
| Zero-tool probe | Temporary in-process empty retrieval registry yielded zero candidates; default mock abstained for “variance” |
| Local real diagnostic | Failed to connect; no generated plan or model result |

Mathematical correctness is covered by the combinatorics, probability,
expanded math and registry tests, including identities, enumeration, exact
fractions and tails. Registry tests check the static catalog and source
references. Retrieval and Phase C tests cover Markdown discovery, verified
priority, fingerprint changes and lexical relevance. Agent tests cover plan
types, dependencies, domain failures, retries, limits and execution traces.
Authored development plans and mock demos exercise end-to-end orchestration
and serialization. Inference tests simulate HTTP status, timeouts, auth,
schema replies, usage and diagnostics. Phase C tests also exercise evaluation
reports, resume and local Kaggle staging.

The measured results establish arithmetic behavior, development recall and
authored-plan success. They do not measure interpretation of new natural
language by a real model. The 9-row benchmark development split and 10-row
held-out split are separate from the 14 authored execution exercises and
28 retrieval questions. Benchmark modes and split audits do not replace a
genuine evaluation run. Critical missing tests include isolated resource
registries, independent source/tool combinations, adding and removing trusted
plugins, a versioned result round trip, a pinned real model fixture, and
unexpected provider/schema combinations observed on that actual endpoint.

## 8. Extensibility matrix

| Scenario | Status | Evidence |
| --- | --- | --- |
| 1. Zero tools and zero sources | Unsupported | Empty corpus raises before planning. |
| 2. Zero tools and multiple sources | Partially supported | Corpus retrieval can work with no linked tools. A successful evidence-only solution is impossible in the production plan format. |
| 3. Multiple tools and zero sources | Unsupported | Pure Python direct calls work independently. The normal agent cannot authorize them without source hits. |
| 4. Multiple tools and multiple sources | Supported | Recursive source ingestion is tested; registered tools across notes are supported. Default checkout has one multi-note physical file. Real planning unverified. |
| 5. New function without core edits | Unsupported | Static imports, central entries and exports are required. |
| 6. New source without core edits | Supported | Well-formed Markdown in a configured directory is discovered automatically. A fresh ID does not independently authorize a tool. |
| 7. Remove a function | Partially supported | Coordinated registry/export changes work in principle. No optional runtime removal boundary. Deleting an imported module can break startup. |
| 8. Remove a source | Partially supported | Remaining files are reindexed. Removing the last concept fails, and removing a linked ID can leave a tool unreachable. |
| 9. Question outside probability | Partially supported | Arithmetic and combinatorics can execute outside probability with a properly linked authored plan. Domain-neutral natural-language solvability is unverified. |
| 10. Unsupported question | Supported | Observed nonsense query yielded `unsupported` with zero attempts; other support judgments depend on provider behavior. |
| 11. Ambiguous question | Partially supported | Observed biased-die script requested face probabilities. General ambiguity recognition remains unverified. |
| 12. Complex multi-step calculation | Supported | Ordered references, nested arguments and exact values are exercised with authored plans. Real plan generation remains unverified. |
| 13. Independent renderer | Partially supported | It can consume current stdout JSON or import the renderer. No stable versioned solution artifact. |
| 14. Switch model profile | Partially supported | Configuration and adapter branches tested with simulated responses; the real local diagnostic failed to connect. |

## 9. Architectural assessment

Preserve the pure math functions, immutable allowlist concept, exact-rational
representation, ordered reference semantics, error separation and small
provider protocol. They isolate calculation from sampling and are better
tested than any model behavior. Keep endpoint compatibility narrow.

The significant coupling is between **retrieval eligibility and execution
authorization**. `_tools` searches global registry source IDs. The parser
requires a retrieved source for each tool, and `solve` returns early on no
hit. A missing or weakly retrieved note can thus disable a correctly
installed math tool. Injecting `context` does not inject a registry. The
executor, schema builder, verifier and evidence selection still access global
registry state. Make both trusted resources explicit per run and consider
course citations separately from tool eligibility. Keep checks for citations
the provider actually claims.

The documentation requires care. AGENTS.md labels several implemented
interfaces as proposals, while older progress and decision sections describe
earlier handoffs. The recent progress chapter distinguishes offline checks
from live verification. The earlier version of this audit framed ALEA as
a cross-domain framework. That framing is superseded by the fixed probability
chapters and the two additional scientific objectives above. The runtime
package uses the Python 3.11+ standard library. uv and uv_build handle
environment/package building, pytest, mypy, Flake8 and Ruff are development
tools, and llama.cpp and the Kaggle CLI are external optional executables.

The registry repeats semantic content across explicit entries and notes.
The candidate selector scans the registry by source per concept, and BM25
reloads, tokenizes and rebuilds documents on every request. This is reasonable
for 61 notes but neither incremental nor measured at scale. Reusing an
immutable snapshot and a fingerprinted registry index would be justified once
resource boundaries are stable. Do not introduce a database or embeddings
for the current tests.

The schema builder and parser duplicate annotation interpretation. They
are both necessary as functions, but should share one normalized type
description so tool discovery fails early on unsupported signatures.
Provider instructions repeat tool metadata in the message, in the constrained
schema and sometimes in full excerpts. Measure the prompt on one actual
model before optimizing. JSON Schema restricts syntax; it cannot establish
meaning. The current runtime and call bounds are cooperative and do not
preempt an arbitrary Python function. Dynamic authorization must not be
confused with code sandboxing.

CLI and math are cleanly separated, but `render` combines serialization and
terminal presentation. Evaluation reparses rendered JSON to score results,
an avoidable round trip once a serializer is factored out. The benchmark
runner and Kaggle scripts already add significant code and configuration
surface despite no live results. Preserve them, but defer expanding them.
Several docs describe historical milestones. Use the tested working tree
and evidence, not labels, as the completion criterion.

## 10. Vision gaps

| Requirement | Current implementation | Evidence | Status | Missing work | Priority |
| --- | --- | --- | --- | --- | --- |
| Zero to N trusted Python functions | Static immutable map of 60 | `registry.py`, empty-registry probe | Partially implemented | Explicit, injectable empty-or-populated registry | P0 |
| Automatic function discovery from annotations/docstrings | Signatures generate type constraints after manual registration | `Tool.parameter_schema`, `agent/schema.py` | Partially implemented | Discover trusted entries, normalize annotations, derive doc metadata or report missing metadata | P0 |
| Explicit authorization | Registry and retrieved tool allowlists | Plan parser and executor | Complete and verified | Preserve authorization when discovery becomes dynamic | P0 |
| Zero to N knowledge files | Recursive Markdown discovery with mandatory nonempty concepts | `load_corpus`, empty-directory probe | Partially implemented | Treat an empty configured corpus as a valid mode | P0 |
| Automatic knowledge discovery and indexing | Recursive formatted Markdown and per-call BM25 | Corpus and retrieval tests | Complete and verified | Broader formats are optional beyond the Markdown contract | P2 |
| Natural-language stdin | Single-question and independent interactive input | CLI pipe and tests | Complete and verified | Model interpretation is a separate requirement | P1 |
| Dynamic relevance for tools and knowledge | Tools derived from note hits | `retrieve` and `_tools` | Partially implemented | Independent tool ranking and source-only execution path | P0 |
| Mathematical planning and multiple steps | Ordered typed plans, exact references | Mock traces and authored fixtures | Partially implemented | Genuine planning on unfamiliar cases and domain-neutral dispatch | P0 |
| Deterministic mathematical computation | Trusted Python functions and exact arithmetic where supported | Math, registry and executor tests | Complete and verified | Keep approximate types explicit | P1 |
| Clarification and abstention where appropriate | Typed stop, input/retrieval rules and mock fixtures | Biased-die and no-match checks | Partially implemented | Validate actual provider decisions and separate abstention from unavailable resources | P1 |
| Curated optimized LLMs | One common transport, configurable prompt, Qwen candidate | Profiles and failed live probe | Implemented but unverified | Pin and run one curated baseline, tune only on development cases | P0 |
| Versioned structured result file | Unversioned stdout JSON and separate benchmark reports | CLI and `render` | Missing | Canonical schema and optional atomic output path | P0 |
| Independent visualization/presentation | Terminal formatter consumes `Answer`; JSON can be externally parsed | `agent/render.py` | Partially implemented | Stable artifacts and consumer tests | P1 |
| Visualization, expanded repertoire and UI | Branding assets and terminal available | `assets/`, `terminal.py` | Unnecessary for the current objective | Defer additional work | P3 |

## 11. Complete syllabus-oriented tool inventory

These rows were generated from the actual callable metadata and signature
annotations. The implementation column is relative to `src/alea/mathematics/`.
Every row is registered manually through an explicit `_entry` in
`src/alea/registry.py` and exported through `tools.py`. Engine-managed
keyword-only `limits: MathSettings` is excluded from plan parameters.
The displayed chapter group is an audit mapping, since the runtime does not
expose this taxonomy as a tool or source selector. Public registry functions
are counted here; validation helpers and private math utilities are not tools.

### Chapter 1 · Combinatorics (11)

| Tool | Parameters | Return | Purpose and formula | Implementation | Source IDs |
| --- | --- | --- | --- | --- | --- |
| `count_product` | `choices: collections.abc.Sequence[int]` | `int` | Count successive choices. ∏ nᵢ | `combinatorics.py` | COMB-PRODUCT-001 |
| `ordered_with_replacement` | `n: int, k: int` | `int` | Count ordered words with replacement. n^k | `combinatorics.py` | COMB-TUPLES-001 |
| `arrangement` | `n: int, k: int` | `int` | Count ordered samples without replacement. n!/(n-k)! | `combinatorics.py` | COMB-ARRANGEMENT-001 |
| `factorial` | `n: int` | `int` | Count permutations of distinct objects. n! = ∏ᵢ₌₁ⁿ i | `combinatorics.py` | COMB-FACTORIAL-001 |
| `permutation_with_repetition` | `multiplicities: collections.abc.Sequence[int]` | `int` | Count distinct multiset orders. (Σ mᵢ)! / ∏ mᵢ! | `combinatorics.py` | COMB-MULTISET-001 |
| `combination` | `n: int, k: int` | `int` | Count unordered samples without replacement. n!/[k!(n-k)!] | `combinatorics.py` | COMB-COMBINATION-001 |
| `power_set_size` | `n: int` | `int` | Count all subsets. 2^n | `combinatorics.py` | COMB-POWERSET-001 |
| `binomial_expansion` | `n: int` | `tuple[int, ...]` | Return the binomial coefficient row. (a+b)^n = Σ C(n,k) a^(n-k) b^k | `combinatorics.py` | COMB-BINOMIAL-001 |
| `stirling_approximation` | `n: int` | `float` | Estimate a factorial. n! ≈ √(2πn) (n/e)^n | `combinatorics.py` | COMB-STIRLING-001 |
| `combination_with_repetition` | `n: int, k: int` | `int` | Unordered selection with replacement. C(n+k−1,k) | `combinatorics.py` | COMB-REPETITION-001 |
| `multinomial_coefficient` | `multiplicities: collections.abc.Sequence[int]` | `int` | Multinomial coefficient. (Σ mᵢ)! / ∏ mᵢ! | `combinatorics.py` | COMB-MULTINOMIAL-001 |

### Chapter 2 · Events and conditioning (12)

| Tool | Parameters | Return | Purpose and formula | Implementation | Source IDs |
| --- | --- | --- | --- | --- | --- |
| `uniform_probability` | `favorable: int, total: int` | `fractions.Fraction` | Compute probability from cardinalities. &#124;A&#124;/&#124;Ω&#124; | `probability.py` | PROB-UNIFORM-001 |
| `complement_probability` | `p: int &#124; fractions.Fraction` | `fractions.Fraction` | Compute the probability outside an event. 1 − P(A) | `probability.py` | PROB-COMPLEMENT-001 |
| `union_probability` | `p_a: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction, p_ab: int &#124; fractions.Fraction` | `fractions.Fraction` | Two-event union. P(A)+P(B)−P(A∩B) | `events.py` | PROB-UNION-001 |
| `inclusion_exclusion` | `p_a: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction, p_c: int &#124; fractions.Fraction, p_ab: int &#124; fractions.Fraction, p_ac: int &#124; fractions.Fraction, p_bc: int &#124; fractions.Fraction, p_abc: int &#124; fractions.Fraction` | `fractions.Fraction` | Three-event inclusion-exclusion. Σ P(Aᵢ)−Σ P(Aᵢ∩Aⱼ)+P(A∩B∩C) | `events.py` | PROB-INCLUSION-001 |
| `conditional_probability` | `p_ab: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction` | `fractions.Fraction` | Conditional probability. P(A∩B)/P(B) | `events.py` | COND-CONDITIONAL-001 |
| `conditional_intersection` | `p_a_given_b: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction` | `fractions.Fraction` | Conditional intersection product rule. P(A&#124;B)P(B) | `events.py` | COND-INTERSECTION-001 |
| `independent_intersection` | `p_a: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction` | `fractions.Fraction` | Independent intersection. P(A)P(B) | `events.py` | COND-PRODUCT-001 |
| `is_independent` | `p_a: int &#124; fractions.Fraction, p_b: int &#124; fractions.Fraction, p_ab: int &#124; fractions.Fraction` | `bool` | Exact independence test. P(A∩B)=P(A)P(B) | `events.py` | COND-INDEPENDENCE-001 |
| `total_probability` | `partition: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]]` | `fractions.Fraction` | Law of total probability. Σ P(Aᵢ)P(B&#124;Aᵢ) | `events.py` | COND-TOTAL-001 |
| `bayes` | `partition: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]], index: int` | `fractions.Fraction` | Bayes theorem posterior. P(Aᵢ)P(B&#124;Aᵢ)/Σ P(Aⱼ)P(B&#124;Aⱼ) | `events.py` | COND-BAYES-001 |
| `tree_path_probability` | `branches: collections.abc.Sequence[int &#124; fractions.Fraction]` | `fractions.Fraction` | Probability tree path. ∏ P(branch&#124;prefix) | `events.py` | COND-PATH-001 |
| `tree_event_probability` | `paths: collections.abc.Sequence[int &#124; fractions.Fraction]` | `fractions.Fraction` | Probability tree event. Σ P(path) | `events.py` | COND-TREE-001 |

### Chapter 3 · Discrete variables and laws (16)

| Tool | Parameters | Return | Purpose and formula | Implementation | Source IDs |
| --- | --- | --- | --- | --- | --- |
| `expectation` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]]` | `fractions.Fraction` | Compute the population expectation. Σ xᵢ pᵢ | `probability.py` | RV-EXPECTATION-001 |
| `variance` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]]` | `fractions.Fraction` | Compute the population variance. Σ pᵢ(xᵢ − E[X])² | `probability.py` | RV-VARIANCE-001 |
| `standard_deviation` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]]` | `fractions.Fraction &#124; float` | Compute the population standard deviation. √Var(X) | `probability.py` | RV-STDDEV-001 |
| `discrete_pmf` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]], x: int &#124; fractions.Fraction` | `fractions.Fraction` | Finite discrete probability mass function pmf. P(X=x) | `probability.py` | RV-PMF-001 |
| `discrete_cdf` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]], x: int &#124; fractions.Fraction` | `fractions.Fraction` | Finite discrete cumulative distribution function cdf. Σₓᵢ≤ₓ P(X=xᵢ) | `probability.py` | RV-CDF-001 |
| `discrete_interval` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]], lower: int &#124; fractions.Fraction, upper: int &#124; fractions.Fraction, include_lower: bool, include_upper: bool` | `fractions.Fraction` | Finite discrete interval probability. Σₓᵢ∈ᴵ P(X=xᵢ) | `probability.py` | RV-INTERVAL-001 |
| `discrete_moment` | `distribution: collections.abc.Sequence[tuple[int &#124; fractions.Fraction, int &#124; fractions.Fraction]], order: int` | `fractions.Fraction` | Raw discrete moment. Σ xᵢʳ P(X=xᵢ) | `probability.py` | RV-MOMENT-001 |
| `bernoulli_pmf` | `k: int, p: int &#124; fractions.Fraction` | `fractions.Fraction` | Bernoulli mass. P(X=1)=p, P(X=0)=1−p | `discrete.py` | DIST-BERNOULLI-001 |
| `binomial_pmf` | `k: int, n: int, p: int &#124; fractions.Fraction` | `fractions.Fraction` | Binomial pmf exactly k successes. C(n,k)pᵏ(1−p)ⁿ⁻ᵏ | `discrete.py` | DIST-BINOMIAL-001 |
| `binomial_interval` | `lower: int, upper: int, n: int, p: int &#124; fractions.Fraction` | `fractions.Fraction` | Binomial interval probability at least or at most. Σₗ≤ₖ≤ᵤ C(n,k)pᵏ(1−p)ⁿ⁻ᵏ | `discrete.py` | DIST-BINOMIAL-RANGE-001 |
| `geometric_pmf` | `k: int, p: int &#124; fractions.Fraction` | `fractions.Fraction` | Geometric pmf first success. (1−p)ᵏ⁻¹p | `discrete.py` | DIST-GEOMETRIC-001 |
| `geometric_cdf` | `k: int, p: int &#124; fractions.Fraction` | `fractions.Fraction` | Geometric cdf first success at most. 1−(1−p)^max(0,k) | `discrete.py` | DIST-GEOMETRIC-CDF-001 |
| `hypergeometric_pmf` | `k: int, population: int, successes: int, draws: int` | `fractions.Fraction` | Hypergeometric pmf without replacement. C(S,k)C(N−S,d−k)/C(N,d) | `discrete.py` | DIST-HYPERGEOMETRIC-001 |
| `poisson_pmf` | `k: int, rate: int &#124; fractions.Fraction` | `float` | Poisson mass. e⁻λ λᵏ/k! | `discrete.py` | DIST-POISSON-001 |
| `hypergeometric_interval` | `lower: int, upper: int, population: int, successes: int, draws: int` | `fractions.Fraction` | Hypergeometric interval without replacement. Σ C(S,k)C(N−S,d−k)/C(N,d) | `discrete.py` | DIST-HYPERGEOMETRIC-RANGE-001 |
| `poisson_interval` | `lower: int, upper: int, rate: int &#124; fractions.Fraction` | `float` | Poisson interval for a count. Σ e⁻λ λᵏ/k! | `discrete.py` | DIST-POISSON-RANGE-001 |

### Chapter 4 · Continuous variables and laws (15)

| Tool | Parameters | Return | Purpose and formula | Implementation | Source IDs |
| --- | --- | --- | --- | --- | --- |
| `uniform_pdf` | `x: int &#124; fractions.Fraction, a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Uniform pdf. 1/(b−a) sur [a,b] | `continuous.py` | DIST-UNIFORM-PDF-001 |
| `uniform_cdf` | `x: int &#124; fractions.Fraction, a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Uniform cdf. max(0,min(1,(x−a)/(b−a))) | `continuous.py` | DIST-UNIFORM-CDF-001 |
| `uniform_interval` | `lower: int &#124; fractions.Fraction, upper: int &#124; fractions.Fraction, a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Uniform interval. longueur([ℓ,u]∩[a,b])/(b−a) | `continuous.py` | DIST-UNIFORM-INTERVAL-001 |
| `uniform_mean` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Uniform mean. (a+b)/2 | `continuous.py` | DIST-UNIFORM-MEAN-001 |
| `uniform_variance` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Uniform variance. (b−a)²/12 | `continuous.py` | DIST-UNIFORM-VAR-001 |
| `exponential_pdf` | `x: int &#124; fractions.Fraction, rate: int &#124; fractions.Fraction` | `float` | Exponential pdf. λe⁻λˣ pour x≥0 | `continuous.py` | DIST-EXP-PDF-001 |
| `exponential_cdf` | `x: int &#124; fractions.Fraction, rate: int &#124; fractions.Fraction` | `float` | Exponential cdf. 1−e⁻λˣ pour x≥0 | `continuous.py` | DIST-EXP-CDF-001 |
| `exponential_interval` | `lower: int &#124; fractions.Fraction, upper: int &#124; fractions.Fraction, rate: int &#124; fractions.Fraction` | `float` | Exponential interval. e⁻λmax(0,ℓ)−e⁻λmax(0,u) | `continuous.py` | DIST-EXP-INTERVAL-001 |
| `exponential_mean` | `rate: int &#124; fractions.Fraction` | `fractions.Fraction` | Exponential mean. 1/λ | `continuous.py` | DIST-EXP-MEAN-001 |
| `exponential_variance` | `rate: int &#124; fractions.Fraction` | `fractions.Fraction` | Exponential variance. 1/λ² | `continuous.py` | DIST-EXP-VAR-001 |
| `normal_pdf` | `x: int &#124; fractions.Fraction, mean: int &#124; fractions.Fraction, sigma: int &#124; fractions.Fraction` | `float` | Normal pdf. e⁻ᶻ²/²/(σ√(2π)), z=(x−μ)/σ | `continuous.py` | DIST-NORMAL-PDF-001 |
| `normal_cdf` | `x: int &#124; fractions.Fraction, mean: int &#124; fractions.Fraction, sigma: int &#124; fractions.Fraction` | `float` | Normal cdf. Φ((x−μ)/σ) | `continuous.py` | DIST-NORMAL-CDF-001 |
| `normal_interval` | `lower: int &#124; fractions.Fraction, upper: int &#124; fractions.Fraction, mean: int &#124; fractions.Fraction, sigma: int &#124; fractions.Fraction` | `float` | Normal interval. Φ((u−μ)/σ)−Φ((ℓ−μ)/σ) | `continuous.py` | DIST-NORMAL-INTERVAL-001 |
| `normal_mean` | `mean: int &#124; fractions.Fraction, sigma: int &#124; fractions.Fraction` | `fractions.Fraction` | Normal mean. μ | `continuous.py` | DIST-NORMAL-MEAN-001 |
| `normal_variance` | `sigma: int &#124; fractions.Fraction` | `fractions.Fraction` | Normal variance. σ² | `continuous.py` | DIST-NORMAL-VAR-001 |

### Supporting arithmetic (6)

| Tool | Parameters | Return | Purpose and formula | Implementation | Source IDs |
| --- | --- | --- | --- | --- | --- |
| `add` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Exact rational add. a+b | `arithmetic.py` | ARITH-ADD-001 |
| `subtract` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Exact rational subtract. a−b | `arithmetic.py` | ARITH-SUBTRACT-001 |
| `multiply` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Exact rational multiply. ab | `arithmetic.py` | ARITH-MULTIPLY-001 |
| `divide` | `a: int &#124; fractions.Fraction, b: int &#124; fractions.Fraction` | `fractions.Fraction` | Exact rational divide. a/b | `arithmetic.py` | ARITH-DIVIDE-001 |
| `power` | `base: int &#124; fractions.Fraction, exponent: int` | `fractions.Fraction` | Exact rational power. aⁿ | `arithmetic.py` | ARITH-POWER-001 |
| `sum_exact` | `values: collections.abc.Sequence[int &#124; fractions.Fraction]` | `fractions.Fraction` | Exact rational sum_exact. Σ xᵢ | `arithmetic.py` | ARITH-SUM-001 |

### Coverage beyond individual tools

| Area | Evidence and limits |
| --- | --- |
| Counting | Multiplication, factorial, Stirling, ordered/unordered selections, repeated permutations, subsets, multinomial and binomial coefficient rows. The tests check binomial symmetry, row sums and Pascal recurrence. There is no symbolic polynomial interface or enumeration of arbitrary objects. |
| Sample spaces and events | Cardinalities, complement, pairwise union, intersection from conditional probability or stated independence, and three-event inclusion-exclusion. There is no first-class set or sample-space representation. Independence testing is pairwise. Mutual independence for a family requires additional joint facts and has no tool. |
| Conditioning and trees | Conditional mass, total probability, Bayes, one path product and disjoint path aggregation. No tree topology, and partition exhaustion/disjointness are not inferred from a list of weights. |
| Discrete variables | Normalized finite rational tables support PMF, CDF, intervals, raw moments, expectation, variance and standard deviation. Centering and standardization have no transform tool or random-variable type. |
| Discrete laws | Bernoulli PMF, binomial PMF and finite interval, geometric PMF/CDF, hypergeometric PMF/interval, Poisson PMF/finite interval. No automatic choice of binomial–Poisson or normal approximation. |
| Continuous laws | Uniform, exponential and normal density, CDF, interval, mean and variance. Standard normal is the normal parameterization with mean 0 and sigma 1. No general density normalization, integration, arbitrary continuous moments, chi-square, Student law, continuity correction, or approximation relationship tool. |

Integer and rational functions are exact subject to configured input,
enumeration, rational-bit and agent result-bit limits. The coefficient row is
an exact integer tuple. Some standard deviations are exact, with irrational
roots approximated. Stirling, Poisson and transcendental evaluations use
binary64. The implementation uses log-domain forms, recurrence, erfc and
expm1 where appropriate, but extreme tails can round to zero and increments
or densities can exceed floating-point range. There is no symbolic engine.

### Pr. Aziz Ifzarne reference and official course

No PDF, repository reference to Ifzarne, or identifiable converted Ifzarne
material was found, including in the ignored originals directory. A public
search surfaced a similarly titled teaching upload, but the exact 42-page
edition, provenance and conversion permissions could not be established.
This audit uses the four chapter names supplied by the project owner.
A page-level comparison cannot yet be completed.
[Public search lead](https://fr.scribd.com/document/1034946284/Cours-Et-Ex-Stat-Et-Proba-GI1-Etudiants-Ok)

The filesystem already separates raw originals from indexed notes and keeps
evaluation data outside knowledge. It does not yet enforce separate provenance
classes for official professor material, external references and provisional
notes. In a future ingestion pass, keep the external PDF in an excluded
originals location, hash the exact authorized edition and label conversions
as external reference material. Preserve official local course documents and
authorization separately. A page check against Ifzarne can establish a
reference citation but cannot establish coverage of the ENSA professor's
official course.

## 12. CLI and execution contract

| Surface | Actual commands, flags or equivalents |
| --- | --- |
| Main executable | Optional command `check-config`, `retrieve`, `coverage`, `solve`, `interactive`, or `diagnose`. Global `--help`, `--config FILE`, `--profile NAME`, repeatable `--set SECTION.KEY VALUE`, `--format text|json`, `--trace/--no-trace`, and `--demo` for solve. Optional question for retrieve/solve. Demo names are win, loss, mean, variance, biased, combinations, arrangements, normal and joint. |
| Inspect | Composed today from check-config, coverage, retrieve and diagnose. Diagnose can make an actual inference request. There is no inspect command. |
| Solve controls | `--set rag.course_path PATH`, `model.seed` plus `model.send_seed`, `model.temperature`, `agent.max_retries`, `agent.max_plan_steps`, `model.request_timeout_seconds`, `agent.max_runtime_seconds`, `app.language` and `app.color`. No supported switches for no-RAG, no-tools, source/tool exclusions, chapter masks or verified/experimental policy. Shrinking retrieval limits is not equivalent to disabling RAG. |
| Diagnostics and output | Trace flag and JSON format. Structured output includes sources and candidates. Real adapter telemetry is available via diagnose/evaluation, not as routine solve timing and token fields. No dedicated source/tool display toggles, timer, confidence, verbose/debug/quiet, or output destination. Plain text can be forced via `NO_COLOR` or `app.color=false`. No visualization flags, compare, benchmark or render CLI commands. |
| Evaluation entry point | `python -m alea.evaluation.run` accepts `--config`, `--profile`, `--split dev|test`, repeatable `--mode A|B|C|D|E`, `--output`, `--resume`, `--audit`, `--set` and help. `evaluation.dataset_dir`, `evaluation.repetitions` and `evaluation.seed` are the supported dataset, repetition and order controls. No per-run item limit, chapter/difficulty filter, workers, disable-shuffle switch or confidence-level override. |
| Retrieval evaluator | `python -m alea.retrieval.evaluate` uses settings and the retrieval-dev dataset. Distinct from model scoring. |
| Optional batch entry point | `scripts/kaggle_batch.py [--config ...] prepare DIRECTORY` with kernel, dataset, assets, server, GGUF, model, license, accelerator, timeout, title, split, mode, context, threads, GPU layers, revision, quantization, max tokens, temperature, seed, repetitions and startup timeout flags. Subcommands submit, status and fetch use DIRECTORY; status/fetch require version and status supports wait. |
| Environment | `ALEA_CONFIG`, `ALEA_PROFILE`, any valid `ALEA_<SECTION>__<KEY>`, a secret read from the name set in `model.api_key_env` (default `ALEA_API_KEY`), `NO_COLOR`, `TERM`, and evaluation Git fallback `ALEA_RUN_COMMIT`. Kaggle credentials belong to the separately configured CLI. `UV_*` settings affect tooling, not mathematical configuration. |
| Makefile | `run` launches the application and accepts `ARGS`. `install` runs locked uv sync. `clean` removes build and cache files. `lint-strict` runs strict mypy and Flake8 over src, tests, scripts and remote. `help` lists targets and CLI help. |

Observed audit commands include `alea diagnose --profile mock --format json`,
`alea solve --demo loss --format json`, and
`python -m alea.evaluation.run --audit --split test`.
The minimal future contract is solve, interactive, inspect, and benchmark.
Keep tuning values in profiles or the existing generic configuration override.
Expose an explicit resource selection, numeric verification policy, format
and output path. Separate structural solution content from trace visibility,
colors and presentation. Compare can initially read existing report files.
Renderer and detailed graph flags can follow a stable contract.

## 13. Four-way scientific ablation

| Arm | What actually executes | Resource independence and validity |
| --- | --- | --- |
| A | Evaluation sends a direct answer prompt | No evidence or tools sent. Model answer is scored independently, but there is no verified/experimental solve artifact. |
| B | Same direct-answer mechanism with bounded notes | RAG only. Numeric answers are generated and scored; normal solve has no equivalent policy. |
| C | One tool-plan attempt, with catalog descriptions but no excerpts sent | **Still corpus-dependent**. Metadata-only retrieval starts from loaded concepts that have linked tool IDs; empty knowledge fails, and selected IDs are still required by the parser. |
| D | One tool-plan attempt with course notes and candidates | Independently validated numeric execution where a plan succeeds. |
| E | Extra legacy evaluation arm allowing corrections | A distinct intervention; leave it out of the four-arm primary experiment or report it separately. |

All share code, question IDs, scorer, model settings and seed policy.
The runner shuffles paired case and arm order using its evaluation seed
and records prompts/config fingerprints, though serving variability is
unmeasured. A/B use a separate answer prompt/schema; C/D use plan schemas
and deterministic execution. Output token costs, context size, vocabulary,
candidate availability and latency therefore differ. E gets additional
calls. Even with one proposal per arm, fair comparison requires reporting
these budgets, pinning server/model and logging dropped candidates and
retrieval/no-match outcomes. A resource omission can improve or worsen
performance. Draw no directional conclusion in advance. In future solve,
experimental direct numerics may be emitted only with an explicit
computationally unverified status, while verified numerics require execution
and appropriate checks.

## 14. JSON contract and graph-data readiness

| Requested fields | Actual solve representation |
| --- | --- |
| Schema version, unique solution ID, language | Missing as top-level fields. Application package version is not a wire version. Language affects rendering/request. |
| Original question, status, mathematical classification | `question` and `status` present. No structured chapter, family or classification. |
| Givens, assumptions/origin, objectives | Text assumptions, optional `target`, optional `unit`, and a verbatim evidence span. No independently typed given list or assumption origin. |
| Sample spaces, events, random variables and distribution parameters | No typed domain entities. Some values are implicit in resolved tool arguments and textual labels. |
| Derivation, LaTeX, intermediate calls | Formula strings are human-readable text, not a LaTeX contract. Trace records arguments, reference paths, results, attempt, source, tool version and verification. No formal derivation tree. |
| Exact and approximate values | Integer JSON numbers and Fraction numerator/denominator objects retain precision when decoded with arbitrary-sized integers. A JavaScript consumer would need a defined large-number strategy. Finite floats, decimal/percentage strings where applicable and `result_precision` describe approximations. Resource limits can reject oversized results. |
| Sources, provenance, clarification, abstention and errors | Retrieved IDs, citations and optional modeling source, with provenance and page fields. Status/message encode clarification/abstention. Trace errors and corrections are conditional on trace output. |
| Validation and uncertainty | Valid plan count, numeric verification and per-step flag. Interpretation explicitly unverified. No calibrated confidence. |
| Resources, model and provider | Corpus fingerprint, candidates, sources, configured model, provider and mock indicator. No complete resource policy/config fingerprint or served-version proof in solve. |
| Tokens, timing and correction attempts | Attempts and textual correction feedback exist. Latency and tokens are adapter/evaluation diagnostics, not canonical solve fields. |
| Visualization and persistence | No graph datasets, solve output files, atomic publication or path option. Successful and unsuccessful solve calls can emit JSON to stdout; startup/configuration exceptions can exit through argparse without a JSON result. Evaluation persistence is a separate artifact. |

Actual offline CLI evidence for terminal outcomes:

```text
biased-die fixture → status=needs_clarification, attempts=1,
message="Quelles sont les probabilités des faces 5 et 6 ?"
zzxyzzxy → status=unsupported, attempts=0, message="no_match"
```

There is no deterministic **graph-data** layer or renderer for mathematical
plots. SVG assets are branding. Current numeric primitives can supply a
future graph module, but the current wire types do not describe graphs.

| Graph family | Reusable math and missing data |
| --- | --- |
| Sample spaces and counting trees | Product and counting primitives return cardinalities. Need explicit outcome/branch nodes and edges. |
| Probability trees, Venn diagrams, contingency tables | Path products, sum of disjoint paths, overlaps and conditional masses can supply values. Need branch topology, event/atom memberships, and table axes/cells. A trace DAG is an execution graph. |
| Discrete PMF/CDF | Individual values or supplied finite tables are available via tools/arguments. Need an explicit support grid and PMF/staircase series. |
| Continuous PDF/CDF, tails and comparisons | Evaluate supported uniform/exponential/normal functions at chosen points. Need bounded deterministic domain selection, sampling grid, interval masks, comparison metadata, and error conventions. |
| Expectation and dispersion markers | Numerical moments exist. Need typed quantity/axis labels to place markers consistently. |
| Benchmark plots, confidence intervals and calibration curves | Benchmark rows and conditional Wilson bounds exist. No plot datasets and no calibrated probabilities to bin. |

Graph data can follow a versioned solution file as an optional deterministic
derivation from tool results, with maximum sample points, branch counts,
series and time. The LLM may identify a supported visualization intent.
The application must derive all actual values from math and structured inputs.
A plotting UI is later work.

## 15. Uncertainty and decisions

| Mechanism | Current evidence |
| --- | --- |
| Softmax/logits/log probabilities | Adapter neither requests nor records token logits/log probabilities. Token counts, if reported, are usage metadata. |
| Model self-confidence and plan agreement | No consumed self-confidence field, independent-plan agreement, or comparative scoring of multiple valid plans. Corrections are sequential repair attempts. |
| Numeric validation | Registry checks, ranges, type checks and some specific invariants. This is deterministic evidence about the selected calculation. |
| Conditional probability and Bayesian inference | Mathematical tools can solve such exercises. They do not estimate the solver's correctness or update confidence. |
| Empirical correctness, calibration and expected loss | Evaluation can measure correctness after labels are supplied. No calibrated confidence, expected-loss policy or learned threshold is used in solve. |
| Answer/clarify/abstain rules | Explicit stops from provider, input checks, no-hit and budget policies. BM25 scores and defaults are ranking/engineering heuristics, not answer probabilities. |

A scientifically defensible first estimator is an empirical correctness rate
on held-aside calibration cases, stratified by a small number of predeclared
features. Candidate features include whether applicable evidence was retrieved,
independent invariant outcomes, tool/parameter support, correction count,
and disagreement between independently elicited plans if later measured.
With small samples, use documented denominators and uncertainty intervals and
avoid per-answer probabilities for unsupported strata. Start with a simple
baseline, assess reliability and Brier score on a separate frozen evaluation
split, and use calibrated estimates for cost-sensitive answer or defer
decisions only after costs and validation evidence are available. Never equate
raw token probabilities, BM25, or a successful plan with mathematical accuracy.

## 16. Evaluation data and metrics

| Dataset | Cases, remit and SHA-256 |
| --- | --- |
| benchmark-dev.jsonl | 9, 9 named families, 5 English and 4 French. Tags COMB 1, PROB 1, COND 2, RV 1, DIST 4. `12bc59f50b9dd5b9373d3b127dd15aa217e397cad95ffa7cc2a9e95d9abb14bb` |
| benchmark-test.jsonl | 10, 10 named families, 5 English and 5 French. Tags COMB 2, PROB 1, COND 3, RV 2, DIST 2. `f1e26ff20be7d964559e5bfa4009ad41dda0bf2b4ccafd51994eb3e5e2ca2246` |
| exercises-dev.jsonl | 14 bilingual exercises with authored plans and expected outcomes. `112a42e200b75ada63635151c7dcbc7c78d6cbf66a75b62ddd746709d42e509e` |
| retrieval-dev.jsonl | 28 bilingual queries with expected source IDs. `e358f04b7e28142c33b7731b78c3e369ef72e5aba3a4ce971769afa5794a8af9` |

Counts are file rows and should not be added as independent exercises.
The benchmark cases cover such families as multinomial coefficients,
overlap membership, conditional branches, two/three-hypothesis Bayes,
finite-law thresholds, hypergeometric tails, normal/exponential laws and
terminal outcomes. Labels include an authored mathematical oracle. Tests
validate structure and exercise representative calculations. No external
review or independent second annotation for every benchmark row was found.
There is no difficulty field or calibration split. Split checks compare
family labels and textual overlap with prompts, notes and development
fixtures. Both audits passed. Closely related mathematical families,
paraphrase leakage, prior-model exposure and reviewer access to the
repository-visible holdout are outside the scope of these checks.

| Metric | Status |
| --- | --- |
| Overall and selective accuracy, coverage, incorrect-answer and abstention rates | Implemented on well-posed rows. Backend failures are separately counted. |
| Clarification quality and unsupported detection | Authored alias-group rubric and status checks. The lexical rubric is a proxy and needs human review for semantic claims. |
| Per-chapter and conditional correctness | Chapter is stored, but aggregate report does not compute per-chapter correctness. Selective accuracy and parameter accuracy conditional on named-tool match exist. No direct accuracy conditioned on human-verified interpretation. |
| Tools, parameters, retrieval and plan validity | Canonical final tool/argument agreement, recall, structurally valid proposals, execution success and retries. Alternative equivalent plans can lower canonical tool agreement without lowering numerical accuracy. |
| Timing and resources | Per-case total and inference duration, median/p95 inference time, token counts where present and process resource summary. Mean, variance and standard deviation of execution time are not first-class report metrics. |
| Confidence intervals and paired analysis | Fixed 95% Wilson interval for an eligible one-case-per-family set. Same question/repetition keys enable pairing; no reported paired significance or paired confidence interval. |
| Brier score, calibration error and reliability curves | Missing. Need genuine outcomes, a defined estimator and separate calibration/evaluation samples. |

Scoring functions, report grouping, schema checks, leakage screens, and
simulated runs can be validated offline. Accuracy, actual latency, uncertainty
calibration and comparative effects require genuine inference. Expand the
benchmark with manually sourced or independently authored questions across
verified chapters and difficulty levels. Use two reviewers or an independent
derivation for labels, reconcile disagreements, keep paraphrases in the same
family, and lock development, calibration and held-out splits by family.
Do not fill the benchmark with small numerical variants of one template.

## 17. Definitive priorities and roadmap

The earlier gap table's engineering observations still apply. Its cross-domain
framing is superseded. Fixed syllabus categories are sufficient.

| Requirement | Existing implementation | Evidence | Status | Missing work | Priority |
| --- | --- | --- | --- | --- | --- |
| Fixed four-chapter classification | Tool and source names encode topic; no consistent runtime mask | Registry and inventory | Partially implemented | Explicit category mapping usable by resources and artifact | P1 |
| External curriculum reconciliation | One provisional notes file | Corpus probe and absent PDF | Missing | Obtain identified Ifzarne edition, classify coverage and distinguish official professor material | P1 |
| Optional tools and corpus | Static catalog and nonempty corpus requirement | Empty-resource probes | Partially implemented | Trusted, independently selected resources with no-hit and empty modes | P0 |
| Four runtime ablations and verified policy | Evaluation A/B and coupled C/D, with E as additional arm | Evaluation code | Partially implemented | Independent resource policy and explicit computational verification | P0 |
| Versioned CLI solution file | Unversioned stdout only | Actual mock output | Missing | Canonical schema, durable output and terminal consumer | P0 |
| Selected small model | Implemented llama.cpp and shared remote transport | Failed local connection, simulated HTTP tests | Implemented but unverified | Pin one supported model/server and run smoke questions | P0 |
| Mathematical graph data | Scalar functions, distribution inputs and calculation trace | Registry and wire types | Missing | Optional deterministic projections with bounded resource use | P3 |
| Statistical reliability | Scoring and split tooling with small authored data | Offline audits and test runs | Partially implemented | Larger independently checked benchmark and observed paired runs | P1 |
| Probability-based decision policy | Structural/numeric checks and terminal outcomes | Agent and reports | Missing | Empirical calibration and explicit costs before thresholds | P1 |
| Universal plugins, switching and front-end expansion | Not needed to demonstrate the academic objectives | Clarified project vision | Unnecessary | Defer | P3 |

| Order | Objective, files and reuse | Change, risk and acceptance | External prerequisite |
| --- | --- | --- | --- |
| 1 · parallel | Reconcile reference curriculum using knowledge and coverage docs, retain existing mathematical implementations. | Map Ifzarne pages to all four chapters and existing IDs; flag official-course status separately. Risk is conflating similar editions or reproducing material without permission. Accept when page-linked inventory and mathematically justified gaps are reviewable. | Exact authorized PDF, plus official course when supplied. |
| 2 · P0 | Independent chapter-scoped resources in registry, corpus, retrieval, plan parser and agent. Reuse explicit allowlist and pure functions. | Introduce a small run-scoped registry assembled from trusted local declarations. Keep chapter groups fixed, let either resource set be empty, and separate citation grounding from permission to execute. Test all four empty/populated combinations and adding/removing a local tool or source without reasoning-engine edits. Avoid arbitrary discovery imports. | None. |
| 3 · P0 | Minimal CLI and versioned solution codec in cli and agent/render, reusing Answer and traces. | Specify supported outcomes, policy, exact values, model/resource metadata and atomic output. Validate fixtures with an independent consumer and show that text/trace display options do not change calculations. | None. |
| 4 · P0 | Single real inference baseline in profiles, HTTP adapter and diagnostics. | Pin one small Qwen GGUF and server; document actual format behavior and performance on unseen single-step, multi-step, ambiguous and unsupported questions. Risk is hardware/config compatibility. | Authorized working server and model. |
| 5 · P1 | Four-arm evaluation using existing runner, scorer and datasets. | Use independent resource masks, frozen labeled families and the same model. Report per-arm budgets, paired metrics and uncertainty. Do not confuse technical audit with scientific replication. | Successful live smoke and independently reviewed labels. |
| 6 · P1 | Empirically justified uncertainty and accuracy work in evaluation and agent. | First establish error labels and calibration baseline; then test a simple selective decision policy and optimize real development failures. Track coverage/accuracy and calibration on untouched cases. | Sufficient independent genuine model observations. |
| 7 · optional | Graph-data module and eventual presentation using the solution contract and registry. | Add a small deterministic graph payload for one educational case with bounded samples. Defer UI, extra laws and graph families until relevant to the reconciled curriculum. | Stable artifact and explicit demand. |

**Next implementation task:** separate the trusted probability tool catalog and
the knowledge corpus as run-scoped inputs. Preserve the 60-tool default and
prove the four resource combinations with offline tests. This can start
without the missing PDF or an endpoint. Obtain the exact reference edition and
arrange genuine inference in parallel. The current implementation genuinely
executes arithmetic and retrieval, and it runs authored plans offline.
Interpretation of unseen exercises, four-way real accuracy, and probabilistic
decision reliability remain unverified. Expanding model compatibility,
Kaggle automation, and presentation would not resolve these blockers.
