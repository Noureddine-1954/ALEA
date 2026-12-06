# ALEA development and evaluation protocol

The development split has nine cases and the initial held-out split has ten.
They are small authored development and evaluation fixtures with documented
independent derivations. The held-out split is visible in the repository.
It is intended to remain frozen before model and prompt selection and has
no claim of secrecy from anyone with access to the repository.
Case families are disjoint across splits. The audit checks source IDs and
verbatim overlap with the corpus, bundled prompts and older development
fixtures. It cannot establish absence of paraphrase overlap or pretraining
exposure. Keep the held-out questions out of prompts, worked examples, and
optimization.

```sh
uv run --locked --offline python -m alea.evaluation.run --audit --split dev
uv run --locked --offline python -m alea.evaluation.run --audit --split test
uv run --locked --offline python -m alea.evaluation.run \
  --profile local --split dev --output runs/model-dev
uv run --locked --offline python -m alea.evaluation.run \
  --profile local --split test --output runs/model-frozen-test
```

Use repeated `--mode` flags to select a subset. Select the same model and
settings for each paired comparison. `--set evaluation.repetitions N` and
`--set evaluation.seed N` control repetitions and reproducible ordering.
The inference seed is controlled independently by `model.seed` and
`model.send_seed`. The runner shuffles cases and conditions reproducibly
within each repetition. With `--resume --output EXISTING_DIR`, it verifies
the manifest and scheduled row prefix and continues at the next missing row.
Preserve an interrupted directory for inspection.

| Mode | Evidence and tool policy |
| --- | --- |
| A | One direct LLM answer without external evidence or tool execution |
| B | One direct LLM answer with bounded course evidence |
| C | One tool plan with candidates ranked on registry metadata and no course excerpts |
| D | One tool plan with bounded course evidence and RAG-selected candidates |
| E | Full pipeline with bounded correction and the configured validation policy |

C and D use the same allowlist, domain checks and result invariants as E to
execute plans safely. Their correction count is zero. Direct and plan modes
use separate output schemas and prompts. Model generation caps are the same
per call. Total cost and tokens can differ when E repairs a plan.

Numeric scoring uses independently authored values. Exact fractions and
integers compare as rational values. Approximate cases use the configured
absolute and relative tolerances. Clarification checks use authored groups
of acceptable terms. Review these decisions manually for claims about
clarification quality. Tool and parameter diagnostics compare against a
canonical final operation. An alternative derivation can solve the exercise
even when it differs from that annotation. Incorrect-answer rate counts
wrong solved answers among all well-posed cases. Explicit abstentions and
backend failures are recorded separately.

Each run writes a checkpoint, manifest, JSON results, per-question CSV,
and Markdown summary. Reports include coverage, selective accuracy, tool
and parameter metrics, plan validity, execution success, corrections,
retrieval recall, latency, and token counts when available. Client resource
usage covers the runner process and excludes a separately hosted model.
Wilson intervals are descriptive when each well-posed trial has a distinct
family. The fixtures are small and authored, so the intervals do not establish
population coverage. No genuine model runs or accuracy estimates have been
reported as of the Phase C checkpoint.

## Reference-v1 evaluation

Add `--dataset reference-v1` to select the frozen 228-record release.
`--split dev` selects development and `--split test` selects held-out.
The default dataset remains the legacy benchmark. Audit without inference:

```sh
uv run --locked --offline python -m alea.evaluation.run --dataset reference-v1 --audit --split dev
uv run --locked --offline python -m alea.evaluation.run --dataset reference-v1 --audit --split test
```

The original reference keys specify 84 automatically scorable primary
numeric targets in development and 53 in held-out. The paired runs retain
rubrics, challenge cases and variants as separately identified report rows.
Numeric agreement, calculation verification and review status are distinct
fields. The report retains the structured solution for planned answers.
Human reviewers can join the prediction IDs with the appropriate frozen
question and rubric in the evaluator workspace. See the
[Stage 06 protocol](probabilistic-reasoning.md) for denominators, exclusions,
provenance and family-grouped development folds.

## Stage 07.1 pilot

From the repository root, keep the environment, compilation caches, figures
and experiment output on the project filesystem.

```sh
mkdir -p .cache/{tmp,python,matplotlib} runs
export UV_CACHE_DIR="$PWD/.uv-cache"
export UV_PYTHON_INSTALL_DIR="$PWD/.cache/python"
export TMPDIR="$PWD/.cache/tmp"
export XDG_CACHE_HOME="$PWD/.cache"
export MPLCONFIGDIR="$PWD/.cache/matplotlib"
uv sync --locked --python 3.11 --extra visualization
```

Start the offline interface with the visualization extra, then open
`http://127.0.0.1:8765/`.

```sh
uv run --locked --offline --extra visualization python -m alea.web --profile mock
```

Run the offline selection audit and then the metadata-only authentication
probe. Supply `GROQ_API_KEY` through the environment without printing it.
The probe makes at most one GET of the model list, sends no exercise, and
requires network authorization in the configuration. HTTP 401 and 403 are
terminal for the request. Verify the key and model access before starting
generation. The probe reported a missing credential in this checkout before
opening a connection.

The file `.grok_api_key` in revision `09e0f1c` is tracked and contains a
credential-shaped value. Treat it as exposed and have the key owner revoke
or rotate it before the pilot. Use a fresh authorized credential supplied
through a secret manager or a hidden terminal prompt.

```sh
read -rs GROQ_API_KEY
export GROQ_API_KEY
```

```sh
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --split dev --pilot --audit
uv run --locked --offline alea diagnose --auth-only --profile groq --format json \
  --set remote.allow_network true
```

The seed-42 pilot selects six core roots from six distinct families in each
of the four chapters. It ranks family IDs and the questions within each
family by separate seeded SHA-256 priorities. The selected IDs and method
are stored with the development dataset fingerprint in the run manifest.
The frozen selection has 18 scalar keys and six mathematical rubrics.
Selection uses no solver outcomes and opens only development files.

After confirming endpoint access and an authorized inference budget, start a
clean five-trial operational pilot. It takes one question per chapter and
one further multi-step question from the frozen development selection.

```sh
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --operational-pilot --audit
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --operational-pilot \
  --set evaluation.seed 42 --set evaluation.repetitions 1 \
  --set remote.allow_network true --output runs/groq-operational-five
```

The operational pilot runs one repetition of mode E. Five trials may produce
more than five API requests because planning corrections are budgeted per
trial. Review the checkpoint, tokens, successful and rejected plans, wall
and inference time and any interruptions. Repeat its command with `--resume`
if interrupted. Proceed to a new A–E campaign once the operational observations
support the configuration. The existing Groq settings and arm definitions apply.
This schedules 120 trials in one repetition. The configured generation and
correction caps bound the number of provider requests. To enable bounded
HTTP 429 retries when the approved quota allows it, set
`model.rate_limit_retries` and `model.max_retry_after_seconds` before starting.
The adapter accepts only a numeric delay under both the configured cap and
the remaining deadline. Retry wait and request time are tracked separately.
Account-specific token pacing is pending actual quota and usage evidence.

```sh
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --split dev --pilot \
  --mode A --mode B --mode C --mode D --mode E \
  --set evaluation.seed 42 --set evaluation.repetitions 1 \
  --set remote.allow_network true --output runs/groq-pilot-ae
```

Preserve earlier campaign directories. To continue the same interrupted
campaign, repeat its command with `--resume` and the same output directory,
options and source tree. The run validates the manifest, selection and
checkpoint prefix. If authentication or rate limits interrupt a trial, the
attempt stays in `interruptions.jsonl` and the trial remains pending. An
incomplete checkpoint line is archived before retrying it. Backend failures
committed to the schedule remain visible as operational outcomes.

| Artifact | What to inspect |
| --- | --- |
| `manifest.json` | Pinned input fingerprints, selection, modes, seed, effective settings and code state. |
| `predictions.partial.jsonl` | Completed trial prefix, including validation, token and timing fields. |
| `interruptions.jsonl`, `checkpoint-fragments.jsonl` | Conditional checkpoints for an operational pause or incomplete write. |
| `predictions.csv`, `results.json`, `report.md` | Completed predictions, automatic scoring exclusions, mode metrics, operating failures and paired contrasts. Inspect the Markdown for the summary and JSON for denominators. |
| `review-packet.json`, `reviewed.json`, `review-metrics.json` | Review input, separately saved annotations and reviewed mathematical metrics. |
| `fit-review-packet.json`, `fit-reviewed.json`, `reviews.jsonl`, `calibration.json` | Mode E review scope, independent labels, family-separated Brier and loss replay. An optional fit requires sufficient support. |

Run the matched retrieval experiment with just D and D-balanced. Both arms
use the same model, generation settings, ranking scores and limits. D packs
notes first, while D-balanced alternates tools and notes, starting with a
tool. The 1,600-unit budget and six-tool limit reproduce the original
development diagnostic settings for both arms. This campaign is separate
from the A–E campaign at the Groq profile's 2,400-unit, 12-tool ceiling.

```sh
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --split dev --pilot \
  --mode D --mode D-balanced --set rag.max_candidate_tools 6 \
  --set rag.context_token_budget 1600 --set remote.allow_network true \
  --output runs/groq-pilot-retrieval
```

Export a packet for a mathematical reviewer after each campaign completes.
Fill in `overall_correct` and `modeling_correct` for each answered trial.
Grade tool selection and parameters independently when the response contains
a proposed tool step, and leave those fields null when inapplicable.
Accept sound alternative derivations. Save the annotated copy separately.
The report requires every answered row to have labels and binds reviews to
the exact result bytes. Review outputs are separate from reliability fits.

```sh
uv run --locked --offline python -m alea.evaluation.pilot_review \
  runs/groq-pilot-ae/results.json > runs/groq-pilot-ae/review-packet.json
uv run --locked --offline --extra visualization python -m alea.evaluation.pilot_review \
  runs/groq-pilot-ae/results.json \
  --annotations runs/groq-pilot-ae/reviewed.json \
  --plot runs/groq-pilot-ae/reviewed.svg > runs/groq-pilot-ae/review-metrics.json
```

### Observed offline retrieval

```sh
mkdir -p runs/stage07-local
uv run --locked --offline --extra visualization python -m alea.evaluation.retrieval_pilot \
  --profile groq --set rag.max_candidate_tools 6 --set rag.context_token_budget 1600 \
  --plot runs/stage07-local/pilot-retrieval.svg > runs/stage07-local/pilot-retrieval.json
```

Add `--full` for the 122 primary development questions. Omit the two
retrieval overrides to use the Groq profile ceilings. Rates are macro means
over questions. Linked tools come from registry metadata, so recall does
not establish that a tool is necessary or sufficient for a solution.

| Development sample | Budget / tool limit | BM25 concept | Balanced concept | BM25 linked tool | Balanced linked tool |
| --- | ---: | ---: | ---: | ---: | ---: |
| 24 pilot | 1,600 / 6 | 70.83% | 61.11% | 49.31% | 65.97% |
| 122 primary | 1,600 / 6 | 74.59% | 71.04% | 52.60% | 69.54% |
| 24 pilot | 2,400 / 12 | 70.83% | 70.83% | 71.18% | 71.18% |

The earlier 76.09% figure was supplied without a corresponding implementation
or artifact in this checkout. The table reports the measured alternating
packing policy. At 1,600 units combinatorics linked-tool recall stayed at
52.00% over 25 primary questions. The development tree enumeration item
`REF-branch-count` missed its product-rule label and linked tool under both
policies, including a diagnostic with the packing budget relaxed. Its tool
ranking contained unrelated density and hypergeometric tools, which points
to lexical ranking as well as the limits of the curriculum proxy for an
uneven tree. Bayes linked-tool recall rose from 16.67% to 50.00% over three
development roots. Both arms still missed the reverse-negative item's Bayes
label and linked tools. There are no primary development targets annotated
with the hypergeometric concept. A generic French without-replacement
terminology probe retrieved the concept and both linked tools in both arms.

These are retrieval measurements. Mathematical correctness, provider latency
and token usage for the live pilot remain pending. No held-out questions
were used to select the pilot or diagnose retrieval.

### Frozen held-out evaluation

After development review, record the final model, endpoint authorization,
configuration and decision policy. Run E once on the 82 primary held-out
questions, subject to the approved quota. This scope covers all four chapters
and excludes paraphrases and challenge rubrics from the headline metric.
Use the same independent mathematical review and retain operational failures.
The manifest fingerprints the code, prompts, corpus, endpoint and dataset.
Freeze all choices before opening results.

The acceptance targets are 95% overall mathematical correctness, 98%
selective mathematical accuracy and 97% coverage. Let `N` be all 82
solvable primary trials, `A` the number answered and `C` the number
independently judged mathematically correct. Report `C/N`, `C/A` when
`A > 0`, and `A/N` respectively. An operational failure, clarification
or abstention contributes to `N` and yields no success. Keep their counts
separate from answered errors. Use independent interpretation and result
review, numerical agreement as a separate metric, and a citation audit
against supplied sources. Review invalidity, ambiguity and scope on the
challenge partition separately from these denominators. Record
family-aware uncertainty and retain all runs, including shortfalls.
Subsequent scientific acceptance after tuning requires an independent
evaluation set.

```sh
uv run --locked --offline python -m alea.evaluation.run \
  --profile groq --dataset reference-v1 --split test --primary --mode E \
  --set remote.allow_network true --output runs/groq-final-test
uv run --locked --offline python -m alea.evaluation.pilot_review \
  runs/groq-final-test/results.json > runs/groq-final-test/review-packet.json
```

Run the review command again with `--annotations` for the reviewed analysis.
Held-out reviews are for final reporting and remain outside calibration.
The report gives both trial-weighted Bernoulli moments and family-weighted
success with a descriptive family bootstrap interval. Conditional accuracy
given correct modeling requires at least five distinct qualifying families.
Below that threshold the report retains counts and leaves the rate empty.

### Development-only ranking diagnostic

Run `uv run --locked --offline python -m alea.evaluation.ranking` to compare
BM25 with the experimental Naive Bayes ranker on five development-family
folds using seed 42. The initial run covered 122 primary development
questions. BM25 macro concept recall was 0.7459, precision 0.1967 and
average precision 0.5827. All three metrics were zero for the experimental
arm. Tool-proxy recall was 0.5260 for BM25 and zero for Naive Bayes. Proxy
targets are tools linked to annotated concepts through registry metadata.
They do not establish which tool sequence solves an exercise.

Mean context consumption was 1,560.30 units for BM25 and 1,564.42 for
Naive Bayes. Local mean wall times were about 51 and 52 ms, respectively,
including corpus and vocabulary loading. These timings describe one run
in this environment. The experiment accessed only development data and
made no inference calls.

A follow-up development arm preserves the first BM25 concept and tool
candidate and uses the experimental order for the remaining slots.
It measured 0.4658 macro concept recall and 0.3347 tool-proxy recall
on the same folds and budgets. This did not reach the BM25 baseline.

### Calibration from manual development reviews

After independently reviewing an authorized run, preselect one attempted
primary answer per development family. Prepare local JSONL with
`question_id`, `verification` (`calculation_checked` or `unverified`),
`repaired` (boolean), and `overall_correct` (boolean). Overall correctness
must include interpretation and derivation review. Keep operational
failures and numeric-only comparisons out of these annotations.

```sh
uv run --locked --offline python -m alea.evaluation.review_packet \
  runs/groq-pilot-ae/results.json --language fr > runs/groq-pilot-ae/fit-review-packet.json
```

Save the independently annotated packet as `fit-reviewed.json` after
completing its proposed answers. Extract its annotations and run the
assessment with five family folds and a predeclared minimum of five families.

```sh
uv run --locked --offline python -c 'import json,sys; p=json.load(sys.stdin); [print(json.dumps(e["annotation"])) for e in p["entries"]]' \
  < runs/groq-pilot-ae/fit-reviewed.json > runs/groq-pilot-ae/reviews.jsonl
uv run --locked --offline python -m alea.evaluation.calibration \
  runs/groq-pilot-ae/reviews.jsonl --folds 5 --minimum-families 5 > runs/groq-pilot-ae/calibration.json
```

Choose and record minimum support and folds before inspecting calibration
results. The report compares out-of-fold Brier scores against a training-only
smoothed base rate on the same scored subset. It includes occupied reliability
bins and reports lower support as missing forecasts. The command never
opens the held-out files.

The calibration report also replays configured losses out of fold. It compares
realized mean loss against always answering the same reviewed proposals.
An unsupported stratum keeps the original answer. Brier uses only supported
forecasts, while the loss comparison includes this fallback. Report counts,
costs and coverage alongside these measures.

### Building an observation-only reliability artifact

During independent review, retain the SHA-256 of the completed results JSON.
Select repetition 0 of mode E and review one primary development question
per family for a single language. The completed paired pilot is accepted
if it provides sufficient support. Use the review JSONL above or generate
a packet with `python -m alea.evaluation.review_packet RESULTS --language fr`.

```sh
reviewed_sha=$(uv run --locked --offline python -c 'import json,sys; print(json.load(sys.stdin)["reviewed_run_sha256"])' < runs/groq-pilot-ae/fit-reviewed.json)
uv run --locked --offline python -m alea.evaluation.fit_reliability \
  runs/groq-pilot-ae/results.json runs/groq-pilot-ae/reviews.jsonl \
  --reviewed-run-sha256 "$reviewed_sha" --language fr --folds 5 --minimum-families 5 \
  > runs/groq-pilot-ae/reliability-fit.json
```

The builder checks the reviewed byte fingerprint, the selected development
release, run completeness, solution provenance and review evidence. It fits
only strata meeting out-of-fold support. At solve time the language,
code, corpus, model, endpoint, prompt, vocabulary and effective settings
must match. Use the same approved inference profile. The fit applies only
to the full-resource verified policy. Invalid or incompatible fits yield
an explicit fallback in the observation record. The estimator cannot
establish that a reviewer was independent, or that an endpoint still
serves the same weights. Keep the reviewed results and the fit in the
local evaluation workspace. The observation does not change the answer.

### Contrastes appariés par famille

Les rapports JSON incluent des contrastes entre bras sur les mêmes
identifiants et répétitions. Les paires dont l’une des évaluations requiert
une revue sont comptées dans les exclusions. La différence est moyennée
d’abord dans chaque famille, puis entre familles. Un rééchantillonnage
déterministe de 2 000 tirages de familles donne un intervalle descriptif
à 95 %. Cela préserve la corrélation entre exercices apparentés. Le rapport
indique aussi les effectifs, les gains et les pertes bruts. Les intervalles
sont exploratoires et ne corrigent pas les comparaisons multiples.

## Conversational development replay

The urn and coin reports are development regressions. The other cases in
`scripts/conversation_regression.py` probe related but different models.
The replay uses the same planner, retrieval, provider and checked result
projection as the conversational application. It records per-call latency,
payload byte count, reported tokens, operational failure, plan attempts and
the final presentation. The script loads credentials from the configured
environment through the standard provider. It stops at the metadata probe
unless the configured model is accessible and disables paid requests.

With authorized access and quota for the public fixture inputs, run from
the project root.

```bash
mkdir -p runs
uv run --locked --offline python scripts/conversation_regression.py \
  --allow-network > runs/conversation-regression.jsonl
uv run --locked --offline python scripts/conversation_regression.py \
  --allow-network --case urn_conversation --forward-history \
  > runs/conversation-forced-history.jsonl
```

The first run replays the observed two preceding coin turns through the
current context filter, then tests a fresh conversation and each standalone
subquestion. The second replay forces the same two summaries into the
provider context to isolate the serialization effect. The original
provider payload, error body and exact application settings were unavailable
for this comparison. The current default sends a system message plus one
JSON-encoded user message, uses nonstreaming JSON-object mode and caps
generated tokens at 2048 in the Groq profile. A missing credential produces
a local diagnostic and zero completion calls.

Review the checked results against the independent keys below. Review the
visible derivation separately for event definitions, premises, choice of law
and valid substitutions. Mark a case correct only when every requested
quantity or clarification and its derivation passes review. Count failed
calls separately using `operational_failure`; count rows with no valid plan
separately from arithmetic or derivation failures. Calculate wall-time median
and p95 from `elapsed_seconds`, and sum reported token counts with the number
of calls missing usage. Keep failures in the denominator, and report fixture
results apart from the family-held-out evaluation.

| Case | Independent check |
| --- | --- |
| Coin union and intersection | For one toss the two outcomes exhaust the sample space and are mutually exclusive, giving 1 and 0. |
| Urn cases | The first count is 5·3·2 of 120. For the second, 20 eligible draws contain two reds and a green, out of 120−56 draws containing green. |
| Cards | Exactly two yellow cards gives 15·21/715 = 63/143. With a black card, count 15·(21−6) draws among 715−210, giving 45/101. |
| Combinatorics | Select an unordered four-element subset of eleven, giving 330. |
| Independence | The product (2/7)(3/8) gives 3/28. |
| Bayes | The defect weights are 1/30 and 1/15. Divide the second by their sum to get 2/3. |
| Discrete and follow-up | Enumerate the eight equally likely toss sequences. Three have exactly two heads and four have at least two. |
| Continuous | Integrate 3e⁻³ˣ over the given interval, obtaining e⁻¹−e⁻². |
| Moments | Weighted first and second moments are 1/2 and 5. Variance is 19/4. |
| Ambiguity | Ask for the number of tosses and the governing coin model if needed. |

## Local scientific laboratory

Use `make run` with an authorized real profile selected, then open
**Experiments**. The shell evaluator and laboratory write the same reference
manifest, checkpoints and reports. The web launcher is `make web`; the
lower-level `python -m alea.web` serves chat and verification without
attaching the evaluator.

| Preset | Scope and configuration |
| --- | --- |
| Quick | Five development roots, one per chapter plus one multi-step root, paired A/E |
| Development | The frozen 24-root family-separated development selection at the chosen seed, paired A–E |
| Retrieval | The same 24 roots, D with BM25 versus D-balanced |
| Full development | All 122 primary development roots, paired A–E |
| Frozen held-out | All 82 primary held-out roots, using the launcher’s predeclared settings |
| Custom development | Seeded sample of primary development roots filtered by chapter, difficulty and category, with selected resource arms |

Preview the dataset, repetitions, resource arms, request ceiling and total
output-token ceiling before authorizing a launch. The request ceiling includes
configured corrections and rate-limit retries. Actual token counts are only
available if the provider reports them. The laboratory never queries an account
quota. Check quota and terms independently. A configured billable run uses
the existing separately authorized shell protocol.

Stop requests take effect before the next trial. The in-flight trial may finish
or reach its timeout. Completed trials are flushed to the checkpoint. Enter
the displayed campaign ID and the same preset, profile and parameters to
resume. The manifest verifies the dataset, model, prompt and effective
configuration. Results are written under `runs/laboratory/ID`. The numerical
graphs use scorable results and expose missing observations. No unreviewed
numerical agreement is counted as independently reviewed correctness.

Generate a mathematical review packet from a completed campaign with the
existing `alea.evaluation.pilot_review` commands above. A completed review
must cover all answered trials and match the exact result bytes. The report
records empirical Bernoulli mean and variance over well-posed trials and
family-cluster contrasts. Load it with
`make web ARGS='--reviewed-report runs/REVIEW.json'`. A reviewed development
calibration report can also be loaded through `--calibration-report`.
Reliability estimates used by the solver still require an independently
validated, compatible development fit. The interactive Beta and loss plots
are explicitly illustrative.

The distinct **Automated tests** view runs allowlisted project test groups
and quality gates. It reports pytest hook events from the running process.
These checks verify software behavior. The scientific protocol below and
independent review establish complete-agent accuracy.

## Release evidence

The [published candidate figure](soutenance/figures/release-retrieval.svg)
uses all 122 primary development questions. It compares the two retrieval
packing strategies against evaluator-only concept and tool labels. There
are no inference calls and no overall-accuracy estimate in this figure.

```sh
mkdir -p runs
uv run --locked --offline --extra visualization python -m alea.evaluation.retrieval_pilot \
  --profile mock --full --plot docs/soutenance/figures/release-retrieval.svg \
  > runs/release-retrieval.json
```

The historical root file `res` records one exploratory response on the
seven-red/five-blue urn. Its checked value agrees with the independent
count C(7,3)C(5,1)/C(12,4) = 175/495 = 35/99. It has no frozen protocol
or independent reviewed outcome and is excluded from reported accuracy.
The adjacent `script.bash` is an old local reproduction note. Use the
current provider and replay instructions above.
