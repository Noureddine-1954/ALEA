# Moulinette: diverse staged evaluation corpus

Moulinette now defines **91 exercise families**: one family for each of the
75 authorized scalar probability operations in the registry, plus 16 authored
multi-step compositions. A family is defined by its mathematical task and
reference method; changing its parameter values does not create another family.
The registry-backed families use operation-specific parameter generators.
Composite families combine concepts such as counting with hypergeometric
probability, total probability with Bayes, or standardization with a normal
CDF. The full concept-to-tool-to-generator-to-oracle matrix is
[moulinette-coverage.csv](moulinette-coverage.csv).

The corpus has four balanced chapter groups matching the curated taxonomy:
COMB, PROB (including conditioning), DISCRETE (including standard discrete
laws), and CONTINUOUS (including continuous density and standard-law tasks).
Within each chapter, families are sampled evenly. The generator assigns each
case a family, concept IDs, author-assigned difficulty, and multi-step flag.
Difficulty labels are descriptive categories, not independently calibrated
psychometric difficulty estimates.

| Arm | Course notes | Local mathematical tools | Bounded correction |
| --- | --- | --- | --- |
| A | No | No | No |
| B | Yes | No | No |
| C | No | Yes | No |
| D | Yes | Yes | No |

The existing evaluator gives each arm the same case ID and question. The
generated key and independent-oracle parameters stay in scorer-side JSONL
metadata; they are not placed in the inference question. The frozen curated
held-out dataset is neither copied nor modified. Results from this generated
corpus are development evidence, not held-out accuracy. Related parameter
variants within one family are dependent for generalization claims.

## Independent reference calculations

The runtime/reference split is explicit: `moulinette.py` builds the case and
cross-checks the ALEA authorized tool against
`moulinette_reference.py`, which does not import the registry or mathematical
engine. The reference code uses closed-form integer/rational formulas,
enumeration for linked urn and event cases, direct probability-mass sums for
binomial, hypergeometric and Poisson intervals, `statistics.NormalDist` for
normal CDF/quantile checks, and an exact power-basis integration oracle for
the piecewise Bernstein density tasks. Tests independently load the stored
oracle arguments and re-evaluate every generated row at each supported size.

The matrix distinguishes the 75 scalar tool tasks from 16 compositions.
Non-scalar registry operations such as event-set construction and affine-law
transformation are represented in scalar-probability compositions where their
result can be scored by the existing scalar evaluator.

## Generate the five datasets offline

Generation needs no provider credential and performs no inference. `--seed`
and `--per-chapter` determine the corpus; the five stages below are balanced
across the four chapter groups. Each command prints configured workload
ceilings and a compact coverage summary. Add `--full-matrix` to the direct
CLI for the 91-row family matrix and per-concept counts.

```sh
uv run --locked --offline --extra visualization python -m alea.evaluation.moulinette \
  runs/moulinette-diverse-8.jsonl --seed 42 --per-chapter 2
uv run --locked --offline --extra visualization python -m alea.evaluation.moulinette \
  runs/moulinette-diverse-100.jsonl --seed 42 --per-chapter 25
uv run --locked --offline --extra visualization python -m alea.evaluation.moulinette \
  runs/moulinette-diverse-500.jsonl --seed 42 --per-chapter 125
uv run --locked --offline --extra visualization python -m alea.evaluation.moulinette \
  runs/moulinette-diverse-1000.jsonl --seed 42 --per-chapter 250
uv run --locked --offline --extra visualization python -m alea.evaluation.moulinette \
  runs/moulinette-diverse-5000.jsonl --seed 42 --per-chapter 1250
```

The same five deterministic generations are exposed through Make, which maps
each accepted size to its chapter allocation and writes the matching file:

```sh
make moulinette MOULINETTE_SIZE=8
make moulinette MOULINETTE_SIZE=100
make moulinette MOULINETTE_SIZE=500
make moulinette MOULINETTE_SIZE=1000
make moulinette MOULINETTE_SIZE=5000
make moulinette-test
```

`make help` lists the Moulinette targets. All generation and reference checks
are offline. Existing corpus files are accepted only if their bytes match the
requested seed and size; the command does not silently replace a differing
dataset.

For seed 42, current observed corpus statistics are:

| Exercises | Families represented / catalog | Concepts | Difficulty: intro / intermediate / advanced | Multi-step cases | Chapter counts |
| ---: | ---: | ---: | ---: | ---: | --- |
| 8 | 8 / 91 | 11 / 58 | 2 / 6 / 0 | 4 | 2 each |
| 100 | 86 / 91 | 57 / 58 | 19 / 69 / 12 | 16 | 25 each |
| 500 | 91 / 91 | 58 / 58 | 96 / 342 / 62 | 88 | 125 each |
| 1,000 | 91 / 91 | 58 / 58 | 191 / 684 / 125 | 178 | 250 each |
| 5,000 | 91 / 91 | 58 / 58 | 951 / 3,414 / 635 | 888 | 1,250 each |

At 5,000 cases each family contributes 41–97 cases; this reflects balancing
within chapters, whose family counts differ. The recorded generated datasets
and complete coverage reports for this seed are in the ignored local `runs/`
directory as `moulinette-diverse-{8,100,500,1000,5000}.jsonl` and
`moulinette-diverse-coverage.json`. Regenerate them with the commands above.

## Configured request ceilings

The current Groq profile schedules four A–D trials per exercise, one
repetition, and zero rate-limit retries. These are configuration maxima, not
expected usage, quota, prices, or measured token consumption:

| Exercises | Trials / maximum requests | Output-token ceiling | Prompt-byte ceiling | Context-token ceiling |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 32 | 65,536 | 2,048,000 | 4,194,304 |
| 100 | 400 | 819,200 | 25,600,000 | 52,428,800 |
| 500 | 2,000 | 4,096,000 | 128,000,000 | 262,144,000 |
| 1,000 | 4,000 | 8,192,000 | 256,000,000 | 524,288,000 |
| 5,000 | 20,000 | 40,960,000 | 1,280,000,000 | 2,621,440,000 |

Actual tokens and latency require a successful authorized provider run. The
environment checked for this work had no configured credential; no remote
inference was launched and no live token/latency measurement or live graph was
created. Existing synthetic fixtures remain labeled synthetic.

## Offline verification

```sh
UV_CACHE_DIR=/tmp/alea-uv-cache PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_moulinette.py
```

The tests independently verify all 91 family definitions and 64 distinct
parameter variants per family, then re-check every row in all five staged
corpora. The A–D integration test retains provider-resource isolation,
checkpoint interruption/resumption and the existing SVG export.

## Authorized live campaigns

Do not use the anonymous public gateway for the campaign. Use a fresh
owner-authorized credential and sufficient quota; never reuse a compromised
key. The A–D runner makes four requests per exercise at the current profile
settings. Review the table of request ceilings above and provider quota before
starting. Begin with the eight-case pilot (32 maximum paired requests); inspect
its real latency, token use, failures and answers before authorizing a larger
stage. Each Make target requires `AUTHORIZE=1`, and the five stages are
separate commands so there is a review point between them.

```sh
uv run --locked --offline --extra visualization alea diagnose \
  --profile groq --auth-only --set remote.allow_network true
make moulinette MOULINETTE_SIZE=8
make moulinette-evaluate MOULINETTE_SIZE=8 AUTHORIZE=1
```

After reviewing the pilot, the subsequent staged campaigns are:

```sh
make moulinette-evaluate MOULINETTE_SIZE=100 AUTHORIZE=1
make moulinette-evaluate MOULINETTE_SIZE=500 AUTHORIZE=1
make moulinette-evaluate MOULINETTE_SIZE=1000 AUTHORIZE=1
make moulinette-evaluate MOULINETTE_SIZE=5000 AUTHORIZE=1
```

Each stage uses the default seed 42, the Groq profile and output directory
`runs/moulinette-live-N`. To resume an interrupted stage, repeat its exact size,
seed, profile and output settings:

```sh
make moulinette-resume MOULINETTE_SIZE=8 AUTHORIZE=1
```

For a non-default seed, profile or output path, supply the same Make variables
to the initial run and every resume, for example
`MOULINETTE_SEED=42 MOULINETTE_PROFILE=groq
MOULINETTE_OUTPUT=runs/moulinette-live-8`. Do not change cases, seed, profile,
settings or output directory during a resume. The existing evaluator validates
its manifest and continues from the checkpoint.

To regenerate figures from a completed actual run:

```sh
make moulinette-graphs MOULINETTE_OUTPUT=runs/moulinette-live-8
```

Automatic numerical agreement is not independently reviewed mathematical
correctness. Review proposed modeling and explanations through the existing
review workflow before making accuracy claims. Do not use these generated
development families as a substitute for the frozen held-out protocol.

## Model efficiency protocol

Use a separate output folder per configuration. The seed-42 eight-exercise
file matches the archived GPT-OSS 120B pilot dataset fingerprint. That pilot
recorded 32 completed trials, 24 numerical matches and 27 answers. Five plans
failed validation. The 32 completed requests reported 50,250 input and 14,359
completion tokens. Eight additional rate-limit interruptions have unknown
usage. The recorded total is 64,609 tokens, or at least 2,692 tokens per numeric
match including failed and incorrect trials. Mean, median and P95 inference
latencies for completed trials were 1.47 s, 1.45 s and 2.41 s. The four
chapter match counts were COMB 6/8, PROB 8/8, DISCRETE 4/8 and CONTINUOUS
6/8. Overall numerical agreement was 24/32 and selective agreement was 24/27. The pilot predates reasoning-token and
truncation telemetry. The two trials per chapter are useful for screening.
Judgments about explanations require independent review.

| Arm | Matches / trials | Input tokens | Completion tokens |
| --- | ---: | ---: | ---: |
| A | 6 / 8 | 2,056 | 3,022 |
| B | 7 / 8 | 8,622 | 2,846 |
| C | 5 / 8 | 16,602 | 3,989 |
| D | 6 / 8 | 22,970 | 4,502 |

The offline payload audit intercepted requests before transport, using the
same eight cases, Groq settings and resource masks. Median serialized bytes
were 917 for A and 3,941 for B in JSON object mode. B and D each sent a median
2,833 bytes of notes. C had 12 candidates per trial and D had 11–12. C went from
9,761 to 4,654 bytes with compact planning, and D went from 12,747 to 7,761.
A and B continued to use their existing direct-answer prompts. The planner
system prompt went from 5,341 to 1,958 bytes. The old configuration sent a
451-byte system prompt for A and B. Full schema mode added a median schema
payload of roughly 19 KB in the tool arms. Start the Groq comparison with
JSON object mode and test strict schema separately. The original pilot had
no correction calls or dialogue history by design. Interactive history already
uses a bounded suffix of up to six relevant prior turns and 4,800 characters.
Timeouts and interrupted attempts may have used provider quota even when
usage is unavailable.

Generate once with `make moulinette MOULINETTE_SIZE=8`. After checking a
fresh direct credential with the auth-only command above, screen one
configuration at a time. This example caps completion at 512 tokens per call
and authorizes at most 32 request reservations for the pilot.

```sh
make model-benchmark AUTHORIZE=1 MOULINETTE_OUTPUT=runs/eff-120b-low-512 \
  ARGS='--set model.reasoning_effort=low --set model.compact_prompt=true --set model.max_output_tokens=512 --request-budget 32 --output-token-budget 16384 --pace-seconds 3'
```

Use a distinct output directory for each run. Set
`--set model.id=openai/gpt-oss-20b` for the 20B comparison or
`--set model.id=qwen/qwen3.8-27b` if the authorized account lists that model.
For 256, 1,024 or 2,048 completion tokens, change the per-call limit and set the
pilot output ceiling to 8,192, 32,768 or 65,536 respectively. To test schema
compatibility in a separate run, add `--set model.structured_output=json_schema`.
The direct Groq adapter applies reasoning effort only to supported models.
Groq structured outputs use non-streaming requests. The hosted gateway
keeps its original transport and configuration. See
[Groq reasoning](https://console.groq.com/docs/reasoning) and
[Groq structured outputs](https://console.groq.com/docs/structured-outputs).

For local testing, `make local-setup` provisions the missing tools and model.
Both model weights and the runtime context need
memory. On this 8-thread i7-8665U laptop, 6.4 GiB RAM was available at inspection
and no GPU device was detected. Start with the 4B tag (3.3–4.0 GB listed
artifact sizes). The 9B tag starts around 6.6 GB before runtime overhead and is
a candidate on a machine with more available memory. See
[Ollama model catalog](https://ollama.com/library/qwen3.5) and
[native chat API](https://docs.ollama.com/api/chat).

```sh
make local-setup
make run-local
```

The launcher prints the endpoint it selected. While it runs, start the pilot
in another terminal with that URL, replacing the port below if necessary.
The evaluation commands use the developer environment from `make setup`
with `uv` on `PATH`. Generate the eight-case corpus with
`make moulinette MOULINETTE_SIZE=8`.

```sh
make model-benchmark MOULINETTE_PROFILE=ollama MOULINETTE_OUTPUT=runs/eff-qwen-4b \
  ARGS='--request-budget 32 --set model.base_url=http://127.0.0.1:11434'
```

Use `OLLAMA_MODEL=qwen3.5:9b` with the launcher and
`--set model.id=qwen3.5:9b` with a different output directory for that pilot.
The Ollama manifest records the installed model digest. The adapter uses
native JSON schema, thinking disabled, an 8,192-token context and a
1,024-token initial output cap. Tune CPU threads with
`make run-local ARGS='--set model.threads 4'`. The managed service disables
cloud features, loads one model at a time and runs one inference concurrently
to bound memory use. A separately started service uses its own settings.
[Ollama local configuration](https://docs.ollama.com/faq)

The local prompt sends formula and applicability fields for sourced notes
that have a formula. Notes without a formula retain their full excerpt.
The profile retrieves two notes and offers up to six tools within 1,300
context units. On the 122 primary development questions, this configuration
retrieved 70.77% of linked tools and 59.97% of annotated concepts on average.
The previous standard BM25 packing retrieved 52.60% and 74.59%, respectively.
Mean packed context fell from 1,560 to 1,156 units. These are retrieval metrics.
They capture changes in candidate availability and leave answer quality to
model evaluation. For checkpoint resumption, keep the launcher open so the
registered endpoint stays the same, or run your own Ollama with a fixed
loopback endpoint.

Larger stages use the same settings and size-specific corpus, with an approved
budget based on the pilot. Start with 100 (400 A–D trials). After a rate limit
or budget stop, resume in place with the same model settings but an increased
owner-approved cap if needed.

```sh
make moulinette-resume MOULINETTE_SIZE=8 AUTHORIZE=1 \
  MOULINETTE_OUTPUT=runs/eff-120b-low-512 \
  ARGS='--set model.reasoning_effort=low --set model.compact_prompt=true --set model.max_output_tokens=512 --request-budget 40 --output-token-budget 20480 --pace-seconds 3'
```

Budget reservations persist across restarts and include interrupted trials.
Each reservation charges the maximum calls including configured retries,
with optional conservative output and total context caps. These are admission
limits. The report separately records observed usage and unknown attempts.
Run only one process per campaign directory. Checkpoint fingerprints require
the original code and model settings for resumption. Finish older interrupted
runs on their original checkout. Short Retry-After waits can use bounded
retries when explicitly configured, with a small jitter. Daily quota errors
pause the campaign. Connection timeouts carry unknown usage.

Regenerate a single run's SVGs with `make moulinette-graphs`. To export the
efficiency figure and JSON summary from the genuine archived baseline:

```sh
uv run --locked --offline --extra visualization python -m alea.evaluation.efficiency \
  runs/moulinette-efficiency runs/moulinette-live-8/results.json
```

Append completed candidate report paths to compare them on the same schedule.
Record environment and provider limits with the run. Compare truncation,
validation, agreement, coverage and latency alongside tokens. Promote a
candidate only after the 100-case development check and independent review.
The curated held-out protocol runs separately after configuration selection.

## Conversational pilot

The production tutor is separate from A–D. It handles common social turns,
authored course explanations and exact practice locally. Use the regular
launcher to try the sequence in the English or French README. A fixed,
bounded pilot exercises the live planner on the remaining turns and logs
reported usage for each turn separately. It uses one planner request at
most per turn, with transport retries disabled. Use fresh, authorized
direct access and confirm quota before starting. Each record is marked
pending review.

```sh
uv run --locked --offline --extra visualization python scripts/conversation_regression.py \
  --profile groq --allow-network --tutor-pilot > runs/tutor-live.jsonl
```

For installed local Ollama use `--profile ollama --tutor-pilot` without
`--allow-network`. Review the premises, interpretation, calculations and
teaching response independently. The deterministic conversation suite
checks dispatch and local teaching without estimating live language
understanding.

For the archived baseline, include the matching case file to recover
difficulty labels and generate model, chapter and A–D agreement plots,
coverage, tokens, latency and failure type figures.

```sh
uv run --locked --offline --extra visualization python -m alea.evaluation.efficiency \
  runs/final-tutor-efficiency runs/moulinette-live-8/results.json \
  --cases runs/moulinette-diverse-8.jsonl
```

The export also reports family and difficulty strata, paired differences,
latency samples, and known per-trial token consumption. Treat subgroup rates
as descriptive. Eight exercises cannot establish superiority. Keep candidate
comparison within matched schedules and reserve the separate held-out
benchmark for the locked configuration.
