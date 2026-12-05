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
uv run --locked --offline python -m alea.evaluation.calibration runs/development-reviews.jsonl --minimum-families 5
```

Choose and record minimum support and folds before inspecting calibration
results. The report compares out-of-fold Brier scores against a training-only
smoothed base rate on the same scored subset. It includes occupied reliability
bins and reports lower support as missing forecasts. The command never
opens the held-out files.

### Building an observation-only reliability artifact

During independent review, retain the SHA-256 of the completed results JSON.
Select repetition 0 of mode E and review one primary development question
per family for a single language. Use the review JSONL above.

```sh
python -m alea.evaluation.fit_reliability runs/dev/results.json runs/dev/reviews.jsonl \
  --reviewed-run-sha256 REVIEWED_RESULTS_SHA256 --language fr --minimum-families 5 \
  > runs/dev/reliability-fit.json
alea solve --set reasoning.observe true \
  --set reasoning.fit_path runs/dev/reliability-fit.json --format json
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
