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
ceilings and actual coverage, including the 91-row family matrix with the
number of generated cases in each family.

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
