# ALEA

Agent Logique d’Évaluation de l’Aléatoire, an academic probability project at ENSA Khouribga.
M1 provides an offline Python library for finite counting, probabilities and
discrete moments. M2 retrieves course concepts and candidate tools offline.
M3 validates and executes structured plans from a scripted mock provider.

## Solve a scripted probability exercise

Run these commands from the repository root in the installed environment.
Each demo name supplies the full French question to the same retrieval and
planning pipeline used by stdin. The mock recognizes the exact demonstration
questions. The registry computes each answer locally. Other wording can
produce an abstention.

```sh
alea solve --demo win
alea solve --demo loss
alea solve --demo mean
alea solve --demo variance --format json
alea solve 'On lance un dé après avoir misé 1 $. Si le résultat est un 5 ou un 6 on double la mise sinon on la perd. Comment calculer la probabilité de gagner 1 $ ?'
printf '%s\n' 'Quelle est la probabilité de faire 5 ou 6 avec un dé biaisé ?' | alea solve
```

Prefix commands with `uv run --locked --offline` if the environment is inactive.
The four computed results are 1/3, 2/3, −1/3 dollar and 8/9 dollar².
The biased-die fixture asks for the relevant face probabilities. The JSON
response includes the corpus fingerprint, candidate tools, attempts, step
formulas, resolved arguments, computed values, verification and source
provenance. Each executed step records its tool version and the paths of any
references. For example, `/distribution/0/1` identifies the probability in the
first distribution row. Fractions use integer numerator and denominator fields.

### Provider and plan interface

Call `alea.agent.solve(question, settings, provider)`. The optional provider
defaults to `MockProvider()`. A provider receives a `Request` with the original
question, retrieved context, attempt number and, on correction, the previous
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
verbatim passage in the question to a retrieved modeling note. The validator
checks the passage and source ID. The renderer takes the citation and its
verification state from the retrieved note. The JSON `verification` field
reports the status of the calculation and marks the interpretation unverified.

Both steps require their cited sources and tools in the current retrieval
context. Integers, exact fraction objects, nested arrays and references to
earlier results are supported. The final reference selects a computed value.
A terminal provider response has exactly `status` and `message`, with status
`needs_clarification` or `unsupported`.

`model.backend` selects the provider. M3 ships `mock`. Retrieval uses the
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
| `rag.course_path` | UTF-8 Markdown file or directory containing chapters (recursively sorted `*.md`). |
| `rag.vocabulary_path` | TOML file with stop words and bilingual synonym groups. Longest phrases match first, before stop-word removal. |
| `rag.bm25_k1`, `rag.bm25_b` | Term-frequency saturation (≥ 0) and length normalization (0–1). |
| `rag.min_score`, `rag.top_k` | Minimum BM25 score and maximum ranked sources considered. Zero-overlap sources are always omitted. Source ID breaks score ties. |
| `rag.max_candidate_tools` | Maximum distinct registered schemas, selected by retained source rank then tool ID. |
| `rag.context_token_budget` | Upper bound on estimated context units. Each word or punctuation mark in a compact JSON hit or schema counts as one unit. The diagnostic envelope is excluded. Model-specific tokenization belongs in the future backend. |

To extend the course, follow an existing `## STABLE-ID — Title` section. Start
each section with contiguous single-line metadata bullets for `Source`,
`Verification`, and `Applicability`, plus optional `Formula` and comma-separated
`Related` IDs. Keep definitions, examples, counterexamples and any more detailed
citation in the section. Cite only material the project has permission to use.
The retrieval call rebuilds its small index from the configured files.
The index uses course text and linked M1 registry descriptions in both languages.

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
a provisional, project-authored note in [knowledge/cours.md](knowledge/cours.md).

## Run the foundation checks

From the repository root, use Python 3.11 or newer and uv.
Run `make install` to install the project and its locked development tools.
For an offline install with cached packages, use `UV_OFFLINE=1 make install`.
Run `make help` to list the Make targets and see ALEA's commands, flags and an example.

```sh
make run
make run ARGS="--profile mock --format json"
make lint-strict
uv run --locked --offline pytest
uv run --locked --offline ruff check .
```

`make lint-strict` checks `src` and `tests` with strict mypy and Flake8.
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
