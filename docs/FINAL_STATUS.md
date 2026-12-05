# ALEA acceptance status

The local application and academic demonstration have been verified.
Scientific acceptance remains pending authorized real-model execution and
independent review. See the [completion plan](COMPLETION_PLAN.md) for the
remaining dependencies and next actions.

| Deliverable | Current evidence | Outstanding |
| --- | --- | --- |
| Deterministic math and solution contract | 88 authorized tools, 59 mapped provisional concepts, exact canonical JSON and representative results across four chapters | Confirm official syllabus scope |
| Independent resources and reference evaluation | Runtime resource tests, frozen dataset validation, reference-v1 evaluator and family folds | Genuine paired inference on approved resources |
| Probabilistic reasoning | Exact Beta updates and expected loss, family-separated Brier comparison, offline policy replay and verified illustrative display | Genuine reviewed calibration. F remains inactive |
| Scientific evaluation | Five-trial operational pilot, frozen 24-question A–E pilot, 82 primary held-out questions, independent review and family uncertainty reports | Genuine operational evidence and reviewed paired and frozen-run results |
| Mathematical visualization | Normal density and CDF rendered in the report and served live over localhost. Offline retrieval plot exported from measured data | Calibration and correctness figures await reviewed results |
| Interactive application | Chromium verified desktop and 390px mobile, both languages, independent switches, clarification, equation trace, PNG plots and exact JSON download | Verify reviewed-results display with genuine data |
| Academic deliverables | French report, nine-slide PDF rehearsal and scripted demo with results in all four chapters | Integrate the live scientific results once available |
| Official curriculum | Versioned provisional curriculum | Authorized official material and identified reference edition |

See [progress](PROGRESS.md) and the [benchmark protocol](benchmark.md)
for current test and experiment evidence.

## Conversational preview

The conversation application has been implemented on top of the offline
baseline. User visual approval is pending. Preview captures include the
[empty conversation](../runs/conversation-preview/01-empty-light.png),
[two-turn exchange](../runs/conversation-preview/03-multi-turn.png),
[dark theme](../runs/conversation-preview/06-dark.png) and
[mobile view](../runs/conversation-preview/09-mobile.png).

The locked suite passed 565 tests and 96 subtests. Chromium verified
LaTeX rendering, graph decoding, exact JSON export, persistent and
searchable history, rename, edit, regeneration, deletion, French and
English, responsive layout and the secondary views. The terminal
rehearsal verified the exact follow-up and graph export. Both use the
same checked solver. Mock results remain scripted.

The current Groq authentication probe reports a missing environment
credential before a network request. Live model comparison, failure-driven
tuning, empirical calibration and held-out acceptance are pending.
The 95% overall correctness, 98% selective accuracy and 97% coverage
figures are targets.

## Real-use regression checks

The safe upstream result of the original HTTP 400 is unavailable. In the
current code, the browser HTTP response emits a 400 for request framing or
input validation. A provider HTTP 400 reaches the conversation as a
provider diagnostic. The local browser boundary accepted the full
numbered urn exercise with two supplied coin turns in a synthetic test,
and omitted the unrelated history. This establishes local acceptance of
that input shape, not the reason the earlier request failed. The previously
saved operational interruption was a rate limit on a different exercise.

The authorization-only command for Groq returned
`authentication/missing_credential` with no upstream HTTP status. When
fresh access and quota are available, replay the original conversation
where its input and profile can be reconstructed, then the complete urn
exercise in a fresh session, each subquestion alone, and similar unfamiliar
exercises. Record the provider diagnostic, structured output mode, prompt
bytes, latency and token counts for each. Use development cases for fixes
and independent mathematical review for any accuracy claim.

The multi-answer artifact ties each quoted subquestion to a checked step
or an explicit unresolved reason. The supplied urn results were verified
by independent enumeration and synthetic plans, not live inference. The
tests checked both 1/4 and 5/16, as well as a failed subquestion followed
by a successful independent calculation. Offline Chromium verified
natural derivations, LaTeX and collapsed technical details.
[Offline response preview](../runs/response-quality/offline-pedagogy.png)

## Pre-experiment freeze

The checked-out revision is `09e0f1cf20a0b8d147298a16a708f2af89b8335b`
on `main`, matching the local `origin/main` reference. The worktree is
dirty with the existing application, evaluation, tests and academic changes
plus the freeze documentation. It contains 26 modified tracked files
and four untracked files, with an empty staged diff. No branch, staged file
or history changed. [Working-tree file list](../runs/pre-experiment-freeze.FLGP3w/final-status.txt)
This audit added no Python code and found no confirmed regression to fix.

### Test count

| Snapshot | Collected with locked Pytest 9.2.0 | Executed in this audit |
| --- | ---: | --- |
| `9751b93` | 530 | Collection only |
| `c8e2db8` | 530 | Collection only |
| `010b505` | 556 | 556 passed, 96 subtests |
| `09e0f1c` | 562 | Collection only |
| Working tree | 562 | 562 passed, 96 subtests |

In matched collection, no test ID from these revisions disappeared.
The six additions from `010b505` to `09e0f1c` are the 401 and 403 diagnostic
cases, the missing-credential probe, retry timing, pilot selection and
interrupted-pilot resume. The working tree adds assertions to existing cases.

The local Pytest cache contains 587 distinct IDs because it retains two
spellings for 25 parameterized cases. Pytest 9.1.1 and Pytest 9.2.0 with
`-o parametrize_long_str_id_strategy=legacy` collect the same longer IDs.
Default 9.2.0 shortens those IDs and still collects 562 cases. The 25 aliases
cover 2 dice cases, 5 resource-limit cases, 15 structural-plan rejection
cases and 3 malformed-course cases. This was verified one for one in the
collected order, and neither source test file changed across the audited
revisions. The cache union minus the six later additions equals 581.
That arithmetic provides a reproducible explanation for an inflated ID
count, but no original 581-passing pytest report was available to determine
how it was obtained. There is no evidence that 19 tests or their coverage
were removed. [Exact node-ID mapping and additions](../runs/pre-experiment-freeze.FLGP3w/test-id-audit.json)

### Retrieval comparison

| Evidence | Ordinary BM25 linked-tool recall | Balanced BM25 linked-tool recall |
| --- | ---: | ---: |
| `010b505`, fresh development-fold diagnostic | 52.60% | Balanced packing absent in this revision |
| `09e0f1c`, fresh full-development packing diagnostic | 52.60% | 69.54% |
| Current working tree, same packing diagnostic | 52.60% | 69.54% |
| Earlier reported experiment | 52.60% reported | 76.09% reported, run evidence unavailable |

The two new packing reports exactly match the saved
`runs/stage07-local/full-retrieval.json` byte for byte. The available
revisions use the same development data, vocabulary, registry and course
inputs. The packing diagnostic uses all 122 primary development questions,
four note slots, six tool slots and 1,600 context units. It computes the
mean per-question recall of registry-linked targets, without inference.
`09e0f1c` introduces an alternating, tool-first packer with reserved cost
for possible note links. The current change to its accounting expression
sums the same costs. The ordinary, pure Naive Bayes and BM25-head Naive Bayes
fold diagnostics reproduce their documented scores. Available fingerprints
are in the raw reports. No historical implementation, manifest, effective
settings or per-item trace supporting 76.09% was found, so the 6.55-point
difference cannot be assigned to a source change or an experimental factor.
[Matched packing report](../runs/pre-experiment-freeze.FLGP3w/current-balanced.json)

The French report now distinguishes the grouped ranking protocol from
the unfitted packing comparison. The defense's retrieval figures and
mock calculations are supported by the existing local evidence. The
calibration example remains explicitly illustrative. Live inference
accuracy and official syllabus equivalence remain unresolved.
The separate 28-question legacy retrieval diagnostic reproduced 91.07%
at k=1 on `c8e2db8`, `010b505`, HEAD and the working tree, and reached
100% at k=4 in the working tree. The defense guide now labels 94.64%
as a historical Phase B result.

### Release gate

The authentication-only probe, run with the key absent, stopped before
making a network request. A tracked Groq-style credential is present in
`.grok_api_key` at HEAD. Its owner must treat it as exposed and revoke or
rotate it before supplying a new authorized credential. No secret value
was displayed, transmitted or changed. Fresh endpoint access, approved
data transmission and quota, then independent mathematical review and
sufficient reviewed families remain external requirements.
[Launch, review and calibration commands](benchmark.md#stage-071-pilot)

## Final development verification

- Installed the locked Python 3.11 environment and visualization extra with
  the project-local uv cache. The locked integration run reported
  **562 passing tests and 96 passing subtests**. The focused post-fix suite
  exercised the evaluation, retrieval, reasoning and web workflows.
- `make lint-strict` passed strict mypy across **90 source files** and
  Flake8. Locked Ruff lint, Ruff formatting and `git diff --check` passed.
- A Chromium rehearsal against the loopback mock server verified solver
  input, language switching, each resource independently disabled,
  clarification, exact solution export, both normal images and the missing
  review/fit states. The example selector overflow found on mobile was
  corrected and the browser check passed at 390px.
- The Chromium print rehearsal exported nine pages. The local browser
  screenshots and PDF are in `runs/final-check/`. The PDF text and all
  referenced slide images were checked.
- Groq authentication still returned an actionable missing
  `GROQ_API_KEY` response before sending any network request. No real model
  was called, and no benchmark accuracy or calibration is claimed.

## Earlier offline verification

- `UV_CACHE_DIR=/tmp/alea-uv-cache uv run --locked --offline pytest -q -rs`
  reported 553 passed, 96 passed subtests and three skipped Matplotlib tests.
- `UV_CACHE_DIR=/tmp/alea-uv-cache PYTHON_CPU_COUNT=1 make lint-strict`
  passed strict mypy and Flake8.
- `UV_CACHE_DIR=/tmp/alea-uv-cache uv run --locked --offline ruff check .`
  passed. `git diff --check -- src tests docs` reported no whitespace errors.
- The 122-question ranking diagnostic used only development data. The
  calibration tests used synthetic review labels. No inference provider
  was contacted and no claim about model correctness or calibration follows
  from those tests.

- In-memory HTTP tests verified the application’s static shell, local-origin
  enforcement, exact solve and resource controls. GJS parsed the client
  script. Live preview could not bind a loopback socket in the managed
  sandbox.
- The offline demo reproduced exact values 1/3 and 8/9 and returned
  `needs_clarification` for the biased die. All eight slide sections and
  their local image references were checked structurally.

- The experimental ranker artifact contained aggregated counts for 122
  primary development questions and 38 fitted concept classes. The mock
  solve accepted the artifact and returned the exact result 1/3. A
  tampered split label triggered deterministic BM25 fallback in tests.
- Reasoning figure checks covered Beta density, expected-loss endpoints
  and calibration-bin observation counts. Matplotlib is still unavailable
  for export verification.

## Stage 07.1 verification

| Acceptance item | Evidence |
| --- | --- |
| Safe authentication | The Groq metadata-only command reported missing `GROQ_API_KEY` before opening a connection. Simulated HTTP 401 and 403 stopped after one request without returning the credential or response body. |
| Selection and resume | A frozen seed-42 development pilot selected 24 primary questions across 24 families, six per chapter. A simulated six-arm run retained the blocked trial and interrupted write separately, rejected a changed selection, and finished all 144 scheduled rows after resuming. |
| Bounded retries and latency | Tests exercised 429 retry limits and timed retry sleep separately from inference work. The evaluator records wall time, transport attempts, retry wait, tokens when available, operational statuses and client resources. |
| Matched retrieval | Offline measurements and per-question misses are in `runs/stage07-local/`. Matplotlib exported `pilot-retrieval.svg`. The A–E and matched D/D-balanced live commands are ready in the benchmark protocol. |
| Mathematical review | The pilot review tool rejects incomplete review labels or mismatched run bytes. It reports reviewed overall and selective accuracy separately from arithmetic agreement and exposes modeling, tool and parameter labels. Tests used synthetic data. |
| Quality gates | 562 tests and 96 subtests passed with workstation Python 3.11.15, pytest 9.1.1 and Matplotlib 3.11.0. Ruff 0.16.2 lint and changed-file formatting passed. Flake8 7.3.0 passed with `--extend-ignore=DAR` to disable the workstation-only docstring plugin. `git diff --check` passed. |
| External blockers | No genuine inference, authorized quota observations or reviewed answers were available in this session. Locked sync could not obtain required wheels, including mypy 2.4.1. Strict typing and the locked suite remain unverified. Installed Ruff still flags pre-existing repository-wide formatting in `tests/test_resource_independence.py`. |

The tests used `PYTHONPATH=src python3 -m pytest -q` with the temporary,
pytest and Matplotlib caches under the project directory. The commands for
reproducing the audit, authentication probe, campaigns and review are in
[the Stage 07.1 protocol](benchmark.md#stage-071-pilot).
