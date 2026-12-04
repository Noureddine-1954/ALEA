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
