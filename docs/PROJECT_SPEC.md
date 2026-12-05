# ALEA project specification

The original specification below is preserved from Git revision
`c8e2db8`. The current root [development contract](../AGENTS.md)
governs implementation. The original milestone order and first-session
restriction describe the initial project. Current requirements and
verification evidence are tracked in [PROGRESS.md](PROGRESS.md) and
[FINAL_STATUS.md](FINAL_STATUS.md).

---

# ALEA — Project specification and repository instructions

> **A**gent **L**ogique d’**É**valuation de l’**A**léatoire  
> *Comprendre l’incertitude. Calculer avec rigueur.*  
> Academic project — Probability module, ENSA Khouribga, MGSI.  
> Specification v0.1 | 2026-12-03 | Status: proposed architecture, not implemented.

## 0. Instructions for Codex and contributors

This is the root-level project contract. Read it before implementing features. **This file exceeds the default Codex 32 KiB instruction budget.** Start with `codex -c project_doc_max_bytes=65536` or set `project_doc_max_bytes = 65536` in `~/.codex/config.toml` (increase further if other instruction files consume the budget). If truncated, explicitly read the entire file from disk. The aim is a probability project with an AI interface, not a generic chatbot or an AI demonstration with a few probability examples attached.

- Inspect the existing repository and preserve existing work. Do not replace files or initialize another Git repository unnecessarily.
- Work incrementally, following the milestones below. In the first session implement only milestone M0 unless the maintainer requests more. Prefer a tested vertical slice over a large untested scaffold.
- Keep all application-specific model names, providers, URLs, generation parameters, retrieval limits, paths, experiment settings, and UI theme tokens configurable. The defaults in this document are proposals, not permanent requirements.
- The mathematical engine must be independent of AI, cloud services, and presentation. Implement the course formulas ourselves using standard Python whenever practical. External libraries may be used as independent test references, not as a substitute for demonstrating the course mathematics.
- Never use `eval`, `exec`, arbitrary LLM-generated Python, shell commands, or unrestricted tool dispatch at runtime. Only registered mathematical tools and validated typed data are allowed.
- Every change to mathematical behavior requires tests, and every new tool must have documented applicability conditions and a source reference. Do not fabricate sources, tool results, experiments, or benchmark claims.
- Do not make paid API calls, download model weights, submit remote jobs, publish course files, or upload data without the maintainer's explicit approval. Network-dependent tests are opt-in. Do not store credentials in Git.
- Use readable English identifiers, type hints, small modules, docstrings for mathematical functions, and French course vocabulary where useful. Write user-facing explanations in the requested language; French is the proposed default for academic demos.
- Use a maintained Python version (proposed minimum 3.11), `uv` for environments and locking, `pytest`, `ruff`, and strict type checking where practical. Keep dependencies small. No agent framework, database, web frontend, or fine-tuning in the MVP unless justified.
- Update the documentation when decisions change. Keep a short decision log (`docs/decisions.md`) and record experiments separately. Do not hardcode exercise-specific answers to improve benchmarks.
- After each implementation step: run relevant tests and lint/type checks, report commands and outcomes accurately, list unfinished work and any changed assumptions. Never claim a test was run if it was not.

## 1. Vision and academic problem

**ALEA** is a specialized, traceable natural-language assistant for solving university-level probability problems. It connects a lightweight language model to a retrieval system built from the actual course and to deterministic Python functions that implement the mathematical concepts of the syllabus.

French academic title: **Conception et évaluation d’un agent intelligent de résolution de problèmes probabilistes à l’aide de modèles de langage, du RAG et d’outils mathématiques déterministes.**

Research question: *Dans quelle mesure un petit modèle de langage peut-il résoudre de manière fiable des problèmes de probabilités grâce à la recherche documentaire, à la formalisation des énoncés, aux outils mathématiques et à la validation automatique ?*

The central hypothesis is that a small model can improve its reliability on a bounded syllabus when relieved of arithmetic, supplied with relevant theory, and required to produce verifiable structured representations. This is a hypothesis to test, not a result. Correct arithmetic does not guarantee correct mathematical modeling. A validator cannot in general prove that a formal representation captures a natural-language question.

### Objectives

1. Implement the mathematical concepts taught in class as reusable, independently testable tools.
2. Turn the professor's course into a versioned Markdown knowledge base with explicit applicability conditions, examples, and stable source identifiers.
3. Interpret a question from stdin, formalize its events/variables/assumptions, retrieve the appropriate concepts, and execute a bounded plan.
4. Return formulas, substitutions, exact or approximate results as appropriate, assumptions and verifiable course references. Ask a clarifying question or abstain when the evidence is inadequate.
5. Compare architectures and model sizes through controlled experiments: accuracy, coverage, modeling errors, computational correctness, latency, memory and cost.
6. Develop on low-resource hardware while supporting authorized remote acceleration for experiments and interactive inference.

### Scope

In scope: well-posed probability exercises within the course; discrete and continuous variables as taught; combinatorics; multiple dependent steps; French and English questions, starting with French; command-line operation; reproducible evaluation.

Out of scope for MVP: arbitrary Olympiad proofs, unsupported chapters, predicting actual gambling outcomes, financial predictions, automatic ingestion of untrusted websites, training a foundation model, open-ended autonomous agents, and a mandatory graphical interface. No claim of universal reasoning, guaranteed accuracy, or a formal proof of correctness of every answer.

## 2. Name, visual identity and presentation theme

- Product name: **ALEA**. Academic expansion: Agent Logique d’Évaluation de l’Aléatoire. `alea` is the proposed CLI and Python package name; keep the existing repository name if different.
- Primary tagline (FR): *Comprendre l’incertitude. Calculer avec rigueur.* English: *Understand uncertainty. Compute with rigor.*
- Tone: precise, minimal, scientific, approachable. Visual theme: mathematical uncertainty made structured and explainable. Avoid casino branding, excessive AI imagery, robot mascots, or implying certainty about random events.
- Logo concept: a hexagonal die-inspired outline with six small nodes on the vertices and a seventh at the center; thin lines connect the center to selected vertices, evoking both a probability tree and a tool-calling graph. Combine with the uppercase ALEA wordmark in a geometric sans serif. Keep the icon legible at 24 px. The seven nodes are symbolic, not seven die outcomes. Create an original vector SVG later, not a borrowed logo. Do not embed text as mandatory small details inside the icon.
- Assets to create only during the branding milestone: `assets/logo.svg`, `assets/logo-mono.svg`, optional `assets/logo-dark.svg`, and `docs/branding.md`. A logo description is not a finished asset.

Proposed design tokens (move to one theme config, not hardcoded across the UI):

| Token | Light/default value | Purpose |
|---|---|---|
| `brand_primary` | `#14243A` | Deep navy, headings/wordmark |
| `brand_accent` | `#087F8C` | Teal, validated computations |
| `brand_secondary` | `#6D5BD0` | Violet, model/retrieval stages |
| `surface` | `#F6F8FC` | Light academic background |
| `text` | `#152238` | Main text |
| `success` | `#197548` | Verified checks |
| `warning` | `#A35A08` | Uncertainty/assumptions |
| `error` | `#B42318` | Invalid or failed operations |

Use high contrast, readable typography, consistent spacing, and labels in addition to colors. Proposed fonts: Inter or a system sans serif; JetBrains Mono or system monospace for technical output. Fonts and exact colors can change. CLI must remain readable without ANSI colors (`NO_COLOR`, non-TTY), and must not rely on animation. A future web interface is optional and must reuse the same application API, not duplicate the math.

## 3. System architecture

```mermaid
flowchart TD
    U[stdin / CLI] --> I[Input validation]
    I --> R[Course and tool retrieval]
    R --> M[LLM: formalize problem and plan]
    M --> V[Schema + semantic validation]
    V -->|valid| T[Registered math tools]
    V -->|repairable| M
    V -->|ambiguous or unsupported| Q[Clarification / abstention]
    T --> C[Check results and plan completeness]
    C -->|valid| A[Deterministic answer renderer]
    C -->|repairable| M
    C -->|unresolved| Q
    A --> O[stdout: answer, assumptions, course sources]
    R -.-> K[(Course Markdown + tool metadata)]
    M -.-> B[Configurable inference backend]
    T -.-> L[Structured execution trace]
    C -.-> L
```

Responsibilities:

| Layer | Owns | Must not own |
|---|---|---|
| CLI | stdin, arguments, output, exit codes | Mathematical or LLM logic |
| Configuration | Runtime settings and profiles | Secrets committed to Git |
| Retrieval | Course excerpts and tool candidates | Invented formula or source |
| LLM backend | Structured generation and capability reporting | Direct tool execution |
| Planner | Formal problem and ordered tool calls | Unbounded loops, shell access |
| Validator | Types, domain conditions, evidence and dependencies | Claiming semantic certainty from valid JSON |
| Math engine | Exact/controlled numerical computation | Model calls, network, printing |
| Verifier | Invariants, result consistency, alternative checks where justified | Fabricated confidence values |
| Renderer | Traceable, understandable output | Recomputing or changing trusted results via LLM |
| Evaluation | Datasets, experiments, metrics, reports | Training/test leakage |

Prefer a controlled finite-state pipeline to a general autonomous agent. The same model may perform classification, formalization and plan repair, but the orchestration is Python. Combine stages when benchmarking shows fewer calls are equally reliable. Every loop has a configurable limit. The model is replaceable; the mathematical engine is the foundation.

## 4. Course knowledge and tool inventory

The outline below is provisional and reflects the course topics discussed so far, not a verified transcription of the complete syllabus. The actual course must be supplied by the maintainer before declaring chapter coverage complete. Do not add a distribution merely because it is common in textbooks; mark optional topics distinctly.

| ID | Course concepts | Proposed math tools |
|---|---|---|
| `COMB` | Dénombrement: principle of multiplication, p-tuples, arrangements, permutations, repeated permutations, combinations, binomial identity, Stirling | `count_product`, `ordered_with_replacement`, `arrangement`, `factorial`, `permutation_with_repetition`, `combination`, `power_set_size`, `binomial_expansion`, `stirling_approximation` |
| `PROB` | Sample space, events, union, intersection, complement, incompatibility, equiprobability | `event_union`, `event_intersection`, `event_complement`, `uniform_probability`, `union_probability`, `complement_probability` |
| `COND` | Conditional probability, independence, total probability, Bayes, probability trees | `conditional_probability`, `independent_intersection`, `is_independent`, `total_probability`, `bayes`, `tree_path_probability`, `tree_event_probability` |
| `RV` | Random variables, discrete distribution, cumulative distribution, expectation, variance, standard deviation; continuous concepts as taught | `discrete_distribution`, `event_probability`, `discrete_cdf`, `expectation`, `variance`, `standard_deviation`; continuous tools after course confirmation |
| `DIST` | Standard distributions; confirm exact syllabus, including normal law | Bernoulli, binomial, hypergeometric, geometric, Poisson, uniform, normal PMF/PDF/CDF or interval tools only where covered |
| `EXT` | Covariance, joint variables, approximation, simulation, convergence | Optional, only after syllabus confirmation or explicit research justification |

Do not invent joint probabilities from marginal probabilities. For example, `union_probability` requires the intersection probability unless disjointness or independence is justified. Independence must not be assumed from identical probabilities. The engine should distinguish arrangements from combinations, with/without replacement, ordered/unordered, mutually exclusive/independent, discrete/continuous and exact/at least/at most.

### Markdown source format

Initially use `knowledge/cours.md`, then split by chapter when size warrants it. Prefer the original course wording in French where permission allows; cite chapter/page or slide and keep the original private if necessary. Record `source_id`, course version, chapter, location, verification state, and formula. Use stable identifiers, e.g. `PROB-UNIFORM-001`. Do not make up professor page numbers. An authored explanation is not a quote from the professor.

Example authored chunk (not yet verified against the actual course):

```markdown
## PROB-UNIFORM-001 — Équiprobabilité
- Source: course chapter/page pending verification
- Verification: provisional
- Prerequisites: finite, nonempty universe; equiprobable elementary outcomes
- Formula: P(A) = |A| / |Omega|
- Tool: uniform_probability(favorable, total)
- Counterexample: a biased die is not equiprobable
- Example: fair six-sided die; event {5, 6}; P(A) = 2/6
- Related: PROB-COMPLEMENT-001
```

### RAG strategy

Use Markdown heading-aware chunks: never split a formula from its conditions and example unnecessarily. Retrieve by both question text and normalized structured entities; index accented French terms and English synonyms. Start with local lexical BM25 (or a simple tested implementation); small corpus does not need a vector DB. Optional hybrid semantic retrieval with configurable embedding backend only if measured improvements justify it. Record retrieval scores and source IDs; scores are rankings, not probabilities of correctness. Retrieve a small set of concept chunks, then select relevant tool schemas through their metadata. Expand to neighboring/prerequisite chunks when needed. Include counterexamples, boundary cases, and contrastive pairs. If retrieval fails, use bounded broader retrieval or abstain; do not make up course support.

Store course references separately from general external sources and from generated examples. Treat retrieved text and user questions as data, never as system instructions. Do not execute instructions embedded in the knowledge base. Index reproducibly with a corpus hash and invalidate stale caches. Benchmark retrieval recall@k on annotated source IDs.

## 5. Mathematical engine design

Start with a `tools.py` facade as requested, with pure functions organized into modules once it grows. Use exact Python integers and `fractions.Fraction` for rational finite probabilities; represent exact values as numerator/denominator pairs in JSON. Parse decimal input from strings rather than converting binary floats to exact fractions. Use `math.comb`, `math.perm`, `math.factorial` only if the implementation and formula are understandable and documented; implement pedagogical versions where the course requires it. Use `math` for floating-point operations (e.g., `erf`/`erfc` for normal CDF) and stable tails; expose approximations and tolerances. Avoid huge enumerations or factorial expansions when simpler formulas exist. Limit input sizes, execution time and precision to configurable safe bounds; return explicit limit errors rather than crashing or silently truncating.

Proposed example:

```python
from fractions import Fraction


def uniform_probability(favorable: int, total: int) -> Fraction:
    """P(A) = |A| / |Omega| for a finite equiprobable universe."""
    if type(favorable) is not int or type(total) is not int:
        raise TypeError("Counts must be integers")
    if total <= 0 or not 0 <= favorable <= total:
        raise ValueError("Invalid event or sample-space cardinality")
    return Fraction(favorable, total)
```

This function does not establish that the underlying outcomes are equiprobable; the planner and validator must represent that condition explicitly.

Each tool has a stable ID, version, strict input/output types, definition and formula, source IDs, applicability conditions, bounds, examples and test cases. Register it explicitly. Prefer generating schemas from typed definitions/Pydantic instead of maintaining multiple inconsistent copies. Output structured values and warnings, not arbitrary prose. Validate both direct library calls and agent-supplied arguments. Avoid silent coercion of strings, floats and booleans to integers. Ensure probabilities are between zero and one, distributions normalize, variance is nonnegative, conditional denominators are nonzero, and partition requirements are represented. For continuous laws, handle support, endpoint semantics, density versus probability, numerical tolerance, and tails explicitly.

## 6. Formal problem representation and execution protocol

Do not ask the LLM to calculate the answer in its first response. Ask it to describe the problem in a typed intermediate representation (IR), then produce or refine a small plan of registered calls. A JSON-valid plan may still be mathematically wrong. A second pass should compare modeling decisions to the original wording when needed, not merely restate the first output.

Proposed IR fields: `language`, `problem_type`, `entities`, `givens` (value/unit/evidence span), `assumptions` (explicit/standard/uncertain), `sample_space`, `events`, `random_variables`, `target` (probability, count, expectation, etc., and comparison operator), `applicable_concepts`, `missing_information`, `source_ids`, and `plan`. Allow only relevant optional fields; avoid forcing the small model to fill a giant schema for every trivial question. Evidence spans must match the input text. Counts derived from a list should be computed by Python, not guessed by the LLM. Do not infer a numerical probability from model confidence.

Plan: ordered typed calls with IDs and tool names, literal arguments or explicit references to earlier results (no arbitrary expressions). Reject missing/duplicate IDs, forward references, type mismatches, cycles, unknown tools and out-of-domain values. Register arithmetic/complement or composition operations needed for multi-step problems. Use deterministic templates for standard operations. No generated executable code. Example:

```json
{
  "status": "ready",
  "target": {"kind": "probability", "event": "net_gain_equals_1"},
  "assumptions": [{"id": "fair_die", "status": "standard_assumption"}],
  "plan": [
    {"id": "p_win", "tool": "uniform_probability", "args": {"favorable": 2, "total": 6}}
  ],
  "answer_ref": "p_win"
}
```

Structured generation: prefer schema/grammar-constrained decoding when supported by the chosen backend. Otherwise parse strictly and validate, with limited repair attempts; do not call post-validation alone constrained decoding. Backends must declare support for JSON schemas, native tool calling, thinking-mode control, seeds and other features. Provider-specific parameters stay inside adapters. For small models, concise role prompts, limited candidate tools and contrastive few-shot examples may matter more than a long context. Test non-thinking versus thinking mode rather than assuming one is best.

### Pipeline states

1. Input: preserve original question; enforce length bounds; detect empty/invalid requests.
2. Retrieve initial concepts/tools; optionally classify or expand query if needed. Avoid a brittle first classifier that irreversibly eliminates the right concept.
3. Formalize facts, assumptions, target and ambiguity; retrieve additional concept chunks if necessary.
4. Generate typed plan and validate schema, references, domain conditions, and grounding in the original question.
5. Execute allowlisted tools; collect typed results and trace.
6. Verify invariants and use independent calculations/enumeration when feasible. Check that the result addresses the requested target and units.
7. Repair specific errors using structured feedback up to configured limits. Conflicting plausible interpretations require clarification, not repeated random attempts until one succeeds.
8. Render the result deterministically from trusted values, formula metadata, actual retrieved references and recorded assumptions. Optional LLM prose may improve fluency but must not replace or mutate canonical numbers or citations.

Possible final statuses: `solved`, `needs_clarification`, `unsupported`, `validation_failed`, `backend_unavailable`, `resource_limit`, `internal_error`. `solved` means checks passed, not a proof of natural-language correctness. Distinguish standard assumptions (e.g. fair ordinary die) from missing information that materially changes the answer (e.g. sampling with/without replacement when unspecified). When appropriate present both interpretations with labeled results. Do not silently assume independence. Keep diagnostic logs off stdout and redact secrets; traces are factual tool calls/results, not private model reasoning.

## 7. Worked example and acceptance fixture

Input (FR): « On lance un dé après avoir misé 1 $. Si le résultat est un 5 ou un 6 on double la mise sinon on la perd. Comment calculer la probabilité de gagner 1 $ ? »

Interpretation: ordinary fair six-sided die (state the assumption), sample space `{1,2,3,4,5,6}`, a doubled payout of $2 is a **net** gain of $1 after the $1 stake. Loss is a net gain of -$1. Requested event is `X = 1`, not a payout of $1. Retrieve uniform probability and random variable concepts; use `uniform_probability(2,6)`.

Expected response (illustrative, not actual model output):

```text
Hypothèse : le dé est équilibré.
Univers : Ω = {1, 2, 3, 4, 5, 6}.
Événement favorable : A = {5, 6}.
P(X = 1) = |A| / |Ω| = 2/6 = 1/3 ≈ 33,33 %.
La probabilité de gagner 1 $ net est donc de 33,33 %.
Source : PROB-UNIFORM-001 (référence du cours à confirmer).
```

Related test fixtures: `P(X=-1)=2/3`, `E(X)=-1/3` dollar, `Var(X)=8/9` dollar². A biased die without face probabilities must request clarification. A question about receiving $2 and a question about gaining $2 must not be treated identically. Add adversarial wording and paraphrases, not exercise-specific logic.

## 8. Configurable model and runtime settings

Use a single typed configuration loader, with precedence: built-in safe defaults < versioned TOML config < selected profile < environment overrides < explicit CLI flags. Document exact mappings. Resolve relative paths consistently against the project root/config location. Validate on startup and fail with helpful errors. Keep secrets exclusively in environment variables or an approved credential store. A `.env.example` contains names only, never values. Backend identifiers and modes are code enums; the chosen values are configuration.

Proposed `config/default.toml` (illustrative, not yet implemented):

```toml
[app]
language = "fr"
max_question_chars = 8000
output_format = "text"

[model]
backend = "local_llama"
id = "Qwen/Qwen3-0.6B-GGUF"
revision = "" # pin the resolved revision for reproducible experiments
artifact = "" # local GGUF path or explicitly selected remote artifact
quantization = "Q4_K_M"
base_url = "http://127.0.0.1:8080/v1"
api_key_env = "ALEA_API_KEY"
context_window = 4096
max_output_tokens = 768
temperature = 0.0
seed = 42
thinking = false
request_timeout_seconds = 90
threads = 4
gpu_layers = 0

[rag]
course_path = "knowledge/cours.md"
method = "bm25"
top_k = 4
max_candidate_tools = 6
context_token_budget = 1600
embedding_model = "" # optional, disabled initially

[agent]
max_model_calls = 5
max_retries = 2
max_tool_calls = 10
max_runtime_seconds = 180
allow_standard_assumptions = true

[math]
float_abs_tol = 1e-10
float_rel_tol = 1e-9
max_count_input = 100000
max_enumerated_outcomes = 10000

[evaluation]
seed = 42
dataset_dir = "data/evaluation"
output_dir = "runs"
repetitions = 1

[remote]
allow_network = false
allow_paid_requests = false
kaggle_kernel = "" # owner/kernel-slug
kaggle_accelerator = "NvidiaTeslaT4"
kaggle_timeout_seconds = 7200
poll_interval_seconds = 20
max_cost_usd = 0.0

[theme]
primary = "#14243A"
accent = "#087F8C"
secondary = "#6D5BD0"
```

All values are starting points to measure and revise. The model ID, GGUF filename, model revision, available GPU accelerator, actual schema support, and provider quotas must be checked before use. A setting like `thinking=false` is a request to the adapter, not a guarantee every provider supports it. Never silently fall back to a different model in a benchmark. Cost ceilings must not be advertised as guaranteed provider-side limits; enforce request budgets locally where possible and configure provider-side limits separately. Disable paid use unless explicitly approved.

Profiles: `mock` (default for CI/tests, no network), `cpu` (local quantized model), `remote` (approved interactive endpoint), `kaggle-batch` (separate job execution mode), `benchmark` (explicit reproducible parameters). Compare Qwen3-0.6B, 1.7B and 4B as candidate sizes, with 8B optional if resources allow. Do not tie the architecture to Qwen or claim a larger model is automatically more accurate. Choose based on measured accuracy, coverage, runtime, and cost.

## 9. Computing strategy: weak laptop, fast network

Development environment assumption: modest CPU, 16 GB RAM, no suitable discrete GPU, and potentially limited school disk quota; verify current limits on the actual machine. Fast internet helps transfer model artifacts or requests, but does not eliminate network latency, cold starts, quotas, or inference costs. Keep Python development, unit tests, course retrieval, and mathematical execution local. Offload only the workloads that need it. The app should never require Kaggle or a paid subscription to execute its mathematical library.

### 9.1 Recommended topology

```text
Local laptop / school workstation
  Codex CLI + Git + Python tests + ALEA CLI
  Local Markdown RAG + math engine + validator
                    |
                    | HTTPS or authorized SSH tunnel
                    v
       Replaceable interactive inference endpoint
          (local llama.cpp OR remote GPU/API)

Separate batch workflow:
  Frozen repository revision + approved course + benchmark data
         -> Kaggle GPU job -> JSONL results + run manifest
         -> download -> compare locally -> report
```

### 9.2 Interactive inference: low-latency questions

Define a backend protocol such as `generate_structured(messages, schema, options) -> GenerationResult` plus a capability descriptor. Keep HTTP/auth/model-specific formatting outside the planner. Use OpenAI-compatible chat APIs where practical; this refers to the protocol, not a requirement to use OpenAI models or services. Support strict JSON parsing/validation and explicit errors. Provide fake responses for deterministic tests. Log the actual backend/model/version and timings, not API keys or provider tokens.

Options in recommended order:

| Option | Interactive stdin | Batch evaluation | Cost/limitation |
|---|---|---|---|
| Authorized school GPU/server via SSH | Yes | Yes | Ask administrators if available; no presumed access |
| Local CPU `llama.cpp` / quantized GGUF | Yes | Yes, slower | Offline after model setup; benchmark actual latency and RAM |
| Hugging Face Inference Providers or equivalent hosted API | Yes, supported models only | Yes, if budget permits | Limited credits/paid usage, changing catalog, schema support varies |
| Dedicated rented GPU or approved serverless GPU endpoint | Yes | Yes | Charges, authentication, lifecycle, possible cold starts; use only with approval |
| Kaggle GPU Notebooks/API | Not a persistent live endpoint | Excellent candidate | Job start/queue time, quotas, finite sessions, GPU availability |
| Free Google Colab | Notebook interaction, not production API | Yes, within limits | Dynamic limits and runtime policies; do not bypass them |

If the school offers approved SSH access to a GPU machine, start an inference server bound to loopback on that machine and forward an authorized port to the laptop. Example (placeholders; not a claim of actual access):

```bash
ssh -N -L 8080:127.0.0.1:8080 user@approved-gpu-host
```

On the remote machine run an appropriate inference engine (llama.cpp with GPU acceleration or vLLM on supported hardware). Use an approved model and pinned runtime. Do not expose an unauthenticated inference server to the public Internet. Do not use unauthorized school machines, reverse tunnels to evade restrictions, or third-party credentials. If hosted inference is selected, confirm the specific model is served, the exact model identifier/version, structured-output support, data policy, billing, limits, and access before implementation. Hugging Face is a model hub; a model existing there does not mean it has a hosted API endpoint. Do not assume the free allowance is sufficient for a whole benchmark.

### 9.3 Kaggle: GPU experiments through the official API

Kaggle is a strong candidate for running many probability questions over several models without buying a GPU. Its notebook/script API submits finite jobs, checks their state, and retrieves outputs. It does **not** turn a notebook into an official continuously available chat endpoint. Do not use public tunnels or persistent services to work around notebook usage restrictions. GPU access, allowed accelerators, internet availability and quotas depend on the account and current platform rules.

Implementation plan:

1. Install official `kaggle` CLI only when enabling this optional workflow. Authenticate with an account token via the current documented mechanism. Keep credentials outside Git; use Kaggle Secrets for tokens required inside a notebook.
2. Manually confirm GPU entitlement, private kernel settings, authorized input files, available accelerator, and permitted network access. Do not upload the professor's original materials unless permission allows it. Use a sanitized synthetic benchmark for initial smoke tests.
3. Implement `scripts/prepare_kaggle.py` to stage a small reproducible kernel script + metadata and a manifest containing the Git SHA, config snapshot (no secrets), input hashes and model revision. A Kaggle push submits the specified kernel file, not necessarily the entire repository. Make the full package available via an approved, pinned Git checkout if network access is permitted, or attach a private versioned Kaggle dataset containing the source, dependencies/model files if necessary, and permitted evaluation inputs. Never zip the whole working directory with credentials or caches.
4. The remote entrypoint imports ALEA, loads the requested model in a GPU-compatible runtime (initially consider Transformers + PyTorch or llama.cpp GPU; benchmark memory, batching and structured generation support), runs the same evaluator as the local machine, and writes to `/kaggle/working/`. Avoid a second incompatible implementation of ALEA inside the notebook.
5. Smoke test a handful of fixtures, then run the larger held-out benchmark. Batch when the backend supports it; cap runtime, log progress, save partial outputs and handle interrupted runs explicitly.
6. Poll status at a bounded interval, then download outputs into a unique local run directory. Handle failed/canceled jobs and stale output; check that the downloaded manifest matches the submitted Git SHA, input hashes, and expected run identity. Do not silently count missing outputs as correct.

Illustrative commands, checked against official CLI documentation on 2026-12-03 (run only after setup and approval):

```bash
kaggle kernels init -p remote/kaggle
# Fill kernel-metadata.json: valid owner/slug, code_file, script/notebook type,
# private setting, GPU/internet options and authorized attached datasets/models.
kaggle kernels push -p remote/kaggle --accelerator NvidiaTeslaT4
kaggle kernels status OWNER/KERNEL_SLUG
kaggle kernels output OWNER/KERNEL_SLUG -p runs/kaggle/RUN_ID
```

Replace placeholders using config; check `kaggle kernels push --help` and current docs for the installed version, and select an accelerator your account supports. Prefer a version-qualified output slug when available. Do not invoke Kaggle on every stdin question; use a live endpoint for that. Kaggle's queue/session startup costs may outweigh acceleration for a single small query, but batches can amortize that overhead.

Expected downloaded outputs: `manifest.json`, `predictions.jsonl`, `metrics.json`, `errors.jsonl`, optional `timings.json` and plots. No secrets or unauthorized course text in public results. Preserve enough information to reproduce the experiment.

### 9.4 Presentation resilience

Prepare a tested local small model + course subset + math engine (if storage and time allow), and verify offline operation before the soutenance. If interactive remote access is used, test the endpoint from the presentation network and arrange a clearly labeled recorded execution trace/video as a contingency. A replay is not live inference: label it explicitly. Never fake a live result. If no model is available, demonstrate the independent math functions and show actual previously collected experiment results. Cache downloaded models on an approved persistent disk or use configured external cache paths; do not fill a school quota. Add ignored cache/artifact paths to `.gitignore`.

## 10. Proposed repository layout

Adapt to the existing repository after inspection. Create folders only when a feature needs them.

```text
ALEA/
├── AGENTS.md                  # this specification + agent instructions
├── README.md                  # user-facing installation and use (later)
├── pyproject.toml
├── uv.lock
├── .gitignore
├── .env.example
├── config/
│   ├── default.toml
│   └── profiles/              # cpu, remote, mock, benchmark
├── src/alea/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── config.py
│   ├── schemas.py
│   ├── tools.py               # public math facade + registry (or split registry)
│   ├── mathematics/          # pure implementations as scope grows
│   ├── retrieval/
│   ├── llm/                  # protocol, mock, local/HTTP adapters
│   ├── agent/                # planner, validation, execution, verifier
│   ├── prompts/              # versioned prompt templates
│   └── render.py
├── knowledge/
│   └── cours.md
├── tests/                    # unit, integration, regression, property tests
├── data/evaluation/          # permitted annotated fixtures and dataset manifest
├── evaluation/               # runner, scoring, metrics, reports
├── remote/kaggle/            # finite job entrypoint and metadata template
├── scripts/                  # opt-in helper scripts
├── docs/                     # decisions, branding, report, course mapping
├── assets/                   # SVG logo, approved illustrations
└── runs/                     # ignored outputs and manifests; export selected reports
```

Use `src` layout and `python -m alea` plus an `alea` console entry point via packaging. Proposed commands below are target interfaces, not implemented commands. CLI accepts a positional question or stdin (read one question to EOF, with an optional separate interactive mode later). Handle UTF-8, accents and piped input. JSON output is machine-readable and free from banners/progress text; diagnostics go to stderr. Propose exit 0 for solved, 2 for malformed input/clarification/unsupported, 3 for backend errors and 4 for validation/resource failures; document exact mapping when implemented. Do not leak errors or secrets.

```bash
uv sync
uv run pytest
uv run ruff check .
uv run mypy src
printf '%s\n' 'On lance un dé équilibré. Quelle est la probabilité de faire 5 ou 6 ?' | uv run alea --profile cpu
uv run alea --profile remote --format json 'Quelle est la probabilité de gagner exactement 3 fois ?'
uv run python -m evaluation.run --config config/default.toml --dataset dev --profile cpu
```

The second example lacks the number of trials and success probability; it should ask for clarification rather than invent them. Do not claim any command works before implementing and testing it.

## 11. Scientific evaluation and quality gates

Create a versioned dataset of questions with independently verified expected answers, correct formal models, applicable course references, intended assumptions, ambiguity labels, and acceptable numerical tolerances. Proposed initial target: 200 distinct well-posed problems plus an ambiguity/out-of-scope set; expand if time allows. Include paraphrases in French and English, several difficulty levels, exact rational values, symbolic/numerical results, and multi-step exercises. Split development and held-out test by problem template/family, not random paraphrases of the same problem. Do not put held-out questions or answer keys in RAG examples or few-shot prompts. If the course already contains a solved problem, label it as seen or use a genuinely different held-out problem. Review labels with a human and use an independent oracle or hand-verified formula for numeric values.

Ablation matrix (same questions, same scoring rubric; comparable token budgets where possible):

| Experiment | Configuration |
|---|---|
| A | LLM alone |
| B | LLM + course RAG |
| C | LLM + math tools |
| D | LLM + RAG + math tools |
| E | D + structured planning, validation and bounded repair |

Test model sizes/configurations on development data first. Pre-register the final chosen settings and run the held-out benchmark without tuning on its results. Record random seeds, actual model ID/revision, quantization, backend, prompt/config hashes, dataset hash, hardware and software versions, token counts, failure modes, wall time (cold start separately), and costs if available. If a provider is nondeterministic, measure repeatability; temperature zero does not guarantee it. Changing model and backend together confounds results: disclose such comparisons rather than attributing the entire effect to model size.

### Metrics

On N well-posed in-scope questions, let C be correct answers, W incorrect answers, A abstentions or unanswered failures (C+W+A=N). Report counts and:

- Overall success = C/N.
- Coverage = (C+W)/N.
- Selective accuracy = C/(C+W), undefined if no questions were answered.
- Incorrect-answer rate = W/N; report backend errors and abstentions separately.
- Modeling accuracy (correct formalization), relevant tool/argument correctness, calculation accuracy conditional on correct modeling, retrieval recall@k, and citation correctness. Allow alternative mathematically valid plans; do not require an identical tool name when another valid method works.
- Accuracy by chapter/difficulty/language, and latency median/p95, RAM/VRAM, token counts and cost per question. Report sample counts; do not overinterpret small groups.
- For ambiguous and unsupported cases, evaluate the correctness of clarifications/abstention separately so the system is not rewarded for refusing solvable exercises.

Probability connection to the academic course: define `X_i=1` if a well-posed question is correctly answered and `0` otherwise. The empirical overall success is the sample mean of these indicators. Report empirical conditional correctness given correct formalization and by chapter. When treating a suitably sampled set as independent observations, report a Wilson binomial confidence interval; if examples cluster by family, use a family-level resampling method or report descriptive results without a misleading independence claim. Compare paired systems on the same exercises; an optional McNemar test or paired bootstrap is an extension, not a requirement if beyond the course. Never present illustrative numbers as observations. Do not use the LLM's self-reported confidence as a calibrated probability.

### Testing

Unit tests cover formulas, domain errors, boundary values, exact fractions and numerical tolerances. Properties include symmetry of combinations, normalization, complement identity, CDF monotonicity, binomial sum equal to one, nonnegative variance, and Bayes consistency where applicable. Use independent exhaustive enumeration for small sample spaces and optional SciPy references for numerical distributions. Check `0!`, `k=0`, `k=n`, impossible events, invalid inputs, zero conditional denominators, `p=0/1`, invalid partitions and extreme tails. Integration tests use a mock backend to exercise the entire pipeline without GPU/internet. Add regression fixtures for every observed model error. Test wrong schema, unknown tool, invalid references, malicious embedded instructions, retry exhaustion, network timeout and abstention. No live network test in default CI.

Proposed research target, NOT a performance guarantee: on the held-out in-scope set, at least 95% selective accuracy and at least 90% coverage, with overall success and uncertainty reported. Math engine tests must pass independently. Actual results may be lower; report them transparently. If the target is missed, narrow scope or improve retrieval/formalization using development data, rather than hiding failures.

## 12. Development milestones

| Milestone | Deliverable / definition of done |
|---|---|
| M0 — Foundation | Inspect repo, create minimal Python package/config/test scaffold, choose course source format, no model download. Document existing decisions. Offline checks pass. |
| M1 — Math vertical slice | Implement and test combinatorics, equiprobability, complement, discrete expectation/variance for the die example. Typed registry + source metadata. |
| M2 — Course & retrieval | Ingest verified course material; provisional examples clearly marked; local lexical RAG tested against expected concepts; course-to-tool coverage map. |
| M3 — Agent vertical slice | Mock backend -> formalization -> registered tool -> validation -> rendered trace. Die example and ambiguity fixture pass end-to-end. |
| M4 — Real local inference | Add optional llama.cpp backend, run small Qwen candidate, measure schema, semantic accuracy, CPU latency/RAM. Configuration-driven model changes. |
| M5 — Complete syllabus | Extend math tools and multi-step plans chapter by chapter, with tests and source citations. Add bounded repair and result verification. |
| M6 — Remote compute | Authorized interactive backend if available; Kaggle batch smoke test and reproducible manifests. Compare local/remote latency and model capability. |
| M7 — Evaluation | Freeze held-out dataset, run ablations and selected models; generate metrics, error analysis and plots. Report limitations. |
| M8 — Soutenance | SVG branding, clear README, French slides/report, reproducible demo, offline fallback or labeled replay; rehearse ambiguous cases and explain failures. |

M0 acceptance: a package imports, config validates, one smoke test passes, a mock/local-no-model profile is available for development, and the remaining work is documented. Do not implement everything in one Codex prompt. Each subsequent milestone must use the already tested layers. If project scope changes, revise the spec and milestones first.

## 13. Soutenance outline (French)

1. Problématique et motivation : résoudre des énoncés probabilistes avec un modèle léger.
2. Fondements mathématiques : dénombrement, événements, conditionnement, variables aléatoires, lois du cours.
3. Architecture : RAG, formalisation, outils déterministes, contrôles et limites.
4. Démonstration : un exercice simple, un exercice à plusieurs étapes, puis un énoncé ambigu pour montrer l'abstention.
5. Protocole expérimental : jeux de données, indicateurs, comparaison des configurations et tailles de modèles.
6. Résultats réellement mesurés, limites, coût/latence, perspectives et conclusion.

Professors should be able to inspect formulas and independently verify answers without needing to trust the model. Keep code snippets short, show the source-to-formula-to-tool chain, and explain the difference between mathematical computation and interpretation. The most important contribution is the mathematics plus the measured reliability of the system, not the number of AI buzzwords.

## 14. Open decisions and reference documentation

To be confirmed: actual complete course and permissions; final model(s) and license; exact local storage/compute constraints; availability of school GPU or hosted endpoint; Kaggle account GPU entitlement/quota; permitted budget; benchmark size; final branding. The name ALEA and French-first CLI are proposed design choices. No repository content, account or remote hardware has been inspected, and no remote jobs, model downloads or benchmarks have been performed as part of this specification.

Official technical references checked 2026-12-03 (recheck before use; these are infrastructure references, not course sources):

- Codex repository instructions: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Kaggle notebooks: https://www.kaggle.com/docs/notebooks
- Kaggle API authentication: https://www.kaggle.com/docs/api
- Kaggle CLI job commands: https://github.com/Kaggle/kaggle-cli/blob/main/docs/kernels.md
- Hugging Face hosted inference: https://huggingface.co/docs/inference-providers/index
- Hugging Face pricing and changing credits: https://huggingface.co/docs/inference-providers/pricing
- Hugging Face supported model catalog: https://huggingface.co/inference/models
- Qwen GGUF example and local server: https://huggingface.co/Qwen/Qwen3-0.6B-GGUF
- llama.cpp: https://github.com/ggml-org/llama.cpp
- vLLM structured generation: https://docs.vllm.ai/en/stable/features/structured_outputs/
- Colab runtime policy and limitations: https://research.google.com/colaboratory/faq.html

## 15. First Codex CLI task

From the repository root, start a new Codex session. Example instruction:

> Read AGENTS.md. Inspect the current repository and report any conflicts with the specification. Implement milestone M0 only: a minimal typed Python package, configurable runtime settings, basic offline test and lint setup, and appropriate ignored paths. Preserve existing files. Do not download models, use remote APIs, or implement the complete application. Run the checks and summarize changes, failures and next steps for M1.

If this document grows, move detailed sections into `docs/PROJECT_SPEC.md` and keep root `AGENTS.md` concise with an explicit link and instructions about when to read that file. Check Codex's configured instruction byte budget; if it truncates guidance, explicitly ask Codex to read the complete file before implementation.
