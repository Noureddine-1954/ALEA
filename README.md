<p align="center"><img src="assets/logo.svg" width="260" alt="ALEA"></p>

# ALEA

[Lire en français](README.fr.md)

**Agent Logique d’Évaluation de l’Aléatoire** is an academic probability project
at ENSA Khouribga. It turns French or English exercises into structured plans,
runs authorized mathematical operations and presents the checked derivation.
Its scientific laboratory applies probability to measuring how reliably the
complete system answers exercises.

## Quick start

Required on Linux: Git, GNU Make, Python **3.11 or later**, `uv` and a browser.
Install prerequisites with your distribution’s package manager or follow the
[official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).
Use a writable checkout with enough space for the locked environment and cache.

```sh
git clone https://github.com/Noureddine-1954/ALEA.git
cd ALEA
make run
```

This is the HTTPS form of the configured Git origin. Anonymous cloning
requires the repository to be public.
`make run` creates the locked environment with plotting dependencies and
starts the web app at `http://127.0.0.1:8765`. A new installation selects
the public inference gateway without asking for an account or a key.
The configured Worker supplies hosted inference. [Gateway operation](docs/gateway.md)

| Provider | First use |
| --- | --- |
| Public gateway | The default with no local inference credential. |
| Direct Groq | Run `make configure` with a fresh personal key under your own account and quota. |
| Ollama | Run `make run-local` with Ollama and a locally installed `qwen3.5:4b` model. |
| llama.cpp | Start an authorized llama.cpp endpoint on `127.0.0.1:8080` and select `local`. |
| Offline demonstration | Run `make run ARGS='--profile mock'` for clearly labeled scripted plans. |

`make setup` remains available for an offline verification after installing
the environment. Saved provider choices and explicit overrides still work.

The release workflow was exercised on Fedora Linux 43 with CPython 3.14.10.
See the [verification record](docs/FINAL_STATUS.md) for exact checks and known
gaps. Other platforms have no release verification in this record.

### Run locally with Ollama

Install the locked Python dependencies once with `make setup`. If your Ollama
service needs the model, download it once with `ollama pull qwen3.5:4b`. Then
run `make run-local` and open
`http://127.0.0.1:8765`. ALEA uses a loopback Ollama service with the requested
model or starts one for this session from your local model cache. Startup uses
the existing weights and Python packages. Inference uses no API key or hosted
provider.

Use `make local-setup` to check model availability or
`make run-local OLLAMA_MODEL=your-model:tag` to select another installed model.
The first model-driven answer can take longer while Ollama loads the weights.
[Local settings and measurements](docs/moulinette.md#model-efficiency-protocol)

## Use ALEA

![Desktop ALEA conversation showing a verified fraction](docs/soutenance/figures/release-desktop.png)

The conversation view supports follow-ups and numbered exercises. Turn on
**Graphs** before submitting an exercise, and expand **Solution details** to
inspect tool parameters, provenance, verification and JSON. The **Experiments**
view previews and runs reference campaigns on a launcher-authorized model.
**Automated tests** runs the actual verification suite and reports collected
items, failures and subtests. [Mobile dark theme](docs/soutenance/figures/release-mobile.png)
· [Verification view](docs/soutenance/figures/release-tests.png)

Use `make cli` for the interactive terminal. Type `/help` for commands,
`/multiline` for a complete exercise, `/trace` for technical evidence and
`/export` for the checked solution artifact. To start the scripted terminal,
use `make cli ARGS='--profile mock'` and type `/demo win`.

Use the noninteractive CLI for exact JSON and reproducible graphs.

```sh
uv run --locked --offline --extra visualization alea solve --profile mock --demo win --format json
uv run --locked --offline --extra visualization alea inspect --profile mock
make graphs
```

Examples included in the offline demo:

- Choose three objects from eight. The unordered count is `56`.
- On a fair die, faces five and six give two outcomes out of six, so the
  probability is `1/3`. With net gains of +1 and −1, the expectation is
  `−1/3` and the variance is `8/9`.
- The standard normal density at zero is `1/√(2π)`, approximately `0.398942`.
  The graph command exports density and distribution figures in PNG and SVG.

| Command | Purpose |
| --- | --- |
| `make setup` / `make configure` | Install and verify / select or change the local profile |
| `make run` / `make web` / `make cli` | Launch the configured app / pass web or terminal flags through `ARGS` |
| `make run-local` / `make local-setup` | Launch with local Ollama / check the installed model |
| `make demo` / `make graphs` | Scripted examples / export standard normal graphs |
| `make test` / `make lint` | Locked tests / strict typing, Flake8 and Ruff |
| `make benchmark` | Audit the 24-question paired development selection offline |
| `make moulinette MOULINETTE_SIZE=8` | Generate a balanced Moulinette corpus offline (`8`, `100`, `500`, `1000` or `5000`) |
| `make moulinette-test` | Independently verify generator families and staged corpora |
| `make moulinette-evaluate MOULINETTE_SIZE=8 AUTHORIZE=1` | Explicitly authorize a remote paired A–D run |
| `make moulinette-resume MOULINETTE_SIZE=8 AUTHORIZE=1` | Resume that run from its existing checkpoint |
| `make moulinette-graphs MOULINETTE_OUTPUT=runs/moulinette-live-8` | Regenerate SVGs from a completed run |
| `make doctor` / `make remove-key` | Check the selected profile / remove the saved key |
| `make clean` / `make help` | Remove build outputs and test caches / list commands |

## Use ALEA as a tutor

Start a conversation in French or select English in the interface. Try
`Explique-moi la loi binomiale`, then `Donne-moi un exemple` and
`Et si on répète l’expérience 11 fois ?`. Ask `Pourquoi cette formule ?`
or `Une autre méthode ?` to examine the reasoning.

Ask for an exercise on one of the four chapters. For example, try
`Donne-moi un exercice sur la loi binomiale sans correction`, followed by
`Un indice`, `Un autre indice`, and `J’ai trouvé 3/8`. The local practice
templates keep the answer hidden until verification or correction. The
numerical key is checked against ALEA’s mathematical registry and a separate
reference calculation. For an unfamiliar quantitative question, the planner
uses the existing verified execution pipeline. Export and plot options
appear with the mathematical solution where applicable.
[Evaluation and reproducibility](docs/moulinette.md#conversational-pilot)

## Mathematics and architecture

```mermaid
flowchart LR
  Q[Exercise and relevant context] --> R[Retrieve authorized tools and course notes]
  R --> P[Model proposes a structured plan]
  P --> V[Validate plan and premises]
  V --> M[Execute deterministic mathematics]
  M --> S[Checked results and derivation]
  S --> G[Graphs and exact solution export]
  S --> E[Reference evaluation and independent review]
```

The four provisional chapters are combinatorics, events and conditioning,
discrete laws and moments, and continuous densities and distributions.
Retrieval (RAG) looks up relevant notes and tool metadata under independent
resource controls. A planner can select allowlisted functions, and validation
checks the references, types, applicability conditions and result invariants.
The engine uses exact rational arithmetic where supported, with declared
approximations for laws requiring numerical evaluation. The checked
calculation supports the derivation. A human still needs to verify that the
model correctly represents the exercise. Graphs use typed solution data.

[Course scope and tool inventory](docs/curriculum-audit.md) ·
[Architecture](docs/architecture.md) ·
[Solution contract](docs/solution-contract.md) ·
[Mathematical graphs](docs/visualization.md)

## Evidence and reproduction

The frozen reference dataset separates question text from evaluator-only
keys and groups related exercises by family. Paired modes compare A (model),
B (model with course knowledge), C (model with mathematical tools), D (both
resources) and E (both resources with bounded correction). The laboratory also
offers matched BM25 and Balanced BM25 development runs. Remote inference
requires reviewing the trial, request and output-token ceilings and explicitly
authorizing each campaign. The server checks the selected profile and rejects
profiles marked billable. Account quotas must be checked with the provider.

The offline diagnostic on 122 primary development questions measured mean
linked-tool recall of **52.60%** for BM25 and **69.54%** for Balanced BM25.
These are retrieval measurements. The project has encouraging manual
real-model feedback. Independently reviewed overall correctness, latency,
calibration and the **95% overall correctness target** are separate release
gates. `make benchmark` reproduces the selection audit. The benchmark protocol
gives the actual inference, resume, review and artifact export commands.

For reviewed binary outcomes, the laboratory treats correctness as Bernoulli.
It shows empirical rates and compares outcomes by exercise family where the
data support it. The Beta–Bernoulli model updates evidence from reviewed
development families, and expected loss compares answering with abstaining.
The illustrative mode teaches the same mathematics with explicitly
illustrative observations. The runtime observes validated fits without
changing the solver’s decision.

[Evaluation and ablation protocol](docs/benchmark.md) ·
[Reference dataset](data/evaluation/reference-v1/README.md) ·
[Probability and reliability](docs/probabilistic-reasoning.md) ·
[French defense](docs/soutenance/README.md)

### Moulinette development coverage

The deterministic, offline generator contains **91 mathematical task
families**: 75 scalar authorized operations and 16 multi-step compositions,
covering **58 course concepts**. The family allocation is 13 COMB, 24 PROB,
24 DISCRETE and 30 CONTINUOUS. The seed-42 staged corpora are balanced across
the four chapters; their actual coverage is:

| Exercises | Families | Concepts | Difficulty: intro / intermediate / advanced | Multi-step |
|---:|---:|---:|---:|---:|
| 8 | 8 / 91 | 11 / 58 | 2 / 6 / 0 | 4 |
| 100 | 86 / 91 | 57 / 58 | 19 / 69 / 12 | 16 |
| 500 | 91 / 91 | 58 / 58 | 96 / 342 / 62 | 88 |
| 1,000 | 91 / 91 | 58 / 58 | 191 / 684 / 125 | 178 |
| 5,000 | 91 / 91 | 58 / 58 | 951 / 3,414 / 635 | 888 |

`make moulinette` generates the selected size without provider calls.
`make moulinette-evaluate` runs the existing paired A–D evaluator, but requires
the explicit `AUTHORIZE=1` flag, an authorized provider profile and reviewed
quota. Reuse the same size, seed, profile and output directory to resume with
`make moulinette-resume`. Evaluation graphs are generated from actual run
artifacts; `make moulinette-graphs` regenerates them. These generated families
are development evidence and remain separate from the frozen curated held-out
benchmark. No overall model-accuracy result is claimed without real inference
and independent review. See [the family matrix](docs/moulinette-coverage.csv),
[generation and campaign commands](docs/moulinette.md), and the [architecture](docs/architecture.md).

## Inference efficiency

`make model-benchmark` runs the same eight development exercises across A–D
for each candidate. The archived GPT-OSS 120B pilot recorded 64,609 tokens
across 32 completed trials, with eight rate-limit interruptions whose usage
is unknown. It recorded 24 numerical matches. Opt-in compact planning reduced
serialized request bytes in the tool arms in an offline replay. Live candidate
agreement and token savings still need measurement.
[Matched comparison, budgets and local setup](docs/moulinette.md#model-efficiency-protocol)

## Configuration, privacy and troubleshooting

The project loads defaults, base configuration, the selected provider profile,
and saved settings for that profile. Environment variables then override
settings, followed by command-line flags. `--profile` overrides `ALEA_PROFILE`,
which overrides the saved selection. `ALEA_CONFIG` or `--config` chooses a
different base file. `GROQ_API_KEY` takes precedence over the optional saved
credential, even when explicitly set to an empty value.

Setup stores provider preferences in ignored `.alea/profile.toml`. With consent,
the official Groq profile reads a private owner-only file in ignored `.alea/`.
Keep the project directory private. Revoke any keys previously exposed in `.grok_api_key` or `.env.example`
and use a fresh one. The key’s local legacy file is ignored, and historical Git
copies still require revocation. Keep credentials out of terminal commands,
commits, bug reports and screenshots. Configured remote inference sends
the question and applicable conversation or retrieved context to the provider.

If setup fails, check `python3 --version`, `uv --version`, disk space and access
to the package index, then rerun `make setup`. The environment and default uv
cache live in `.venv/` and `.uv-cache/` in the checkout, including on
space-constrained workstations. Override `UV_CACHE_DIR` with a writable path
if needed. For model errors, use `make doctor`. For an occupied web port, use
`make web ARGS='--port 8766'`. The browser stores conversations locally on
the selected origin. Keep the web server bound to loopback.

[Settings reference](config/default.toml) · [Provider profiles](config/profiles)

## Development and attribution

- `src/alea/mathematics` and the registry contain pure formulas, typed tool
  metadata and validation. Add a mathematical reference, applicability
  conditions and boundary tests before exposing a new tool.
- `src/alea/agent`, `src/alea/retrieval` and `knowledge/` handle planning and
  evidence. Use the [authorized source workflow](docs/knowledge.md).
- `src/alea/evaluation` and `data/evaluation` hold the evaluator and frozen
  datasets. Follow the dataset’s provenance and split rules when adding tasks.
- `src/alea/web_assets`, `tests/` and `docs/soutenance/` contain the interfaces,
  regression suite and academic presentation material.

Make focused changes, run `make test` and `make lint`, and record new evidence in
the existing [progress log](docs/PROGRESS.md). The repository history credits
Noureddine El moutaouakkil and the Git identity `Noureddine-1954`. The official
course materials and exact Ifzarne edition still need reconciliation.

## Release and licensing

The proposed initial version is **0.1.0**. The original project code
has no approved release license yet. Vendored KaTeX retains its upstream
notice. [Release checklist](docs/FINAL_STATUS.md#public-release-gate) ·
[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

When the public gateway returns HTTP 429, wait for the displayed retry
interval or select an authorized alternative. During an outage, launch
`make run ARGS='--profile mock'` for the explicit scripted demo.
