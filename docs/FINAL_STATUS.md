# ALEA acceptance status

See the [public release gate](#public-release-gate) for the authoritative
publication decision. Earlier sections retain historical verification.

The local application, installed Ollama inference and academic demonstration
have been verified. Scientific acceptance still requires paired execution,
independent review and a frozen held-out evaluation. See the
[completion plan](COMPLETION_PLAN.md) for the remaining dependencies and next
actions.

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

## Real-use follow-up at base 68a572e

The original HTTP 400 remains unconfirmed. The current Groq credential
probe returned `authentication/missing_credential` before any upstream
request. The replay is prepared for the two-turn fixture, fresh prompt,
individual subquestions and related exercises. There are zero new live
completion calls and no observed live latency, token use or correctness.

Two defects were reproduced locally. An oversized provider error body
could hide a recoverable structured-generation error, and the Groq
retrieval configuration omitted authorized tools needed by the verified
urn derivation. Synthetic HTTP tests now cover bounded sanitized error
classification and stopping before repeating an identical correction.
With real-profile retrieval and a synthetic plan, the two verified urn
results agree with independent enumeration at 1/4 and 5/16. The offline
tests also cover partial results, numbered instructions and follow-up
context. Web and terminal presentation share the deterministic renderer.
Mathematical monitoring, held-out accuracy, calibration and official
course equivalence remain open.
[Replay and independent checks](benchmark.md#conversational-development-replay)

Locked verification with the visualization extra passed 577 tests and
96 subtests. Strict mypy, Flake8, Ruff lint and formatting, and
`git diff --check` passed.

The offline packing diagnostic on all 122 primary development questions
measured linked-tool recall of 52.60% for BM25 and 69.54% for balanced
BM25, matching the earlier published figures at the reported precision.
[Per-question diagnostic](../runs/conversation-retrieval.json)

## Public release verification · 2026-12-06

- **Environment.** Fedora Linux 43 Workstation, CPython 3.14.10, uv
  0.11.13, Firefox 161.0. An isolated source tree at a path containing
  spaces started with an empty local uv cache and no virtual environment,
  provider configuration or credentials. Source transfer preserved Git’s
  course symlink. The locked setup downloaded dependencies into that tree,
  verified 88 tools and 65 indexed concepts, and completed a second setup
  with the same configuration. GitHub clone access and other operating
  systems were not exercised.
- **Public commands.** Verified setup, mock configure, doctor, demo, the
  24-root benchmark preview, PNG/SVG graph exports, the PTY terminal, and
  `make run` in the isolated tree. A synthetic stored credential had
  mode 0600. `make clean` preserved the key, configuration and graph
  evidence, and `make remove-key` removed only the stored key.
- **Software verification.** 584 locked tests and 96 subtests passed.
  Strict mypy, Flake8, Ruff lint and formatting, and `git diff --check`
  passed. The browser reported 152 genuine mathematics test passes.
  Synthetic integration checks covered campaign checkpoint and resume
  without treating the trials as live results.
- **Browser.** Firefox exercised the French desktop at 1320 × 864 CSS
  pixels and dark mobile at 500 × 764 without a wider document. It decoded
  both normal graphs, rendered the checked two-part exercise in LaTeX,
  previewed a ten-trial campaign without starting it, drew grouped charts
  from the recorded retrieval measurements, and exported the interactive
  teaching example in both SVG and PNG.
  [Desktop](soutenance/figures/release-desktop.png) ·
  [Mobile](soutenance/figures/release-mobile.png) ·
  [Multi-question](soutenance/figures/release-multi.png) ·
  [Tests](soutenance/figures/release-tests.png) ·
  [Campaign preview](soutenance/figures/release-experiments.png) ·
  [Illustrative reliability](soutenance/figures/release-reliability.png)
- **Credential hygiene.** Removed `.grok_api_key` from the index and
  sanitized the credential-shaped value in the tracked `.env.example`.
  The checked index contains neither match. The original local legacy
  file and Git history were preserved. Revoke all keys previously exposed
  in either location.
- **Scientific status.** The original manual feedback is exploratory.
  The Groq probe stopped locally before any request because an authorized
  credential was unavailable. The configured local llama.cpp model-listing
  probe also reported a connection failure. No live campaign, independent correctness
  measurement, or empirical reliability fit resulted from this release
  verification. The independently recomputed hypergeometric reference is
  `94/143`. The recorded development retrieval recall remains 52.60%
  and 69.54% for the two documented methods.

## Zero-configuration inference gateway

- The Worker passed six Node tests. Wrangler 4.171.0 bundled it successfully
  in a dry run. The local Cloudflare runtime exercised the actual SQLite
  Durable Object and returned HTTP 429 after four same-client requests
  under a synthetic upstream.
- In a fresh Fedora source tree with no existing environment, local
  provider settings or credentials, `make run` installed the locked
  environment from an isolated dependency cache and selected the public
  gateway profile. With a loopback Worker and synthetic upstream, the web
  app returned the independently checked count 165 through both ordinary
  JSON and streamed SSE. No live inference is implied by that test.
- The full locked suite passed 586 tests and 96 subtests, plus strict
  mypy, Flake8, and Ruff lint and formatting. The application sends no
  local credential through the gateway profile even when a credential
  environment variable is configured for another profile.
- No Cloudflare deployment or real upstream call was authorized and
  available for this verification. The public URL remains unset. Release
  acceptance requires an authorized deployment with a fresh server-side
  secret, a verified URL and a credential-free real-model smoke test.
  [Deployment and verification workflow](gateway.md)

## Public release gate

**Recommendation: keep version 0.1.0 as an unpublished candidate.** The
local software and documentation are ready for maintainer review. Live
availability, scientific acceptance, redistribution rights and credential
remediation remain release gates.

| Gate | Evidence or required owner action |
| --- | --- |
| [x] Local installation and launch | A fresh source copy at a path with spaces started without a virtual environment, dependency cache, credentials or preferences. On Fedora 43 with Python 3.14.10 and uv 0.11.13, `python3 scripts/release_smoke.py` exited 0. It installed locked dependencies through `make run`, checked the gateway selection and explicit mock mode, solved the two-part exercise, verified terminal JSON, exported SVG/PNG and ran the mathematical pytest group through the local API. |
| [x] Local quality and dependency checks | `make test` passed 587 tests and 96 subtests. `make lint benchmark` exited 0. The Python audit scanned 26 entries without reported advisories, and the locked gateway npm audit reported zero advisories. Vendored KaTeX 0.18.2 addresses the known advisory affecting the older copy. |
| [x] Gateway transport and quota | `npm ci --no-audit`, `npm test` and `npm run build:check` succeeded. There were six Node tests. Wrangler 4.171.0 performed a dry build. Local Workerd returned HTTP 429 on the fifth same-client request. A separate fresh-source loopback test obtained the exact count 165 through JSON and SSE with a synthetic upstream. |
| [x] Browser and evidence | Firefox 161.0 rendered KaTeX 0.18.2, both normal plots and the two-part solution. It ran all 152 mathematics tests through the browser, previewed ten trials without authorizing inference, and exported the illustrative reliability graph in SVG and PNG. Captures cover 1320 × 864 desktop and 500 × 764 dark mobile. [Conversation](soutenance/figures/release-desktop.png) · [Multi-question](soutenance/figures/release-multi.png) · [Mobile](soutenance/figures/release-mobile.png) · [Tests](soutenance/figures/release-tests.png) · [Experiments](soutenance/figures/release-experiments.png) |
| [x] Reproducible offline science | Reference keys and family splits passed the local tests. The 24-question development selection had 18 automatic targets and six rubrics. A separate full-development retrieval check reproduced 52.60% and 69.54% mean linked-tool recall on 122 primary questions. [Measured retrieval figure](soutenance/figures/release-retrieval.svg) · [Protocol](benchmark.md#release-evidence) |
| [ ] Hosted verification | The read-only GitHub Actions workflow is configured. Record its first successful run after an authorized push. Verify a real anonymous clone after visibility is approved. Only Fedora Linux was exercised locally. |
| [ ] Historical credentials | Revoke affected Groq credentials, review usage and confirm revocation privately. Authorize a fresh public history or a coordinated rewrite. Re-scan published refs before sharing the repository. [Security remediation](../SECURITY.md#historical-findings-and-remediation) |
| [ ] Licensing and attribution | Approve a license for the original code and confirm rights for course notes, exercises and keys, academic materials, branding and screenshots. MIT is recommended for the original code. [Third-party notices](../THIRD_PARTY_NOTICES.md) |
| [ ] Real gateway launch | The configured Worker lists its model. Its most recent completion returned HTTP 429. After quota is available, verify unfamiliar exercises from a credential-free clone through JSON and SSE. [Runbook](gateway.md#operator-deployment) |
| [ ] Reviewed scientific evidence | Complete the authorized operational pilot, matched A–E development runs and a frozen held-out run. Report independent correctness, coverage, latency, tokens and family-aware uncertainty. The offline figures and reports above do not measure real inference accuracy. |
| [ ] Publication | Approve the updated captures and final French defense, then authorize the repository visibility, push, tag and announcement separately. [Release draft](release-notes.md) |

### Release tree audit

The audited publication candidate comprised 215 paths and approximately
3.35 MB of regular-file content, including genuine captures and bundled math
fonts. The count excludes ignored environments, downloads and local
credentials. Files were reviewed by the role below rather than moving
working packages for appearance.

- **Production.** `src/alea/`, `gateway/worker.mjs` and `gateway/wrangler.toml`.
  The mathematical engine, solution contract and evaluator architecture
  are retained. The live laboratory now presents provider counts in their
  matching column and separates executed-tool counts from reviewed tool selection.
- **Configuration and verification.** `config/`, the Makefile, both package
  lockfiles, `.github/workflows/`, Python tests and Worker tests.
  Mock, local, direct and gateway profiles have distinct valid uses. No
  profile was dropped. The KAGGLE launcher and experiment variants remain
  opt-in development infrastructure.
- **Public guides and academic assets.** README files and linked current
  architecture, security, contribution, gateway and course documentation,
  along with the French defense and selected browser captures. Renamed
  the lowercase `docs/progress.md` to `docs/phase-history.md` to preserve it
  without colliding with `docs/PROGRESS.md` on case-insensitive filesystems.
- **Evidence and development scratch material.** The reference dataset
  and selected plots are reproducible candidates. The two old root files
  `res` and `script.bash` remain for the owner’s review. The script is
  a historical note that reads an old local key path. Use the supported
  commands in the public README instead. Their historical
  exploratory answer and replacement workflow are documented in the benchmark
  protocol. No user-created material was deleted.
- **Generated and private material.** Package environments, npm installs,
  caches, private sources, credentials, conversation storage and raw
  experiment outputs are ignored. The limited credential scan passed
  on the current working tree and index. Its history mode exited 1
  for the known affected commits. No remote ref, deployment, history
  or repository visibility was changed.

## Moulinette verification and feature freeze

Validated all 200 generated keys with independent formula checks. In a
16-trial synthetic integration, the evaluator interrupted after five trials,
resumed the remaining eleven, and verified all four provider resource
boundaries, including local calculation in arms C and D. The two SVGs in
the local Moulinette verification run describe the synthetic fixture only.

Feature freeze begins after this verification. Subsequent work is limited to
demonstrated bug fixes, scientific evaluation, security remediation,
documentation, presentation and public-release acceptance. The live
Moulinette campaign requires owner approval of the budget and provider
access, followed by independent review. The publication blockers remain
listed in the public release gate above.
[Commands and request bounds](moulinette.md)

## Final experimental validation update — 2026-12-06

- Extended deterministic generation to balanced stages of 8, 100, 500,
  1,000 and 5,000 cases. Tests independently verify exact keys at all five
  sizes using closed-form counting and probability formulas. The curated
  held-out dataset and its files were not changed.
- The A–D factorial runner and its checkpoint behavior were preserved; the
  existing synthetic integration remains the only checkpoint/resume evidence
  available in this environment. It checks that each paired arm receives the
  intended notes/tool masks. No new remote experiment was started.
- At this earlier checkpoint, verification reported 599 passed tests and
  coverage was still limited to four templates. The later Moulinette sections
  below supersede that dataset status and give the final regenerated coverage.
- **Remote blocker:** no `GROQ_API_KEY` environment credential or local ALEA
  credential file was present. No live pilot, observed token/latency
  measurement or genuine evaluation graph exists. The SVGs in
  `runs/moulinette-verification.YSCuAo/` are synthetic fixtures. Do not report
  them as real model performance.
- Remaining owner actions: provide a fresh authorized inference credential
  and quota or authorize an available nonbillable endpoint; review the pilot's
  measured workload before any larger run; independently review mathematical
  modeling/explanations; and approve any later public release. No deployment,
  publication or push was performed.

## Moulinette diversity resolution — 2026-12-06

- Replaced the four-template coverage with 75 registry-backed scalar
  probability task families and 16 separately specified multi-step families
  (91 total). The generated family matrix is
  [moulinette-coverage.csv](moulinette-coverage.csv); it links chapter,
  concept IDs, authorized tool(s), generator, independent oracle, difficulty
  and multi-step status.
- Generated seed-42 datasets of 8, 100, 500, 1,000 and 5,000 items. Each is
  balanced 1:1 across COMB, PROB, DISCRETE and CONTINUOUS. Coverage is 8, 86,
  91, 91 and 91 families; 11, 57, 58, 58 and 58 concepts; and 4, 16, 88,
  178 and 888 multi-step cases. Detailed family and concept counts are in
  `runs/moulinette-diverse-coverage.json` (local generated artifact).
- Added an independent reference calculator that does not import ALEA's
  registry or mathematical implementation. It uses independent formulas,
  exact finite enumeration/sums, standard-library normal numerical methods,
  and an expanded power-basis exact density integral. Tests independently
  verify each family across 64 variants and re-evaluate every generated row
  at each stage. The held-out dataset remains unchanged.
- Remote inference and live scientific graphs remain pending owner-authorized
  credentials and quota. The generated data and synthetic A–D test results
  are not live model observations and do not support an accuracy claim.
- Final offline verification after corpus regeneration: full pytest reported
  600 passed and 96 passed subtests. `make lint-strict`, Ruff check, Ruff
  format check, and `git diff --check` passed. The five seed-42 corpus files
  were regenerated after the catalog stabilized; each has exactly one
  quarter of its rows from each chapter. No provider calls were made.

## Release-candidate consolidation — 2026-12-06

- Added Make targets for offline generation, Moulinette tests, explicitly
  authorized A–D evaluation, checkpoint resume and graph regeneration.
  Remote targets require `AUTHORIZE=1`; all five generation sizes were
  exercised through `make` and produced their expected balanced chapter
  counts. The committed documentation uses those commands.
- Updated the English and French READMEs, architecture flow, French report,
  defense guide and slides with the 91-family/58-concept coverage and the
  distinction between generated development data and the frozen curated
  held-out benchmark.
- Final local gates: `make setup` (51 tests), `make test lint benchmark`
  (600 tests, strict typing, Flake8, Ruff, formatting and offline 24-question
  audit), `make moulinette-test` (13 tests), publishable-file secret scan,
  six Cloudflare Worker tests and Wrangler dry build all passed. The dry build
  did not deploy. The held-out dataset was not changed.
- No real provider inference or measured model accuracy was produced. Current
  generated-corpus statistics, request ceilings and development-only limits
  are documented in [Moulinette](moulinette.md).

### Owner actions blocking public release

1. Repeat the credential-free completion smoke when the configured Worker
   has available quota. The post-consolidation check below records HTTP 429.
2. Provide authorized quota and run the staged live A–D evaluation, followed
   by independent review and the separate frozen held-out protocol. Do not
   report model accuracy before those observations and reviews exist.
3. Confirm revocation of the previously exposed credential and settle the
   project license and redistribution permissions for course and other
   third-party material before public publication.
4. Authorize any eventual push or public release. No deployment, push,
   history rewrite or publication occurred in this work.

## Inference efficiency and optional local execution

- The archived matched GPT-OSS 120B pilot used the same seed-42 eight-case
  file as the current model-screening command. It logged 32 completed trials
  and eight additional rate-limit interruptions. Recorded input and output
  total 50,250 and 14,359 tokens. Usage for the interruptions is unknown.
  There were 24 numeric matches, 27 answers and five plan validation
  failures. Independent modeling and explanation review is pending.
- The compact planner reduced the measured system prompt from 5,341 to
  1,958 UTF-8 bytes. In an offline replay, median JSON object request size
  dropped by about 52% in C and 39% in D. The archived 120B settings and
  hosted gateway profile retain their previous defaults. These byte
  measurements leave live candidate token consumption and correctness open.
- Direct Groq supports opt-in reasoning effort and non-streaming schema
  requests. Optional Ollama uses loopback native chat, configurable budgets,
  structured JSON, and an installed model digest for campaign provenance.
  Its payload and telemetry were tested offline. This laptop had 6.4 GiB
  available RAM, no detected GPU device and no running Ollama service.
  The 4B model is the first local screening candidate.
- The public Worker URL is configured. The final credential-free check
  successfully listed the configured model. The single completion request
  returned HTTP 429 with Retry-After 26,059 seconds and unknown usage.
  The offline smoke passed the hosted profile selection and the web,
  terminal, laboratory and export checks. Worker tests and dry build passed.
- The genuine historical pilot and the offline compaction audit support
  separate reports. Regenerate the baseline SVG and JSON or append matched
  candidate reports with the [efficiency protocol](moulinette.md#model-efficiency-protocol).
  The generated corpus and the frozen curated benchmark remain separate.

To finish model selection, provide authorized direct Groq quota, provision a
compatible local Ollama installation and model, then compare on the matched
32-trial screening schedule. Review promising configurations on 100
development cases before authorizing held-out evaluation. A successful
credential-free completion smoke remains pending gateway quota reset.

## Final conversational tutor

- Web and interactive terminal share the tutor. Common identity and scope
  questions, authored French and English lessons, practice requests, and
  checked binomial examples can run locally. Practice supports progressive
  hints and exact answer verification. The exercise key remains hidden
  until correction or verification. Definitions cite the configured course
  source and preserve its verification status.
- Unfamiliar formulations use the bounded planner and existing execution
  validators. Topic changes and conversation reset retire the active
  practice exercise. Numerical graphs continue to use the solution
  contract. The tutor stays outside the scientific A–D execution path.
- Verified the offline launcher from an isolated Fedora 43 source copy with
  a path containing spaces, a fresh Python 3.14 environment, and no user
  configuration. The first cold graph request exceeded the smoke client's
  ten-second limit. With a longer graph-specific timeout, the new clean
  copy passed web, plotting, terminal and pytest laboratory checks. The
  interactive terminal also passed a practice and reset walkthrough.
- All five Moulinette sizes passed offline. Figure regeneration ran twice
  against a copy of the historical report and preserved its bytes. The new
  [evaluation export protocol](moulinette.md#conversational-pilot) records
  difficulty and family strata, paired contrasts and failure types.
- The prior live quota stop remains unverified for recovery. No direct Groq
  credential or installed Ollama model was available for the final
  screening. Candidate accuracy, token savings, live tutoring behavior
  and explanation quality remain pending. Complete the authorized bounded
  pilots, independent mathematical review and a fresh-clone hosted solve
  before release acceptance.

The reproducibility outputs are under `runs/final-tutor-efficiency/`.
`efficiency.svg` and `efficiency.json` describe the genuine archived
pilot. `payload-replay.svg` and `payload-replay.json` describe a local
transport interception with no provider dispatch. The replay reproduced
median request sizes of 9,761 versus 4,653.5 bytes in C and 12,746.5 versus
7,760.5 bytes in D. The evaluation denominators are 24/32 numerical
agreement, 24/27 selective agreement and 27/32 coverage.

Final gates reported 632 Python tests, 96 subtests and six Worker tests
passing. Strict type checking, Flake8, Ruff, formatting, the offline
benchmark, Moulinette checks, secret scan, Git diff check and Wrangler dry
build passed. The curated dataset and Worker configuration had no diff.

## Local Ollama launcher verification

`make run-local` served the web app with `qwen3.5:4b` and only the Ollama
profile. The system daemon had an empty model list, so the launcher started
Ollama 0.40.21 from the user cache with cloud disabled. `make local-setup`
checked the installed tag. The web API rejected the gateway profile and the
managed Ollama port closed on Ctrl+C. The launcher used the installed weights.

On the i7-8665U with four inference threads and CPU-only execution, the
checked probability of rolling 5 or 6 on a fair six-sided die was `1/3`.
The cold JSON request took 170.52 s, including approximately 20.01 s to
start the inference runner. Ollama processed 576 prompt and 73 output tokens.
An identical request through the conversation endpoint took 39.98 s and
reused the prompt cache. The explicit combination case returned `220` in
0.15 s with zero LLM requests. The earlier profile timed out on the cold
case. These measurements cover a single model-driven exercise and the exact
counting path. [Local run artifacts](../runs/local-ollama-cpu/)

The locked suite passed 638 tests and 96 subtests. Strict mypy, Flake8,
Ruff lint and formatting, the 24-question offline benchmark audit, and
`git diff --check` passed. The laboratory regression now waits on its
worker with a bounded join after its ten-second poll failed during CPU
inference.

On 122 primary development questions, the local retrieval profile averaged
70.77% linked-tool recall and 59.97% concept recall, compared with 52.60%
and 74.59% for the previous standard BM25 packing. Mean context units fell
from 1,560 to 1,156. This guided the local preset. A controlled model comparison,
independent review, frozen held-out evidence and the public release gates
remain pending. [Local runbook](moulinette.md#model-efficiency-protocol)

The seed-42 Moulinette screen reached its four-request cap and retained its
checkpoint. All four arms used `ML-compose-event-complement-space-0000`,
whose independent key is `1/2`. A and B agreed numerically. C and D each
returned a plan that failed text validation, before any math tool could run.

| Arm | Numerical outcome | Inference seconds | Prompt tokens | Output tokens |
| --- | --- | ---: | ---: | ---: |
| A · Model | `0.5` | 65.77 | 208 | 82 |
| B · Notes | `1/2` | 199.86 | 335 | 155 |
| C · Tools | Plan rejected | 229.15 | 517 | 279 |
| D · Notes and tools | Plan rejected | 176.45 | 637 | 73 |

This is a paired check on one development exercise. Inspect the raw local
responses on a bounded replay to locate the empty fields before selecting
the candidate for the larger experiment. [Checkpoint and next steps](PROGRESS.md#local-first-acceptance-plan)

## Clean-checkout local bootstrap

On Fedora Linux x86-64, an isolated source copy in a path containing spaces
started with no uv or Ollama on `PATH`, no application environment, and an
empty Ollama model cache. `make run-local` downloaded uv 0.11.13, a managed
CPython 3.14.5, the locked dependencies, the checksum-verified Ollama 0.40.21
archive and `qwen3.5:4b`. The browser session endpoint reported Ollama as its
only available profile. Downloads and installation required no elevated user
privileges. The installed Ollama runtime occupied 2.6 GiB and the model cache
occupied 3.1 GiB in this run.

A second launch used `LOCAL_OFFLINE=1` and an unreachable proxy for external
HTTP traffic. The newly provisioned Ollama model returned the checked
probability `1/3` in 134.51 seconds. Ctrl+C released the managed Ollama port.
The same source copy returned the exact combination count `220` without
inference. The fixture initially followed the tracked course symlink and
created a duplicate source ID. The corrected fixture preserved the symlink
as Git does. [Local verification artifacts](../runs/clean-local-bootstrap/)

The locked suite passed 642 tests and 96 subtests. Strict mypy, Flake8,
Ruff lint and formatting, the 24-question offline benchmark audit, shell
syntax and `git diff --check` passed. Linux ARM64, macOS and WSL2 package
selection is documented. The clean-checkout run was on Fedora x86-64.
