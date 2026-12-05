# ALEA

Agent Logique d’Évaluation de l’Aléatoire, an academic probability project at ENSA Khouribga.
M1 provides an offline Python library for finite counting, probabilities and
discrete moments. M2 retrieves course concepts and candidate tools offline.
M3 validates and executes structured plans. The planner can use an offline
mock, local llama.cpp or an authorized remote endpoint. Phase B provides
60 mathematical tools alongside 61 provisional notes. Tool availability and
knowledge retrieval are independent run resources.

## Phase C status

Use the provider diagnostic before a live demo. It queries the configured
model listing and runs a short dice plan through validation and execution.
The response reports the configured format, whether the fixture matched,
request duration and token usage if the server supplies it.

```sh
uv run --locked --offline alea diagnose --profile mock --format json
uv run --locked --offline alea diagnose --profile local --format json
uv run --locked --offline alea interactive --profile local --trace
NO_COLOR=1 make run ARGS="--profile local"
```

The remote diagnostic uses the same explicit network and billing settings
as `solve`. The mock diagnostic checks the offline pipeline. No live model
endpoint or authorized original course document was available in this checkout.
The Phase C implementation has offline verification, with live inference,
course reconciliation, the measured benchmark and a Kaggle smoke job still
pending.

- Configure and freeze the development and held-out runs using the
  [benchmark protocol](docs/benchmark.md).
- Ingest authorized originals using the
  [course ingestion guide](docs/knowledge.md).
- Stage a finite authenticated remote experiment with the
  [Kaggle batch guide](docs/kaggle.md).
- Rehearse the presentation and offline demo with the
  [soutenance guide](docs/soutenance/README.md).

## Launch ALEA

After `make install`, use a configured profile from the repository root.

```sh
make run ARGS="--profile local"
alea interactive --profile remote --set app.language en
alea solve --profile local --trace 'Combien de combinaisons de 3 objets parmi 8 ?'
printf '%s\n' 'How many ordered arrangements of 3 from 8 without replacement?' |
  alea solve --profile local --set app.language en --format json
```

In a terminal, `alea` opens the prompt. With piped input, it reads one question
to EOF. Explicit `interactive` handles one question per line and produces JSON
Lines when configured for JSON. Use `/quit`, Ctrl-D, or Ctrl-C to exit. Each
question is independent. If ALEA asks for a missing detail, resubmit the
exercise with that detail. Prompts and the banner go to stderr. Interactive
output is compact by default. Use `--trace` to show steps or `--no-trace` to hide
them. Citations and assumptions are included in compact answers.

### Local llama.cpp

Start a compatible `llama-server` with an already available GGUF. The local
profile uses Qwen3-0.6B as an experimental alias. Other models work by selecting
their served alias and capabilities. Example server command for a CPU run:

```sh
llama-server --model /path/to/model.gguf --alias Qwen3-0.6B \
  --host 127.0.0.1 --port 8080 --ctx-size 4096 --threads 4 --gpu-layers 0
alea interactive --profile local
```

Set the artifact path, context size, threads and GPU layers on the server.
The selected GGUF determines quantization. Corresponding ALEA settings can
record the deployment values. ALEA connects to the running server and leaves
process and model management to the operator. CPU inference needs sufficient
RAM for the model and context. GPU offloading requires a matching llama.cpp
build and sufficient VRAM. Mock and remote modes require only Python on the
client. [llama.cpp server reference](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md)
· [Qwen3-0.6B GGUF model card](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF)

### Authorized remote inference

For a school GPU server given approved SSH access, bind the inference service
to loopback on the server and forward its port to the client:

```sh
ssh -N -L 8080:127.0.0.1:8080 user@approved-gpu-host
```

Use `--profile local` through the tunnel for llama.cpp, or select
`--profile remote` for another compatible server. A self-managed remote
endpoint can use the following settings after authorization:

```sh
alea interactive --profile remote \
  --set model.base_url https://inference.example.org/v1 \
  --set model.id served-model \
  --set model.billable false \
  --set remote.allow_network true
```

For an approved hosted provider, use its HTTPS Chat Completions base URL and
exact served model ID. Set the credential in the environment variable named
by `model.api_key_env`. For example, Hugging Face documents
`https://router.huggingface.co/v1` with a token via `HF_TOKEN` and
provider-dependent model capabilities. Set `remote.allow_network=true` and
enable `remote.allow_paid_requests` only with authorization for billed usage.
The remote profile treats requests as billable by default. Remote requests
contain the question, selected concept metadata and, on repair, bounded
feedback from the preceding proposal. Retrieval and calculation remain local.
[Hugging Face Chat Completions reference](https://huggingface.co/docs/inference-providers/tasks/chat-completion)

### Inference settings

- `model.structured_output` selects `json_schema`, `json_object`, or `text`.
  Schema mode sends per-tool constraints based on the retrieved signatures.
  JSON object mode asks the server for JSON. Text mode relies on prompt
  instructions. All modes pass through the same strict local validator.
  Change the mode explicitly if a server rejects the configured format.
- `model.temperature` and `model.max_output_tokens` are sent in the request.
  Set `model.send_seed=true` for endpoints that support `model.seed`.
  The local adapter sends `model.thinking` as a llama.cpp chat-template
  option. Whether it takes effect depends on the model template.
- `model.request_timeout_seconds`, `model.max_prompt_bytes` and
  `model.max_http_response_bytes` bound the transport. The server enforces its
  token context window. Reduce retrieval limits if the chosen context is small.
  `agent.max_retries` and `agent.max_model_calls` bound plan repair.
  HTTP, authentication and transport failures end the request.
- The bundled prompt can be edited at `src/alea/prompts/plan.txt` or overridden
  with `model.prompt_path`. The file uses UTF-8.

## Solve a scripted probability exercise

Run these commands from the repository root in the installed environment.
Each demo name supplies the full scripted question to the same retrieval and
planning pipeline used by stdin. The mock recognizes the exact demonstration
questions. The registry computes each answer locally. Other wording can
produce an abstention.

```sh
alea solve --demo win
alea solve --demo loss
alea solve --demo mean
alea solve --demo variance --format json
alea solve --demo combinations --set app.language en
alea solve --demo arrangements --set app.language en
alea solve --demo normal
alea solve --demo joint
alea solve 'On lance un dé après avoir misé 1 $. Si le résultat est un 5 ou un 6 on double la mise sinon on la perd. Comment calculer la probabilité de gagner 1 $ ?'
printf '%s\n' 'Quelle est la probabilité de faire 5 ou 6 avec un dé biaisé ?' | alea solve
```

Prefix commands with `uv run --locked --offline` if the environment is inactive.
The four computed results are 1/3, 2/3, −1/3 dollar and 8/9 dollar².
The biased-die fixture asks for the relevant face probabilities. The normal
demo returns an approximate density and the joint-law demo abstains. The JSON
response includes the corpus fingerprint, candidate tools, attempts, step
formulas, resolved arguments, computed values, verification and source
provenance. Each executed step records its tool version and the paths of any
references. For example, `/distribution/0/1` identifies the probability in the
first distribution row. Fractions use integer numerator and denominator fields.

### Independent resource modes

The same `solve` pipeline accepts no resources, knowledge only, tools only, or
both. Tool execution is authorized by the immutable catalog selected for that
run. A source ID is optional on a calculation step; when supplied, it must name
a retrieved concept associated with that tool. Citations document support and
do not authorize execution. Tool candidates are ranked independently from
course-note retrieval, with relevant notes providing an additional ranking
signal. An empty or absent knowledge directory is valid.

```sh
# D — full ALEA
alea solve --profile local 'On lance un dé équilibré. Quelle est la probabilité de 5 ou 6 ?'

# C — tools without RAG (scripted offline pipeline demonstration)
alea solve --profile mock --no-rag --demo win

# B — RAG without mathematical tools; theoretical answer requires citations
alea solve --profile remote --no-tools --policy verified 'Explain equiprobability.'

# A — model only; direct numeric prose is computationally unverified
alea solve --profile remote --no-rag --no-tools --policy experimental 'Estimate this probability: ...'

# Inspect actual resources for a run
alea inspect --format json
alea inspect --format json --no-rag --no-tools
alea inspect --exclude-tool uniform_probability --exclude-source PROB-UNIFORM-001
```

The local or remote examples require a configured inference service; they do
not fall back to the mock. The mock recognizes only its fixed demo questions or
caller-supplied JSON responses in tests. It does not demonstrate natural-
language accuracy. Experimental direct responses are marked
`verification.calculation` as `unverified` in JSON and labeled in terminal
output. In verified mode, direct theoretical responses need retrieved sources
and cannot include an uncomputed numerical claim.

To add an independently discoverable function, define it in one of the trusted
fixed modules in `alea.mathematics` and use
`alea.mathematics.tooling.authorized_tool` with a stable source ID, applicability
conditions and a checked example. Discovery scans only the fixed trusted module
objects; it does not import arbitrary files or third-party plugins. A new
mathematical module would require explicitly adding that module to the trusted
set. Remove the decorator/function to remove a dynamically declared tool;
remove dependent callers and public exports as well when applicable. The
existing 60-tool metadata and public `alea.tools` exports remain compatible.

### Provider and plan interface

Call `alea.agent.solve(question, settings, provider)`. The optional provider
uses the configured backend. A provider receives a `Request` with the original
question, retrieved knowledge and candidate tools, the run-scoped authorized
catalog, answer policy, attempt number and, on correction, the previous
response and validation feedback. It returns JSON text. For scripted tests,
`MockProvider(responses=(invalid_json, corrected_json))` returns one response
per attempt and repeats the final one if further corrections are requested.

```json
{
  "status": "ready",
  "assumptions": [],
  "grounding": {"evidence": "perdre si 5 et 6 gagnent", "source": "RV-NET-GAIN-001"},
  "steps": [
    {"id": "win", "tool": "uniform_probability", "args": {"favorable": 2, "total": 6}, "source": "PROB-UNIFORM-001"},
    {"id": "lose", "tool": "complement_probability", "args": {"p": {"ref": "win"}}, "source": "PROB-COMPLEMENT-001"}
  ],
  "answer_ref": "lose"
}
```

This example uses the loss question. The optional `grounding` field links a
verbatim passage in the question to a retrieved modeling note. A grounding object can also carry a
`target` label and a `unit` string, empty if dimensionless. Supply both fields
when labeling a result. The validator checks the passage and source ID. The renderer takes the citation and its
verification state from the retrieved note. The JSON `verification` field
reports the status of the calculation and marks the interpretation unverified.

Steps require tools in the current run catalog, not source mappings. A step's
optional source must be present in retrieval and associated with that tool.
Modeling grounding still requires exact question evidence and a retrieved
source. Integers, exact fraction objects, nested arrays and references to
earlier results are supported. The final reference selects a computed value.
A terminal provider response has exactly `status` and `message`, with status
`needs_clarification` or `unsupported`.

`model.backend` selects the provider. The default is `mock`. Retrieval uses the
existing `rag` settings and execution uses the configured `math` limits.
Under `agent`, `max_plan_steps`, `max_response_chars` and `max_argument_depth`
bound each proposed plan. `max_result_bits` bounds exact output components.
`max_model_calls`, `max_retries` and `max_tool_calls` bound the entire solve,
including failed calls. The runtime deadline is cooperative between synchronous
operations. Setting `detailed_trace=false` omits argument values.
Setting `allow_standard_assumptions=false` requires confirmation of listed
assumptions before execution. Facts stated in the exercise may be used directly.

Solve exits 0 when solved, 2 for clarification, unsupported or malformed input,
3 for provider unavailability and 4 for resource, validation or invariant
failure. Passing the checks establishes numerical and structural properties.
Assessing whether a plan accurately models new wording remains a separate task.

## Retrieve course concepts

From the repository root, after installation:

```sh
uv run --locked --offline alea retrieve 'Combien de tirages ordonnés sans remise ?'
printf '%s\n' 'What is the expected value?' | uv run --locked --offline alea retrieve --format json
uv run --locked --offline alea coverage
uv run --locked --offline python -m alea.retrieval.evaluate
```

In Python, call `retrieve(question, load_settings().rag)` from
`alea.retrieval`. The result carries a corpus SHA-256, ranked concept records
with BM25 scores, complete Markdown excerpts, provenance, verification status,
formulas and conditions. Candidate records describe registered Python parameter
and return types, versions and source IDs. Retrieve treats Markdown as data.
The caller decides whether a concept applies to the question before using any tool.

`matched` indicates a lexical match. `no_match` means no indexed term cleared
the score filter. `context_limit` means matches exceeded the budget.
`empty_query` reports blank input and exits 2. Other retrieval statuses exit 0.
Input, configuration and corpus errors exit 2 with diagnostics on stderr.
JSON goes to stdout. The coverage command lists every ingested source ID and
its registered tools, with an empty array for unmapped concepts in JSON.

| Retrieval setting | Effect |
| --- | --- |
| `rag.course_path` | UTF-8 Markdown file or directory containing chapters. Directory indexing recursively sorts `*.md`, skips symlinks and excludes originals under `sources/`. |
| `rag.vocabulary_path` | TOML file with stop words and bilingual synonym groups. Longest phrases match first, before stop-word removal. |
| `rag.bm25_k1`, `rag.bm25_b` | Term-frequency saturation (≥ 0) and length normalization (0–1). |
| `rag.verified_boost` | Multiplier bonus for relevant verified notes. |
| `rag.title_weight` | Weight of matching concept headings. Set to zero to use body and heading terms together in BM25 without a heading bonus. |
| `rag.min_score`, `rag.top_k` | Minimum BM25 score and maximum ranked sources considered. Zero-overlap sources are always omitted. Source ID breaks score ties. |
| `rag.max_candidate_tools` | Maximum distinct registered schemas, ranked from tool ID, description, formula and applicability, with an additional signal from matching course concepts. |
| `rag.context_token_budget` | Upper bound on estimated context units. Each word or punctuation mark in a compact JSON hit or schema counts as one unit. The diagnostic envelope is excluded. Model-specific tokenization belongs in the future backend. |

To extend the course, follow an existing `## STABLE-ID — Title` section. Start
each section with contiguous single-line metadata bullets for `Source`,
`Verification`, and `Applicability`, plus optional `Formula` and comma-separated
`Related` IDs. Keep definitions, examples, counterexamples and any more detailed
citation in the section. Cite only material the project has permission to use.
The retrieval call rebuilds its small index from the configured files.
The note index uses bilingual course text. Tool schemas are ranked separately
from registered metadata and remain discoverable when there are no notes. The
query normalizer recognizes repeated letters in uppercase or quoted words
when an exercise asks about arranging letters. It adds a retrieval term
for multiset permutations and leaves counting to the registered tool.

The development evaluation uses expected source IDs in
[data/evaluation/retrieval-dev.jsonl](data/evaluation/retrieval-dev.jsonl).
For each query it divides the number of expected IDs present in the returned
context by the number annotated, then averages across queries. Set
`ALEA_RAG__TOP_K` to compare cutoffs. See [M2 progress](docs/progress.md)
for measured recall, coverage and limitations.

## Worked example — net gain on a fair die

Stake $1 on a fair six-sided die. A 5 or 6 returns $2 including the stake,
for a net gain of $1. Each of the other four faces returns $0, for a net
gain of −$1. After installation, this example runs in `uv run --locked --offline python`.

```python
from alea.tools import (
    complement_probability,
    expectation,
    uniform_probability,
    variance,
)

faces = range(1, 7)
winning_faces = {5, 6}
win = uniform_probability(len(winning_faces), len(faces))
lose = complement_probability(win)
net_gain = [(2 - 1, win), (0 - 1, lose)]
print(win, lose, expectation(net_gain), variance(net_gain))
# 1/3 2/3 -1/3 8/9
```

The mean is (+1)(1/3) + (−1)(2/3) = −1/3 dollar per bet.
The squared deviations from that mean are (4/3)² and (−2/3)².
Their weighted sum is (1/3)(16/9) + (2/3)(4/9) = 8/9 dollar².
The face-count calculation relies on equiprobability.

## Mathematical API

Import the functions from `alea.tools`.

| Functions | Inputs and results |
| --- | --- |
| `count_product`, `ordered_with_replacement`, `arrangement`, `factorial`, `permutation_with_repetition`, `combination`, `power_set_size` | Exact integer counts. Supply stage sizes or group multiplicities as a sequence. Selection without replacement requires 0 ≤ k ≤ n. The empty selection counts once. |
| `binomial_expansion`, `stirling_approximation` | The first returns the integer coefficients of (a+b)ⁿ in increasing powers of b. The second returns the leading floating-point approximation to n! for n ≥ 1. |
| `uniform_probability`, `complement_probability` | Exact `Fraction` probabilities. Count elementary outcomes only when the finite universe is equiprobable. |
| `expectation`, `variance`, `standard_deviation` | Supply a sequence of distinct (outcome, probability) tuples with exact masses summing to one. Expectation and population variance return `Fraction`. Standard deviation returns a `Fraction` for rational roots and a `float` approximation for irrational roots. |

Additional chapters and tool families are listed in the
[coverage matrix](docs/course-coverage.md).

| Chapter | Phase B coverage |
| --- | --- |
| Combinatorics | Cartesian-product cardinality, ordered and unordered selections with or without repetition, multinomial coefficients and binomial coefficient rows. |
| Events and conditioning | Union, three-event inclusion-exclusion, conditional and independent intersections, independence checks, total probability, Bayes and probability trees. |
| Finite discrete variables | Point masses, CDF, explicit open or closed intervals, raw moments, expectation, variance and standard deviation. |
| Standard discrete laws | Bernoulli, binomial, geometric, hypergeometric and Poisson. Binomial, hypergeometric and Poisson have closed integer interval tools. Geometric has a CDF with trial indices starting at one. |
| Standard continuous laws | Uniform, exponential and normal density, CDF, interval probability, mean and variance. Exponential parameters use a rate. Normal parameters use a standard deviation. |
| Composition | Exact addition, subtraction, multiplication, division, integer powers and summation. Reference outputs from prior steps as arguments. |

Exact input accepts integers and rational objects. Discrete interval flags
use JSON booleans. Binomial and hypergeometric probabilities are exact, and
positive geometric mass and CDF operations preserve rational arithmetic.
Poisson and transcendental density and probability calculations use binary64
approximations. The JSON field `result_precision` distinguishes exact and
approximate outputs. Extremely small tails can round to zero. Arithmetic
tools require exact operands.

Correct tool execution establishes numeric consistency. For example, event
overlaps must fit their marginals, distributions must normalize, and Bayes
requires positive evidence. The question still has to justify the choice of
model, independence, a partition or whether sampling uses replacement.
The original course was unavailable for this audit. Joint laws, covariance
and correlation await course confirmation.

The [development exercises](data/evaluation/exercises-dev.jsonl) contain
authored plans and independent expected outcomes. They exercise the complete
local pipeline, including bilingual multi-step plans and terminal outcomes.
These fixtures are available for development and should be excluded from
future held-out evaluation.

Counts require Python integers. Outcomes and probabilities accept integers and
`fractions.Fraction`. For exact decimal input, use `Fraction("0.1")`. Invalid
types raise `TypeError`, and invalid mathematical domains raise `ValueError`.

Direct calls use the built-in math limits. Pass `limits=load_settings().math`
from `alea.config` to apply a configured profile. `math.max_count_input`
bounds counts, including the sum of multiset multiplicities.
`math.max_enumerated_outcomes` bounds sequence lengths and binomial row size.
`math.max_rational_bits` bounds reduced numerators and denominators of rational
inputs, running sums and results. Exceeding a bound or the representable float
range raises `alea.tools.MathLimitError`.

`TOOL_REGISTRY["combination"]`, for example, exposes the tool's version, named
Python parameter schema, return annotation, formula, conditions, examples and
source IDs. Its `call({"n": 4, "k": 2})` returns 6. Each source ID refers to
a provisional, project-authored note in [the supplementary corpus](knowledge/supplementary/cours.md).

## Run the foundation checks

From the repository root, use Python 3.11 or newer and uv.
Run `make install` to install the project and its locked development tools.
For an offline install with cached packages, use `UV_OFFLINE=1 make install`.
Run `make help` to list the Make targets and see ALEA's commands, flags and an example.

```sh
make run
make run ARGS="solve --demo win --format json"
make lint-strict
uv run --locked --offline pytest
uv run --locked --offline ruff check .
```

`make lint-strict` runs strict mypy and Flake8 on the package, tests and
Kaggle scripts.
`make clean` removes build outputs, coverage data, tool caches and Python
bytecode caches under `src` and `tests`. It keeps the virtual environment.

A successful configuration check exits 0 and writes a summary to stdout. Invalid input or
configuration exits 2 with a diagnostic on stderr.

## Configure a run

[config/default.toml](config/default.toml) lists every setting. Precedence, from
lowest to highest, is built-in defaults, base TOML, selected profile TOML,
environment, then CLI. To change a single value, override just its key.

| Setting | How to select it |
| --- | --- |
| Base file | `--config FILE` overrides `ALEA_CONFIG`. The default lookup is `config/default.toml` in the working directory. An explicitly selected file must exist. |
| Profile | `--profile NAME` overrides `ALEA_PROFILE`, then the base file's top-level `profile`. The default is `mock`. Profile tables are loaded from `profiles/NAME.toml` beside the base file. A built-in mock profile is available for a standalone installation. |
| Any TOML setting | `ALEA_<SECTION>__<KEY>` in uppercase, e.g. `ALEA_APP__LANGUAGE=en`. Use raw strings, decimal numbers, and `true` or `false` for booleans. |
| CLI overrides | Repeat `--set section.key value`. The last value for a key wins. `--format text` or `--format json` takes priority over `--set app.output_format`. |

Relative course, dataset, output and local model paths use the **base file's
directory** across all override layers. When running with built-in defaults
alone, paths use the working directory. Checking settings does not open these
paths or create them. Custom profiles follow the same TOML section layout as the
base file.

`model.api_key_env` holds the name of a credential variable. Keep the credential
in the process environment. The configuration check needs no credentials and
performs no inference or network requests. Configuration for later milestones
is available under `model`, `rag`, `agent`, `evaluation`, `remote`
and `theme`.

The [decision log](docs/decisions.md) records the course format and remaining
milestones.

### Conversational workspace

```sh
uv run --locked --offline --extra visualization python -m alea.web --profile mock
```

Open `http://127.0.0.1:8765`. The chat supports searchable browser-local
conversations, edit and retry, light and dark themes, and the same authorized
solver as the CLI. Use Shift+Enter for a line break, Ctrl/⌘+K to search, and
Ctrl/⌘+Shift+O for a new conversation. Inline LaTeX uses the bundled KaTeX
0.16.25 browser assets under their MIT license. Graphs use the existing
visualization extra. The solution JSON download preserves exact values.

The web server binds to IPv4 loopback and accepts work from its own origin.
An operator can add a configured model profile with `--allow-profile NAME`.
Network and cost restrictions still apply to each profile. Each request
provides at most six preceding turns from the active conversation, capped at
4,800 question and summary characters. Previous turns are untrusted context.
Editing an earlier question starts a branch and preserves the original chat.

The progress stream reports completed handoffs in the real solver. For a
provider and model that accept SSE with the configured output format, opt in
with `--set model.stream_conversation true`. The solver assembles private plan
deltas and validates the complete plan before showing the mathematical result.
Stop cancels the browser request. A buffered upstream call may finish on its
provider even after the browser disconnects. The mock uses real tool execution
with scripted plans, including a demonstrated dice follow-up.

HTTP rate-limit retries are opt-in with
`--set model.rate_limit_retries 1`. ALEA retries an HTTP 429 only when
the server supplies a numeric `Retry-After` delay within both
`model.max_retry_after_seconds` and the remaining request budget.
The default performs one transport attempt. The evaluator records
transport attempts separately from plan corrections.

The web workspace also shows measured offline retrieval and an illustrative
Beta–Bernoulli decision. To display real accuracy, coverage, latency and
token counts, supply the independently reviewed JSON generated by the
benchmark protocol with `--reviewed-report PATH`. Enable observation with
`--set reasoning.observe true --set reasoning.fit_path PATH` to use a
compatible fit. The reason for falling back remains visible when support
or provenance is insufficient. The solver response and solution export
remain independent of the recommendation.

### Interactive terminal

```sh
uv run --locked --offline alea
```

With a terminal, the default launches the conversational prompt. Piped stdin
and explicit `solve` and JSON options keep their existing behavior. Use
`/help` for commands, `/demo win` for the scripted dice example, and
`Et la variance du gain ?` as a follow-up. `/multiline` accepts lines until
a line containing only a period. GNU Readline or libedit provides tab
completion and prompt history where installed. `/history` and `/resume ID`
reopen conversations under the configured output directory. `/graphs` and
`/export` save artifacts for the latest solution.

See the [completion plan](docs/COMPLETION_PLAN.md), [experimental protocol](docs/benchmark.md#stage-071-pilot)
and [French defense materials](docs/soutenance/README.md).
