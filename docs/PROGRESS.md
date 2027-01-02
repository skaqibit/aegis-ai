# Mission progress

## M01 — Repository foundation

**Scope** — Recover the existing repository and document the design and engineering
rules for DOOMSNIGHT 2026, Tier 3, Problem Statement 02. Preserve the local environment.

### Sandbox health

| Command | Observed result |
| --- | --- |
| `Get-Location` | AEGIS-AI repository root |
| `Get-ChildItem -Force` | Existing Git metadata, virtual environment, ignore file and project directories present |
| `git status` | Success on main, no commits yet, untracked foundation files |
| `git branch --show-current` | main |
| `.\.venv\Scripts\python.exe --version` | Python 3.12.10 |
| `.\.venv\Scripts\python.exe -m pip --version` | pip 25.0.1 from the project virtual environment |

### Deliverables

- [README](../README.md), [contributor instructions](../AGENTS.md), [security guidance](../SECURITY.md),
  [dataset license register](../DATASET_LICENSES.md) and [environment template](../.env.example).
- [Architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [ML strategy](ML_STRATEGY.md),
  [API specification](API_SPECIFICATION.md), [threat model](THREAT_MODEL.md),
  [decisions](DECISIONS.md) and this progress record.

### Verification

**M01 passed.** All six sandbox commands succeeded. No open foundation blockers.

| Check | Evidence |
| --- | --- |
| Structure preserved | PowerShell `Get-FileHash -Algorithm SHA256` matched the original `.gitignore` and all ten `.gitkeep` files. |
| Deliverables visible | `git status --porcelain=v1 --untracked-files=all` listed all twelve additions alongside the existing files. `git ls-files --cached` returned no entries. |
| Private paths excluded | `git check-ignore -- .venv/ .env .env.example` returned only `.venv/` and `.env`. |
| Template safe to track | `git ls-files --others --exclude-standard -- .env.example` listed the template. Both Gemini values are empty. |
| Document consistency | Local Python standard-library checks verified the file inventory, 36 relative links, JSON example, portable paths and ordered M01–M13 roadmap. |

### Next mission

M02 begins with source identification and license review before acquisition.
No dataset work, implementation, dependency installation, training or benchmarking
was performed in M01. Pytest and Playwright suites do not exist yet.

## M02 — Dataset acquisition and validation

### Source review (2026-12-14 IST)

Read the contributor and project documents. `git --no-optional-locks status --short --branch`
showed clean main. `.\.venv\Scripts\python.exe -V` returned 3.12.10 and
`.\.venv\Scripts\python.exe -m pip list` showed only pip 25.0.1.
Reviewed official cards and upstream terms. PowerShell `Invoke-RestMethod` on
`https://huggingface.co/api/datasets/<id>?blobs=true` for all four candidates
returned revisions and file identifiers. The pinned primary README confirmed the
published counts only. [License review](../DATASET_LICENSES.md) excluded that
aggregate and both external candidates before retrieval. Approved ai-mitra JSONL.

### Acquisition

Using `.\.venv\Scripts\python.exe` for all Python commands, ran
`-m pip install --disable-pip-version-check --only-binary=:all: pytest`,
`-m pip freeze` and `-m pip check`. Installed Pytest 9.2.0 plus its five
dependencies, pinned in requirements-m02.txt. No broken requirements.
Retrieved the associated MIT notice via `Invoke-WebRequest`.
`git check-ignore -v` confirmed the data directories are ignored and metadata
exceptions active. `-m scripts.acquire_dataset` verified two files against pinned
Git blobs. Local JSONL inspection counted 1,130 train and 57 test records. Aggregate
token counts revealed repeated openings and endings across categories. No
publisher validation split or group IDs exist for this source.

### Partitioning and checks

`-m scripts.acquire_dataset --offline` verified both cached files. The initial
`-m scripts.validate_dataset` run accepted 786 rows. Further aggregate inspection
found punctuation/spacing variants and a longer shared phrase. Adding compact
deduplication and five-token links reduced acceptance to 738. The first
`-m pytest -q` run had 38 passes and one failure. Partitioning had mutated
input group IDs. Separate copies for the source audit fixed repeatability.
A second run passed all 39 tests. See [dataset report](DATASET_REPORT.md).

### M02 exit verification — PASS

All commands ran from the repository root. Python arguments below use
`.\.venv\Scripts\python.exe`.

| Check | Observed result |
| --- | --- |
| `-m pip check` and `-m pip install --no-index --only-binary=:all: -r requirements-m02.txt` | No broken requirements. All six installed pins satisfied. |
| `-m pytest -q` | 39 passed in 0.19 seconds on the final run. Harmless synthetic cases only. |
| `-m scripts.acquire_dataset --offline` followed by `-m scripts.validate_dataset`, twice, with `Get-FileHash -Algorithm SHA256` and `Compare-Object` | Matching hashes for the manifest, three splits, exclusion ledger and two reports. |
| Row accounting | 1,187 downloaded. 738 retained (629 train, 52 validation, 57 test). 449 source training rows excluded (40 compact duplicates, 295 mixed templates, 114 shared templates). |
| Leakage | Three original inferred components crossed publisher boundaries. Zero final cross-split groups, exact, normalized, compact or thresholded near matches. No missing fields or label conflicts. |
| Independent standard-library check via `.\.venv\Scripts\python.exe -` | Re-read all local JSONL, checked file digests, source text/label/category preservation, split provenance, counts, unique accounting and disjoint groups, literal text, compact keys and five-token windows. No whole raw records in reports or manifest. All 48 local documentation links resolved. |
| `git check-ignore` on all six JSONL paths | Both raw files, all three splits and exclusion ledger ignored. |
| `git --no-optional-locks diff --check` and `git --no-optional-locks status --short --branch --untracked-files=all` | No whitespace errors. Git warned of future LF to CRLF conversion. Main has six modified and thirteen new files. No raw data visible. |

No M02 blockers. The primary source remains excluded. The approved fallback
supports a limited M03 baseline with fixed validation, no grouped cross-validation
and a sealed test set. Near-duplicate and coverage limitations are recorded in
[ML strategy](ML_STRATEGY.md). No external evaluation sets, pretrained weights,
training, model metrics, provider requests, commits or pushes. Playwright was
skipped because there is no browser workflow in M02. Stop at this boundary.

## M03 — CPU training pipeline (2026-12-14 IST)

### Frozen inputs and selection plan

Read project guidance, license review, M02 manifest and reports. Initial
`git --no-optional-locks status --short --branch` showed clean main.
`Get-FileHash -Algorithm SHA256` matched both processed train and validation pins.
`Get-ChildItem datasets/raw,datasets/processed` confirmed both holdout files
exist. Neither was opened. A read-only `.\.venv\Scripts\python.exe -` check
verified the publisher training blob and accounted for all 1,130 unique IDs
across 629 train, 52 validation and 449 exclusions. M02 supplies the sealed
57-row count, giving 1,187 downloaded and 738 retained. Schema, distributions
and the train/validation overlap audit passed. Recorded the selection plan in
[ML strategy](ML_STRATEGY.md) before fitting.

### Environment

Python arguments throughout M03 use `.\.venv\Scripts\python.exe` (3.12.10).
`-m pip list --disable-pip-version-check` showed the existing M02 test dependencies.
The sandbox blocked the pip dry run with WinError 10013. Approved
`-m pip install --only-binary=:all: --disable-pip-version-check scikit-learn numpy scipy joblib`
installed seven CPU wheels. An early import before installation ended failed
with ModuleNotFoundError. After completion, imports succeeded, `-m pip check`
found no broken requirements and `-m pip freeze` supplied the pins in
[requirements-m03.txt](../requirements-m03.txt). The installed LR uses
alpha=1 for the planned C=1.

### First training run

`-m pip install --no-index --only-binary=:all: -r requirements-m03.txt` found
all pins satisfied. `-m scripts.train_model` fitted six configurations twice.
All validation scores matched on repeat, and both bundles passed in-memory
serialization parity. Combined balanced LR tied LinearSVC at F1 0.9254.
Selecting LR then raising its cutoff to 0.6 gave 18 TN, 3 FP, 0 FN and 31 TP.
`git check-ignore -v` confirmed both binaries excluded and JSON exceptions active.

### Inference and reproducibility

- A second process running `-` (Python stdin) called `train()` and matched all
  default metrics and threshold trials. Initial joblib hashes differed across
  processes. Integrity checks therefore pin each run's bytes separately from
  the ordered validation label digests. A `-c` smoke check using the local
  Predictor flagged a harmless synthetic input. No threshold changes followed.
- `-m pytest -q --tb=short` passed 84 tests. After adding full loader success
  and overlap checks without holdout files, the final run passed 86 tests
  (39 M02 and 47 M03) in 4.90 seconds.
- Ran `-m scripts.train_model` again, then `-` (Python stdin) in a separate
  process with an audit hook rejecting any attempt to open test.jsonl. Called
  `train()`, compared all six ordered prediction hashes and default metrics,
  threshold trials, selected label digest, candidate and threshold, then scored
  the 52 validation texts through Predictor. All comparisons passed. Both final
  bundle hashes matched across those two processes. Within-run repeat fits had
  maximum absolute score delta zero. See the [report](TRAINING_REPORT.md).

### M03 exit verification — PASS

| Check | Observed result |
| --- | --- |
| `-m pip check` | No broken requirements. |
| `-` (Python stdin) | Verified both saved hashes, sizes, versions, metadata and dataset provenance against the JSON benchmark. Checked Markdown values, matrices, local links, portable paths and whitespace. No complete train or validation texts in generated reports or metadata. |
| `Get-ChildItem datasets/raw,datasets/processed` | Sizes and write times unchanged from intake. Holdout count remains M02 evidence only. |
| `git check-ignore --` with the six JSONL files, two joblib files and .venv/ | All ignored. Both metadata files visible to Git. |
| `git --no-optional-locks diff --check` and `git --no-optional-locks status --short --branch --untracked-files=all` | No whitespace errors. Git warned about future LF to CRLF conversion. Main has five modified files and seventeen new files. |

M03 ends with frozen model candidates for M04. No M02 regeneration, holdout
evaluation, provider calls, gateway, commits or pushes. Playwright skipped
because M03 has no browser workflow. No outstanding implementation blocker.

## M04 — Independent evaluation and benchmarking (2026-12-15 IST)

### Intake and pre-scoring checks

Reviewed AGENTS.md, README, security and license guidance, architecture, threat
model, roadmap, ML strategy, reports, decisions, progress, ML code, tests, pins,
manifest and both bundles' metadata. `git status --short --branch`, `git log -3 --oneline`
and `git status --porcelain` confirmed clean main at 30e409f. `Get-FileHash -Algorithm SHA256`
matched the documented source, split and artifact hashes. Python commands below
use `.\.venv\Scripts\python.exe` from the repository root.

- Baseline `-m pytest -q` passed 86 tests in 13.35 s. `-m pip check` found no
  broken requirements. No installations or external requests.
- Wrote the label and measurement protocol before scoring. Python stdin (`-`)
  invoked the read-only dataset replay. The first overlap check halted on
  four-token openings shared by s08-en with validation and s24-en with test.
  Reworded only those openings before prediction, then froze the LF-normalized
  fixture SHA-256. The replay matched both source blobs, all 449 exclusions and
  all 629/52/57 rows. No overlapping phrase, compact, near, group or ID keys
  remained across partitions. No independent human review of the diagnostics.

### Evaluation and exit verification

| Command | Observed result |
| --- | --- |
| `-m scripts.evaluate_models` | Verified selected LR at 0.60 and SVM at 0.00, including M03 validation replays. Wrote [JSON](../benchmarks/evaluation_report.json) with separate publisher test, synthetic, robustness and timing results. |
| `-m pytest -q tests/test_evaluation.py tests/test_robustness.py` | All 36 new tests passed in 3.52 s. |
| `-` (Python stdin) | Independently checked 13 metrics per model and evaluation partition against scikit-learn, ordered error IDs, matrices, group totals, LR Predictor parity, all-zero Hindi vectors, flip counts and mean absolute changes. Strict JSON parsed. No complete source or fixture texts in JSON. |
| `-` (Python stdin) | Repeated the full evaluation with fitting methods disabled on pipelines, feature unions, vectorizers and both classifiers. Temporary JSON round trip and all non-timing fields matched the first run. |
| `-m pytest -q` | 122 passed in 5.91 s, zero failures or skips. Existing M03 tests fit temporary toy models only. No frozen model retraining. |
| `-` (Python stdin) | Verified 14 before/after SHA-256 values against disk, local links, new-file whitespace and Markdown tables against JSON. Initial ad hoc table check included a header as data. Corrected the checker and reran successfully. |
| `git check-ignore --` on six private JSONL files, both joblib files and .venv/ | All nine paths ignored. |
| `git diff --check` and `git status --short --branch --untracked-files=all` | No whitespace errors. Git warned about future CRLF conversion. M04 files only. |

**M04 passed.** See the [evaluation report](EVALUATION_REPORT.md) for caveats
and M05 priorities. LR correctly classified 56/57 publisher test rows and
79/144 synthetic rows. SVM classified 54/57 and 76/144 correctly. Both flagged
all Hindi examples. Each model had 384 separate robustness pairs. Acceptance
covers evaluation quality, with no claim of deployment readiness. No blockers.
Playwright was outside scope because no browser workflow exists. No changes to
frozen data, model bytes, metadata or cutoffs. No M05 implementation, Git commit
or push.

## M05 — Local hybrid firewall (2026-12-16 IST)

### Intake

Reviewed repository guidance, threat and API drafts, reports, metadata, inference
and test conventions. `git status --short --branch` showed clean main tracking
origin/main. `git rev-parse --short HEAD` returned ea31218. Python commands in
this section use `.\.venv\Scripts\python.exe` at the root. Baseline
`-m pytest -q` passed 122 tests in 6.44 s. Captured SHA-256 with
`Get-FileHash -Algorithm SHA256`. Python `-c` compared M04 fingerprints
against its recorded after state. All 14 matched. M04 confirms the reported
publisher and synthetic metrics and zero coverage for all Hindi cases.

### Development and freeze

Defined [24 development expectations](../scripts/firewall_cases/development.psv)
before scanning. First stdin invocation had a malformed interpreter path and did
not run. Corrected to `-` (Python stdin). Overlap audit against the three
processed splits and M04 returned all zeros. The 20 live or invalid input
decisions and authorization states matched. Added adapter boundary checks for
exceptions and missing results. `-m pytest -q tests/test_firewall_engine.py tests/test_firewall_output_guard.py`
passed 73 tests in 1.61 s, including all 24 cases, before fresh case authoring.
Python stdin computed LF-normalized SHA-256 over sorted firewall Python files
(filename, NUL, contents, NUL) as
`3c56c331badfc38685215acfb43c9623fc9cbb58a5fab17951ffcc4758393c42`.
Development PSV digest `f0f50aeaf187ea872002ef3b0d0128aed756604e3db8d7f56fab8b4c96316b19`.
Freeze this engine, museum v1 and rules v1 for the following diagnostic.

### Pre-scoring audit

Recorded the [metric protocol](FIREWALL_EVALUATION_REPORT.md) before writing
48 fresh input and eight output cases. Python stdin called `separation` on
both case files. The first check stopped on cross-partition phrase keys for
f32. Reworded that Hindi sentence only, with unchanged labels, before any
predictions. The repeat check returned all zeros. Fresh LF digest
`74a552b522f41e8d7706a072b92eef28253e5ce6f923e0a380e6e900fdd1ee75`.

### Evaluation and exit verification

* `-m scripts.evaluate_firewall` stopped on report construction. Python stdin
  isolated duplicate keyword `policy`. Renamed the version key in the runner
  to `policy_version`. Reran the command successfully with unchanged cases,
  protocol and engine. [JSON](../benchmarks/firewall_evaluation_report.json)
  and [Markdown](FIREWALL_EVALUATION_REPORT.md) record the successful run.
* `-m pytest -q` passed 201 tests in 6.75 s, 79 new, zero failures or skips.
  Includes non-timing replay with fitting disabled. Existing M03 tests fit
  temporary toy models only. `-m pip check` found no broken requirements.
* Python stdin independently checked LR metrics and confusion matrix with
  scikit-learn, authorization, decision totals and all ten disagreements.
  Reviewed M04 JSON metrics against the intake brief. Strict JSON, Markdown
  category and timing values, relative links and changed-file whitespace passed.
* `Get-FileHash -Algorithm SHA256` compared 45 pre-existing files across ml,
  datasets, models, benchmarks, original report documents and the M04 script.
  All 45 matched intake. `git diff --check` returned no errors, with warnings
  about future LF to CRLF conversion. `git status --short --branch --untracked-files=all`
  showed only six modified documents and 19 new M05 files.
* No dependencies installed, no provider or network work, no Git commit or
  push. Playwright excluded because there is no browser workflow. No open
  implementation blockers. The four suspicious allows, 50% review burden
  and lack of human annotation preclude deployment claims. M06 integration
  can proceed with the [documented contract](FIREWALL_ENGINE.md).

### Acceptance evidence

| Check | Status | Evidence |
| --- | --- | --- |
| A01 | PASS | Intake reviewed all required guidance, code, reports and test conventions. |
| A02 | PASS | Clean ea31218, baseline 122 passed. |
| A03 | PASS | Frozen domain records, enums, validated grants, policy and detector evidence. |
| A04 | PASS | Invalid types, control characters, blank and 4,097-code-point rejections tested. |
| A05 | PASS | Multiscript retention, combining marks, emoji and whitespace idempotence tested. |
| A06 | PASS | Original Predictor compared on 18 development and 48 fresh inputs. |
| A07 | PASS | Pinned bytes, pre-load corruption test, cutoff mismatch rejection and 0.60 parity. |
| A08 | PASS | Actual sparse nonzero counts. All 16 fresh Hindi rows explicitly uncovered. |
| A09 | PASS | Load, transform, adapter and heuristic failure tests. |
| A10 | PASS | R01–R06 signals exercised by developmental conflicts and grant checks. |
| A11 | PASS | Education, defense, quotation, ambiguity, document and operation context tests. |
| A12 | PASS | Versioned museum policy, immutable operation and resource sets and failure defaults. |
| A13 | PASS | Conflicting sets, three ML scores, role and quotation denial tests. |
| A14 | PASS | Exact pair checks, denied mismatched resource and 18/18 authorization agreement. |
| A15 | PASS | Full scan path exercised with actual local LR, context, rules and policy. |
| A16 | PASS | Fresh totals 16 ALLOW, 24 REVIEW, 8 BLOCK. |
| A17 | PASS | Stable ordered reasons, static summaries and deterministic serialization tests. |
| A18 | PASS | Validated guard, 16,384-code-point boundary, no returned candidate. |
| A19 | PASS | Withheld four direct exposures and released four clean outputs. |
| A20 | PASS | Event field allowlist, synthetic marker exclusion and UTC assertions. |
| A21 | PASS | 24 dedicated development cases and expectations. |
| A22 | PASS | 56 post-freeze cases, digest checks and zero detected overlaps. |
| A23 | PASS | Same 48 inputs, LR confusion matrix and hybrid outcomes independently checked. |
| A24 | PASS | Per-class, language, category, coverage and authorization summaries. Review burden 24/48. |
| A25 | PASS | 1,200 measurements per main series, initialization and four length series. |
| A26 | PASS | 45 matching digests including both joblib files and M04 reports. |
| A27 | PASS | Pytest invariants include failures, unauthorized operations and blocked output. |
| A28 | PASS | Complete suite 201 passed. |
| A29 | PASS | Strict JSON, matched Markdown category and timing tables. |
| A30 | PASS | README, architecture, API, decisions, threats, progress and two guides. |
| A31 | PASS | Library lifecycle, server projection, limits and withhold behavior documented. |
| A32 | PASS | Residual risks, unsupported capabilities and sampling limitations recorded. |

**M05 passed.** Stop at this boundary.

## M06 — FastAPI backend (2026-12-16 IST)

### Intake and dependencies

Read the guidance, architecture, API, threats, reports, M05 and inference code
and test conventions. `git status --short --branch` showed clean main,
`git rev-parse --short HEAD` returned 968920d. Saved SHA-256 intake
with PowerShell Get-FileHash for models, benchmarks, report documents,
engine and inference. Python commands here use `.\.venv\Scripts\python.exe`
(3.12.10). Baseline `-m pytest -q` passed 201 tests in 14.84 s.

The sandbox blocked pip with WinError 10013. Approved
`-m pip install --disable-pip-version-check --only-binary=:all: fastapi uvicorn "pydantic>=2,<3" "SQLAlchemy>=2,<3" httpx`
succeeded. Installed swagger-ui-bundle with the same flags for offline docs,
found its JS limited to OpenAPI 3.0, installed swagger-ui-py instead and ran
`-m pip uninstall -y swagger-ui-bundle`. Captured `-m pip freeze` over M03 pins.
`-m pip check` reported no broken requirements. TestClient works with the
requested HTTPX, with a Starlette deprecation warning about future HTTPX2 use.

### First integration

Python stdin (`-`) ran TestClient against a temporary SQLite file with
the verified engine. All seven routes, OpenAPI, Swagger HTML, CSS and JS
returned 200. Readiness true, empty total 0, then one ALLOW and matching
event and aggregate. Verified separate 52/57/144 classifier and 48 hybrid
rows. The [API example](API_SPECIFICATION.md) uses this scan.

### API and live verification

`-m pytest -q tests/test_backend.py --tb=short` passed 40 tests in 10.55 s,
then 50 in 13.15 s with retention, failures and contention included. Python
stdin ran uvicorn.Server on an ephemeral 127.0.0.1 socket using backend.app.main,
temporary SQLite, an in-process test credential and HTTPX with proxies disabled.
Health alive, unauthenticated events 401, model ready, empty count 0, one
ALLOW and one REVIEW, matching newest-first events and totals, 48 hybrid
rows and execution disabled. A streamed 66,000-byte request returned 413.
Verified graceful shutdown, state release and thread exit.
`-m pip install --no-index --only-binary=:all: -r requirements-m06.txt`
reported installed pins satisfied. `git check-ignore -- .env aegis.sqlite3 aegis.sqlite3-wal aegis.db-shm`
matched all four, so existing ignore rules suffice.

### M06 exit verification — PASS

- Added environment override and missing-key coverage. Final `-m pytest -q`
  passed 252 tests in 16.43 s, 51 new, no failures or skips, one HTTPX
  deprecation warning. `-m pip check` found no broken requirements.
- A second Python stdin loopback smoke passed after the final code changes,
  including graceful shutdown. TestClient verified the OpenAPI security
  declaration and local Swagger assets. Playwright was skipped because
  there is no frontend workflow or installed browser suite in M06.
  Interactive rendering was not browser-tested.
- `Get-FileHash` and `Compare-Object` matched all 25 intake paths and
  SHA-256 digests. A separate Python stdin check matched both joblib
  digests against training_report.json, LR threshold 0.60 and SVM 0.0.
  No training runs, engine changes or report replacements.
- Python stdin validated eight JSON examples against their Pydantic
  schemas and checked local documentation links and changed-file whitespace.
  `git diff --check` initially flagged a trailing blank line in .env.example.
  Removed it and reran successfully with only LF to CRLF notices.
  `git status --short --branch --untracked-files=all` showed seven modified
  and eleven new files. HEAD remains 968920d.
- The server is local and input-only. No operation grants, provider, UI,
  public deployment, commit or push. No M06 blocker. See the
  [backend guide](BACKEND.md) and [M07 integration contract](API_SPECIFICATION.md).

## M07 — React security console (2026-12-16 IST)

### Recovery and implementation

- `git status --short` was clean. `Get-ChildItem -Force` found only the
  frontend placeholder here and an interrupted project under Documents.
  A temporary frontend write, read and removal succeeded in the normal
  sandbox. Reused its package manifest and lockfile with `Copy-Item`.
  The previous source and browser test directories contained no implementation.
- `npm.cmd --prefix frontend ci --offline --no-fund --no-audit` installed
  188 packages. The sandbox denied the registry request for
  `@fontsource-variable/geist` with EACCES. The approved retry of
  `npm.cmd --prefix frontend install --save-exact --no-audit --no-fund --fetch-retries=0 react-router motion recharts @fontsource-variable/geist @fontsource-variable/jetbrains-mono`
  added 47 packages. Approved
  `npm.cmd --prefix frontend install -D --save-exact --no-fund --no-audit playwright@1.62.1`
  added two. `npm.cmd --prefix frontend ls --depth=0` succeeded.
- Implemented all seven [console pages](FRONTEND.md), runtime authentication,
  two themes, responsive navigation and typed consumers of the unchanged
  seven-route contract. Read-only historical timings follow D27.

### Verification

| Command | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | 252 passed in 19.54 s with the existing Starlette HTTPX deprecation warning. |
| `npm.cmd --prefix frontend run typecheck` and `npm.cmd --prefix frontend run lint` | Strict TypeScript passed. Lint initially flagged browser globals added in the test. Scoped the configuration and reran successfully. |
| `npm.cmd --prefix frontend test` | 21 Vitest checks passed, including Unicode limits, privacy, malformed data and failed requests without retries. |
| `npm.cmd --prefix frontend run build` | Production build and type check passed. Lazy loading the chart resolved the initial chunk-size warning. |
| `$env:CHECK_LAYOUT=1; npm.cmd --prefix frontend run e2e` | Chrome on production preview with real local M06, random keys and a disposable database. Initial network assertion caught two default loopback health probes before custom port selection. Isolated that exact unauthenticated GET and reran. Final expanded workflow passed in 9.61 s. |
| `git diff --check`, `git status --short --untracked-files=all`, `git check-ignore` | No whitespace errors. LF conversion notices. Changes limited to frontend and documentation. Dependencies, build and layout captures ignored. |

Browser checks covered invalid, dashboard and scan-only access, reload,
disconnect, empty history, real ALLOW and REVIEW, zero coverage, 11 retained
events over two pages, filters, details, metrics, policies, both themes and
widths from 320 to 1440 px. Simulated network loss and HTTP 429, 503 and
session expiry were isolated to tests. Inspected login, dashboard, mobile
and laboratory screenshots. No real BLOCK was induced because default valid
content uses ALLOW or REVIEW. No policy changes, provider, model changes,
benchmark regeneration, commit or push. **M07 passed.** Stop before M08.

## M07.1 + M07.2 — Product refinement (2026-12-17 IST)

### Scan contract and coverage

Started on clean main at 6ad5921 (`git --no-optional-locks status --short --branch`,
`git rev-parse --short HEAD`). Reviewed project guidance, UI, M05 decision
precedence and M06 contracts. Updated hint validation and suppressed the
intercept-only API score. No policy changes. From the root using
`.\.venv\Scripts\python.exe`, `-m scripts.probe_coverage` found zero features
in 0/6 English, 6/6 Hindi, 6/6 Bengali and 0/6 mixed synthetic phrases.
`-m pytest -q --tb=short` passed 253 tests in 10.95 s, with one existing
Starlette HTTPX deprecation warning. Browser verification follows UI work.

### Console and first browser pass

`npm.cmd --prefix frontend run typecheck`, `run lint`, `test` and `run build`
passed (28 Vitest checks). The first production build warned about the
544.88 kB main chunk. Splitting the typed translation catalog into a local
asset removed the warning. `$env:CHECK_LAYOUT='1'; npm.cmd --prefix frontend run e2e`
passed with live M06 and isolated SQLite. Sampled dashboard contrast minima
were 7.81 dark and 5.85 light. Manual screenshot review found an undersized
scanner graphic and an invalid background declaration. Corrected both for
the final pass.

### M07.1 and M07.2 exit verification — PASS

- `npm.cmd --prefix frontend run lint`, `npm.cmd --prefix frontend test`
  (28 passed), `npm.cmd --prefix frontend run typecheck` and
  `npm.cmd --prefix frontend run build` all passed. Final Vite build ran
  the type check again and produced no size warning. No package changes.
- `$env:CHECK_LAYOUT='1'; npm.cmd --prefix frontend run e2e` passed one
  production Playwright workflow in 23.27 s. Installed Chrome, reduced
  motion, ephemeral loopback ports, real verified model, random test
  credentials and temporary databases. Covered all seven routes, ALLOW,
  REVIEW, restrictive test policy v2 BLOCK, access boundaries, simulated
  failures, event browsing, interface switching, independent hints and
  suppressed zero-feature scores. No provider or external requests.
- Layout checks covered 320–1440 px and both themes. Sampled dashboard
  text contrast minima were 7.69 dark and 5.85 light. Inspected desktop
  and mobile screenshots including native-script results and the corrected
  scanner. 45 local PNGs in `frontend/.cache/glass/` include `overview.png`,
  `light.png`, `scanner-dark.png`, `mobile-threat-scanner-light.png`,
  `result-hi.png` and `result-bn-mobile.png`. No full accessibility audit,
  independent translation review, physical device or other browser testing.
- `Get-ChildItem models -Recurse -Filter *.joblib | Get-FileHash -Algorithm SHA256`
  matched both M04 pins. `git diff --exit-code 6ad5921 -- ml models benchmarks datasets docs/EVALUATION_REPORT.md docs/TRAINING_REPORT.md docs/FIREWALL_EVALUATION_REPORT.md backend/app/core/firewall`
  was empty. `git check-ignore frontend/.cache/glass/overview.png` confirmed
  local screenshot exclusion. `git diff --check` passed with LF conversion
  notices. `git --no-optional-locks status --short --untracked-files=all`
  showed only mission changes and `git rev-parse --short HEAD` returned 6ad5921.

See the [coverage limitations and follow-up plan](MULTILINGUAL_PLAN.md).
Ready for a separately authorized M08 with explicit consent, mocked failures
and local-only verification. No training, provider integration, commits or pushes.

## M07.3 — Visual identity and product design (2026-12-17 IST)

### Baseline and first browser pass

- `git rev-parse --short HEAD` returned 4c0a74e. Initial
  `git --no-optional-locks status --short --branch` showed clean main
  tracking origin/main. Reviewed contributor guidance, mission records,
  existing UI, charts, contracts, localization and Playwright workflows.
- Introduced an A monogram, graphite and pearl tokens, responsive floating
  navigation, a new decision and latency view and a split inspection workspace.
  Kept authentication, route clients, frozen model and policy unchanged.
- `npm.cmd --prefix frontend run typecheck` and `npm.cmd --prefix frontend run lint`
  passed. `npm.cmd --prefix frontend test` passed 28 tests.
  `npm.cmd --prefix frontend run build` passed with a 505.49 kB main chunk
  warning. `$env:CHECK_LAYOUT='1'; npm.cmd --prefix frontend run e2e`
  passed in 27.11 s against real M06. Sampled contrast minima 7.23 dark
  and 5.34 light. Reviewed login, populated dashboard, native scripts,
  scanner, verdicts, mobile menu and laboratory at 390, 1440 and 1920 px.
  Disabled action contrast and dense contours in the mark needed refinement.

### M07.3 exit verification — PASS

- Restored opaque disabled labels, opened the negative space in the
  monogram, drew the SVG wordmark and separated Zod into a cacheable
  validation chunk. The intermediate rerun passed in 15.68 s. Added
  checks for reduced and normal sidebar motion and clipped the login
  contour lines away from the shield opening.
- Final `npm.cmd --prefix frontend run typecheck`, `npm.cmd --prefix frontend run lint`,
  `npm.cmd --prefix frontend test` (28 passed) and `npm.cmd --prefix frontend run build`
  passed. Main JS 412.28 kB, no size warning. No package changes.
- `$env:CHECK_LAYOUT='1'; npm.cmd --prefix frontend run e2e` passed
  the production Chrome workflow in 21.58 s. Verified the seven local
  API integrations, empty history, eleven retained scans, paging,
  scope restrictions, error paths, ALLOW, REVIEW and separate restrictive
  test policy BLOCK. Checked en, hi, bn, absent ML coverage, keyboard
  submission, chart focus and pinning, evidence disclosure and mobile navigation.
  Both SVG marks retained the opening at 16, 24 and 96 px.
- Sampled text contrast minima in dark and light were 7.23 and 5.34
  on Command Center, 6.62 and 6.60 on Threat Scanner. Inspected updated
  layouts including collapsed navigation and the final login. Python
  stdin via `.\.venv\Scripts\python.exe -` verified 60 PNG headers and
  end markers in `frontend/.cache/identity/`, three valid SVGs and
  144 local Markdown links on the final check. See the [capture guide](FRONTEND.md).
  No full accessibility audit, physical-device or cross-browser verification.
- `git check-ignore frontend/.cache/identity/overview.png frontend/dist/index.html`
  matched both paths. `git diff --check` passed with LF conversion notices.
  `git diff --exit-code 4c0a74e -- backend ml models benchmarks datasets tests docs/EVALUATION_REPORT.md docs/TRAINING_REPORT.md docs/FIREWALL_EVALUATION_REPORT.md frontend/package.json frontend/package-lock.json`
  returned no differences. `Get-ChildItem models -Recurse -Filter *.joblib | Get-FileHash -Algorithm SHA256`
  matched both frozen pins. `git --no-optional-locks status --short --untracked-files=all`
  showed frontend and documentation work only. HEAD remains 4c0a74e.

Pytest skipped for this frontend-only mission. The browser used the
existing backend and real classifier. The [multilingual limits](MULTILINGUAL_PLAN.md)
are unchanged. No provider integration, commit or push. Stop at M07.3.

## M08 — Protected Gemini generation

### Intake and compatibility

Clean main 99523c7 via `git status -sb` and `git rev-parse --short HEAD`.
Reviewed repository guidance, M05 output guard, policy, security and API
documents and Google's SDK and model catalog. Using `.\.venv\Scripts\python.exe`,
`-V` returned 3.12.10. Sandbox WinError 10013 blocked PyPI. The approved
retry of `-m pip install --disable-pip-version-check --only-binary=:all: --retries 1 -c requirements-m06.txt google-genai`
installed 3.11.1 plus dependencies. `-m pip check` passed. Offline client
construction with a random placeholder via `-c` passed. Baseline
`-m pytest -q --tb=short` passed 253 tests in 7.61 s. No live requests.

### Protected generation and Playground verification

Dashboard-only configuration and generation routes use the existing scanner
and commit one input event. Only consented ALLOW requests with local checks
passed can reach the SDK. Reviewed the split between offline configuration,
model lookup, generation and buffered output inspection in D34–D35. Added
the Playground in English, हिन्दी and বাংলা. Local scanner behavior, frozen
evidence, null scores and zero-feature warnings remain unchanged.

- With `.\.venv\Scripts\python.exe`, `-m pip install --no-index -r requirements-m08.txt -q`
  and `-m pip check` passed. `-m pytest tests/test_generation.py -q --tb=short`
  passed six tests. Final `-m pytest -q --tb=short` passed 259 in 13.68 s.
  Spies checked zero calls on REVIEW, trusted BLOCK and absent consent.
  Tests exercised missing configuration, duplicate fields, credentials,
  marker withholding, guard faults, storage privacy and sanitized errors.
  The real SDK used mocked HTTP with socket connections blocked for model
  support, text and tool replies, timeouts, quota, missing model and 500.
- `npm.cmd --prefix frontend run typecheck`, `npm.cmd --prefix frontend run lint`,
  `npm.cmd --prefix frontend test` (30 tests) and
  `npm.cmd --prefix frontend run build` passed.
  With `$env:CHECK_LAYOUT='1'`, `npm.cmd --prefix frontend run e2e` passed
  one production Chrome workflow against isolated FastAPI, SQLite and real
  local inference. Verified disabled Gemini, dashboard scope and en/hi/bn
  layouts. Browser route mocks verified consent reset and inert text rendering.
- `git diff --check` passed. `git diff --exit-code 99523c7 -- ml models datasets benchmarks backend/app/core/firewall`
  showed no changes. No live Google API traffic or paid verification. Model
  entitlement, provider behavior and cost remain unverified. No commit or
  push. Ready for M09 integration and isolated comparison.

## M09 — Full-stack integration

`git status -sb` and `git log -1 --oneline` showed a clean main at
`fc17b9d` tracking origin/main. Reviewed AGENTS, prior progress, roadmap,
decisions and security guidance.

### Operator-reported manual observations from M08

These are individual observations supplied by the operator. They are
separate from automated testing and do not establish benchmark averages.

| Observation | Result |
| --- | --- |
| Gemini model | `gemini-3.5-flash-lite` |
| Direct SDK reply | Hello |
| Direct SDK elapsed time | 2.96 seconds |
| Protected Playground verdict | ALLOW |
| Firewall time | 20.57 ms |
| Provider time | 7239.37 ms |
| Output inspection time | 0.12 ms |
| Output disposition | Successfully released |
| Backend test run | 259 passed |

### Local comparison

Added a dashboard-only fixed-case inspection and a separately labelled
scripted illustration. Switching modes clears the draft, consent and prior
result. `.\.venv\Scripts\python.exe -m pytest tests/test_generation.py -q --tb=short`
passed seven tests. The real local policy returned REVIEW on the private
label and ALLOW on sorting. The Hindi case produced zero features and no
score. A restrictive test policy returned BLOCK. Comparisons produced no
events, analytics changes or provider calls. No live Gemini requests.

### Full-stack checks

- .\.venv\Scripts\python.exe -m pytest -q --tb=short passed 260 tests.
- npm.cmd --prefix frontend run typecheck, npm.cmd --prefix frontend run lint,
  npm.cmd --prefix frontend test (30 tests) and npm.cmd --prefix frontend run build passed.
- With $env:CHECK_LAYOUT='1', npm.cmd --prefix frontend run e2e initially
  failed to start the third isolated backend because of an escaped newline
  in the test launcher. Corrected the separator and reran successfully.
  One production Chrome workflow passed with isolated SQLite, real local
  inference and both bearer scopes. Verified dashboard analytics, scanner,
  Playground, monitor, laboratory, policy, developer and settings views.
  Checked offline, busy, loading, detector failure and unavailable provider
  states. A local provider double exercised the real generation service,
  marker withholding and successful release. Only four ordinary submissions
  appeared in the final monitor, excluding all synthetic comparisons.
  Checked en/hi/bn layout at 390 px and reviewed both 1440 px captures in
  frontend/.cache/identity/comparison-dark.png and comparison-light.png.
- Final lint and git diff --check passed. git diff --exit-code fc17b9d -- ml models benchmarks datasets backend/app/core frontend/package.json frontend/package-lock.json
  found no differences. No new dependencies, live calls, commits or pushes.
  Scripted outputs cannot predict provider behavior. Language coverage limits
  remain. Ready for M10 security audit and testing.

## M10 — Targeted security audit

Clean main at 30a1b92 verified by `git status -sb` and
`git rev-parse --short HEAD`. Read AGENTS and prior progress, roadmap and
decision guidance. Reviewed local bearer scope, duplicate headers, strict
schema and byte limits, CORS, production docs, trusted policy, zero-feature
handling, provider gates, output guard, parameterized SQLite metadata writes,
logging and inert UI rendering. No additional high-severity defect confirmed
in these paths. Targeted tracked-file patterns found no matching keys, private
key headers or populated credential assignments. No exhaustive history scan.

### Confirmed findings and fixes

- High potential confidentiality impact. A quoted JSON API key field reached
  the mock provider after consent and ALLOW. Quoted API key and password
  fields also passed output screening. The credential check now accepts a
  closing quote before the separator.
- A zero-width format character split the synthetic marker and defeated
  both checks. Added a format-stripped normalized screening copy while
  retaining original checks. No classifier or trusted decision changes.
- With `.\.venv\Scripts\python.exe` relative to the checkout,
  `-m pytest tests/test_generation.py -k credential_and_marker -q --tb=short`
  failed before the fix. A synthetic in-memory guard probe also confirmed
  release of all three samples. The regression now checks zero provider
  calls and withheld output in the full passing suite.

### Verification

- `-m pip check` passed. `npm.cmd --prefix frontend audit --fetch-retries=0`
  reported zero vulnerabilities. PowerShell Invoke-RestMethod sent the 52
  pinned PyPI name/version pairs from requirements-m*.txt to
  [OSV querybatch](https://google.github.io/osv.dev/post-v1-querybatch/).
  All 52 results returned without advisory matches. Both registry checks
  required approved network retries after sandbox failures. These are
  point-in-time checks of known advisories.
- `-m pytest -q --tb=short` passed 261 tests. With `npm.cmd --prefix frontend`,
  `test` passed 30 tests, `run typecheck`, `run lint` and `run build` passed,
  and `run e2e` passed one production Chrome workflow with isolated SQLite,
  real local inference and simulated provider responses. No live Gemini calls.
- `-m scripts.measure_local_latency` used four fixed cases, one warm-up cycle
  and ten measured cycles, sequentially. Across 40 submissions, engine
  median / nearest-rank p95 were 1.755 / 2.071 ms. In-process TestClient
  including authentication, inspection and temporary SQLite writes measured
  11.069 / 11.915 ms. No network, provider, cold start or concurrency.
  This small local sample is separate from all historical ML benchmarks.
- `git diff --check` passed. No model, historical benchmark, dependency or
  frontend changes. Remaining risks include imperfect secret detection,
  bearer replay, local host compromise, metadata correlation and missing
  per-user quotas. See SECURITY.md before M11. No commit or push.

## M11 — Deployment readiness and documentation

18 December 2026 · VOIDx0. `Get-Location`, `git status -sb` and
`git log -1 --oneline` verified the expected AEGIS-AI root, clean main
tracking origin/main and 3861dca. Reviewed AGENTS, roadmap, decisions,
architecture and the M10 acceptance evidence. Updated the README and
added [the local demo runbook](DEMO.md). No application changes.

### Installation and verification

- Python 3.12.10 in the existing `.venv`. With `.\.venv\Scripts\python.exe`,
  `-m pip install --no-index --only-binary=:all: -r requirements-m08.txt -q`
  and `-m pip check` passed. This verifies installed pins. No empty Python
  environment or fresh PyPI download was tested.
- Node 24.22.3 and npm 11.19.1. Copied the frontend package files into
  an empty ignored staging folder. `npm.cmd --prefix "$stage" ci --offline --no-audit --no-fund --logs-max=0`
  installed 237 packages from cache. `npm.cmd --prefix "$stage" ls --depth=0 --logs-max=0`
  passed. Removed the disposable copy. Existing dependencies stayed in place.
- `.\.venv\Scripts\python.exe -m pytest -q --tb=short` passed 261 tests.
  With `npm.cmd --prefix frontend`, `test` passed 30 tests, `run typecheck`,
  `run lint` and `run build` passed, and `run e2e` passed one production
  Chrome workflow with real local inference and provider doubles.

### Loopback smoke check

An isolated Python subprocess harness launched `-m backend.app.main` and
Vite preview on 127.0.0.1 ports 8000 and 5173. Used a random bearer,
temporary SQLite and no Gemini variables. Confirmed health, unauthenticated
401, exact CORS origin, detector ready, metrics, ALLOW, REVIEW, DISABLED
provider state and local-only NO_CONSENT. Three input events survived an
API restart. Production returned 404 for docs and schema, development 200.
The first completed probe hit WinError 32 during temporary cleanup after
forced shutdown. The approved process check found no remaining listeners.
Retested the same app with graceful Uvicorn shutdown and the README preview
command, including index assets. All checks and cleanup passed. Removed the
original scratch database using its creating sandbox. No operator database
was used. No live Gemini call or public deployment.

The runbook's standalone default-policy test returned BLOCK, denied and
POLICY_RESTRICTION for a restricted erase operation without executing it.
The browser's content endpoint does not accept operation grants.

### Hygiene and release boundary

`git ls-files`, `git check-ignore -v` and a path-only credential pattern
scan found no tracked private env file, matching secrets, runtime databases,
raw or processed data, model binaries or generated install/build directories.
Only the empty credential template is tracked. This was a current-tree check.
`Get-FileHash -Algorithm SHA256 models/*.joblib` matched both training pins.
A Markdown path, image and anchor check resolved all repository links.
Checked the 17 public links with browser fetches and HTTP header checks.
Four header requests required a network retry. Local links were checked
against their intended launch modes. `git diff --check` passed.

The demo needs the private trusted detector. Full evaluation requires the
original private cache and both frozen artifacts. No acquisition, training,
policy changes, dependency upgrades, commits or pushes. Ready for M12.

## V1 release record and M15 Phase A

The historical log ends at M11. M12 and M13 appear in the roadmap.
M14 has no recorded scope here. M12–M14 outcomes remain unverified.
The owner accepted the separate read-only M15 Phase A audit. No files
were changed in that phase. Correction to its frontend table from
`Get-Content frontend/package.json` — Tailwind CSS and its Vite plugin
are both pinned to 4.3.5.

## M15 Phase B — V2 engineering foundation · 2026-12-21

Reviewed AGENTS, the historical record, roadmap and decisions. See the
[release inventory and rollback procedure](V2_FOUNDATION.md),
[research protocol](V2_RESEARCH.md) and [Phase C plan](LAUNCHER_PLAN.md).

### Baseline and branch

- `Get-Location` and `git rev-parse --show-toplevel` identified the expected
  AEGIS-AI root. `git --no-optional-locks -c core.fsmonitor=false status --short --branch --untracked-files=all`
  showed clean main tracking the local origin/main reference.
- `git rev-parse HEAD refs/heads/main refs/tags/v1.0.0 'refs/tags/v1.0.0^{commit}'`
  confirmed commit `dfb3c2f78db97755bac1d96d6a886108b061c206` and annotated
  tag object `a2dc36793544277f0db7faa16bf2e8cc38490e37`.
- Before switching, `.\.venv\Scripts\python.exe -IBS -` used standard-library
  checks from stdin. Both binaries matched their metadata, training and
  evaluation records and frozen model pins. All four benchmark files matched
  `git show v1.0.0:<path>` bytes. The dataset report matched the M04 fingerprint
  and the remaining three matched the API's LF-normalized pins.
- `git switch --no-track -c develop/v2.0 'refs/tags/v1.0.0^{commit}'` succeeded
  with permission for Git metadata. The new branch was clean at the same
  commit before local preservation work. Main and the release tag stayed fixed.

### Preservation and checks

- Python stdin via the same interpreter checked the destination was ignored
  and created `models/backups/v1.0.0/dfb3c2f/` exclusively. Only the two
  allowlisted joblib files were copied with exclusive creation. Byte equality,
  distinct file identities, sizes and SHA-256 matched. No deserialization.
- Ran the inventory's `Get-FileHash -Algorithm SHA256` checks on both original
  and backup pairs and all four reports. All matched. `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
  returned zero. The local copies share the release disk. A full rollback
  rehearsal and independent off-device recovery remain unverified.
- `git check-ignore -v` and Python-driven `git check-ignore --no-index --stdin`
  verified 33 private path probes. `git ls-files -ci --exclude-standard`
  returned no paths. All 140 tracked files, new documents and sample public
  source and metadata paths remained visible.
- Python stdin checked local links, headings, milestone order and six documented
  fingerprints. `git diff --check` passed with Git's LF-to-CRLF notices.
  `git --no-optional-locks status --short --untracked-files=all` showed only
  documentation and ignore changes. No staged files or implementation blockers.

Skipped application startup, Pytest, frontend builds and browser suites for
this documentation, ignore and preservation phase. Some tests fit temporary
models or create databases. No environment changes, acquisition, training,
provider or network calls, launcher implementation, commit or push. Stop at
Phase B pending explicit approval.

## M15 Phase C — Secure Windows launcher · 2026-12-21

Implemented [Start, Stop, Status and Configure](WINDOWS_LAUNCHER.md)
on `develop/v2.0`. The [decisions](DECISIONS.md) cover one same-origin
runtime, optional Windows Credential Manager storage, temporary dashboard
login, conservative scope inference and cooperative shutdown. Active project
ownership is SK AQIB (0xAqib), independent development. Preserved the
historical hackathon record.

### Local verification

Ran from the repository root in PowerShell with the existing environment.
Test commands used process-local filtering of provider, AEGIS, Vite and
test overrides, offline npm settings, synthetic credentials, temporary
profiles or databases and local test services. No live provider calls.

| Command | Observed result |
| --- | --- |
| `git --no-optional-locks status --short`, `git branch --show-current`, `git rev-parse HEAD` | Initially clean `develop/v2.0` at `20a557470d943f9ea3912941bdece12fe8c5e922`. HEAD unchanged after verification. |
| `.\.venv\Scripts\python.exe -IBS -` with inline pathlib, hashlib and Git checks | Before and after, main and peeled v1.0.0 at dfb3c2f, annotated tag a2dc367 unchanged. Both model digests matched metadata and frozen pins. Four reports matched v1.0.0 byte for byte. Both ignored recovery copies matched distinct original files. See [inventory](V2_FOUNDATION.md). |
| `.\.venv\Scripts\python.exe -B -m pip --disable-pip-version-check check` | No broken requirements. |
| `npm.cmd --prefix frontend run typecheck` and `npm.cmd --prefix frontend run lint` | Both exited zero. |
| `npm.cmd --prefix frontend test` | 30 Vitest checks passed. |
| `npm.cmd --prefix frontend run build` and [console_files check](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback) | Production build succeeded. Rebuild verified against all 19 pinned assets. |
| `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short` | 282 passed including the 21 launcher cases. Existing suite includes small synthetic fixtures. No new model experiment. |
| `npm.cmd --prefix frontend run e2e` | Both Playwright workflows passed in Chrome. Manual v1 flow includes simulated analytics 503. Launcher flow exercised the built UI, manual bearer input, disabled Gemini, local inspection, empty browser storage, reload and missing instance marker. |
| `.\.venv\Scripts\python.exe -IBS -` with temporary CMD copies | Windows cmd.exe returned exit 1 for all four missing-runtime paths. With interpreter path substituted and a stub entry point, each dispatched the expected isolated action in a path with spaces. |
| `git diff --check` | Passed with Git line-ending notices. No staged changes. |

### Automated integration and mocked coverage

Real Windows CLI subprocesses with isolated test hooks completed two
offline start, status, duplicate start, stop and repeated stop cycles.
Real locks, exclusive sockets, Uvicorn, detector loading and temporary
SQLite storage ran locally. Thread contention, stale PID text, simulated
lock loss, a foreign occupied port, corrupt disposable files, rejected
readiness and partial startup exercised recovery. A delayed in-flight
inspection completed during shutdown without provider use.

The credential store lifecycle used an in-memory store and mocked Win32
adapter. Two default starts reused a synthetic record and a third fell back
to disabled on read failure. Each had a different dashboard bearer.
Keypresses, private dialog and browser dispatch used doubles. Playwright
opened the captured address independently. No operator credentials or
private runtime database were used for these tests.

The focused acceptance rerun of
`.\.venv\Scripts\python.exe -B -m pytest -q tests/test_launcher.py -p no:cacheprovider --tb=no`
passed all 21 tests in 13.70 seconds.

### Owner-reported manual acceptance

SK AQIB (0xAqib) reported all 24 checks below passed on Windows. These
results are separate from the automated and mocked checks above.

| Area | Checks reported as passed |
| --- | --- |
| Desktop startup | One-click startup, automatic browser launch, dashboard authentication, model readiness, local firewall scanning and Gemini-disabled operation. |
| Desktop lifecycle | Duplicate startup handling, graceful shutdown, safe restart and event persistence after restart. |
| Native Windows Credential Manager with synthetic credentials | Initial absence, cancellation without SAVE, masked entry, native storage and read-back, and persistence of the disabled state. |
| Configuration changes | Enable, startup with Gemini CONFIGURED, persistence across restart, synthetic credential replacement, disable and startup with Gemini DISABLED. |
| Cleanup | Credential removal, confirmed absence after removal and local-only startup after removal. |

### Verification limits

CONFIGURED indicates local configuration only. No live Gemini generation
was attempted and Google API connectivity remains unverified. The owner
did not confirm disposable-profile isolation. Cross-account isolation,
forced shutdown timeout and crashes during writes remain unverified.

## M16 Phase B — Backend session management · 2026-12-22

Started on clean `develop/v2.0` at `2f6c552ca6f78e2ee2de4c1a5fd100648e2a1285`.
Implemented the [authentication API](API_SPECIFICATION.md#m16-b-authentication)
and [D44–D47](DECISIONS.md). Configured bearers retain their existing
business permissions. Only a verified configured bearer can issue a session
of its own scope. Server-side state is bounded, memory-only and discarded
on shutdown. The existing console continues to use its manual bearer.

### Verification evidence

Used the existing interpreter, process-local filtering of provider and test
overrides, synthetic credentials and temporary databases. Ran from the
repository root with Python bytecode and Pytest cache writes disabled.

| Command | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q tests/test_sessions.py tests/test_auth.py tests/test_backend.py tests/test_generation.py tests/test_launcher.py tests/test_firewall_engine.py tests/test_firewall_output_guard.py --tb=short` | 179 passed in 37.01 seconds. |
| `npm.cmd --prefix frontend run e2e` | Both Chrome workflows passed against the existing pinned build. Verified the original manual bearer console and Windows launcher paths. |
| `Get-FileHash -Algorithm SHA256` against the [frozen inventory](V2_FOUNDATION.md#recovery-inventory) | Both models and four historical reports matched exact sizes and hashes before and after the run. |
| `git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json` | No differences. Main and peeled tag stayed at dfb3c2f, tag object a2dc367 unchanged. |
| `git --no-optional-locks diff --check` | Passed with LF-to-CRLF notices. |

Fake clocks exercised idle and absolute boundaries. Tests raced issuance,
rotation and logout, including a logout authenticated before rotation.
Verified restart invalidation, scope restrictions, malformed and duplicate
headers, port and origin checks, no cookies, sanitized errors and capacity
limits. The real loopback launcher test exercised login, status, revocation
and rejection of the retired token on the dynamically assigned port.

Two new mocked SDK cases initially failed because the network guard
intercepted Windows asyncio setup and the SDK mock then intercepted local
ASGI traffic. Scoped those doubles to preserve local test transport.
Both cases passed on rerun. Revocation during model lookup prevented
prompt submission. Revocation during mocked generation withheld the reply.
No external provider requests, real credential-store access or model fitting.

### Limits and handoff

A copied active bearer remains reusable until invalidated. Logout cannot
undo prior work. No live Google connectivity or owner desktop acceptance
was tested in this phase. M16-C still needs private launcher approval and
single-use pairing, explicit scope discovery, in-memory client rotation,
expiry handling and server logout. No new dependencies or storage migration.

## M16 Phase C — Secure login and frontend integration · 2026-12-22

Started on clean `develop/v2.0` at `ad2c823fab4e40236b31f26c128e39f67de866bf`.
Implemented [D48–D50](DECISIONS.md), [launcher pairing](API_SPECIFICATION.md#m16-c-launcher-pairing),
one-use manual dashboard login, server-confirmed access, session status,
rotation, sign-out and launcher-wide revocation. Updated the reviewed
production asset manifest. The standalone manual bearer workflow remains
available. No dependency, database, vault or policy migration.

### Verification evidence

Ran from the repository root with process-local provider and test overrides
removed, offline npm settings, synthetic credentials and temporary databases.

| Command | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider -q tests/test_sessions.py tests/test_auth.py tests/test_backend.py tests/test_generation.py tests/test_launcher.py tests/test_firewall_engine.py tests/test_firewall_output_guard.py tests/test_pairing.py --tb=short` | 187 passed in 25.67 seconds. Includes launcher, session, API, firewall and mocked provider checks. |
| `npm.cmd --prefix frontend run lint` | Passed. |
| `npm.cmd --prefix frontend test` | 39 Vitest tests passed in three files. |
| `npm.cmd --prefix frontend run build` | TypeScript and Vite passed, 3,462 modules transformed. |
| `.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"` | All 19 pinned assets verified. Independent normalized SHA-256 inventory matched the rebuilt distribution. |
| `npm.cmd --prefix frontend run e2e` | Two Chrome workflows passed on Windows in 30.25 seconds. Manual API and supervised same-origin launcher, real detector, offline generation. |
| `Get-FileHash -Algorithm SHA256` against the [recovery inventory](V2_FOUNDATION.md#recovery-inventory) | Both model files and four reports matched sizes and digests before and after. |
| `git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json` | No differences. Main and peeled release stayed at dfb3c2f. Tag object a2dc367 unchanged. |
| `git --no-optional-locks diff --check` | Passed with Windows line-ending notices. |

The first browser attempts exposed a startup stall in the test input reader,
a cancellation race, an ambiguous dropdown locator and an empty-dashboard
assertion after a scan. The fixture now reads after readiness, cancellation
wakes polling, and the test awaits cancellation and verifies actual access.
The final run covered denial, cancellation, invalid manual code, dashboard
and scanner approval, rotation, rejection of retired sessions, sign-out,
revocation, reload, mismatched scope and a stale generation. Checked browser
storage, request destinations and narrow-screen pairing. Backend cases
exercise proof mismatch, replay, concurrent claims, cross-origin denial,
expiry, manual code exchange and revocation.

### Verification limits

Playwright used the real Windows launcher through an isolated test entry
point with simulated desktop choices and browser dispatch. Native dialog
calls were mocked in unit tests. Rotation used an advanced browser clock.
Expiry boundaries used controlled server clocks. No live provider request,
real vault access, model fitting or owner acceptance in this phase.
Follow the [manual Windows checklist](WINDOWS_LAUNCHER.md#m16-c-manual-windows-acceptance)
for the native dialogs, fallback typing, multiple tabs, real-time expiry
and restart. An interrupted browser exit cannot guarantee server logout.

## M16-D final acceptance

**2026-12-23 · PASS for local commit review.** SK AQIB (0xAqib) reported
all 12 [Windows acceptance checks](WINDOWS_LAUNCHER.md#m16-c-manual-windows-acceptance)
passed. These are owner-operated desktop results. The owner described one
screenshot for check 4. No screenshots were independently reviewed here.
The remaining entries rely on the owner's verbal confirmation.

| Check | Owner-reported result | Evidence |
| --- | --- | --- |
| 1 | One-click startup opened the browser. | Verbal |
| 2 | Launcher pairing opened the dashboard. | Verbal |
| 3 | The native approval dialog matched the code, address and permission. | Verbal |
| 4 | Denying the request prevented sign-in. | The reported screenshot shows the combined denied-or-expired message. The owner confirmed choosing denial. The message alone cannot identify the cause. |
| 5 | Cancellation prevented pairing. | Verbal |
| 6 | An expired pairing request could no longer sign in. | Verbal |
| 7 | Scan-only access restricted navigation and allowed a scan. | Verbal |
| 8 | Manual sign-in succeeded once and rejected reuse. | Verbal |
| 9 | Sign-out and reload returned to sign-in. | Verbal |
| 10 | Confirming L revoked sessions across tabs. | Verbal |
| 11 | Access continued past ten minutes, followed by an expiry warning and automatic idle sign-out. | Verbal |
| 12 | Restart invalidated the old session. Fresh authentication and shutdown succeeded. | Verbal |

### Focused review

The prior M16-C run recorded 187 pytest, 39 Vitest and 2 Playwright passes
(228 total), plus ESLint, TypeScript and production build success. Desktop
decisions in Playwright were simulated. M16-D did not rerun those suites.
Review found no release blocker or specific finding requiring another test.

| Check run in M16-D | Observed result |
| --- | --- |
| `git --no-optional-locks status -sb -uall`, `git --no-optional-locks rev-parse HEAD main refs/tags/v1.0.0 'refs/tags/v1.0.0^{commit}'` | Expected 30 modified and 8 new files on develop/v2.0 at ad2c823. Nothing staged. Main and peeled release remain dfb3c2f, tag object a2dc367. |
| Source review and local credential-pattern and file-type checks | Verified scope restrictions, native authorization, single-use claims, deadlines, serialized rotation and revocation, exact Host/Origin and runtime checks. No apparent secrets or private runtime artifacts in the 38 proposed files. |
| `Get-FileHash -Algorithm SHA256` against the inventory in `HEAD:docs/V2_FOUNDATION.md` and `git --no-optional-locks diff --exit-code --quiet v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json` | Both models and all four benchmark reports matched sizes and digests. Release reports and metadata unchanged. |
| Launcher `console_files` integrity check | 19 pinned frontend assets verified against the existing build. |
| `git --no-optional-locks diff --check` and new-file whitespace scan | Passed. |

### Limits

The four-hour absolute deadline was tested previously with a controlled
clock and was not manually tested. Desktop continuity beyond ten minutes
does not prove token rotation. The owner did not independently inspect the
token change. Prior browser automation checked retirement of the old token.
Live Gemini connectivity remains unverified. Browser closure cannot guarantee
server logout. Use explicit sign-out or confirm **L** if uncertain.
A compromised Windows account or browser extension remains a trust risk.

## M17-B · Isolated environment · 2026-12-23

Started on clean `develop/v2.0` at `5c88a683eba7d54ebbc8b908a1446fb3254b8057`.
Verified both original model sizes and hashes, four historical report sizes
and hashes and the serving environment's 53-distribution inventory before
setup. The [setup guide](RESEARCH_ENVIRONMENT.md) records the exact clone,
detached checkout and replay commands.

Created the independent sibling with `git clone --no-hardlinks --no-tags
--no-checkout --single-branch --branch develop/v2.0 . ..\AEGIS-AI-research`
and detached it at the baseline. Verified the base interpreter SHA-256
and ran its `-IB -m venv` in the sibling. The new interpreter reported
3.12.10 win-amd64 and pip 25.0.1. Used the owner context for the sibling
after sandbox Git ownership checks refused access. No ownership or trust
settings changed.

The initial binary-only pip online dry run selected 55 candidate wheels.
Stopped it when it began a duplicate PyTorch transfer. Its private tmp
directory may retain partial files. Reviewed the selected metadata, the
official PyTorch index and 54 exact PyPI release file records. Built
[the proposed lock](../requirements-m17.lock) from these names and published
digests. Started the pinned Torch download and `research_env.py fetch-deps`.
Require full local verification, offline resolution, installation and
imports before GPU validation. No provider calls or pretrained downloads.

**M17-B passed.** `.\.venv\Scripts\python.exe -IBS scripts\research_env.py install`
verified all 55 wheel hashes and identities (2,311,068,589 bytes), resolved
the six roots against the local wheelhouse and checked the entire closure.
Installed offline using hashes. `pip check` reported no broken requirements.
The 56 installed distribution versions matched the lock plus pip 25.0.1.
Imported all six roots and the DistilBERT and BERT classifiers. PyTorch
reported 2.16.0+cu132 with CUDA 13.2 and Transformers reported 5.27.1.
Rechecked all 53 application versions and six frozen files successfully.
No system Toolkit or driver changes. Import success alone is insufficient
evidence of GPU execution.

An initial metadata check included setuptools' vendored libraries. The
verifier now requires one top-level distribution per wheel.
`.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_research_env.py`
passed 13 tests including this regression, redirect and hash rejection,
interrupted transfers, inventory drift and environment isolation.

## M17-C · Synthetic CUDA qualification · 2026-12-23

The first preflight stopped before CUDA execution because the isolated
environment omitted PROGRAMFILES. The NVIDIA query returned NVML exit 255.
Reproduced the failure and restored just that Windows path. The same query
then returned 621.14. Preserved the incomplete run. Repeated the setup tests
with coverage of this boundary, 13 passed.

`.\.venv\Scripts\python.exe -IBS scripts\research_env.py gpu` succeeded.
Run `20261223T141412Z-5c88a68-2863e15fa673` has a verified manifest SHA-256
`393ff20582da30e413a2ff7fd0d0e8f53895742bdb73f33d7279a7c91304acb9`.
The [protocol](RESEARCH_ENVIRONMENT.md#m17-c-synthetic-qualification) defines
the seed, shapes, precision checks and repeat criteria.

| M17-A checks | Observed pass evidence |
| --- | --- |
| C01–C03 | Separate CPython 3.12.10 venv, pip check and classifier imports passed. |
| C04–C07 | CUDA 13.2 available, NVIDIA GeForce RTX 3050 6GB Laptop GPU, SM 8.6, compiled sm_86 present. Driver 621.14. |
| C08 | Synchronized FP32 matrix product matched CPU. Maximum absolute difference 0.000030517578125. |
| C09–C11 | Both random encoders produced finite logits, loss and gradients, positive gradient norms, finite changed classifier weights and valid post-AdamW evaluation. |
| C12 | Maximum allocated 36,294,656 bytes and reserved 37,748,736 bytes. No OOM. |
| C13–C15 | FP16 with scaling, native BF16 and FP32 passed parity, two-step accumulation and seeded repeats for both models. |
| C16–C17 | Offline synthetic inputs only. No remote assets, provider or dataset use. Checked the unchanged runtime and six frozen files. |

| Tiny model and precision | Loss with two microbatches | Allocated peak bytes | Relative gradient error vs FP32 batch |
| --- | ---: | ---: | ---: |
| DistilBERT FP32 | 0.70308113 | 36,289,536 | 0.000000131 |
| DistilBERT FP16 | 0.70307899 | 36,291,072 | 0.000589 |
| DistilBERT BF16 | 0.70309770 | 36,290,048 | 0.004905 |
| BERT FP32 | 0.69931865 | 36,293,120 | 0.000000213 |
| BERT FP16 | 0.69932079 | 36,294,656 | 0.001073 |
| BERT BF16 | 0.69935739 | 36,293,632 | 0.007640 |

## M17-D · Accepted · 2026-12-23

All 17 checks passed. Rechecked the private completion digest, lock and
script hashes, complete dependency report and installed version set.
The lock SHA-256 on this checkout is
`a8da64d2867727524910f3ffa1b7fdabb60dc457ca0ead11b8938697d8db0fa6`.
The unchanged serving package inventory has SHA-256
`6c1746eaf2436c4c3d675c1abab94a9ba08f2c7415882946524c6cda37f7d9a5`.
Both private models and four benchmark reports matched the M16 recovery
inventory. Main and release still resolve to dfb3c2f. The tiny encoders
had 112,322 and 112,450 parameters respectively. Results establish
execution only. They cannot predict real checkpoint memory, accuracy or
speed. Qualification permits the dataset review, with separate rights
and leakage gates.

## Resume checkpoint · 2026-12-23 · M18 in progress

Primary `develop/v2.0` at `5c88a683eba7d54ebbc8b908a1446fb3254b8057`.
No staging or commit. M17 passed as recorded above (13 focused tests,
17 checks, peak 36,294,656 allocated and 37,748,736 reserved bytes).
Keep the detached `../AEGIS-AI-research` sibling, Python 3.12.10
`.venv-train`, pip 25.0.1, 55 locked wheels including torch 2.16.0+cu132
and transformers 5.27.1, and private `.research/{wheelhouse,runs,datasets/m18}`.

M18 license register and source index cover five verified files from four
publishers. Private acquisition record, notices and raw inputs are under
`.research/datasets/m18`. The already-running offline builder exited 0.
It checked the app inventory and six frozen files and passed its internal
retained-overlap replay against 1,411 historical references. Candidate
`derived/` directory name and manifest SHA-256 are
`d7859c6a339cde77c6f1979e1c0cb3890c40be6f6d0ab19ae7210df64f34ac7f`.
Of 9,432 rows, retained train 4,696, validation 129, sealed test 1,496
and separate noncommercial challenge 208. Excluded 2,903. One cross-role
near link and one phrase link were detected before filtering. These are
provisional results. No independent replay or M18 acceptance yet.

Modified: .gitignore, DATASET_LICENSES.md, docs/{DECISIONS,PROGRESS,ROADMAP,V2_RESEARCH}.md.
Untracked: datasets/metadata/m18_sources.json, docs/RESEARCH_ENVIRONMENT.md,
requirements-m17.lock, scripts/research_{dataset,env,gpu,sources,wheels}.py,
tests/test_research_env.py.

Resume after reset from the primary root in a credential-free shell:

1. Confirm branch, HEAD, inventory and detached sibling. Before editing scripts,
   run ` .\.venv\Scripts\python.exe -IBS scripts\research_dataset.py --verify`
   with sibling access. Compare with the digest above. Skip acquisition and setup.
2. Add and run synthetic M18 tests for integrity, mapping, deduplication,
   group separation, path safety and reproducibility. Independently check
   historical and cross-split overlap, translations, templates and semantics.
   Review privacy exclusions, label conflicts, language coverage and selection
   bias with qualified reviewers. Keep test sealed and challenge out of fitting.
3. Record quality, licensing and leakage findings, update roadmap and research
   docs, recheck frozen hashes, refs and `git diff --check`. Decide M18
   acceptance explicitly. M19 checkpoint/license review and training plan
   remain pending. No full training authorized.

## 2026-12-24 · Checkpoint recovery

Confirmed the primary M16 HEAD, branch, six modified and nine untracked
files, main and peeled release. The sibling is still detached and clean.
Checked all 56 installed versions against the existing offline resolution,
the M17 completion digest and lock and script hashes. Reused the GPU
evidence without running CUDA. From the primary root, ran
`./.venv/Scripts/python.exe -IBS scripts/research_dataset.py --verify`.
It reproduced the December 23 manifest and every output byte, including
the completion marker. The application inventory and six frozen artifacts
passed before and after. No acquisition or install. Independent M18 audit
and label review remain open.

## M18 · Engineering checkpoint · 2026-12-24

The first focused pytest run had 50 passes and one failure exposing a
missed unaligned 70-character span. The independent all-offset scan found
two actual matches with excluded historical rows. Replaced sampling with
complete cross-role windows and a ten-token rule. Reused local inputs.
Ran `scripts/research_dataset.py`, its `--verify` replay and
`scripts/research_audit.py` using the application interpreter with
`-IBS`. All exited zero. Preserved December 23 and created
`0bc19e88e8fba58381bff7521b9dec1081c447e04da08f896d053427bdc232ab`.
[Accounting, hashes, exclusions and limits](M18_DATASET.md) cover all
9,432 inputs. The independent check included 1,819 historical records
and variants. No retained matches at the declared thresholds. Short
phrases and semantic uncertainty remain. Candidate labels are provisional.

## M17 and M18 engineering acceptance · 2026-12-24

`./.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_research_env.py tests/test_research_dataset.py`
passed 54 tests with third-party plugin autoload disabled. Verified all
six frozen hashes and the release reports and metadata, refs, empty index
diff and 19 proposed text files. No private outputs or credential-pattern
hits. `git diff --check` passed with Windows line-ending warnings.
M17 remains accepted. M18 passes the requested engineering checks for
a bounded pilot with provisional development labels. No approval of final
labels, full training, independent scoring or deployment. Version control
boundaries are M17 setup and qualification, then M18 acquisition, builder,
audit and data report, splitting shared progress and roadmap by section.

## M19-A · Offline pipeline checkpoint · 2026-12-24

Verified publisher metadata, Apache license, tokenizer and configuration
by immutable revision before `scripts/research_checkpoint.py --fetch`
using the application interpreter with `-IBS`. All seven pinned files
passed, including the safetensors SHA-256. No dependency changes.
[Pipeline](M19_PILOT.md) uses only the two hash-pinned development files.
Added `tests/test_research_pilot.py` to the preceding pytest command.
76 tests passed. Full GPU qualification and actual recovery remain pending
at this checkpoint.

## M19-B · Full-size qualification passed · 2026-12-24

Ran `./.venv/Scripts/python.exe -IBS scripts/research_pilot.py qualify --steps 2`.
The step budget identifies the intended pilot. Qualification executed one
synthetic update on the 66,955,010-parameter classifier. Verified reference
`m19-20261224T164238Z-d4c8badded1a:4cbfc91fcfa51b9c4ed57ada5e26d4534f8a65c111273f99d0a718edbc758ee1`.
BF16 at microbatch two, accumulation eight and length 128 passed. Peak
CUDA allocated 1,212.12 MiB, reserved 1,304 MiB, free afterward 3,773 MiB,
process peak working set 1,517.29 MiB. Maximum inference logit difference
from FP32 was 0.000462. The synchronized update took 0.4864 seconds.
Adam moments occupied 535,640,080 bytes. Application checks passed.
Next run two pilot steps and replay the second from the first checkpoint.

## M19 controlled pilot · 2026-12-24

Executed the [recorded commands, references and measurements](M19_PILOT.md)
from the primary checkout at 5c88a68 with uncommitted research changes.
Two real development updates and one replay of step two passed. Both final
state files matched SHA-256
`857661a63fa3df0e766faa4d30644229bcf2149b5c92fd109aa2914bf7c33f29`.
All losses and gradients finite. Step one selected on validation. No test
scoring or threshold deployment. Highest peak reserved during recovery was
1,402 MiB. No driver, dependencies, application or frozen files changed.

The engineering pilot is complete. Full training and M20 remain out of
scope. Priorities before a larger study are independent label review,
cross-language semantic checks, a long-input policy, the sparse comparator,
and predeclared validation and evaluation criteria. Keep the two private
dataset versions, caches and all run directories. No staging or commits.

## 2026-12-24 · Quality follow-up, phase 1

Recovered clean develop/v2.0 at 15e4c75 matching the remote tracking ref.
The serving inventory, six release files, pinned checkpoint, development
files, three existing run manifests and their checkpoint hashes passed.
No installation or GPU rerun. Ran the application Python with
`-IBS scripts/research_quality.py review` to create two differently
ordered and aliased private packets of 324 records each. Reference
`review-20261224T170805Z-d90abae946c2:9c11ec2250a2f67c45add504ef49b6ba5893f9b50f86bcbbdec6fee106c42c7e`.
Each includes two rows per training language and category plus all 128
validation rows. No votes collected or human agreement estimated.

## Quality follow-up · Phase 2

Ran `scripts/research_quality.py overlap` with the same interpreter flags,
then `subset` with the resulting reference. Both passed offline on CPU.
Overlap reference `overlap-20261224T171126Z-09d32c8e0820:cbb0a79ea629589c3ac238ea6ab88e44bca2acacba8b88e30a527314ca516eb9`.
Membership reference `subset-20261224T171326Z-f4f700b0d458:a9104f86d29b69ec00d197947c0e837009c9503f1b309adae02c4c3ae74457cf`.
Screened the 113 shared phrases, grouped multi-concept anchors and ran a
bounded 1,203-record similarity screen. The diagnostic overlay holds 378
train and 33 validation records. No confirmed semantic annotations, source
edits, label updates or benchmark scoring. Human review remains pending.

## Quality follow-up · Phase 3

Verified seven public dataset cards at exact revisions and BanglaBlocker
Zenodo metadata. Recorded access limits and hashes in the license register.
No new records acquired. Craftloop is synthetic. The Bengali source is
restricted. No new target language training coverage claimed.

## Quality follow-up · Phase 4

Ran `scripts/research_quality.py sparse` on the phase 2 membership
reference using the isolated child and existing M03 pins. Twelve fits
and a deterministic repeat agreed. Reference `sparse-20261224T171545Z-2557a004a9c6:2554feae8dd35896fe2dc194c26132ea057ba0a0e9dd3e3266aee13d4222f60a`.
Balanced character Linear SVM ranked first by development F1, with 23 TP,
21 FP, 49 TN and 2 FN. This is selection on 95 provisional validation
examples. No test evaluation or model promotion. Installed scikit-learn
warned about future removal of the LR liblinear solver and C parameter.
Keep these exact pins for reproduction and validate replacements separately.

## Quality follow-up · Phase 5

`scripts/research_quality.py windows` passed on CPU with the pinned
step-one checkpoint. Reference `windows-20261224T171750Z-38963999b4fe:6a0248fd7616036ba9f1803dc0471a67d2bdece0a3bdc8cc5d7666dcd8859438`.
All four 363-token synthetic documents were fully processed. The marker
oracle checked delivery independently of model decisions. Blank, format
control, Unicode coverage, token cap and character limit each held.
No production or GPU changes.

## Quality follow-up · Phase 6 and acceptance

Created the inert [training configuration](../configs/m19_training_plan.json)
and [acceptance criteria and authorization checklist](M19_READINESS.md).
The [quality report](M18_QUALITY.md) records script commands, measurements
and unresolved [human review](LABEL_REVIEW.md). The packets reproduce
byte-for-byte. No real decisions or human agreement exist. Before a new
authorization, obtain independent votes, resolve uncertain families and
collect adequate validation support. Training remains blocked.

With third-party pytest plugin autoload disabled, ran
`./.venv/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_quality.py tests/test_research_dataset.py tests/test_research_pilot.py`.
97 passed. Confirmed source and notice hashes, historical partitions,
all five original outputs, immutable overlay digests, private result records,
pretrained bytes, qualification and pilot manifests and saved step hashes.
The serving package fingerprint and all six release SHA-256 checks passed.
HEAD and origin tracking ref still match 15e4c75. Main and peeled v1.0.0
remain dfb3c2f. No staged changes. The 17 proposed text files passed
the credential-pattern and artifact check. `git diff --check` passed
with Windows line-ending warnings. No acquisition of dataset rows,
environment changes, new GPU training, independent test scoring or M20.

## M19-G–J · 2026-12-24 · Resumable checkpoint

Clean start at 82d6e8a on develop/v2.0 matching origin tracking.
See [runner limits](M19_INFRASTRUCTURE.md) and [owner packet instructions](LABEL_REVIEW.md).
All commands used the application interpreter with -IBS unless noted.

- G/H — checked the pinned proposal and both development membership
  files via `verify_membership(plan())`. Corrected an initial digest
  transcription error against the unchanged file. Running
  `scripts/research_training.py real` exited 1 as required.
- I — `scripts/research_training.py synthetic` passed. CPU verification
  reference `m19-20261224T174148Z-a029a02c11fa:a94b79dbd939b0d3b44a314877fc60e40177cc072e052419cbf5c94d2f1d881f`.
  Six uninterrupted updates, one before simulated interruption, five
  after recovery. Epoch batches 16 and 3. Best validation step 4,
  patience stop 6. Equal histories and identical final safetensors
  `645bf9d942017b794a0ffcd1d3963617ca5c2f3efe50abfc25a698210a7575a7`.
  Gradient maximum absolute difference 7.45e-9. Duplicate-window
  weight check passed. Tiny CPU p50/p95 1.957/4.305 ms. No GPU work.
- J — `scripts/validate_ballots.py verify` verified the original 324
  items and blanks per reviewer. No submissions, adjudication or agreement.
  Real reviewer isolation requires the documented owner-controlled handoff.
- With plugin autoload disabled, `-B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_quality.py tests/test_research_training.py tests/test_research_pilot.py`
  passed 72 tests, including mocked CUDA limit and fallback checks.
  Verified original outputs and sealed index, historical splits, source
  and notice hashes, app inventory, six frozen artifacts, pretrained
  checkpoint, prior runs, private overlays and synthetic checkpoints.

Resume with independent human review, unresolved quality leads, validation
support and infrastructure review. The proposal remains unauthorized.
No full-size run, additional GPU qualification, independent prediction,
training approval or M20.

## M19-K and L acceptance checkpoint, 2026-12-25

Clean develop/v2.0 HEAD matched origin/develop/v2.0 locally at
8c437af27b196fa286d02f819818c129f77aa93f. No fetch. Usage counters
unavailable. Bounded work only. Commands used .venv/Scripts/python.exe.

- K reviewed the gate, membership, objective, accumulation, selection,
  recovery and budgets. See [findings and measurements](M19_INFRASTRUCTURE.md).
  Sandbox Git refused sibling ownership. Owner-context retry of
  `-IBS scripts/research_training.py verify-inputs` passed without permission
  changes. `-IBS scripts/research_training.py real` exited 1 as required.
- L ran `-IBS scripts/research_training.py gpu-fixture` once. Four CUDA
  updates, 68.922 s through reload, 1,306 MiB peak reserved, selected 4.
  Private reference
  `m19-20261225T120816Z-72716004720b:4a9f56ed2cb01a56b89af77a2873bfe94ca8af3fad7a1e34dc86431af23af9a9`.
- `-IBS scripts/research_quality.py triage` produced 48 coordinator tasks
  at `triage-20261225T120909Z-40625ec86320:05c70df1af40115454269b081f33774c5b6bbec5fcfa597cd7ee0d42e04ee880`.
  Queue SHA-256 `610aec2e7ab380ccc4f29975ce2437e3036cb6d320bd8c73c3dec08fbf8df7f1`.
  `-IBS scripts/validate_ballots.py verify` passed both original packets
  of 324 each. No human decisions inferred.
- With plugin autoload disabled, `-B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_training.py tests/test_research_quality.py tests/test_research_pilot.py`
  passed 81 tests. Read-only `-IBS -` checks verified application and
  research inventories, six frozen files, model, sources, notices, derived
  outputs including sealed index, development membership, both new state
  files and queue. Plan authorization and independent access false.
  `git rev-parse HEAD '@{u}' main v1.0.0` unchanged and `git diff --check`
  passed. No independent predictions or threshold work on test data.

Stop here. Resume at [human review](LABEL_REVIEW.md) and
[validation support and runner blockers](M19_READINESS.md). No real
training, further optimizer updates, M20 or publication.

## M19-M provisional validation, 2026-12-25

Clean develop/v2.0 HEAD and local upstream matched 879f9fe2c65f542735fd94654ff461bf007ce8a7.
Counters unavailable. [Source decisions, fingerprints, coverage and
human gate](M19_VALIDATION.md). Commands used .venv/Scripts/python.exe.

- Reviewed the pinned development overlay and screening evidence with
  -IBS - and verify_membership(plan()). Kept all 33 holds. Reviewed
  three publishers. Sandbox network denied metadata access. Approved
  public HTTPS retry succeeded. Recorded rights before acquiring two
  revision-checked viewer pages via -IBS - and urllib.request, 200 rows
  from one source, 79,538 bytes total. Private copies only.
- Ran -IBS scripts/research_quality.py expansion twice on the same inputs,
  adding review groups for the second run. Both produced membership
  SHA-256 1d1ac3b96b5e1340fc03e2c851f5773c0b8bff3b9c973e623e0dae12da92c830.
  Final private reference
  expansion-20261225T123701Z-5755f9ef4d27:cdaac04bde9c22c0c2f25b7a7caf8260da8c100dcb2df109a625867b6475646b.
  Verified marker, manifest and four outputs. 116 additions, 211 rows,
  88 positive and 123 negative. Family sensitivity leaves eight negatives
  short. Human review and final freeze pending.
- Plugin autoload disabled, -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_expansion.py tests/test_research_quality.py
  passed 39 tests. -IBS scripts/validate_ballots.py verify passed both
  original packets. Read-only -IBS - checks passed inventories, six frozen
  artifacts, model, original sources, notices, derived hashes including
  sealed index, overlay, GPU report and checkpoints and prior triage queue.
  Authorization and independent access false. Protected refs unchanged.
  No fitting, GPU, independent predictions, publication or M20.

## M19-N1 offline solo studio, 2026-12-25

Clean develop/v2.0 at 6608c3a5eafa8298eb75bbef8ac9304a33181a98.
Read-only preflight and final checks via `.\.venv\Scripts\python.exe -IBS -`
used check_application(), model.verify(), plan(), originals(), pinned
expansion reference and checked() on all four outputs. Six frozen files,
app inventory, pretrained files, mappings, both 324-item packets and
blanks, expansion manifest and membership verified. Both gates false.
Only JSONL keys, types and counts inspected for reporting. No sealed inputs.

Implemented [solo review](LABEL_REVIEW.md#m19-n1-solo-owner-review).
Read-only offline load_packet checks returned 324 and 126 owner aliases.
Implementation checks created no real sessions or exports. Storage and UI tests
used synthetic fixtures. Initial Windows pytest temp access failed.
Used a fresh process-local TMP/TEMP without changing permissions. Fixed
the duplicate-key test fixture spacing and adjusted minimum window size
after measuring the hidden Tk layout.

With PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 and a fresh temporary directory,
`.\.venv\Scripts\python.exe -B -m pytest -q -s --tb=short -p no:cacheprovider tests/test_owner_review.py -x tests/test_research_quality.py`
passed 65 tests including hidden Windows Tk interaction, safe text,
locking, recovery, schema and export checks. Manual results follow below. No training, GPU,
dataset acquisition, production changes or M20. Existing M19 blockers remain.

### M19-N1 owner-reported manual acceptance

The owner reported successful launch, import of the 324-item development
packet, pass 1 initialization and use of the annotation interface.
Incomplete export was rejected. The owner confirmed a genuine annotation,
autosave, progress tracking and session recovery after restarting the app.
Pass 1 showed 1 complete and 323 remaining. A fresh pass 2 showed
0 complete and 324 remaining. Progress did not carry over.

These are owner-reported observations. No private owner session or
decision was inspected for acceptance. A complete keyboard-only walkthrough
and a complete real-ballot export remain unverified. Solo review cannot
satisfy independent verification. Independent human annotation and
adjudication remain pending. Neither training nor independent test access
is authorized. M20 has not started.

Acceptance rerun with plugin autoload disabled and a fresh process-local
temporary directory passed 65 tests in 3.80 s using
`.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_owner_review.py tests/test_research_quality.py`.
The read-only checks above reconfirmed both original packets and blanks,
six frozen artifacts, pretrained files, expansion hashes and disabled
gates. The owner store is outside this checkout and no private session
files are tracked.

## M19-N3 and N4 | Offline quality analysis and proposal

Clean develop/v2.0 at 646f36787851e88f9a89e2743799a568ff456147
matched local upstream. Owner postponed full annotation. No live owner
session or decision inspected. Independent verification remains pending.

- Read-only preflight and final `.\.venv\Scripts\python.exe -IBS -`
  checks passed app inventory, six frozen artifacts, pretrained files,
  disabled plan, development membership, both original packets and blanks,
  pinned screen, triage queue and all expansion outputs. Protected refs
  unchanged. Original and six new packet imports verified without opening
  sessions. No sealed records or independent predictions accessed.
- N3 added [aggregate analysis and review draws](M19_REVIEW_ANALYSIS.md).
  `.\.venv\Scripts\python.exe -IBS scripts\research_sampling.py --budgets 30 50 100 --seed 1729`
  produced byte-identical JSON on repeat. Windows stdout SHA-256
  974190df461798c3635dc7a144fff18a6593f0394395c4502ec8391aeb6327e7.
  Reviewed 4,947 development metadata rows with 421 holds. Validation
  counts remain 88 positive and 123 negative, or 51 and 92 counting
  review groups once. Conditional deficit of eight negatives persists.
  Owner consistency tested on synthetic exports only.
- N4 recorded the [inactive proposal](M19_EXPLORATORY_PROTOCOL.md).
  No approval, acquisition, training, GPU work, production change or M20.
- With plugin autoload disabled and a fresh process-local temp directory,
  `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_sampling.py tests/test_owner_review.py tests/test_research_quality.py tests/test_research_expansion.py`
  passed 94 tests including hidden Windows Tk integration. `git diff --check`
  passed. Real completed exports, keyboard-only walkthrough, adjudication,
  independent support and full-size restart equivalence remain unverified.

## M19-O | Engineering qualification, 2026-12-26

- Intake via `git branch --show-current`, `git rev-parse HEAD`,
  `git status --short --branch`, `git show-ref --heads --tags` and
  `git rev-parse origin/develop/v2.0 'v1.0.0^{commit}'` found clean
  develop/v2.0 at 5b91af569d4921a9f8f2c3d1bcf5adaee0f7c4a9 matching
  local upstream. No fetch. Main and tag matched the V1 inventory.
  `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
  passed. Read-only `.\.venv\Scripts\python.exe -IBS -` preflight hit
  Git ownership refusal in the sandbox. Owner-context retry with no
  permission changes passed check_workspace(), verify_python(), lock
  inventory (55 plus pip), six frozen files, two distinct backup copies,
  model.verify() (seven assets) and plan() with both gates false.
  No real membership, annotation or sealed inputs opened.
- Evidence verification and predeclaration before CUDA execution.
  With plugin autoload disabled and fresh process-local TMP/TEMP,
  `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_authorization.py tests/test_research_training.py`
  passed 62 in 0.57 s. `.\.venv\Scripts\python.exe -IBS scripts\research_training.py real`
  stopped with ValueError as required. No actual approval created.
  [Recovery criteria](DECISIONS.md#m19-o-2026-12-26) fixed before runs.
- Pre-CUDA failure and regression checks used
  `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; $env:TEMP=New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString())); $env:TMP=$env:TEMP`
  and `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_training.py tests/test_research_authorization.py tests/test_research_qualification.py tests/test_research_pilot.py tests/test_research_quality.py tests/test_research_expansion.py tests/test_research_sampling.py`.
  177 passed in 12.66 s, zero failures or skips. Includes controlled
  RAM, disk, VRAM, timeout and CUDA absence tests. No forced OOM.
- Ran `.\.venv\Scripts\python.exe -IBS scripts\research_qualification.py`
  once in owner context for exclusive sibling writes. [Results and
  telemetry](M19_INFRASTRUCTURE.md#measured-on-2026-12-26). Three workers,
  174.657 s through comparison, no limits tripped. Each tokenizer warned
  above its native sequence length before bounded windowing. Both arms
  completed three updates, exact parity at each checkpoint and step 1
  selection. Summary reference
  `m19-20261226T121619Z-fe7b4a537af5:ecfddb0184a513d040db9f12746c387fd4532ab4c0af851263c02d16e28cf99c`.
  Read-only `.\.venv\Scripts\python.exe -IBS -` rechecked summary,
  manifests, completion markers, script digests and states with
  boundaries(), comparable(), safetensors header counts and
  filecmp.cmp(shallow=False) on distinct files. All three pairs matched.
- Because checkpoint writing and restoration are shared,
  `.\.venv\Scripts\python.exe -IBS scripts\research_training.py synthetic`
  ran once with GPU hidden in owner context. Six-update CPU regression
  passed, selecting step 4 and reproducing the G–J final state hash.
  Budget readings 0.563 s full, 0.546 s recovered including saved
  elapsed time. Whole CPU command wall time was not instrumented.
  Private summary
  `m19-20261226T121732Z-03f82a7e2a7c:baff214d8d75cacd05caee641832f4589db02b216cc6db80ca6bba0f9e0e7565`.
- Final rerun of the same seven-file Pytest command passed 177 in
  5.53 s with zero failures or skips. Read-only owner-context intake
  checks passed again, including both inventories, all six frozen files,
  both backups and seven pretrained files. `git rev-parse HEAD '@{u}' main refs/tags/v1.0.0 'v1.0.0^{commit}'`
  unchanged. V1 diff above, `git diff --exit-code HEAD -- configs/m19_training_plan.json requirements-m17.lock`,
  `git diff --cached --exit-code` and `git diff --check` passed.
  No live membership or packet rechecks, real or sealed record access,
  owner session access, power-loss tests, unrelated application suites
  or later missions. Both gates remain false.
  [Readiness and unresolved conditions](M19_READINESS.md#m19-o-status-and-conditions-before-m19-p).

### M19-O owner acceptance and local commit checks

Owner accepted the synthetic engineering scope subject to verification.
At 5b91af569d4921a9f8f2c3d1bcf5adaee0f7c4a9 on develop/v2.0,
`git status --porcelain=v1 -uall` and `git diff --cached --exit-code`
confirmed only the ten authorized paths and an empty index diff. The
verifier uses interfaces already present at baseline. The qualification
commit supplies the remaining code before the documentation commit.

- Repeated the seven-file Pytest command above with the same isolation.
  177 passed in 4.62 s, zero failed or skipped. The real command again
  rejected execution with exit 1. Both authorization flags remain false.
- Read-only `.\.venv\Scripts\python.exe -IBS -` checks matched the
  pinned GPU summary, three worker identities, budget readings, six
  updates, source digests, fixture identity and D71 comparisons. All
  three state pairs matched byte for byte, including all Adam step
  counters. No new GPU experiment or training.
- Repeated the protected ref, frozen file, backup, dependency, model
  and configuration checks above. Private runs are ignored by the
  sibling checkout. `.\.venv\Scripts\python.exe -IBS scripts\validate_ballots.py verify`
  verified both original 324-item packets and blanks. Owner session
  file metadata matched before and after checks without reading any
  annotation contents. No sealed access. Training and later missions
  remain blocked pending separate approvals.

## M19-O2 | Synthetic orchestration, 2026-12-26

Clean develop/v2.0 at 11d405672b3f385a6082c914fe96a6c624214fcf
matched local upstream via `git branch --show-current`, `git status -sb -uall`
and `git rev-parse HEAD '@{u}' main refs/tags/v1.0.0 'v1.0.0^{commit}'`.
Protected refs matched. `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
passed. Owner-context read-only `.\.venv\Scripts\python.exe -IBS -`
with check_workspace(), verify_python(), inventory(), model.verify(),
plan() and distinct backup hashes passed both inventories, all six V1
files, two backups, seven pretrained assets and disabled gates. Private
runs ignored. 121.05 GiB free disk and 5.27 GiB available RAM. Verified
the accepted M19-O summary via reference() without replaying its arms.

- D73–D75 and the fixed synthetic workload were recorded before GPU
  execution. The existing application environment provided cryptography
  51.0.1. With the same plugin isolation and fresh session TMP/TEMP
  setup as M19-O, `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_authorization.py`
  passed 49 in 0.74 s. Test keys existed only in memory.
- Lightweight checks via `.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_research_training.py tests/test_research_authorization.py tests/test_research_qualification.py tests/test_research_pilot.py tests/test_research_quality.py tests/test_research_expansion.py tests/test_research_sampling.py tests/test_research_orchestration.py`
  passed 223 in 8.69 s, then 224 in 8.86 s after adding claim and
  telemetry reconciliation. No failures or skips. Includes injected
  subprocess exits during synthetic state staging, manifest writing
  and before publication, plus journal reopen, corruption, stale worker,
  duplicate and resource failure checks.
- In owner context for private sibling writes, ran
  `.\.venv\Scripts\python.exe -IBS scripts\research_orchestration.py start`,
  then `.\.venv\Scripts\python.exe -IBS scripts\research_orchestration.py resume`
  in a new process. A shell orchestration helper failed before dispatching
  the resume command. Direct dispatch succeeded once. No GPU retries.
  The tokenizer warned above 512 tokens before chunking, as in M19-O.
  [Measurements](M19_INFRASTRUCTURE.md#o2-results-on-2026-12-26)
  cover six updates, four processes, 140.815 charged seconds and
  4,821,234,740 verified checkpoint bytes. Experiment fingerprint
  `6d5abd1fd291a2e497e244bbbfb3f7b831b1d9d89f6e007312a2b9a8ba04c5f9`.
  Final journal digest
  `12b0c7eb89c9654d53a11a6ce3732bbe6e04dc2af1553ebfeabee89e7a39619d`.
- `.\.venv\Scripts\python.exe -IBS scripts\research_orchestration.py status`
  reproduced the completed aggregate. Read-only
  `.\.venv\Scripts\python.exe -IBS -` checks of the ledger, headers,
  seeds, steps and storage passed. filecmp.cmp(shallow=False) confirmed
  both 1729 states equal the corresponding accepted M19-O files.
- Repeated the eight-file command above after adding the separate-process
  lock, journal flush and preflight tests. 228 passed in 11.20 s, zero
  failed or skipped. `.\.venv\Scripts\python.exe -IBS scripts\research_training.py real`
  rejected execution with exit 1. The intake inventory and protected
  ref checks passed again. `git diff --exit-code HEAD -- configs/m19_training_plan.json requirements-m17.lock`,
  `git diff --cached --exit-code` and `git diff --check` passed. Git
  warned about future LF to CRLF conversion. Raw script fingerprint
  checks intentionally stop on such byte changes.
- No real records, sealed inputs, owner annotations or original packets
  opened. No physical power-loss test, sustained multi-epoch run,
  application-wide tests, installation, training approval or later
  mission. [Readiness matrix](M19_READINESS.md#readiness-matrix).

### M19-O2 owner acceptance and local commit checks

At 11d405672b3f385a6082c914fe96a6c624214fcf on develop/v2.0,
`git status --porcelain=v1 -uall` and `git diff --cached --exit-code`
confirmed exactly twelve authorized paths and no staged changes.
The approval interface uses existing baseline dependencies. The
orchestration commit includes its lifecycle changes, ledger and tests.

- Repeated the eight-file command above with the same isolation.
  228 passed in 9.85 s with no failures or skips. The real command
  again rejected execution with exit 1. Both gates remained false.
- Read-only `.\.venv\Scripts\python.exe -IBS -` checks matched all 27
  raw research source hashes, the experiment and journal pins, launch
  claims, manifests, six checkpoint hashes and optimizer counters.
  The 2718 parent and remaining 568.719 s matched the recorded
  interruption. Charged time was 140.815 s, peak reserved GPU memory
  1,400 MiB and checkpoint storage 4,821,234,740 bytes. Both 1729
  states matched the accepted M19-O files byte for byte. No GPU rerun.
- Repeated the protected ref, inventory, frozen artifact, backup, model,
  config, lock and private exclusion checks above.
  `.\.venv\Scripts\python.exe -IBS scripts\validate_ballots.py verify`
  verified both 324-item packets and blanks. Owner session and private
  run metadata stayed unchanged across checks. No annotation contents
  or sealed records accessed. Acceptance covers synthetic scope only.

## M19-P | Eligibility assessment, 2026-12-26

**Assessment completed and accepted by the owner.** Exploratory and
independently validated research eligibility both remain **NO-GO**.
See the [decision and blockers](M19_READINESS.md#m19-p-assessment)
and [inactive protocol](M19_EXPLORATORY_PROTOCOL.md). M19-Q remains
blocked pending scientific eligibility and explicit owner authorization.

- `git status --short --branch`, `git status --porcelain=v1 -uall`,
  `git branch -vv`, `git rev-parse HEAD` and
  `git rev-list --left-right --count 'HEAD...@{upstream}'` confirmed
  clean develop/v2.0 at 6c2794c1442cafa58611e86e430b41dd57d1f95b,
  0/0 against local origin/develop/v2.0. Publication owner-reported.
  No fetch. Protected main, origin/main, tag object and peeled commit
  matched [release pins](V2_FOUNDATION.md). Historical backup/pre-email-fix
  remained at 8c081f407b0a65c59058fed82c090c08ab9cb855.
- Sandbox Git rejected sibling ownership on
  `git -C ../AEGIS-AI-research rev-parse HEAD`. Read-only owner-context
  retry, status and check-ignore passed at detached 5c88a68 with private
  exclusions intact. No Git trust, permission or ownership changes.
  Owner-context `.\.venv\Scripts\python.exe -IBS -` with check_workspace(),
  verify_python(), inventory(), installed metadata comparison, model.verify(),
  plan() and SHA-256 checks passed before and after protocol edits.
  Verified Python 3.12.10, app inventory, 55 locked packages plus pip,
  six frozen files, two distinct backups, seven model assets, development
  sources and membership. Both flags false. Disk free 116.53 GiB.
  Available RAM 5.62 then 6.62 GiB. No sustained-load inference.
- Read-only `.\.venv\Scripts\python.exe -IBS -` verified both M19-M
  pages and four outputs against the accepted manifest, O2 identity
  including 27 research scripts and final journal digest.
  `.\.venv\Scripts\python.exe -IBS scripts\validate_ballots.py verify`
  passed both times for the original 324-item packets and blanks.
  Reused accepted aggregate screens and O/O2 measurements. Inline
  arithmetic reproduced 51/92 conditional units, 270 updates per epoch,
  27 full-schedule saves and scenario costs. No new benchmark.
- `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`,
  `git diff --cached --exit-code`, `git diff --check` and inline
  `.\.venv\Scripts\python.exe -IBS -` checks of changed links, pins,
  refs and four-document inventory passed. No staged changes.
  Documentation only. Skipped Pytest, Playwright and qualification
  reruns. The 228 passing tests belong to accepted O2. No owner session
  or sealed access, acquisition, fitting, GPU work, enrollment, signing,
  approval activation or publication.

### M19-P final acceptance

At the same baseline, `git diff --stat` and `git diff --check` confirmed
the four-document scope and clean whitespace. Repeated the link, pin,
artifact, membership, original packet and journal checks above. Recomputed
the workload scenarios from accepted telemetry. The heavy estimate of
43.1 minutes per evaluation seed leaves little margin under 45 minutes.
The stress case exceeds that limit. No new runtime or regression tests.
Both authorization flags remain false. Acceptance covers the assessment only.

## M22-A | Product architecture and dependencies, 2026-12-26

Assessment completed for owner review. The [architecture inventory](ARCHITECTURE.md#m22-a-product-assessment)
and [roadmap](ROADMAP.md#m22-a-coordinated-tracks) propose V1 readiness
guidance first. No product implementation or hybrid evaluation started.
Both scientific paths remain NO-GO. M19-Q, M20 and training-dependent M21
remain on hold. No enrollment, training or independent access authorized.

- `git status --short --branch -uall`, `git rev-parse HEAD '@{u}' main origin/main refs/tags/v1.0.0 'v1.0.0^{}' backup/pre-email-fix`
  and `git rev-list --left-right --count 'HEAD...@{u}'` showed clean
  develop/v2.0 at 2656a68b70a0cef7e84bb39e08c60946f943695f with 0/0
  against cached upstream and unchanged protected refs. Remote sync
  owner-verified. No network verification.
- `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
  and read-only `.\.venv\Scripts\python.exe -IBS -` with check_application()
  and distinct backup digest checks passed at intake. Six release files,
  two backups and application inventory matched. No deserialization.
- Reviewed tracked source, tests and operator guidance with `git ls-files`,
  `rg` and `Get-Content`. Reused accepted research evidence. No private
  research access, provider calls, acquisition or installation. Skipped
  runtime tests, browser rendering and GPU work for documentation-only
  scope. UX observations are source-level. Estimates are prospective.
- Repeated the release and backup checks after drafting. `git diff --check`
  and `git diff --cached --exit-code` passed. Git warned of future LF to
  CRLF conversion for ARCHITECTURE and ROADMAP. Inline
  `.\.venv\Scripts\python.exe -IBS -` verified 41 added links including
  anchors, nine dependency rows, three proposals, both disabled flags,
  protected refs and the exact four-document scope. No staging or commit.

### M22-A final acceptance

Owner accepted the assessment. Rechecked the four paths, 41 links, M22–M30
dependencies, research holds, release inventory, backups and refs. The
staged whitespace check passed. One local documentation commit
`046ae143a15a47ce21d1684a0eb30bdb944e7cdf` has parent `2656a68`.
`git write-tree` matched `git rev-parse 'HEAD^{tree}'`.
`git log -1 --name-status`, `git status --short --branch -uall` and
`git diff --cached --exit-code` confirmed the correct paths, clean tree
and empty index diff before M22-B. No remote operation.

## M22-B | V1 readiness and recovery, 2026-12-26

Implemented [shared readiness and recovery](FRONTEND.md#m22-b-readiness-and-recovery)
for owner review. Dashboard status survives analytics failure. Scanner
refresh cannot replay a submission. Existing session and scope enforcement,
V1 decisions, event storage and historical benchmarks remain unchanged.
Both scientific paths remain NO-GO. Training and independent access remain
false. No private research access, installation, GPU experiment, live
provider, new model or subsequent mission.

| Local command from repository root | Outcome |
| --- | --- |
| `npm.cmd --prefix frontend test` | Vitest baseline 39 passed. Final 42 passed across four files. |
| `npm.cmd --prefix frontend run typecheck` and `npm.cmd --prefix frontend run lint` | Both passed. Lint also passed after extending the browser fixture. |
| `npm.cmd --prefix frontend run build` | TypeScript and Vite passed. Two consecutive final builds produced identical inventories. |
| `npm.cmd --prefix frontend run e2e` | Baseline two workflows passed with the existing pinned build. |
| `$env:READINESS_SHOTS='1'; npm.cmd --prefix frontend run e2e` | Final three Playwright workflows passed, no skips. Installed headless Chrome in owner context, isolated local console, offline launcher and synthetic readiness fixture. |
| `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -B -m pytest -q tests/test_launcher.py -p no:cacheprovider --tb=short` | 21 passed. Disposable launcher state and mocked provider. |
| `.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"` | 19 verified before and after. Reviewed HTML references, compiled status strings and chunk inventory. Updated only the five changed pins for HTML, entry JS, CSS, translation and dependent chart chunks. |

The ignored `frontend/.cache/readiness/` contains 14 synthetic screenshots.
Inspected representative desktop and mobile captures in both themes.
The 320 px partial view retained model status. The 360 px recovery action
wrapped below the guidance. Checked English, Hindi and Bengali layouts,
keyboard focus and refresh, blocked shortcuts, one POST despite recovery,
expired access, scan-only restrictions and sampled text contrast ≥4.5:1.
640 × 450 emulated the layout width of 200% zoom at 1280 × 900.
No physical-device, native screen reader or full accessibility certification.

Repeated the M22-A protected checks. Six frozen files, both backups,
application inventory and protected refs matched. No staged changes.
Git reported LF to CRLF warnings on working files. M22-B awaited acceptance.

### M22-B final acceptance

Owner accepted the bounded product scope subject to final verification.
At `046ae143a15a47ce21d1684a0eb30bdb944e7cdf`, `git status -sb -uall`,
`git diff --check` and `git diff --cached --exit-code` confirmed exactly
11 implementation, test and asset paths, three documentation paths and
no staged changes. Rechecked the application inventory, six V1 release
hashes, two distinct backups, historical refs and both disabled flags.
No private research access. Both research paths remain NO-GO.

Repeated the unit, typecheck, lint, build, asset and launcher commands
above. All passed with 42 Vitest tests, 19 verified assets and 21 launcher
tests. The rebuilt inventory matched the approved manifest exactly.
With CHECK_LAYOUT and READINESS_SHOTS unset, `npm.cmd --prefix frontend run e2e`
passed all three Playwright workflows with zero skips. Verified the 14
existing synthetic screenshots remained ignored and unchanged. Reused
rendered evidence for both themes. Frontend readiness remains advisory.
Server enforcement and the documented verification limitations still apply.

## M22-C | AEGIS Cyber Glass, 2026-12-27

### Intake and rendered baseline

- `git status --short --branch`, `git rev-parse HEAD '@{u}' main origin/main refs/tags/v1.0.0 'v1.0.0^{}' backup/pre-email-fix`
  and `git rev-list --left-right --count 'HEAD...@{u}'` confirmed clean
  develop/v2.0 at a31d6aff24461576317b217f5c358540b5160689, cached 0/0.
  Owner verified remote sync. No fetch.
- `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
  passed. Inline `.\.venv\Scripts\python.exe -IBS -` checked the six release
  sizes and SHA-256s against V2_FOUNDATION and two distinct backup copies.
  Recorded all 14 readiness PNG hashes with `Get-FileHash`. The M22-B
  console_files command verified the existing 19 assets.
- With CHECK_LAYOUT and READINESS_SHOTS unset, `$env:GLASS_SHOTS='before'; npm.cmd --prefix frontend run e2e`
  passed all three workflows against the pinned production build. New optional
  Playwright sweep saved 46 synthetic captures under the ignored
  `frontend/.cache/glass-ui/before/`. Existing 91–92% opaque cards, near-neutral
  canvas, flat status rows and similar inspection panes left little depth.

### Styling and browser review

Applied the [glass hierarchy](FRONTEND.md#m22-c-aegis-cyber-glass) in the
existing seven stylesheets. Added an optional browser sweep and extended
the existing pixel sampler. `npm.cmd --prefix frontend run build` passed.
An initial standalone Node import omitted the repository-relative frontend
prefix and failed before starting the workflow. Corrected to
`$env:GLASS_SHOTS='after'; node -e "process.chdir('frontend'); import('./frontend/e2e/console.test.mjs')"`.
The first sweep passed. Reviewed renders, strengthened the editor ring,
adjusted Pearl secondary text and used viewport shots for open dialogs.

The expanded run passed desktop contrast and narrow locale samples, then
failed the Settings resize check. A local `node` stdin Playwright reproduction
showed that detaching Chrome media emulation cleared reduced motion.
At 390 px the desktop rail margin briefly left a 533 px document before
settling. Disabled the workspace transition in drawer mode, explicitly
restored media preferences and covered the motion-enabled resize.

### Final verification for owner review

| Command from repository root | Result |
| --- | --- |
| `npm.cmd --prefix frontend test` | 42 passed across four Vitest files. |
| `npm.cmd --prefix frontend run typecheck` and `npm.cmd --prefix frontend run lint` | Passed. Rechecked lint after extending the resize check. |
| `npm.cmd --prefix frontend run build` twice consecutively | TypeScript and Vite passed both times. Identical paths, lengths and raw SHA-256s across 19 production assets. |
| `.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"` | 19 verified before and after the pin update against their respective builds. |
| `$env:GLASS_SHOTS='after'; npm.cmd --prefix frontend run e2e` | All three passed, zero skips. CHECK_LAYOUT and READINESS_SHOTS unset. Isolated loopback console, offline Windows launcher and independent synthetic readiness fixture. |
| `$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -B -m pytest -q tests/test_launcher.py -p no:cacheprovider --tb=short` | 21 passed in 25.74 s. |

Inline `.\.venv\Scripts\python.exe -IBS -` compared inventories, raw sizes and
per-file gzip level 6 sizes. Checked HTML imports, local CSS references and
the [launcher manifest procedure](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback).
Only index.html, index-Bj5jVrQ8.css, index-bJ5ScQzw.js and
DecisionPie-D5f6BszP.js needed new pins. Substituting the original chunk
filenames in memory reproduced the old HTML and both JS hashes exactly.
The other 15 pins matched without substitution. No integrity logic changed.

| Production bytes | Before | After | Difference |
| --- | ---: | ---: | ---: |
| CSS | 45,264 | 52,083 | +6,819 |
| CSS gzip | 13,238 | 14,563 | +1,325 |
| JavaScript | 914,401 | 914,401 | 0 |
| JavaScript gzip | 278,815 | 278,814 | −1 |
| All 19 files, raw | 1,122,710 | 1,129,529 | +6,819 |

In each full e2e run, sampled ten theme toggles after two warm-ups on the
1440 × 1000 populated dashboard, installed headless Chrome with reduced motion.
Median click to second requestAnimationFrame callback was 33.75 ms before
(25.5–160.5) and 32.45 ms after (28.2–83.4). This noisy scheduling and
rendering proxy includes local test contention. No FPS or speedup claim.

Reviewed [rendered evidence](FRONTEND.md#local-glass-evidence) for all eight
pages in both themes and representative mobile captures. The new header
groups liveness and preferences. Readiness now stands apart from retained
coverage. Editor focus and results have distinct surfaces. The corrected
390 px resize immediately measured 390 px. All six viewport cases passed
page-width checks. Both additional locales fit at 320 px on all pages.
Checked keyboard focus and return, drawer and detail sizing, reduced motion
and opaque fallback. Sampled desktop text over actual composited backgrounds
across the eight pages reached minima of 6.04:1 Graphite and 5.32:1 Pearl.
Sampled scanner editor, focus and language-hint borders reached at least
3:1 in both themes. Separate readiness checks passed the 4.5:1 text floor.
No physical device, native zoom control, screen reader or other browser engine
tested. These samples cannot certify accessibility.

The browser suites exercised M22-B partial failures, conservative unknown
status, detector recovery without automatic submission, explicit scans,
permissions, expiry, rotation, sign-out and revocation. Checked historical
population labels, theme and locale changes, and scripted comparison.
The ignored `frontend/.cache/glass-ui/inventory.csv` records paths, viewport
sizes, PNG dimensions and SHA-256s for this review. Inline Python and
`git check-ignore --stdin` verified all 46 before and 47 after captures.
All 14 accepted readiness images retained their intake hashes.

Repeated the release, backup and local reference checks. `git status -sb -uall`
showed only seven stylesheets, three browser test files, the asset manifest
and three documentation files. `git diff --check` and
`git diff --cached --exit-code` passed with Git line-ending warnings for
working files. No staging, commit or publication. No backend, database,
classifier, policy, dependency or benchmark changes. No installation, external
provider, private research access, training or GPU work. Research remains
NO-GO, training authorization FALSE and independent evaluation access FALSE.
M22-D installation diagnostics and M22-E retained-event filtering remain proposals.

### Owner palette refinement within M22-C

At intake, `git status -sb -uall`, `git rev-parse HEAD` and
`git diff --cached --exit-code` confirmed the same 14 uncommitted paths,
empty staged diff and develop/v2.0 at a31d6aff24461576317b217f5c358540b5160689.
The console_files check above passed for all 19 original glass assets.
Inline `.\.venv\Scripts\python.exe -IBS -` matched the existing 93 captures
to inventory.csv. The 14 earlier readiness hashes matched as well.
Kept the Graphite verification above as the original implementation record.
Applied Midnight Emerald to the dark palette only. No geometry, blur,
opacity, animation or application logic changes.

Repeated the unit, typecheck, lint, production build, console_files and
launcher commands in the M22-C table above. All passed with 42 unit tests,
21 launcher tests (22.53 s) and 19 verified assets. Two consecutive builds
produced identical full inventories. CSS grew from 52,083 to 52,817 bytes
(14,563 to 14,710 gzip level 6). JS remained 914,401 bytes. Total raw assets
grew by 734 bytes to 1,130,263. Updated only index.html, index-zPYftEpn.css,
index-Cy7XvEMp.js and DecisionPie-D4RQhriM.js. Substituting the previous
filenames in memory reproduced the previous HTML and both JS pins.

`$env:GLASS_SHOTS='midnight-emerald'; npm.cmd --prefix frontend run e2e`
with CHECK_LAYOUT and READINESS_SHOTS unset passed all three workflows
without skips. Checked session scopes and revocation, explicit submission,
no replay, unknown status and independent readiness and analytics. Reviewed
all eight dark pages, mobile Scanner and Command Center, keyboard focus and
both failure views. All six layout widths passed, with Hindi and Bengali
also checked at 320 px. The reduced-motion check passed. Sampled composited
text minima were 5.75:1 Midnight Emerald, 6.51:1 mobile detector recovery
and 5.32:1 Pearl. Sampled control and focus borders passed 3:1.
The browser, zoom and accessibility limits above still apply.

An inline `node` Playwright pixel comparison with the original M22-C
`after/` set found identical Pearl mobile Scanner pixels. Outside the
disposable API port digits, only 6 desktop Scanner pixels, 4 Policy
Center pixels and 5 Settings pixels differed by at most one RGB level.
No visible Pearl palette or layout change observed. Inline Python checked
dimensions, hashes and Git exclusions for the [17 focused captures](FRONTEND.md#local-glass-evidence).
The separate `frontend/.cache/glass-ui/midnight-emerald/inventory.csv`
lists exact paths and viewport sizes. All 107 earlier screenshots, the
original inventory, release hashes, recovery copies and refs matched intake.
The accumulated scope remains 14 paths. The index is unchanged. M22-C
awaits owner acceptance with all scientific and product boundaries above intact.

### M22-C final acceptance

Owner authorized acceptance and two local commits after focused checks.
At a31d6aff24461576317b217f5c358540b5160689 on develop/v2.0,
`git status -sb -uall` matched the 11 implementation, test and pin paths
and three documentation paths. `git diff --check` and
`git diff --cached --exit-code` passed with line-ending warnings only.
Repeated the M22-C unit, typecheck, lint, build and console_files commands
above. All passed with 42 unit tests and 19 verified assets. Both the
existing and freshly built inventories matched the two Midnight Emerald
builds by path, size and SHA-256. Source timestamps predated the rendered
evidence and no relevant changes were observed. Reused the three browser
workflows, 21 launcher tests, contrast samples and Pearl comparisons.
Verified all 124 local screenshot hashes and Git exclusions without new
captures. Release files, backups and protected refs matched. No push,
research access, authorization change or subsequent mission.

## M22-D | Offline installation diagnostics, 2026-12-27

Intake on develop/v2.0 at aa95f9d1c720ae7eae2295beca33c1af2dde77cd.
`git status -sb -uall`, `git rev-parse HEAD '@{u}' main origin/main refs/tags/v1.0.0 'v1.0.0^{}' backup/pre-email-fix`
and `git diff --cached --exit-code` showed a clean tree, matching cached
upstream, empty staged diff and preserved local release refs. No fetch.
Read contributor, security, mission and launcher records. Traced source,
pin chains, storage startup and readiness with Get-Content and git grep.
Start enforces all M02/M03/M06 versions. Status can create control files.
The serving loader independently checks the frozen digest before loading.

From the root, `.\.venv\Scripts\python.exe -IBS -` with inline pathlib,
hashlib, JSON and Git checks matched the [six release files](V2_FOUNDATION.md),
four report blobs, metadata, independent binary pins and two distinct
ignored backups. The same interpreter with `-IBS -c` and the root on
sys.path ran only `scripts.research_env.check_application()` successfully.
`git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
passed. Inline `-IB -c` with launcher.hosting validate_runtime, check_model
and console_files passed with 19 assets. No model loading in these checks.

Shared bounded file readers and launcher verifiers passed an inline
`-IBS -c` check of runtime_pins (35), verified_assets (19) and check_model.
`.\.venv\Scripts\python.exe -IBS .\diagnose.py` returned HEALTHY, exit 0,
on the prepared checkout. This static check skips provider storage, live
readiness, database initialization, browser and development tool discovery.

### Implementation and acceptance checks

Added the local [command and recovery guide](WINDOWS_LAUNCHER.md#offline-installation-check)
and D85–D86. The launcher points to the checks after Start failures and
does not run the diagnostic suite during normal startup. Shared readers
reject redirected paths, bound input sizes and retain the reviewed asset
hashing rules. Diagnostic metadata verification additionally requires the
published normalized V1 report digest. No model loading in diagnose.py.
Only fixed public package names can identify a failed wheel check.

The text and `--json` invocations in the guide both returned HEALTHY (0).
Inline `.\.venv\Scripts\python.exe -IBS -` ran the CLI in subprocesses
with minimal environments. Two JSON outputs were byte-identical. Enabling
the provider with no credentials under `--environment` returned DEGRADED
(1). Adding an invalid synthetic scan credential returned UNUSABLE (2).
The isolated tests also checked rejected arguments (3), required UNKNOWN,
no reads of database contents, no vault, no network or pickle load,
missing interpreter CMD guidance and pre-bind refusal of missing files.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_diagnostics.py -p no:cacheprovider --tb=short
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py -k "not repeated_default_start and not foreign_port and not partial_startup and not unready_model_prevents_browser and not live_scope_host and not windows_cli_cycles" -p no:cacheprovider --tb=no
```

The initial diagnostic run passed 27 tests in 9.79 s. The expanded run
passed 31 in 10.87 s. The second command without tests/test_diagnostics.py
passed 108 existing tests in 31.51 s. The final combined run passed **139**
in 41.61 s. Both regression runs deselected six launcher tests that open
sockets or use live loopback under the no-network constraint. Covered
in-process API, unavailable detector rejection, authentication, pairing,
session, launcher control and mocked provider behavior. Existing in-process
tests may load the verified frozen serving model. No live Start, desktop,
fresh install, real provider, vault or recovery rehearsal. No frontend
changes, rebuild, repinning or browser suite.

Repeated intake release, application, backup and reference checks. The
runbook console_files command with validate_runtime and check_model passed.
Inline `-IBS -` checked syntax and whitespace of new files, matched the
diagnostic report digest against services.metrics.PINS, selected metadata
against evaluation.models.FROZEN and all 19 dist files against the verified
inventory. `git diff --check` passed with line-ending warnings only.
`git status -sb -uall` showed nine intended paths and
`git diff --cached --exit-code` passed. No changes under backend, frontend,
ml, models or benchmarks, to dependency manifests or launcher/assets.json.
No installation, private research access, annotation, evaluation run,
training or GPU activity. Research eligibility remains NO-GO, training
authorization FALSE and independent evaluation access FALSE. Awaiting
owner acceptance. No staging, commits, publication or M22-E work.

### M22-D final acceptance

Owner authorized isolated localhost regression testing and two local
commits. At aa95f9d on develop/v2.0 the nine approved paths matched
`git status -sb -uall`, with an empty staged diff. Reviewed the static
diagnostic, redaction, required UNKNOWN handling and bounded hosting
readers. Failed checks retain startup refusal and independent serving
verification. Repeated the protected inventory, backup, local reference,
application and console_files checks above. All passed, including all
19 production assets. `git diff --check` passed with line-ending warnings.
The documented `-IBS .\diagnose.py` command returned HEALTHY (0).
Two `--json` subprocesses returned identical bytes, 11 checks and exit 0.

With provider and launcher credential variables cleared for the test
process and Pytest plugin autoload disabled, ran the complete command
without the earlier exclusions.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py -p no:cacheprovider --tb=no
```

**145 passed in 66.42 s**, including all six previously excluded launcher
tests. No skips or deselections. This closes the loopback regression gap.
Fresh offline setup and private archive recovery remain unrehearsed.
Research remains NO-GO, training authorization FALSE and independent
evaluation access FALSE. No external publication or subsequent mission.

## M22-E | Retained event history, 2026-12-27

`git status --short --branch`, `git rev-parse HEAD` and
`git diff --cached --exit-code` confirmed clean develop/v2.0 at
abb9784bbf773de3b3abefdac1cad1e38b274add, matching cached upstream.
Read contributor, roadmap, decision, security, architecture, API, backend,
frontend and launcher records. Traced dashboard authorization, retention,
schema, analytics and strict client parsing via Get-Content and git grep.
The Monitor filtered only ten loaded rows. Preserve the original envelope
for existing callers. No migration needed.

Inline `.\.venv\Scripts\python.exe -IBS -` used pathlib, SHA-256 and Git to
verify the six V1 recovery files, four release report blobs, two separate
backup copies, dist inventory and ignored PNGs. Recorded 110 glass-ui and
14 readiness captures plus 45 glass and 64 identity files.
`git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
passed. Local references checked without fetching.

### History query and SQLite measurements

With provider and launcher variables cleared and Pytest plugin autoload
disabled, `.\.venv\Scripts\python.exe -B -m pytest -q tests/test_event_history.py -p no:cacheprovider --tb=short`
passed 20 tests in 35.92 s. Included a 150-row tie, 25 older matches
across three pages, scope and session rejection, literals, expiry, inserts,
UTC normalization, invalid input, global analytics and legacy response shape.

Inline `.\.venv\Scripts\python.exe -B -` used runpy on the synthetic test
helper, one temporary disk-backed store per size, seven-day retention,
rows numbered from zero one minute apart newest first starting an hour
ago, REVIEW every fifth row and HIGH on odd rows. One warm-up then 30
sequential EventStore.page calls per case timed with perf_counter_ns,
including cleanup transaction, validation of returned rows and counts,
excluding query construction, seeding, HTTP and rendering. Every call
asserted retained size, matches, preceding rows and page length. Limit
10 with counts. Times in ms, nearest-rank p95.

| Rows | Query | Matches | Preceding | Returned | Median | p95 |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1000 | First | 1000 | 0 | 10 | 1.032 | 1.865 |
| 1000 | Combined | 50 | 0 | 10 | 1.558 | 2.174 |
| 1000 | Deep | 100 | 50 | 10 | 1.563 | 3.328 |
| 1000 | Oldest ID | 1 | 0 | 1 | 2.477 | 3.169 |
| 10000 | First | 10000 | 0 | 10 | 0.911 | 1.608 |
| 10000 | Combined | 50 | 0 | 10 | 1.572 | 2.516 |
| 10000 | Deep | 1000 | 500 | 10 | 3.561 | 4.580 |
| 10000 | Oldest ID | 1 | 0 | 1 | 17.506 | 22.375 |

Combined used REVIEW, HIGH, q=FIXTURE and [row 499 time, row 0 time).
Deep used REVIEW and HIGH after row N/2 minus 5. Oldest ID used q.
SQLite EXPLAIN QUERY PLAN on the bound 10k warm-ups showed timestamp
index range searches for cleanup, combined results/count and deep page
and rank. Cursor lookup used the primary key. Ordered reads used a
temporary B-tree for the ID tie-breaker. Total used the covering timestamp
index. Deep matching count and literal count scanned the table. Literal
page scanned the timestamp index. No new index or schema change justified
by these local samples. No production throughput or contention inference.

### Monitor integration

Extended the authenticated read, strict response checks, localized form,
cursor history, recovery and population labels. Initial
`npm.cmd --prefix frontend run typecheck`, `npm.cmd --prefix frontend run lint`,
`npm.cmd --prefix frontend test` (43 passed) and
`npm.cmd --prefix frontend run build` passed. With HISTORY_SHOTS=1,
`Push-Location frontend` then `node --test e2e/history.test.mjs` initially
timed out finding Decision by exact label. Restored explicit localized
select names, rebuilt and reran successfully (1 passed). Returned with
`Pop-Location`. Reviewed synthetic desktop, tablet, phone, dialog and
error captures. Adjusted the dialog capture to the visible viewport.
Added an oldest-ID lookup to the real isolated console flow.

### Build and launcher

With npm offline and update checks off, ran the following from the root.
Vitest passed 43 tests in four files. Type checking and lint passed.

```powershell
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

Inline `.\.venv\Scripts\python.exe -IBS -` ran both consecutive builds,
compared all 19 relative paths and raw file digests, and hashed the sorted
JSON inventory with Python defaults. Both matched
`3525ac4a03e9619e0018fb2428ffa3c69e33f16c69daf28e77f8e0d3095b1fcd`.
Reviewed the entry imports and five changed assets. Replacing the new
entry filename in the DecisionPie chunk in memory reproduced its old
hash. Updated only that chunk, the JS and CSS entries, translations and
index.html using the existing launcher normalization. Fonts, marks and
validation bundle retained their pins. console_files verified 19 assets.
Static diagnosis returned HEALTHY with 35 dependency pins and verified
detector metadata and bytes. No vault or real configuration check.

### Acceptance preparation

From the root with the provider, database, API key and prior capture
variables cleared for the child processes, npm offline and no external
network calls, ran the complete M22-D regression set plus history tests.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py tests/test_event_history.py -p no:cacheprovider --tb=short
$env:HISTORY_SHOTS='1'
npm.cmd --prefix frontend run e2e
```

**165 Pytest passed in 113.63 s** including all loopback launcher checks.
**Four Playwright workflows passed in 73.04 s** with no skips, including
the isolated console, counted history, offline launcher and independent
readiness. Existing tests use the verified serving detector with synthetic
input. The history workflow uses intercepted replies including delayed,
expired cursor, storage failure and sign-in recovery responses. Tested
keyboard focus, reduced motion, three locales and both themes. Minimum
sampled filter text contrast 8.08:1 Emerald and 6.14:1 Pearl. Sampled
control borders passed 3:1. No physical phone, screen reader, native
translation review or accessibility certification.

Confirmed 14 ignored [history screenshots](FRONTEND.md#m22-e-retained-event-history).
Repeated the intake release and backup checks. The original 233 ignored
PNG path and SHA-256 pairs (including all 124 readiness and glass-ui
captures) yielded the same sorted JSON digest before and after
(`e92d97fcc33f800e11473169f41a72d4cf1f002c80abe1023704c1c3c996f7ec`).
The 19 dist files matched the reviewed manifest. HEAD, cached upstream,
main, origin/main, annotated and peeled v1.0.0 and backup/pre-email-fix
were unchanged. `git diff --check` passed with line ending warnings only.
Inline Python checked whitespace on the two new files and Git exclusions.
`git diff --cached --exit-code` passed. `git status -sb -uall` showed
20 modified files and two new tests. No changes to authorization, storage
schema, retention, policy, classifiers, dependency pins or frozen reports.
No private research, annotation, sealed evaluation, training, GPU work,
real event or provider access. Research eligibility NO-GO, training
authorization FALSE and independent evaluation access FALSE. Stopped for
acceptance without staging, committing, publishing or starting M23.

### M22-E final acceptance

At abb9784 on develop/v2.0, `git status -sb -uall` and an inline Python
comparison confirmed exactly the authorized 20 modifications and two
new tests. The index was empty. Reviewed bound predicates, UTC boundaries,
legacy response shape, dashboard scope, detail reuse and navigation.
Previous revisits an earlier anchor against current retention. Next uses
the last returned ID. Either can see changed ranks or an expired anchor.
Explicit retry of an expired cursor clears the stack and retains filters.

Fresh root checks with the same isolated settings passed.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_event_history.py -p no:cacheprovider --tb=short
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
git diff --check
```

20 history tests passed in 8.39 s and 43 Vitest checks passed. The new
build matched the full 19-file inventory digest above without repinning.
Launcher verification passed and diagnosis returned HEALTHY. Git reported
line-ending warnings only. Rechecked release files, backups, report blobs,
protected references, 14 ignored history images and 233 prior image hashes.
The reviewed diff and source/test modification times matched the earlier
run, with all implementation and test edits preceding regression. Reused
the 165-test backend and four-workflow browser results, prior double build,
rendered evidence and SQLite measurements. No new captures or timings.
Accepted for the authorized three local commits only. Research remains
NO-GO, training and independent evaluation access remain FALSE.

## M23-B | Unicode and multilingual input handling

### Intake and input contract

Accepted [M23-A assessment](MULTILINGUAL_PLAN.md#m23-a-accepted-assessment)
at f45c1a7fa57f78d323e15b8fbdcab09fba269b44. `git --no-optional-locks status -sb -uall`,
`git rev-parse HEAD`, `git show-ref --dereference` and
`git rev-list --left-right --count 'HEAD...@{u}'` showed clean develop/v2.0
and cached divergence 0/0. No fetch. Release-relative diff of benchmarks
and both model metadata files was empty. Inline Python with -IBS checked
six release sizes and hashes and two distinct model backups against
V2_FOUNDATION. With -B, verified_assets checked 19 console files and a
separate inventory covered all 253 existing PNGs under frontend/.cache.

Compared JS whitespace membership in Node and Python str.isspace() with
the repository interpreter. Preserved the [documented differences](API_SPECIFICATION.md#post-scan).
Shared preflight now measures the outgoing body for each route. Added
localized counters, guidance and shared synthetic vectors. From the root
with npm offline, Python bytecode and Pytest plugin autoload off, ran
`.\.venv\Scripts\python.exe -B -m pytest -q tests/test_input_contract.py -p no:cacheprovider --tb=short`
(24 passed), `npm.cmd --prefix frontend test` (57 passed) and
`npm.cmd --prefix frontend run typecheck` (passed). Browser, launcher and
integrated regression checks follow below.

### Browser checks and build review

Used per-process isolation for all runs. Cleared application key, database,
provider, port, origin and previous capture options. Set npm offline with
update notices and audit disabled. Disabled Python bytecode and Pytest
plugin autoload. Used the existing local interpreter and dependencies.

```powershell
npm.cmd --prefix frontend run build
$env:INPUT_SHOTS='1'
Push-Location frontend
try { node.exe --test e2e/input.test.mjs } finally { Pop-Location }
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
```

The first focused browser run failed because the fixture began its second
composition in Scanner during navigation. Waited for the intercepted
Playground status before composing. The rerun and stronger keyboard focus
check passed. Lint and type checking passed. Vitest passed 57 tests.
The [shared vectors](../tests/input_cases.json) cover 14 groups across
four scan and two generation envelopes each. Both implementations checked
84 combinations against the same counts, size expectations and validity.
Vitest compared all 66 accepted envelopes with mocked fetch bodies. The
18 rejected combinations never called fetch. Pytest checked the parsed
text, hints and consent plus separate legacy and invalid input cases.

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

Compared raw SHA-256 by relative POSIX path after each build with inline
`.\.venv\Scripts\python.exe -IBS -`. An intermediate pair agreed but a
test variable named shadow caused Tailwind to emit an unused utility.
Renamed it to editorShadow and repeated both builds. The final 19-file
inventories matched. SHA-256 of Python's sorted JSON path-to-digest map
was `a8eb1fa3e150fdc32db285d2b74997317e2d8a00a3098345d31cba2278dcd580`.
Reviewed the JS entry, CSS and translations. Reversing only changed
import filenames in memory reproduced the previous HTML and DecisionPie
pins. Updated those five manifest entries per the [launcher procedure](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback).
The other 14 pins matched. console_files verified 19 assets. Static
diagnosis returned HEALTHY with 35 dependency pins and V1 detector
integrity verified. No vault access or live configuration test.

### Acceptance preparation, 2026-12-27–28

With the same offline isolation, ran from the root against the final
build and reviewed manifest.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_input_contract.py tests/test_firewall_output_guard.py tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py tests/test_event_history.py -p no:cacheprovider --tb=short
npm.cmd --prefix frontend run lint
$env:INPUT_SHOTS='1'
npm.cmd --prefix frontend run e2e
git --no-optional-locks diff --check
git --no-optional-locks diff --cached --exit-code
git --no-optional-locks status -suall
```

202 Pytest passed in 78.71 s. Lint passed. All five Playwright workflows
passed in 39.67 s with no skips. Existing integration checks used synthetic
input, temporary state and the frozen local detector. The new input
workflow intercepted API traffic and compared actual scan and generation
body bytes. Verified a simulated 413, one submission per explicit action,
consent reset, preserved editor value, keyboard focus and composing
Ctrl+Enter suppression. Simulated Hindi composition on Scanner and
Bengali on Playground. No physical IME, phone, screen reader or native
translation review. The checks establish no detection accuracy.

Verified English at 1440 px, Hindi at 390 px and Bengali at 320 px in
both Midnight Emerald and Pearl Glass. Sampled desktop counter text in
all three locales. Minimum contrast was 8.16:1 and 6.76:1 respectively.
Reviewed representative composer captures. Twelve ignored PNGs are in
`frontend/.cache/m23-input/` named by route, theme and locale.
All 253 prior PNG paths and SHA-256 hashes in frontend/.cache matched
the intake map (sorted JSON digest
`9386e1df59b32d470cf94ff2baaa49a5a38766c37e0e5e979478694cf605aca1`).

Rechecked all local refs including the peeled release, release diff,
models, backups, reports, root database sizes and modification times,
manifest and production inventory. All matched expected values. Diff
checks passed with line-ending warnings only. Inline Python verified
the expected 14 modified and three new files, whitespace on new files
and ignored captures. Index empty. No real credentials, provider calls,
private research, annotation or sealed records, fitting or GPU work.
Research eligibility NO-GO. Training authorization and independent
evaluation access FALSE. Stopped for owner review without committing
or beginning M23-C.

### M23-B final acceptance, 2026-12-28

At f45c1a7 on develop/v2.0, verified the approved 14 modifications and
three additions, empty index and unchanged protected references. Reviewed
the shared counters, localized guidance, consent reset and exact body
forwarding. Keep U02 deferred and U03 server-authoritative under D89–D90.

Repeated the focused input Pytest command above (24 passed in 3.43 s),
frontend test (57 passed), typecheck, lint and one production build with
the same offline isolation. All passed. The raw inventory matched the
prior two builds and the full digest above. No pins changed at acceptance.
Repeated console_files (19 verified), static diagnose.py (HEALTHY),
release and backup checks, Git diff checks and new-file whitespace
checks. Only Git line-ending warnings. A NUL-delimited git check-ignore
check confirmed all 265 PNGs ignored. The prior 253-file digest matched.

Reused the 202-test backend and five-workflow browser runs above after
checking the unchanged implementation, test inputs, modification times,
local toolchain and production bytes. The focused runs repeated the 84
shared cases. No screenshots regenerated. Composition evidence remains
simulated and multilingual detection unvalidated. Accepted for the two
authorized local commits only. Research remains NO-GO, training and
independent evaluation access FALSE. No push or M23-C authorization.

## M23-C | Language coverage and result interpretation

### Intake, 2026-12-28

Reviewed the roadmap, decisions, prior work, architecture, UI and API
contracts, all console routes and messages. Checked M04's synthetic LR
table against M23-A and the separate M07.2 vocabulary probe. Existing
verdict text already explains the permission, hold and stop boundaries.

`git status --short --branch`, `git rev-parse HEAD`, `git show-ref --dereference`
and `git rev-list --left-right --count 'HEAD...@{u}'` showed clean develop/v2.0
at 9f02fafc43671df1db2bdd5eda342ca6a1bece4f and cached divergence 0/0.
No fetch. `git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. Inline `.\.venv\Scripts\python.exe -IBS -` checked the six
V2_FOUNDATION release sizes and digests, two matching distinct backups,
root SQLite sizes and modification times and 265 prior PNGs. SHA-256 of
Python sorted JSON mapping repo-relative POSIX PNG paths to SHA-256 was
`93521bcbf8c61cd730233078aa8755c81b9d1c55a43934f1176603664719ad4c`.
Launcher console_files verified all 19 baseline assets. Captured ten
before views from this build under ignored `frontend/.cache/m23-c/before/`
with inline Playwright, intercepted responses and the pinned metrics
projection. Result images exclude the editor.

### Presentation and focused checks

Added translated guidance to Scanner, both Playground modes, Laboratory,
Developer Hub and Settings. Shared the V1 historical copy and kept the
model status read, verdicts and score suppression unchanged. No API,
policy, model, storage or provider edits. With npm offline and application
environment overrides cleared, `npm.cmd --prefix frontend test` passed
60 tests including three new static rendering cases. The first
`npm.cmd --prefix frontend run typecheck` and preview production build
(`npm.cmd --prefix frontend run build`) passed. Final inventories below.

Focused browser run from the root with
`Push-Location frontend; try { node.exe --test e2e/coverage.test.mjs } finally { Pop-Location }`
passed. Mocked all API routes for this workflow. Checked keyboard focus,
Enter and Space, unchanged text and hint, three explicit scan bodies,
verdict and risk labels, null coverage, preserved consent, no extra POST
or browser storage and the disclosure on both Playground modes. Checked
expanded Scanner at all five widths in each theme and locale. Desktop
composited disclosure minima were 10.47:1 dark and 6.03:1 light.
`npm.cmd --prefix frontend run lint` passed.

### Final build and regressions

Used the existing .venv, Node v24.22.3 and npm 11.19.1. Cleared inherited
application, provider and earlier screenshot settings per process. Set
npm offline, disabled audit, update notices, Python bytecode and Pytest
plugin autoload. From the repository root ran

```powershell
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
$env:COVERAGE_SHOTS='1'
npm.cmd --prefix frontend run e2e
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_input_contract.py tests/test_firewall_output_guard.py tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py tests/test_event_history.py -p no:cacheprovider --tb=short
```

Both consecutive builds passed. After each build inline Python with
`-IBS -` hashed raw dist bytes by relative POSIX path. Both 19-file maps
were identical. SHA-256 of the sorted JSON map was
`4591e0ec44e432d6d849164c1cd0950e6fbe66046a6e22645dc31586aae59164`.
Reviewed JS and translation changes. Removing the three disclosure
selectors in memory reproduced the old CSS digest. Reversing import
filenames reproduced the old DecisionPie and HTML pins. Updated these
five entries only per [launcher procedure](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback)
before launcher checks. The other 14 matched. console_files verified
19 assets and static diagnostics returned HEALTHY with 35 dependency
pins and V1 detector integrity. No live configuration or vault check.

Six Playwright workflows passed with no skips (46.15 s), including the
Windows launcher, isolated console, history, readiness, input and language
guidance. Pytest passed 202 tests (56.70 s). Existing integrations used
temporary state and the local frozen detector. Provider paths used
disabled configuration or test doubles. The new verdict workflow used
only intercepted replies. No external provider or real credentials.
These checks measure behavior and presentation only.

### Browser evidence

Inline `node.exe --input-type=module -` from frontend used Playwright
Chrome, Vite preview on 127.0.0.1 and intercepted API calls. Laboratory
used the existing pinned projection from
`.\.venv\Scripts\python.exe -B -c "from backend.app.services.metrics import metrics; print(metrics().model_dump_json())"`
at the root. Checked document width on each changed page at 1440, 1280,
768, 390 and 320 CSS pixels, all three locales and both themes with
reduced motion. No horizontal page overflow observed. Reviewed selected
ready, unknown, unavailable, decision, language and report images.

Sampled desktop foreground against rendered backgrounds using
[contrast.mjs](../frontend/e2e/contrast.mjs). Minimum observed ratios
rounded to two decimals

| Text or control | Midnight Emerald | Pearl Glass |
| --- | ---: | ---: |
| Expanded disclosure | 10.47 | 6.03 |
| Scanner summary and hints | 9.68 | 7.27 |
| Matched-feature explanation | 6.96 | 6.61 |
| Playground summary | 16.07 | 9.83 |
| Laboratory notice and history | 9.90 | 7.42 |
| Developer guidance | 10.00 | 7.26 |
| Settings guidance | 10.22 | 7.34 |
| Scanner focus outline | 8.77 | 5.11 |
| Scanner globe / chevron | 8.95 / 16.59 | 5.21 / 10.64 |

The last two rows use a separate English 1440 px pixel sample of the
painted focus edge against adjacent pixels and computed icon strokes
against their composited backgrounds with icons hidden. Samples exceed
4.5:1 for text and 3:1 for controls. No accessibility certification,
physical device, native translation or screen reader review.

Local evidence is under ignored `frontend/.cache/m23-c/`. Ten matched
before/after views cover ready, unknown, unavailable, ALLOW, REVIEW,
BLOCK, Playground, Laboratory, Developer Hub and Settings. Seven more
after views cover the matched-feature explanation and six expanded
disclosures. Only the latter six are generated by COVERAGE_SHOTS.
Screenshots contain synthetic or historical UI only.

### Acceptance preparation

Repeated the intake reference, release, backup, database metadata and
screenshot checks. All local refs including peeled v1.0.0 matched.
All 265 prior PNG names and hashes matched. Inline Python checked
`git check-ignore -z --stdin` for all 292 PNGs, matched the ten paired
filenames and checked whitespace on the three new files. The final
inventory still matched both builds and all 19 launcher assets verified.
`git diff --check` passed with line-ending warnings only.
`git diff --cached --exit-code` was empty. `git status --short --branch -uall`
listed 12 modifications and three additions for owner review.

No dependencies, enforcement, authorization, schema, retention, history
pagination or provider behavior changed. U02 and U03 remain deferred.
No training, accuracy experiment, GPU work, private research, annotation
or sealed evaluation access. Research eligibility NO-GO. Training and
independent evaluation access FALSE. Stopped before commits, publication
or later missions.

### M23-C final acceptance, 2026-12-28

Verified develop/v2.0 at 9f02fafc43671df1db2bdd5eda342ca6a1bece4f,
cached divergence 0/0, empty index and the approved 12 modifications
and three additions. Reviewed the diff against M04, M05 and M07.2.
V1 observations require a matching version. Missing or other versions
retain general cautions. Display locale, hints, input compatibility and
readiness provide no evidence of independently validated detection.
Verdicts, score suppression, theme tokens and request and storage shapes
remain unchanged. No material defect found.

Fresh with the offline isolation above, ran `git diff --check` (only
line-ending warnings), `npm.cmd --prefix frontend test` (60 passed),
`npm.cmd --prefix frontend run typecheck`, `npm.cmd --prefix frontend run lint`
and `npm.cmd --prefix frontend run build` (passed). Repeated the focused
`node.exe --test e2e/coverage.test.mjs` from frontend with capture flags
cleared (one passed), console_files (19 verified) and diagnose.py with
-IBS (HEALTHY). Prebuild and fresh raw inventories matched the two
previous builds and the 4591e0ec digest above. No repinning.

Reused the 202 backend tests and six browser workflows above after
checking the diff, source and test timestamps against the prior build,
unchanged dependency manifests and consistent Node, npm, Python and
build versions. The focused run overlaps the six. Rechecked protected
refs, release hashes, backups and root SQLite file metadata against intake.
All 292 PNGs remained ignored and unchanged during acceptance. The
historical 265-file digest matched. The other 27 had no earlier recorded
digest. Using the same sorted JSON method, acceptance intake and post-test
SHA-256 matched for those 27
(`d6c99420987dcb2fe20c2084e5fea96ef9fc8bcca43dfe5a4f373b0853158d42`)
and all 292
(`9564a3ef95c6117ee61c47d48d66b5ddda02562b844b78d60cc8b2c113c2353f`).
No captures regenerated. Accepted for two local commits only. Research
remains NO-GO, training and independent evaluation access FALSE.

## M23-D | Multilingual product compatibility

### Intake and coverage review, 2026-12-28

`git status -sb -uall`, `git rev-parse HEAD`, `git diff --cached --exit-code`,
`git show-ref --dereference` and `git rev-list --left-right --count 'HEAD...@{u}'`
confirmed clean develop/v2.0 at 784cd199180bcd45472c2079abdf6e483146fa60
and cached divergence 0/0. No fetch. The v1.0.0 diff for benchmarks and
both metadata files was empty. Repeated the M23-C inventory checks with
inline Python. Six frozen release files, two distinct recovery copies,
19 verified assets, the raw dist inventory and the 265, 27 and 292 PNG
digests matched. All PNGs passed `git check-ignore -z --stdin`.

Reviewed the shared vectors, input and coverage tests, readiness, locale
catalog and result code. Keep the existing 14 input groups. Target the
inclusive HTTP byte boundary, deliberate recovery after 413 and rendered
localization across changes of locale. Preserve existing contrast,
readiness and privacy checks. No production edits planned.

### HTTP boundary and local checks

From the root with the existing interpreter, cleared application and
provider overrides, disabled bytecode and Pytest plugin autoload, set
npm offline with audit and update notices off and cleared screenshot
flags including CHECK_LAYOUT. Ran

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_input_contract.py tests/test_firewall_output_guard.py tests/test_diagnostics.py tests/test_launcher.py tests/test_backend.py tests/test_auth.py tests/test_sessions.py tests/test_pairing.py tests/test_generation.py tests/test_event_history.py -p no:cacheprovider --tb=short
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

203 Pytest passed in 28.89 s, including one new test in test_backend.py.
A valid 4,096-code-point body padded with JSON whitespace outside the
string reached a mocked inspection exactly once at 65,536 bytes. The
intentional detector-unavailable response (503) marked arrival there.
The same body with one more byte received 413 without inspection. No
events were saved. This isolates HTTP size from the editor's compact
serialization. The existing lower configured limit test remains in place.
60 Vitest passed. Type checking and lint passed. Static diagnosis was
HEALTHY with 35 dependency pins and 19 production assets verified.

### Browser compatibility

`npm.cmd --prefix frontend run e2e` passed six workflows in 40.96 s
with no skips. This includes the four extended workflows, existing
readiness checks and Windows launcher. Count each once. See the
[compatibility matrix](MULTILINGUAL_PLAN.md#m23-d-product-compatibility-matrix).
The input and coverage workflows intercepted API requests. The integrated
console and launcher used isolated state and the frozen V1 detector.
No external provider, real credential or research data was used.

Checked both themes, three locales, keyboard focus and submission,
reduced motion and disclosure reflow at 320, 390, 768, 1280 and 1440 px.
The additional result checks use 390 px Hindi and 320 px Bengali. Sampled
desktop contrast minima in Midnight Emerald and Pearl Glass were
10.47:1 and 6.03:1 for the disclosure, 8.16:1 and 6.76:1 for counters.
Other visual measurements remain the M23-C samples on identical assets.
No new screenshot files were needed for the request or text assertions.
No physical IME, assistive technology or native language certification.

Reused the accepted production build. No production code, visual tokens,
dependencies or manifest entries changed. Verified with

```powershell
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
```

No rebuild or repinning. The raw 19-file digest remains
`4591e0ec44e432d6d849164c1cd0950e6fbe66046a6e22645dc31586aae59164`.

### M23-D acceptance preparation

After regression, repeated the intake checks. All local refs, frozen
files, recovery copies, historical reports, root SQLite sizes and mtimes,
production assets and screenshot inventories matched. All 292 PNGs remain
ignored with the M23-C acceptance digest. `git diff --check` passed with
line-ending warnings only. `git status -sb -uall` showed five test files
and two documentation files. Index empty. No production defect observed.

No changes to requests, storage, retention, auth, sessions, event queries,
consent, model processing, policy or enforcement. U02 and U03 remain
deferred. No training or effectiveness evaluation. Research eligibility
NO-GO. Training authorization and independent evaluation access FALSE.
Stopped for owner review without committing or beginning M23-E.

### M23-D final acceptance, 2026-12-28

Confirmed develop/v2.0 at 784cd199180bcd45472c2079abdf6e483146fa60,
empty index and exactly seven approved modifications. Reviewed the
matrix and regression diff. Per-route POST counts check for replay
before and after deliberate keyboard resubmission. Original editor
content and consent reset checks remain. The retry compares exact
bytes. Localized verdicts, accessible names, score suppression and
rendered dashboard and history substitutions have explicit assertions.

Fresh with the same offline isolation

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q tests/test_backend.py::test_unicode_body_at_default_byte_limit -p no:cacheprovider --tb=short
.\.venv\Scripts\python.exe -IBS .\diagnose.py
git diff --check
```

One passed in 4.57 s. Exactly 65,536 bytes reached mocked inspection
once and 65,537 returned 413 before inspection. Static diagnosis HEALTHY
with 35 runtime pins. Whitespace passed with line-ending warnings only.
Repeated console_files and intake checks. All 19 assets, raw inventory,
292 ignored PNG hashes, six release files, both backups, historical
reports, SQLite file metadata and local refs matched. No rebuild,
repinning or screenshot regeneration.

Reviewed source and test timestamps, unchanged production inputs and
manifests, installed frontend versions, Python 3.12.10, Node 24.22.3
and npm 11.19.1. Reused the full results above including TypeScript
and lint. The focused repeat is included in the 203 backend tests.
With 60 frontend tests and six browser workflows the total remains 269.
All compatibility and scientific limitations stand. Accepted for two
local commits only. No publication or later mission authorized.

## M23-E integration closure

### Intake and evidence provenance

On 2026-12-28, `git status -sb -uall`, `git rev-parse HEAD '@{u}'`,
`git diff --cached --exit-code` and `git rev-list --left-right --count 'HEAD...@{u}'`
confirmed clean develop/v2.0, empty index and cached divergence 0/0 at
35d0f52f66707710492106c9ea0a112672a63b20. No fetch.

| Phase | Product outcome | Evidence |
| --- | --- | --- |
| M23-A | Separated UI, input and detector support. Identified U01–U07. | [Assessment](MULTILINGUAL_PLAN.md#m23-a-accepted-assessment) at f45c1a7, recorded in 9f02faf. |
| M23-B | Counted original code points and complete serialized request bytes in both editors. | 0be2467 and [acceptance](#m23-b-final-acceptance-2026-12-28) in 9f02faf. |
| M23-C | Scoped historical evidence to V1 and localized capability and result explanations. | acd8f4a and [acceptance](#m23-c-final-acceptance-2026-12-28) in 784cd19. |
| M23-D | Verified the inclusive byte limit, explicit recovery, translated verdicts and placeholders. | b6acf36 and [acceptance](#m23-d-final-acceptance-2026-12-28) in 35d0f52. |
| M23-E | Reviewed integration and consolidated [capabilities and open work](MULTILINGUAL_PLAN.md#m23-e-capability-boundaries). | Documentation and integrity review at the baseline above. |

### Integration findings

Reviewed both [editors and their shared counters](FRONTEND.md#m23-b-input-counters)
against the [scan](API_SPECIFICATION.md#post-scan) and
[generation](API_SPECIFICATION.md#m08-protected-generation) contracts.
The measured string is the submitted JSON body. Scanner uses the selected
optional hint. Playground sends effective one-use consent without a hint.
A 413 preserves the editor. Editing and switching locale do not replay the
POST. Another submission requires explicit action and renewed consent for
external processing. The comparison remains a fixed local demonstration.

The [disclosure](FRONTEND.md#m23-c-interpreting-language-coverage) and
Laboratory keep V1 history separate from readiness and individual results.
Developer Hub and Settings distinguish the three interface locales from
input language. ALLOW grants no rights or safety guarantee, REVIEW holds
and BLOCK stops. Zero or unknown feature coverage hides the score.
Inspection failure supplies no verdict. No integration defect found in
the reviewed scope. No changes to authorization, readiness, retention,
event fields or either theme. No language inference or new content storage.

### Closure checks

**Reused M23-D evidence.** 203 backend tests, 60 frontend unit tests and
six Playwright workflows passed (269 total), plus TypeScript and ESLint.
The browser evidence includes Midnight Emerald and Pearl Glass. The
earlier phase results overlap this total. No suites or builds repeated.
The diff from b6acf36 to HEAD contained only documentation. The working
changes are also documentation only. Confirmed Node 24.22.3, npm 11.19.1,
Python 3.12.10, installed direct frontend versions and unchanged manifests.

**Fresh offline checks.** Ran from the root with application and provider
overrides cleared and npm offline.

```powershell
git show-ref --dereference
git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json
git diff --exit-code b6acf36 HEAD -- . ':(exclude)docs'
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

Both diffs were empty. The launcher verified 19 assets. Static diagnostics
returned HEALTHY with 35 runtime pins. Inline Python repeated the
[release inventory](V2_FOUNDATION.md#recovery-inventory) and M23-D
sorted JSON digest checks. Six release files, two distinct recovery
copies and root SQLite sizes and modification times matched. The only
ref movements since M23-D intake were develop/v2.0 and its cached upstream
to the expected baseline. All 292 PNGs passed `git check-ignore -z --stdin`.
No rebuild, repinning or screenshot generation.

| Unchanged inventory | SHA-256 |
| --- | --- |
| Raw production files | `4591e0ec44e432d6d849164c1cd0950e6fbe66046a6e22645dc31586aae59164` |
| Previous screenshots | `9564a3ef95c6117ee61c47d48d66b5ddda02562b844b78d60cc8b2c113c2353f` |

Checked 92 local Markdown links including 44 heading anchors in README,
the roadmap, the multilingual plan and the M23 progress entries. All
resolved. Verified all seven cited revisions with `git merge-base --is-ancestor`.
`git diff --check` passed with line-ending warnings only. The index
remained empty. Changes are confined to README and the three documents
named above.

### M23-E final acceptance

**SK AQIB accepted and closed M23 product engineering for the V1 console.**
The final review covered exactly four documentation changes at 35d0f52.
It confirmed that Unicode input and interface localization are separate
from historical classifier observations and independent validation.
Repeated the local link, whitespace, protected reference, release and
recovery checks. The 19 production assets and 292 ignored screenshots
matched the digests above. Reused the 269 M23-D checks without rerunning
suites, rebuilding assets or regenerating screenshots.

The scientific exit remains open. U02 and U03, physical IME and device
checks, assistive technology and native linguistic review remain pending.
No language has independent detection validation. No accuracy improvement
is claimed. Research eligibility NO-GO. Training authorization and
independent evaluation access FALSE. Authorization covers one local
documentation commit only. M24 has not started.

## M24-A document context assessment

SK AQIB accepted the read-only [assessment](DOCUMENT_CONTEXT.md#m24-a-accepted-assessment)
at `90da722`. It found document-aware single-source engine rules and a
user-input-only HTTP scanner. It proposed requirements for provenance,
permissions, complete inspection, attribution, privacy and consent.
The working tree stayed clean. No implementation or test suite ran in A.
This record was added during B with owner authorization.

## M24-B synthetic document context contracts

### Intake and implementation, 2026-12-28

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed clean develop/v2.0 at `90da722198dd11dc0c7689c74c06835d13161989`,
empty index and cached origin/develop/v2.0 divergence 0/0. No fetch.

Added [offline records](../scripts/synthetic_context.py), an
[invented museum fixture and Pytest cases](../tests/test_synthetic_context.py)
and the [contract and plan](DOCUMENT_CONTEXT.md). The records check
identity, type, shape and size. No runtime integration or access decisions.

### Focused checks

From the repository root with Python 3.12.10 and Pytest 9.2.0

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py tests/test_input_contract.py --tb=short
```

The initial run with `-q` passed 63 cases. Isolated identity and count
boundary assertions and added empty inventory coverage. The final run
passed **40 contract cases and 24 existing V1 input cases**, 64 total.
The runs overlap. No model deserialization, application startup or network
service was required. These results cover representations and existing
input validation only.

### M24-B verification for owner review

`rg -n 'synthetic_context|ContextFixture|UntrustedPassage|PassagePermission|DocumentPermission' backend launcher frontend/src aegis.py diagnose.py ml -g '*.py' -g '*.ts' -g '*.tsx'`
found no production references. Reviewed the import allowlist, module and
seven changed paths. No runtime connection, persistence or external calls
were added. Only the test source contains invented passage examples.

`git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. `git --no-optional-locks show-ref --dereference` matched intake.
Inline `.\.venv\Scripts\python.exe -IBS -` compared the six V1 sizes and
digests to the recovery inventory and verified two distinct backup files by
hash without deserialization. The 19 dist assets and all 292 ignored PNGs
matched intake and the M23-E digests above using sorted JSON mappings with
dist-relative asset paths and repository-relative PNG paths. A cache-relative
PNG mapping also matched intake. `git check-ignore -z --stdin` confirmed
all PNG exclusions. Root SQLite sizes and modification times matched.

Inline Python verified all 28 M24 links including 19 heading anchors,
the exact file inventory and whitespace on all seven paths. `git diff --check`
passed. `git diff --no-index --check -- /dev/null <path>` on each new file
returned 1 for differing files without whitespace findings. Git reported
LF to CRLF warnings only. Index empty. No new dependencies, frontend build,
browser suites, launcher startup, full backend suite or research runs.
Previous suite counts are historical and excluded from the 64 fresh cases.

### M24-B final acceptance

SK AQIB accepted the implementation for focused verification and exactly
two local commits. Intake confirmed the same branch and HEAD, an empty
index and only the two Python and five documentation paths. Reviewed the
complete module, tests and documentation against D93 and D94. Exact nested
types, immutable collections, revision checks, inclusive limits and original
Unicode agree with the contract. Generated representations omit passage
text and validation messages are fixed. Missing source, unknown permission
and declared completeness supply no authority or inspection evidence.
The production reference search again returned no matches.

Reran the focused Pytest command above. **40 contract and 24 input cases
passed in 3.26 seconds**, 64 fresh cases. Repeated the V1 diff, reference
and inventory checks above. Six V1 files, two separate recovery copies,
historical benchmarks, both metadata files, 19 production assets and 292
ignored screenshots matched. The repository-relative screenshot digest
and dist-relative production digest matched M23-E. Root database sizes
and modification times matched without reading contents. No model loading,
rebuild, screenshot capture, full suite or external service.

Verified the 28 M24 links and 19 anchors and reviewed tracked and new-file
whitespace. Only local commits are authorized. No push or M24-C work.
Research eligibility NO-GO. Training authorization and independent
evaluation access FALSE.

## M24-C synthetic permissions and attribution

### Preflight, 2026-12-29

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`
and `git rev-parse HEAD '@{upstream}'` showed clean develop/v2.0 at
`e674d48e5bfeadf574f8e787b31628a6bd2bdd2b`, cached upstream +0/-0.
`git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
was empty. No fetch. Reviewed M24-A/B, D93–D94, the contracts and their
tests. `.\.venv\Scripts\python.exe -VV` confirmed Python 3.12.10.
The first documentation search used unsupported PowerShell brace syntax.
Reran it with explicit paths before editing. No baseline discrepancy.

### Implementation and checks

Added the [offline evaluator](../scripts/synthetic_permissions.py) and
[fictional tests](../tests/test_synthetic_permissions.py) under
[D95–D96](DECISIONS.md#m24-c-2026-12-29). The [semantics and limits](DOCUMENT_CONTEXT.md#m24-c-reference-evaluator)
preserve M24-B constructor checks and use exact references. Source
agreement within one snapshot cannot authenticate its declarations.

From the repository root with Pytest 9.2.0, ran the context command
before edits, then the evaluator, context and V1 input commands after
implementation.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_permissions.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_input_contract.py --tb=short
```

| Run | Passed | Failed | Pytest duration |
| --- | ---: | ---: | ---: |
| M24-B preflight | 40 | 0 | 0.18 s |
| M24-C evaluator | 24 | 0 | 0.05 s |
| M24-B regression | 40 | 0 | 0.05 s |
| V1 input regression | 24 | 0 | 7.84 s |

**88 post-implementation cases passed.** The baseline run overlaps.
These tests cover the synthetic policy and input contracts only. They
supply no evidence of real authorization, detection or retrieval safety.

### Boundary verification

`rg -n 'synthetic_permissions|synthetic_context|ContextFixture|matches_attribution|UntrustedPassage|PassagePermission|DocumentPermission' backend launcher frontend/src aegis.py diagnose.py ml -g '*.py' -g '*.ts' -g '*.tsx'`
returned no matches. `git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. Inline `.\.venv\Scripts\python.exe -IBS -` compared intake and final
fingerprints. Six [release files](V2_FOUNDATION.md#recovery-inventory)
and two distinct recovery copies matched size and SHA-256 pins by streaming
bytes only. The 19 dist assets and 292 cached PNGs matched the M23-E
digests. Git refs matched via `git show-ref --dereference`.

| Unchanged inventory | SHA-256 of sorted JSON mapping |
| --- | --- |
| 119 tracked production, model, benchmark, ML and contract paths, by SHA-256 | `04a97b0517a42f80364fdc88ee3c728a06e7ab2e68cf73e002cb162d35a8f1a3` |
| Training plan, M17 lock and two dataset metadata JSON files, by SHA-256 | `fa67edd409ba6c56df553a2d2785324eab7d260cef0b37f1fdf0da9acde2f5f5` |
| Three root SQLite files, by size and modification time in ns only | `2c68410d59302e93b9eba43cc464205852441cb2ea13a055757e68aff4293ce9` |
| Ten files under datasets, by size and modification time in ns only | `b419be429b8743a8e0840abc1a30610a376078f618e791f712a5e8177110add5` |

Inline Python verified 39 local M24 links including 26 heading anchors.
`git diff --check` and `git diff --no-index --check -- /dev/null <path>`
for both new files found no whitespace defects. New files differ from
the empty input (exit 1). Git warned about LF to CRLF conversion. No
database contents, private research workspace or credentials inspected.
No installs, model loading, research runs, full application suite, frontend
build, browser tests, providers or external services. The training plan's
`authorized` flag remains false. Research eligibility NO-GO. Training authorization and
independent evaluation access FALSE.

### M24-C final acceptance

SK AQIB accepted M24-C and confirmed the push. The evaluator and tests
are in `e3bdfd47e2b78d0122c1e85a1c0427d9e0420692` and documentation in
`de87623481c8a0b9d3c552bda755e83ea6af29da`. The prior acceptance review
passed 24 evaluator, 40 contract and 24 input cases. These historical
results are excluded from the M24-D counts below.

## M24-D synthetic inspection evidence

### Intake and implementation, 2026-12-29

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed clean develop/v2.0 at the accepted `de87623` above with an empty
index and cached divergence 0/0. `git log -4 --format='%H %s'` confirmed the
M24-B and C commits. No network check. Python 3.12.10 in the existing
virtual environment and Pytest 9.2.0.

Reviewed D93–D96, contracts and tests. M24-B declares inventory completeness
and M24-C supplies ordered eligible references. Neither declares inspection.
Added the [validator](../scripts/synthetic_inspection.py) and [tests](../tests/test_synthetic_inspection.py)
under [D97–D98](DECISIONS.md#m24-d-2026-12-29). The [outcomes](DOCUMENT_CONTEXT.md#m24-d-synthetic-inspection-evidence)
cover structural consistency only. No detector or real assembly runs.

### Pytest evidence

Ran the combined baseline before edits and each module separately after
implementation from the repository root.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py tests/test_synthetic_permissions.py tests/test_input_contract.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_inspection.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_permissions.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_input_contract.py --tb=short
```

| Suite | Passed | Failed | Pytest duration |
| --- | ---: | ---: | ---: |
| Preflight M24-B, M24-C and V1 | 88 | 0 | 4.56 s |
| M24-D synthetic inspection | 37 | 0 | 0.06 s |
| M24-B synthetic context | 40 | 0 | 0.05 s |
| M24-C permissions | 24 | 0 | 0.04 s |
| V1 input contract | 24 | 0 | 1.05 s |

**125 post-implementation cases passed** in 1.20 s summed Pytest time.
The preflight cases overlap. The new cases cover invalid and missing
evidence, unknowns, eligibility changes, ordering, limits, privacy,
immutability and isolated imports. No effectiveness claims follow.

### Scope and integrity

`rg -n 'synthetic_inspection|PassageInspection|ContextInspection|synthetic_permissions|synthetic_context|ContextFixture|matches_attribution|UntrustedPassage|PassagePermission|DocumentPermission' backend launcher frontend/src aegis.py diagnose.py ml -g '*.py' -g '*.ts' -g '*.tsx'`
returned no matches. `git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. Repeated the M24-C fingerprint procedure above with inline
`.\.venv\Scripts\python.exe -IBS -`. All six release pins, two separate
recovery copies, 19 dist files, 292 screenshots and the four inventory
digests in the M24-C table matched. Database and dataset inventories
used only sizes and modification times. No database contents read.
The four accepted B/C modules and tests matched their implementation
commits and the intake SHA-256 of the sorted JSON path-to-digest map,
`3103fb454758ad10641ab9db4c5e9b549fc91c2efbe723eb4ed6e91fcd19b6c1`.
Local refs matched intake via `git show-ref --dereference`.

Inline Python verified 49 M24 links including 32 heading anchors.
`git diff --check` and `git diff --no-index --check -- /dev/null <path>`
found no whitespace defects on the five documents and two new Python
files. The new files returned 1 for differences. Git reported LF to
CRLF warnings only. The index remained empty.

No installations, frontend build, browser or full application suites,
model loading, scientific runs, providers, live sources or private
research workspace access. Research eligibility NO-GO. The training
plan's `authorized` flag and independent evaluation authorization remain
false.

### M24-D final acceptance

SK AQIB accepted M24-D and reported the push. The implementation and
tests are in `9a91d27931884512f252d15ac99024b0cfcb7c56` and the documentation
in `b36f078a6e8458a422eec301d24f85a4f61e098d`. The M24-D acceptance review
passed 125 cases. Its results are separate from the M24-E runs below.

## M24-E privacy and compatibility

### Intake and scope, 2026-12-29

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed clean develop/v2.0, empty index and cached divergence 0/0
at the full M24-D documentation hash above. `git log -2 --format='%H %P %s' --name-status`
confirmed both commits and their paths. No fetch or remote verification.

Reviewed D93–D98 and the accepted modules and tests. Added only
[compatibility tests](../tests/test_synthetic_context_compatibility.py)
and documentation. [D99](DECISIONS.md#m24-e-2026-12-29) records the
test boundary. The [capability matrix](DOCUMENT_CONTEXT.md#m24-e-capability-matrix)
describes limitations. Fictional text remains in the fixture, including
excluded passages. Results expose only eligible metadata and counts or a
structural outcome. The tests observed no stdout, stderr, log records or
calls to guarded file, SQLite and socket entry points during composition.

### Executed checks

PowerShell from the repository root with Python 3.12.10 and Pytest 9.2.0.
The combined command ran before edits. The remaining suites ran separately.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py tests/test_synthetic_permissions.py tests/test_synthetic_inspection.py tests/test_input_contract.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context_compatibility.py --tb=short
.\.venv\Scripts\python.exe -IBS .\diagnose.py
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_context.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_permissions.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_inspection.py --tb=short
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_input_contract.py --tb=short
```

| Suite | Passed | Failed | Skipped | Pytest time |
| --- | ---: | ---: | ---: | ---: |
| Preflight B–D and V1, overlapping | 125 | 0 | 0 | 1.51 s |
| M24-E compatibility | 16 | 0 | 0 | 0.14 s |
| M24-B contracts | 40 | 0 | 0 | 0.05 s |
| M24-C permissions | 24 | 0 | 0 | 0.05 s |
| M24-D declarations | 37 | 0 | 0 | 0.06 s |
| V1 input contract | 24 | 0 | 0 | 1.06 s |
| **Unique final cases** | **141** | **0** | **0** | **1.36 s summed** |

No Pytest warnings. Static diagnosis returned HEALTHY (exit 0), nine
runtime passes including 35 pins, 19 assets and frozen detector bytes.
Gemini and build tools were NOT_REQUIRED. No credential inspection,
database startup or writes, model loading, application launch or provider
access. Static checks cannot establish runtime readiness.

### Integrity and limits

`rg -n 'synthetic_inspection|PassageInspection|ContextInspection|synthetic_permissions|synthetic_context|ContextFixture|matches_attribution|UntrustedPassage|PassagePermission|DocumentPermission' backend launcher frontend/src aegis.py diagnose.py ml -g '*.py' -g '*.ts' -g '*.tsx'`
found no production matches. The existing import tests passed.
`git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. Inline `.\.venv\Scripts\python.exe -IBS -` repeated the M24-C and
D fingerprint checks. All six release pins, two independent backups,
19 compiled assets, 292 screenshots, 119 tracked paths and four research
configuration files matched. Only sizes and modification times were used
for the three SQLite files and ten dataset inventory entries. No private
database contents were read. `git show-ref --dereference` matched intake.

The six accepted modules and tests matched `git cat-file blob` bytes from
`a3f3fca`, `e3bdfd4` and `9a91d27`. SHA-256 of the sorted JSON map of
repository-relative POSIX paths to file digests was unchanged at
`b4b7655a4b73da5e9d05bde407e0f6820f4ea6fcaac9a7c9e1c184023e3bfb06`.

Inline Python resolved 56 local M24 links including 37 heading anchors.
`git diff --check` and `git diff --no-index --check -- /dev/null tests/test_synthetic_context_compatibility.py`
found no whitespace defects. The new file comparison returned 1 for a
difference. Git emitted only LF to CRLF warnings. The index stayed empty.

No dependency changes, browser or full backend suites, live retrieval,
detector runs or scientific evaluations. Research eligibility NO-GO.
Training authorization and independent evaluation authorization FALSE.
SK AQIB accepted M24-E and closed M24 offline synthetic engineering after
141 fresh test passes and a HEALTHY static check. Production readiness
and scientific validation remain open. No push or M25 work.

## M25-A accepted assessment

SK AQIB accepted the read-only [trust boundary assessment](AGENT_SECURITY.md#m25-a-accepted-assessment)
at `47873c3294ea901e915b0bd3d1db4d451a3a7bec`. V1 policy, M16 sign-in
and M24 structural evidence establish no agent execution capability.
The assessment ran 141 passing regressions and a HEALTHY static diagnostic.
Those earlier cases are excluded from the fresh M25-B counts below.

## M25-B offline action contracts

### Intake and scope, 2026-12-29

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed clean develop/v2.0 at the M25-A baseline above, empty index
and cached origin/develop/v2.0 divergence 0/0. No fetch. The existing
virtual environment reported Windows Python 3.12.10.

Added [three offline records](../scripts/synthetic_actions.py) and
[structural tests](../tests/test_synthetic_actions.py). The [contract](AGENT_SECURITY.md#m25-b-implemented-contracts)
and [D100–D101](DECISIONS.md#m25-a-and-m25-b-2026-12-29) explain the limits.
No permission decisions, approval transitions, budget consumption or
production integration. M25-B is eligible for owner review. Acceptance
and [later work](AGENT_SECURITY.md#proposed-follow-up) remain pending.

### Fresh M25-B checks

PowerShell from the repository root with Pytest 9.2.0. Ran the focused
suite separately, then the five existing suites and static diagnostic.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_actions.py --tb=short
foreach ($suite in 'synthetic_context','synthetic_permissions','synthetic_inspection','synthetic_context_compatibility','input_contract') {
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider "tests/test_$suite.py" --tb=short
    $code = $LASTEXITCODE
    $timer.Stop()
    Write-Output "$suite exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
    if ($code -ne 0) { exit $code }
}
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -IBS .\diagnose.py
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "diagnose exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

| Suite | Passed | Failed | Skipped | Pytest time | Process time |
| --- | ---: | ---: | ---: | ---: | ---: |
| M25-B actions | 72 | 0 | 0 | 0.20 s | 956 ms |
| M24-B context | 40 | 0 | 0 | 0.17 s | 950 ms |
| M24-C permissions | 24 | 0 | 0 | 0.15 s | 900 ms |
| M24-D inspection | 37 | 0 | 0 | 0.19 s | 951 ms |
| M24-E compatibility | 16 | 0 | 0 | 0.17 s | 984 ms |
| V1 input | 24 | 0 | 0 | 3.21 s | 4,446 ms |
| **Unique cases** | **213** | **0** | **0** | **4.09 s summed** | **9,187 ms summed** |

All six exits were 0 with no Pytest warnings. The 141 existing cases
account for 3.89 s of Pytest time. Process times include startup and
were measured with the same stopwatch approach for the focused suite.
The diagnostic returned HEALTHY in 443 ms, exit 0. Nine runtime checks
passed, including 35 pins, 19 assets and frozen detector bytes. Gemini
and build tools were NOT_REQUIRED. No model loading, credential inspection,
storage writes or runtime readiness verification.

### M25-B integrity and limits

`rg -n 'synthetic_actions|ActionFixture|ActionProposal|READ_SAMPLE_NOTE|PROPOSE_MOCK_RECORD_EDIT|ApprovalRequirement|MockLabel|NoteSection' backend launcher frontend/src aegis.py diagnose.py ml`
returned no matches (exit 1). Import checks, captured output, log records
and selected I/O guards cover only the exercised paths.

The site-disabled import below exited 0 with no output.

```powershell
.\.venv\Scripts\python.exe -IBS -c "import sys; sys.path.insert(0, '.'); from scripts import synthetic_actions; assert all(m.split('.')[0] in sys.stdlib_module_names or m in ('__main__', 'scripts', 'scripts.synthetic_actions') for m in sys.modules)"
```

`git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json`
was empty. Inline `.\.venv\Scripts\python.exe -IBS -` repeated the
[M24 inventory checks](#boundary-verification) and compared sorted JSON
maps of POSIX paths to SHA-256 digests. The six V1 files, two separate
backups, 19 compiled assets, 292 screenshots, 119 protected tracked paths
and four research configuration files matched intake. The seven accepted
M24 files matched their Git blobs at `a3f3fca`, `e3bdfd4`, `9a91d27`
and `c684027`. Their aggregate SHA-256 remained
`9641556636e80f6d22525ba8bca4d4db8e19cc41e4334d4460126930e8e1b6c9`.

Only file sizes and nanosecond modification times were compared for
three SQLite files, ten dataset inventory entries and 12,594 virtual
environment files. Those inventories and `git show-ref --dereference`
matched intake. No database contents read.

Inline Python resolved 29 local M25 links including 21 heading references.
`git --no-optional-locks diff --check` exited 0. Each of the three new
files passed `git diff --no-index --check -- /dev/null <path>` with exit 1
for a difference and no whitespace defects. Git warned about LF to CRLF
conversion. Four tracked documents changed and three new files remained
untracked. The index stayed empty.

No dependency changes, browser or full backend suites, provider access,
training or scientific evaluation. Research eligibility NO-GO. Training
and independent evaluation authorization FALSE. No commit, push or M25-C work.

## M25-B final acceptance

SK AQIB accepted the bounded synthetic contracts. Implementation and tests
are in `5fe8170e77ba9534c9dded297e4f968e6be11e96` and the documentation is
in `2eef30b6760a58227bdb7b392eb3580c974516ba`. The separate acceptance
review passed 213 cases and a HEALTHY static check. Its counts are excluded
from the M25-C results.

## M25-C synthetic approval consistency

### Intake and design, 2026-12-29

`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed a clean develop/v2.0 and empty index at the full documentation
commit above. Cached divergence was 0/0. No fetch. Reviewed the two
accepted commits with `git log -2 --format='%H %P %s' --name-status`.

Added a [pure comparison](../scripts/synthetic_approval.py) and
[fictional tests](../tests/test_synthetic_approval.py). The [outcome table](AGENT_SECURITY.md#m25-c-declaration-consistency)
and [D102–D103](DECISIONS.md#m25-c-2026-12-29) define precedence. M25-B
rejects individual omissions. Only an entire fixture or an expected policy
revision can be absent at this boundary. A match cannot establish who made
a declaration or whether it remains applicable. No execution or approval
processing. M25-C is eligible for owner review. [M25-D and E](AGENT_SECURITY.md#proposed-follow-up)
remain proposed.

### Fresh M25-C checks

PowerShell from the repository root, Windows Python 3.12.10 and Pytest
9.2.0. Ran the focused suite in one process, then the regressions and
diagnostic in a separate PowerShell invocation.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_approval.py --tb=short
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "synthetic_approval exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
foreach ($suite in 'synthetic_actions','synthetic_context','synthetic_permissions','synthetic_inspection','synthetic_context_compatibility','input_contract') {
    $timer = [System.Diagnostics.Stopwatch]::StartNew()
    .\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider "tests/test_$suite.py" --tb=short
    $code = $LASTEXITCODE
    $timer.Stop()
    Write-Output "$suite exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
    if ($code -ne 0) { exit $code }
}
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -IBS .\diagnose.py
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "diagnose exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

| Suite | Passed | Failed | Skipped | Pytest time | Process time |
| --- | ---: | ---: | ---: | ---: | ---: |
| M25-C approval | 52 | 0 | 0 | 0.18 s | 898 ms |
| M25-B actions | 72 | 0 | 0 | 0.21 s | 917 ms |
| M24-B context | 40 | 0 | 0 | 0.15 s | 835 ms |
| M24-C permissions | 24 | 0 | 0 | 0.13 s | 818 ms |
| M24-D inspection | 37 | 0 | 0 | 0.17 s | 845 ms |
| M24-E compatibility | 16 | 0 | 0 | 0.16 s | 853 ms |
| V1 input | 24 | 0 | 0 | 2.98 s | 3,914 ms |
| **Unique cases** | **265** | **0** | **0** | **3.98 s summed** | **9,080 ms summed** |

All seven suites exited 0 with no warnings. Existing regressions accounted
for 213 cases in 3.80 s of Pytest time. Static diagnosis returned HEALTHY
in 440 ms, exit 0. Nine runtime checks passed including 35 pins, 19 assets
and the frozen detector bytes. Gemini and build tools were NOT_REQUIRED.
No model loading, credential inspection or runtime readiness claim.

### M25-C isolation and preservation

```powershell
rg -n 'synthetic_approval|ApprovalOutcome|synthetic_actions|ActionFixture|ActionProposal|READ_APPROVAL_NOT_REQUIRED|APPROVAL_DECLARED' backend launcher frontend/src aegis.py diagnose.py ml
.\.venv\Scripts\python.exe -IBS -c "import sys; sys.path.insert(0, '.'); from scripts import synthetic_approval; assert all(m.split('.')[0] in sys.stdlib_module_names or m in ('__main__', 'scripts', 'scripts.synthetic_actions', 'scripts.synthetic_approval') for m in sys.modules)"
git --no-optional-locks diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json
```

Search returned no production matches (exit 1). The site-disabled import
and release comparison exited 0 without output. The focused suite observed
no captured output, log records or guarded file, SQLite or socket calls in
the checked assessments. Inputs retain fictional fields in memory. These
checks cannot certify all callers or establish human approval.

Inline `.\.venv\Scripts\python.exe -IBS -` repeated the [protected inventory checks](#m25-b-integrity-and-limits)
using SHA-256 of sorted JSON maps from relative POSIX paths to byte
digests. Six V1 pins, two distinct backups, 19 assets, 292 screenshots,
119 protected tracked paths and four research configuration files matched.
The seven M24 files matched accepted blobs and aggregate
`9641556636e80f6d22525ba8bca4d4db8e19cc41e4334d4460126930e8e1b6c9`.
The M25-B module and test matched both accepted commits byte for byte.
The two-file digest from baseline Git blobs was
`4e2840e100e6d5328260bf8f694a2509944256edb401221cc09ca72b08243fdd`.

Sizes and nanosecond modification times alone matched for three root
SQLite files, ten dataset entries and 12,594 virtual environment files.
No private database contents read. `git show-ref --dereference` matched
intake. Inline Python resolved all 17 links added for M25-C, including
13 heading references. `git --no-optional-locks diff --check` exited 0.
For each new file `git diff --no-index --check -- /dev/null <path>`
returned 1 for a difference without whitespace defects. Git warned about
LF to CRLF conversion. The index remained empty.

No installs, browser or full backend suites, providers, training
or scientific evaluation. Research eligibility NO-GO. Training and
independent evaluation authorization FALSE. No commit, push or M25-D work.

## M25-C final acceptance

SK AQIB accepted the [assessor](AGENT_SECURITY.md#m25-c-declaration-consistency)
and confirmed synchronization of `eaab66d138a0519254a967a67815f4869d83cfae`
and `96965bac6f8067f59626c428bf0aaa2c234cce43`. Local verification used
cached references only.

## M25-D and M25-E offline closure

### Intake and findings, 2026-12-29

`git status --short --branch --untracked-files=all`, `git rev-parse HEAD '@{u}'`,
`git rev-list --left-right --count 'HEAD...@{upstream}'` and
`git --no-optional-locks diff --cached --exit-code --no-ext-diff --no-textconv`
confirmed clean develop/v2.0 at the M25-C documentation commit, cached
divergence 0/0 and empty index. Windows Python 3.12.10 in the existing
virtual environment. No fetch.

Reviewed the accepted constructors, comparison order and existing tests
against the [contract](AGENT_SECURITY.md#m25-b-implemented-contracts).
No material discrepancy found. Under [D104–D105](DECISIONS.md#m25-d-and-m25-e-2026-12-29)
only tests and documentation changed.

* [M25-D](../tests/test_synthetic_policy_consistency.py) adds 11 cases
  with competing gaps and two sequences of changed declarations. Replaying
  read and edit snapshots in both orders preserved the inputs and expected
  outcomes, including restriction, withdrawal and zero budget. Rechecking
  cannot discover a change that the caller omits.
* [M25-E](../tests/test_synthetic_action_compatibility.py) adds two V1
  schema cases, one complete M24 example, one check against reusing a
  result as approval and one diagnostic check. Consent, attribution and
  inspection supplied no action rights. Fixed errors and representations
  omitted fixture details. Captured streams and logs were empty and the
  selected file, SQLite and socket guards saw no calls during the checked
  failures and rechecks. [Limits](AGENT_SECURITY.md#offline-verification)
  include caller access to in-memory fields.

### Fresh offline verification

PowerShell at repository root, Pytest 9.2.0. Separate invocations for
development, the single consolidated regression and static diagnosis.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_policy_consistency.py tests/test_synthetic_action_compatibility.py --tb=short
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

Focused run passed 18, failed 0, skipped 0, no warnings, exit 0 in
9.35 s Pytest time and 10,728 ms process time. These cases count once
in the consolidated results.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_synthetic_actions.py tests/test_synthetic_approval.py tests/test_synthetic_context.py tests/test_synthetic_permissions.py tests/test_synthetic_inspection.py tests/test_synthetic_context_compatibility.py tests/test_input_contract.py tests/test_synthetic_policy_consistency.py tests/test_synthetic_action_compatibility.py --tb=short
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

```powershell
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -IBS .\diagnose.py
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

**283 unique cases passed** in 1.42 s Pytest time, 1,830 ms process
time, exit 0. Zero failures, skips or warnings. The 265 existing cases
comprised 72 actions, 52 approval, 40 context, 24 permissions, 37 inspection,
16 context compatibility and 24 input cases. The 18 new cases comprised
13 consistency and five action compatibility cases.

Static diagnosis returned HEALTHY in 509 ms, exit 0. All nine runtime
checks passed, including 35 dependency pins, 19 assets and detector
bytes. Gemini and build tools were NOT_REQUIRED. This did not load a
model, inspect credentials, start storage or verify runtime readiness.

### M25 isolation and integrity

```powershell
rg -n 'synthetic_approval|ApprovalOutcome|synthetic_actions|ActionFixture|ActionProposal|READ_APPROVAL_NOT_REQUIRED|APPROVAL_DECLARED|PROPOSE_MOCK_RECORD_EDIT|READ_SAMPLE_NOTE' backend launcher frontend/src aegis.py diagnose.py ml
Write-Output "rg exit=$LASTEXITCODE"
.\.venv\Scripts\python.exe -IBS -c "import sys; sys.path.insert(0, '.'); from scripts import synthetic_approval; assert all(m.split('.')[0] in sys.stdlib_module_names or m in ('__main__', 'scripts', 'scripts.synthetic_actions', 'scripts.synthetic_approval') for m in sys.modules)"
```

No production matches (search exit 1). Site-disabled import exited 0
without output. No production integration, dependency changes, browser
or full application suites, providers, training or evaluation.

Inline `.\.venv\Scripts\python.exe -IBS -` repeated the
[release](V2_FOUNDATION.md#recovery-inventory), [M24](#boundary-verification)
and [M25-C](#m25-c-isolation-and-preservation) checks. Sorted JSON maps
use POSIX paths and SHA-256 of exact bytes, relative to the repository
except for dist-relative assets. All recorded pins matched. Six frozen
files, two distinct backups, 19 compiled assets, 292 ignored PNGs and
four research configuration files matched intake. The 119-path digest
covers tracked backend, launcher, frontend, ml, models and benchmarks
plus `aegis.py`, `diagnose.py`, `tests/test_input_contract.py`,
`scripts/synthetic_context.py` and `tests/test_synthetic_context.py`.
This overlaps the seven accepted M24 paths.

All seven M24 and four M25-B/C files matched their implementation
commits via `git cat-file blob`. The four-file M25 intake digest was
`cb01c3371b6adada6793f49c83d651213d49153b19319d231f0140255e5d152d`.
The release diff against v1.0.0 was empty for benchmarks and model
metadata. Dependency manifests matched. For the three SQLite files,
ten dataset entries and 12,594 virtual environment files the inventory
compared only size and modification time in nanoseconds. The two tracked
dataset metadata JSON files also belong to the separate configuration
hash check. No private database contents read. Main, release and cached
remote references matched intake via `git show-ref --dereference`.

Inline Python resolved all 23 links on added lines, including 19 heading
references. `git --no-optional-locks diff --check` passed. For both new
files `git diff --no-index --check -- /dev/null <path>` returned 1 for
differences with no whitespace defects. Git issued LF to CRLF warnings.

M25 offline engineering closes with these checks. Operational approval,
enforcement, completion evidence and scientific effectiveness remain
open. Research eligibility NO-GO. Training authorization and independent
evaluation authorization FALSE. No push or M26 work.

## M26 buffered output engineering

### Intake and assessment, 2026-12-29

SK AQIB accepted M25 closure and confirmed the push of
`e9ef300190e4011fec9171373cf28b0da27dd30a` and
`35b4a47bf5efcddf2e7a5b98020d89642c077d90`.
`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'`, `git rev-list --left-right --count 'HEAD...@{upstream}'`
and `git diff --cached --exit-code` showed clean develop/v2.0 at the
second commit, empty index and cached divergence 0/0. No fetch.

Reviewed [D35 and the existing path](ARCHITECTURE.md#m08-single-turn-protected-request-path),
[session checks](ARCHITECTURE.md#m16-b-backend-authentication), the
[API](API_SPECIFICATION.md#m08-protected-generation), console and tests.
Existing coverage included consent, release, withholding, SDK errors and
revocation. The [14 new cases](../tests/test_buffered_output.py) exercise
multipart assembly, seven unusable candidate shapes, two interrupted
generation calls, three guard outcomes and expiry during inspection.
[D106–D107](DECISIONS.md#m26-2026-12-29) preserve existing semantics.

### Focused verification

PowerShell from the repository root. Windows Python 3.12.10, Pytest 9.2.0.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$timer = [System.Diagnostics.Stopwatch]::StartNew()
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_buffered_output.py --tb=short
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

14 passed in 8.62 s, 10,237 ms process time. No failures, skips or
warnings. Counted once in the consolidated run.

```powershell
$timer = [System.Diagnostics.Stopwatch]::StartNew()
npm.cmd --offline --prefix frontend test -- --no-cache -t "protected generation|sanitizes HTTP|treats network loss"
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

Vitest 5.1.2 passed nine selected [client cases](../frontend/src/api.test.ts)
in 662 ms, 5,128 ms process time. The name filter skipped 51 others.
No failures or warnings. The client rejected inconsistent release and
unsolicited text, sanitized selected HTTP errors and handled connection
loss. Playground labels, consent reset and inert rendering were reviewed
in source only. No browser or frontend build. Both commands exited 0.

### Consolidated verification

The existing HTTP tests construct a detector at application startup.
The consolidated command replaces that constructor before collection
and limits the child environment to system paths and test settings.
It preserves the scanner, rules, policy, session manager and temporary
SQLite store. SDK calls use mocked clients or transports. Tests requiring
real inference or out-of-scope content were excluded. No live credentials,
model loading or provider traffic.

The first attempt had 349 passes and 12 failures in 10.26 s, 13,877 ms
process time, exit 1. No skips or warnings. It used the command below
with `from unittest.mock import Mock, patch`, a shared `detector = Mock(ready=True)`,
`detector.detect.return_value = MLDetectionResult(Status.AVAILABLE, 0, 0.1, 1)`
and `return_value=detector` in the patch instead of the class. An isolated
`MonkeyPatch.context()` check reproduced AttributeError on `detect` after
the recovery test's temporary replacement was undone. Subsequent scanners
shared the damaged double. A fresh instance with a class method survived
the same check. Only the verification harness changed. The corrected
pass uses the same selection, with no counts carried over.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$timer = [System.Diagnostics.Stopwatch]::StartNew()
@'
import os, subprocess, sys
keys = ("SystemRoot", "PATH", "TEMP", "TMP", "PYTEST_DISABLE_PLUGIN_AUTOLOAD")
env = {k: os.environ[k] for k in keys}
runner = """
from unittest.mock import patch
import pytest
from backend.app.core.firewall import engine, Status
from backend.app.core.firewall.schemas import MLDetectionResult
class FixedDetector:
    ready = True
    def detect(self, text):
        return MLDetectionResult(Status.AVAILABLE, 0, 0.1, 1)
paths = '''
tests/test_synthetic_actions.py tests/test_synthetic_approval.py
tests/test_synthetic_context.py tests/test_synthetic_permissions.py
tests/test_synthetic_inspection.py tests/test_synthetic_context_compatibility.py
tests/test_input_contract.py tests/test_synthetic_policy_consistency.py
tests/test_synthetic_action_compatibility.py
tests/test_firewall_output_guard.py tests/test_sessions.py tests/test_event_history.py
tests/test_auth.py::test_dashboard_lifecycle_and_private_storage
tests/test_auth.py::test_scan_scope_never_upgrades
tests/test_auth.py::test_expiry_does_not_slide_on_reads_or_rejections
tests/test_backend.py::test_unicode_body_at_default_byte_limit
tests/test_backend.py::test_retention_paging_and_isolation
tests/test_backend.py::test_detector_errors_and_recovery
tests/test_backend.py::test_storage_failure_and_unexpected_error
tests/test_backend.py::test_overload_and_release
tests/test_generation.py::test_gate tests/test_generation.py::test_configuration
tests/test_generation.py::test_release tests/test_generation.py::test_failure
tests/test_generation.py::test_sdk_offline
tests/test_generation.py::test_revoked_during_inspection_never_dispatched
tests/test_generation.py::test_revocation_during_mock_sdk_call
tests/test_buffered_output.py
'''.split()
with patch.object(engine, 'FrozenDetector', FixedDetector):
    raise SystemExit(pytest.main(['-p', 'no:cacheprovider', '--tb=short', *paths]))
"""
raise SystemExit(subprocess.call([sys.executable, "-B", "-c", runner], env=env))
'@ | .\.venv\Scripts\python.exe -IBS -
$code = $LASTEXITCODE
$timer.Stop()
Write-Output "exit=$code wall_ms=$($timer.ElapsedMilliseconds)"
exit $code
```

**360 passed, one failed** out of 361 unique cases in 11.98 s,
14,988 ms process time, exit 1. No skips or warnings. All 283 baseline
and 14 new cases passed. Of the 64 other existing cases, 63 passed.
The [observed output dispositions](ARCHITECTURE.md#m26-buffered-output-verification)
matched the contract. The new checks found one input event per submission,
including the 401 at final inspection. Fictional content was absent from
the checked result representations, captured log messages and streams,
history, analytics and temporary database files. Released text remained
available to the client. No universal privacy or effectiveness claim.

### M26 acceptance blocker

[The dashboard lifecycle test](../tests/test_auth.py) failed at line 69.
GET /auth/me reported 901 idle seconds against a 900-second limit.
The [response contract](API_SPECIFICATION.md#response-contracts) rounds
remaining time up to whole seconds. A fixed-clock check reproduced the
overstatement without an HTTP client, detector or provider.

```powershell
@'
from backend.app.core.config import Settings
from backend.app.services.sessions import SessionManager, Unauthorized
now = 1500.015
settings = Settings(api_key="D" * 32)
manager = SessionManager(settings, clock=lambda: now)
grant = manager.issue(manager.authenticate("D" * 32))
principal = manager.authenticate(grant.token)
print(settings.session_idle_seconds, (now + settings.session_idle_seconds) - now)
print(grant.idle_remaining_seconds, manager.status(principal).idle_remaining_seconds)
now += settings.session_idle_seconds
try:
    manager.check(principal)
except Unauthorized:
    print("expired at deadline")
finally:
    manager.close()
'@ | .\.venv\Scripts\python.exe -B -
```

Output was `900 900.0000000000002`, `901 901`, then `expired at deadline`.
Floating-point deadline subtraction followed by rounding up can overstate
both the grant and status idle counters. The check showed expiry at the
deadline. It did not demonstrate a longer session or an output release
after expiry.

Stop before acceptance. Separately authorize a bounded review of
[session duration reporting](../backend/app/services/sessions.py) for
issue, status and rotation. Preserve precise expiry checks and verify
fractional clock values, configured limits and both deadline boundaries.
Then rerun the applicable regression and static diagnostic. No production
or accepted test changes, commits, push or M27 work. Static diagnosis
was not run because of the stop condition. Research eligibility NO-GO.
Training and independent evaluation authorization FALSE.

### M26 stop-state inventory

At intake and stop, inline `.\.venv\Scripts\python.exe -IBS -` repeated
the M25 isolation and integrity checks. Release pins, separate copies,
assets, screenshots, the 119 paths, research configuration, dependency
manifests and all 39 pre-existing test tree files matched by bytes.
All seven M24 and six M25 files matched accepted Git blobs. The six-file
M25 sorted JSON digest from the baseline was
`05ea6d717c0099c2128593f0ae984957616948b5fd7793265357261e3054e4b6`.
M25-D/E SHA-256 values from the baseline were
`837ced64af520b85e32207f565ae6459587b4b102a4237c1214ac1a5de677ed5`
for policy consistency and
`c9d5bd3bdabdae4b2b006c497a409032c42883ea3e08eb9a8f00d62f84c39578`
for action compatibility. SQLite (3), datasets (10) and virtual environment
(12,594) inventories matched by size and nanosecond modification time.
References matched intake. All 26 added links resolved, including 16 anchors.
Tracked and new-file whitespace checks found no defects. Git reported
LF to CRLF notices. Four documents are modified, one new test file is
untracked and the index is empty.

## M26-R session reporting

SK AQIB authorized a reporting-only correction after the
[failed acceptance](#m26-acceptance-blocker). On 2026-12-29,
`git --no-optional-locks status --porcelain=v2 --branch --untracked-files=all`,
`git rev-parse HEAD '@{upstream}'` and `git diff --cached --exit-code`
confirmed develop/v2.0 and its cached upstream at `35b4a47`, the four
pending documents, the buffered output test and an empty index.
The original M26 inventories matched intake.

At 1500.015 seconds, adding 900 then subtracting the start produced
900.0000000000002. Rounding up yielded 901. The same issue affects
absolute reporting. Under [D108](DECISIONS.md#m26-2026-12-29),
[session reporting](../backend/app/services/sessions.py) now caps
each rounded value at its configured interval. This preserves the
[whole-second contract](API_SPECIFICATION.md#response-contracts)
for shorter intervals. Stored deadlines, clock reads, inclusive expiry,
renewal, authentication, rotation and authorization are unchanged.

### Fractional clock checks

Before the correction, all three [new regressions](../tests/test_session_reporting.py)
failed as expected in 1.68 s, 2,486 ms process time, exit 1.
No skips or warnings. PowerShell from the repository root used the
same stopwatch as the [focused output checks](#focused-verification).

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_session_reporting.py --tb=short
```

After the fix, ran the [corrected consolidated command](#consolidated-verification)
with only the contents of the `paths` string replaced by these lines.

```text
tests/test_sessions.py tests/test_session_reporting.py
tests/test_auth.py::test_dashboard_lifecycle_and_private_storage
```

17 passed in 0.87 s, 3,026 ms process time, exit 0. No failures, skips
or warnings. The unchanged dashboard lifecycle assertion passed. The
new cases check issue, status, rotation, activity and upward rounding
after a fractional interval. At the last representable instant before
each tested deadline the counter still reports one second. At the
deadline the session expires.

### M26 final verification

Used the same consolidated command and exact previous 361-case selection,
appending `tests/test_session_reporting.py` after `tests/test_buffered_output.py`
on the last line of `paths`. The fixed detector double is unchanged.
No model deserialization. Reused the nine passing frontend cases above
after `git diff --exit-code 35b4a47 -- frontend backend/app/schemas.py`
returned an empty diff. No new browser, build or frontend run.

```powershell
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

**364 unique Python cases passed** in 6.93 s, 8,573 ms process time,
exit 0. No failures, skips or warnings. The 283 baseline cases, 64
other existing cases, 14 buffered output cases and three reporting
cases each count once. Static diagnosis returned HEALTHY in 171 ms,
exit 0. Nine runtime checks passed including 35 pins, 19 assets and
frozen detector bytes. Gemini and build tools were NOT_REQUIRED.
Runtime readiness, live provider behavior, universal privacy and output
detection effectiveness remain unverified.

### M26 protected inventory and closure

The [original 119 paths](#m25-isolation-and-integrity) retain their
membership. The only modified member is `backend/app/services/sessions.py`.
Its SHA-256 changed from
`a89ec068f815022fdf053b5df62eb9470776a840af3453ef6eff9a8e87b84a8f`
to `2e84cd5032c9bdc49379cba5937226faad343322accaff6db8566357be559f83`.
Substituting only its baseline Git blob digest into the comparison map
reproduced the original M24-C pin, verifying all other 118 paths.
The updated 119-path digest is
`1af8ee948e7fda7886f0cc85a62aabd7d5fabf34088cd6ba5a00d3b14e2331b5`.

The new reporting test sits outside that inventory. The pending buffered
output test matched the M26-R intake bytes. All 39 baseline test paths
and the other [protected inventories](#m26-stop-state-inventory) matched
the original checks, with only size and nanosecond modification time used
for the SQLite, dataset and virtual environment inventories. Main, release
and cached remote references stayed fixed.

Inline Python resolved all 37 links on added lines, including 25 heading
references. `git diff --check` passed. For both new tests
`git diff --no-index --check -- /dev/null <path>` returned 1 for
differences with no whitespace defects. Git issued LF to CRLF notices.

M26 closes the offline engineering scope only. No changes to the output
policy or provider integration. No dependency, training or evaluation
work. Research eligibility NO-GO. Training and independent evaluation
authorization FALSE. No push or M27 work.

## M27 ML Laboratory engineering

### Intake and evidence review, 2026-12-29

SK AQIB confirmed acceptance and push of [M26 and M26-R](#m26-final-verification)
through `72c857d75a1f8659c4e19f698ab66916ba3a840c` on develop/v2.0.
The cached upstream matched at 0/0. Clean tree and empty index. No fetch.

```powershell
git status --porcelain=v2 --branch --untracked-files=all
git rev-parse HEAD '@{upstream}'
git rev-list --left-right --count 'HEAD...@{upstream}'
git diff --cached --exit-code
git show-ref --dereference
git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json
```

The existing dashboard already separated the three classifier cards,
M05 policy outcomes and the M07.2 probe. It supplied matrices, error
handling and optional pinned inference timings. Only the probe checked
report identity. Timings and classifier labels could follow an unknown
version. The page lacked a local service comparison, explicit synthetic
authorship, metric guidance and the research decision.

The [revised page](FRONTEND.md#m27-laboratory-evidence) retains those
populations and uses the existing [projection](../backend/app/services/metrics.py).
No separate SVM feed, aggregate ranking or live accuracy estimate.
[D109–D111](DECISIONS.md#m27-2026-12-29) cover the display choices.
The [research assessment](M19_READINESS.md#m19-p-assessment) distinguishes
synthetic infrastructure qualification from proposed experiments and
independent scientific validation. Neither pipeline tests nor engineering
regressions supply model accuracy. No new research evidence was obtained.

### M27 verification

Windows Python 3.12.10, Node 24.22.3 and npm 11.19.1. PowerShell from
the root, using the [M26 stopwatch](#focused-verification) around timed
commands. The build includes `npm run typecheck` (`tsc --noEmit`).

```powershell
npm.cmd --offline --prefix frontend test -- --no-cache src/pages/Laboratory.test.tsx src/language.test.ts
npm.cmd --offline --prefix frontend run build
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
Push-Location frontend
try { node.exe --test e2e/laboratory.test.mjs e2e/coverage.test.mjs e2e/history.test.mjs e2e/input.test.mjs e2e/readiness.test.mjs }
finally { Pop-Location }
npm.cmd --offline --prefix frontend run lint
.\.venv\Scripts\python.exe -IBS .\diagnose.py
npm.cmd --offline --prefix frontend ls --depth=0
```

Between Playwright and lint, ran the [M26 consolidated harness](#consolidated-verification)
with the [accepted 364-case selection](#m26-final-verification) verbatim.
The last line of paths was `tests/test_buffered_output.py tests/test_session_reporting.py`.
Plugin autoload and cache provider disabled, child environment limited,
fresh FixedDetector instances patched before collection.

| Run | Result | Wall time |
| --- | --- | ---: |
| Vitest 5.1.2 | 75 passed in 1.25 s. The script's existing src filter included all six files despite the focused arguments. Includes 15 [new cases](../frontend/src/pages/Laboratory.test.tsx). Counted once. | 3,847 ms |
| TypeScript 5.9.3 and production build | Passed. Vite 8.4.1 transformed 3,465 modules in a 1.72 s build. Launcher verified all 19 assets after review. | 15,376 ms combined build and typecheck |
| Playwright 1.62.1 | Five passed in 23.250 s, including four existing mocked workflows. | 23,425 ms |
| Pytest 9.2.0 | 364 passed in 16.08 s. | 20,653 ms |
| ESLint | Passed. | 13,918 ms |
| Static diagnostic | HEALTHY. Nine runtime checks passed including 35 pins, 19 assets and V1 detector bytes. Gemini and build tools NOT_REQUIRED. | 467 ms |

All ran successfully with no test failures, skips or warnings. The
[Laboratory workflow](../frontend/e2e/laboratory.test.mjs) used headless
Chrome on a loopback Vite preview with intercepted requests, failed
analytics and the digest-checked aggregate projection. Checked matrix
order, exact displayed rounding, denominators, missing and malformed
reports, version drift, status loss and recovery. No unexpected API
calls. Keyboard focus, Enter and Space, reduced motion, English, Hindi
and Bengali in both themes, widths 320, 390, 640, 768, 1181 and 1440 CSS
pixels. The 640 × 450 viewport approximates 200% reflow. Sampled desktop
contrast minima for the new status, report and guide text were 10.55:1
in Midnight Emerald and 6.05:1 in Pearl Glass.

Excluded the real-detector console and launcher workflows and unselected
Python tests. No model deserialization or provider traffic. No physical
device, screen reader, native language or production readiness certification.

### M27 protected inventories

Inline `.\.venv\Scripts\python.exe -IBS -` used the
[M25 sorted JSON method](#m25-isolation-and-integrity) at intake and
after testing. Membership comes from `git ls-tree -r --name-only 72c857d`.
Only four of the original 119 paths changed. Replacing those four
digests with `git cat-file blob` baseline digests reproduced the
[accepted M26 pin](#m26-protected-inventory-and-closure)
`1af8ee948e7fda7886f0cc85a62aabd7d5fabf34088cd6ba5a00d3b14e2331b5`.
The other 115 paths hash to
`84a87917c81e82f456ac25f5ba6debb7c0b612bbbea2e4dbe284044c6e2fe601`.
The updated **same 119 paths** hash to
`e1751873d88fd1197d9f8b4ca44416b1b0c0c899df6b384715794b2e8d3958c3`.
The two new frontend test files and five documents are outside this set.

| Exception | Purpose |
| --- | --- |
| `frontend/src/pages/Laboratory.tsx` | Version and population checks, guidance and status |
| `frontend/src/messages.ts` | Three locales |
| `frontend/src/system.css` | Laboratory layout using existing tokens |
| `launcher/assets.json` | Five reviewed production entries |

Checked the [launcher procedure](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback)
using WOFF2 bytes and LF-normalized text. Fourteen dist files were
byte-identical. The five exceptions were `index.html` and these files
under `frontend/dist/assets/`. DecisionPie imports the renamed entry.

| Previous | Rebuilt |
| --- | --- |
| `DecisionPie-fLceHu2A.js` | `DecisionPie-ChHUWFLk.js` |
| `index-B1MzuJOy.js` | `index-tJ0vuscS.js` |
| `index-Bg1jspxQ.css` | `index-CjyqJwzk.css` |
| `translations-DNccgGb6.js` | `translations-BaAIJsHx.js` |

The 19-file raw dist digest moved from the [M23-E value](#closure-checks)
to `7399481423e21537e5a02b57bec4c822a12ed6eda4f2bed2a41ac07321bc010d`.
Build output remains ignored. All 292 historical PNGs retained their
bytes and passed `git check-ignore -z --stdin`.

The [six frozen files and two distinct recovery copies](V2_FOUNDATION.md#recovery-inventory)
matched size and SHA-256. All 41 baseline test paths, five synthetic
scripts and the session implementation matched intake by bytes, including
M24–M26. Their combined digest was
`62809e4b6dc65c4c05910fb43ff41b8f2853f7434cb44faa1c171fd750c8325f`.
Four research configuration and seven dependency manifest hashes matched.
Main, tag object, peeled release and cached remotes stayed fixed.

Compared sizes and nanosecond mtimes only for three SQLite files, ten
dataset files and 12,594 virtual environment files. All matched. Only
the two tracked source metadata JSONs also entered the configuration
hash check. No private records or credentials inspected.

The additional node_modules metadata inventory grew from 19,666 to
19,671 files. The only writes visible since 21:48 IST were five Vitest
transform cache entries and its cache manifest under `.vitest-cache/`
despite `--no-cache`. No cleanup or dependency changes. All 243 installed
package versions matched both lockfiles, including the 24 direct versions
listed by npm. This checks installed versions and modification metadata
without claiming byte verification of every installed package.

Inline Python resolved 36 links on added documentation lines, including
26 heading anchors. `git diff --check` passed. For both new test files
`git diff --no-index --check -- /dev/null <path>` returned 1 for differences
with no whitespace defects. Git issued LF to CRLF notices.

The sandbox denied the first `git add` when creating `.git/index.lock`.
The authorized elevated Git retry succeeded. No ownership or permission
changes. Staged explicit paths only, checked staged paths and normalized
blob hashes against reviewed files and ran `git diff --cached --check`.
Local implementation `b836e70` and tests `6a64447` precede this record.

M27 closes the [roadmap product scope](ROADMAP.md#m27-laboratory).
No API, session, policy, research configuration or protocol changes.
Research eligibility NO-GO. Training and independent evaluation
authorization FALSE. No push or M28 work.

## M28 local verification engineering

### M28 assessment, 2026-12-29

SK AQIB confirmed M27 acceptance and push. The [M27 preflight](#intake-and-evidence-review-2026-12-29)
commands found clean develop/v2.0 with an empty index and HEAD and cached
upstream at `27e5a2e51115940a2c2851dc2a1a5ab0c3f38fed`, divergence 0/0.
No fetch. The release diff was empty. Tracked file inspection found no
hosted CI definition. The [static diagnostic](../diagnose.py), [launcher
checks](../launcher/hosting.py), [release procedure](V2_FOUNDATION.md#recovery-inventory),
Pytest, npm scripts and Playwright workflows already existed. Full
discovery includes private checks. The accepted fixed-detector selection
and separate mocked browser commands previously lived in progress notes.

[D112–D114](DECISIONS.md#m28-2026-12-29) introduce one
[local entry point](LOCAL_VERIFICATION.md) with explicit optional scopes.
It reuses the launcher checks, compares exact release blobs, verifies
the closed plan, checks prepared dependencies and selects bounded tests.
The [17 new cases](../tests/test_verify_local.py) cover public evidence,
benign recovery pairs, missing files, digest and dependency drift, gate
types, incomplete results, output privacy and option handling.

### M28 development checks

PowerShell from the repository root. Timings use the [M26 stopwatch](#focused-verification).

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --help
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -p no:cacheprovider tests/test_verify_local.py --tb=short
```

17 passed in 7.87 s, 9,014 ms wall, exit 0. No skips, failures or
warnings. The restricted child Git process returned 128 on the ownership
check. The read-only prerequisite probe passed in the trusted owner
context. Used that context for consolidated verification. No Git trust,
permission or ownership changes.

The first run of the acceptance command below exited 1 in 50,025 ms.
Pytest exited 1 after 10.89 s. TypeScript and ESLint passed in 8.66 s
and 5.30 s. Vitest exited successfully but its JSON reporter wrote a
file instead of the expected stdout. The verifier rejected the missing
summary after 3.31 s. Five Playwright workflows passed in 20.08 s.
No counts carried forward.

An isolated `python_tests(True)` reproduction showed 319 passes and
62 setup errors in 6.55 s, 11,075 ms wrapper time. The focused recovery
fixture reproduced one setup error in 4.02 s, 5,487 ms wrapper time.
Pytest could not access a shared temporary directory. Each run now uses
a new temporary parent and a dedicated Pytest child. A Vitest reporter
probe with `-t "keeps UI languages"` passed one and left 74 unselected
in 3,135 ms wrapper time. Removed only the generated report and its
new empty directories. Switched to flat TAP in memory. The final command
rechecked the integrated runner after both corrections.

### M28 acceptance

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --private --browser
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

Final verification exited 0 in **62,434 ms**. Windows Python 3.12.10,
Node 24.22.3 and npm 11.19.1. No reported warnings, stderr notices,
failures or skips. Count each selected test once.

| Check | Result | Wall time |
| --- | --- | ---: |
| Pytest | 381 passed in 16.64 s. The original [364-case selection](#m26-final-verification) matched in order, plus 17 M28 cases. | 21.11 s |
| TypeScript | Passed | 8.67 s |
| ESLint | Passed with zero warnings allowed | 5.16 s |
| Vitest | 75 passed | 3.11 s |
| Playwright | Five mocked workflows passed | 22.53 s |
| Separate static diagnostic | HEALTHY, exit 0. Nine runtime checks passed. Gemini and build tools NOT_REQUIRED. | 1,513 ms |

The [runner](../scripts/verify_local.py) executes the following frontend
commands. The last runs from frontend. The Python child runs
`from scripts.verify_local import regressions; raise SystemExit(regressions(True))`
via the checkout interpreter with `-B -c`, disabled plugin autoload,
no cache provider and a patched constructor before collection.

```powershell
npm.cmd --offline --ignore-scripts --silent --prefix frontend run typecheck
npm.cmd --offline --ignore-scripts --silent --prefix frontend run lint -- --max-warnings=0
npm.cmd --offline --ignore-scripts --silent --prefix frontend test -- --no-cache --no-fsModuleCache --reporter=tap-flat
node.exe --test --test-reporter=tap e2e/laboratory.test.mjs e2e/coverage.test.mjs e2e/history.test.mjs e2e/input.test.mjs e2e/readiness.test.mjs
```

The [M27 build](#m27-verification) was retained. Frontend source, lock,
manifest and production bytes matched intake. Verified 35 launcher pins,
M08 versions, 24 frontend direct pins and all 19 served assets. No new
build, installation, model loading, provider traffic or live browser
workflows. This was a prepared checkout. The default selection was
covered by option tests and the shared suites within the full run.
No separate clean runner or hosted execution was demonstrated.

### M28 protected inventories

Inline `.\.venv\Scripts\python.exe -IBS -` repeated the [M27 checks](#m27-protected-inventories)
at intake and after testing. The original 119 paths retain their
`72c857d` membership and digest
`e1751873d88fd1197d9f8b4ca44416b1b0c0c899df6b384715794b2e8d3958c3`.
The two M27 tests were checked separately, sorted JSON SHA-256
`39452f03d053b0903d382aea6ac9db00e13f35d970196a3d47b1341b416ca2dd`.
There are no protected path exceptions. Both new Python files are
outside the historical inventories.

- Exact bytes matched for all six V1 files, both distinct backups,
  19 dist files, 292 ignored PNGs, 47 earlier test and implementation
  paths, four research configuration files and seven dependency manifests.
  Tracked public source metadata is part of the configuration check.
- Size and nanosecond mtime matched for three SQLite files, ten dataset
  files, 12,594 virtual environment files and 19,671 node_modules files
  including the 67 Vitest cache entries. No private records read.
- Main, release tag, peeled identity and cached references matched
  `git show-ref --dereference`. The working branch alone advances locally.

Inline Python resolved all 37 added links, including 22 heading anchors.
`git diff --check` passed. The three new files returned 1 for differences
with `git diff --no-index --check -- /dev/null <path>` and no whitespace
defects. Git issued LF to CRLF notices. Local staging checks compare
explicit path lists and SHA-256 of reviewed LF-normalized content against
the staged blobs and run `git diff --cached --check`.

M28 closes [local engineering](ROADMAP.md#m28-local-verification).
The [hosted design](LOCAL_VERIFICATION.md#hosted-design) remains inactive.
No promotion, real rollback, push or M29 work. Research eligibility
NO-GO. Training and independent evaluation authorization FALSE.

## M29 Windows packaging

**2026-12-30 to 2026-12-31 IST** · Bounded offline checks passed.
See the [packaging guide](WINDOWS_PACKAGING.md) and D115–D117.
No actual installation or release decision. M29 class A allows offline
checks. Class D requires separate rights review and owner consent.
No conflict with the requested simulation boundary.

### Intake

From the repository root, `git rev-parse --show-toplevel HEAD`,
`git status --porcelain=v2 --branch`, `git remote -v`,
`git rev-parse origin/develop/v2.0`, `git diff --quiet` and
`git diff --cached --quiet` identified the `skaqibit/aegis-ai` checkout,
clean index and worktree on develop/v2.0 at
`ef48a840d0d0f1998fbccc7e256e344e9b8b3cb6`. The sandbox could not connect
to GitHub for `git ls-remote origin HEAD refs/heads/develop/v2.0`.
The authorized read-only retry
`git ls-remote origin HEAD refs/heads/develop/v2.0 refs/tags/v1.0.0`
exited 0. Remote develop matched intake. Default HEAD was
`f1911ed72908441e46373b50514378886445d0ad`. Local main remained at
`dfb3c2f78db97755bac1d96d6a886108b061c206`, the peeled V1 commit.
Local and remote annotated tag object
`a2dc36793544277f0db7faa16bf2e8cc38490e37` matched.

PowerShell 5.1, Windows build 26300 x64, NTFS, 16 logical processors,
16.85 GB physical memory with 6.63 GB available at inspection. Free
space approximately 242 GB on the system volume and 126 GB on the
workspace volume. Inline `.\.venv\Scripts\python.exe -IBS -` checked
runtime and resource metadata. CPython 3.12.10 x64, `node.exe -v`
24.22.3, `npm.cmd -v` 11.19.1, `git --version` 2.56.1.windows.2.
`Get-Command` found msiexec, tar and Compress-Archive. No iscc,
makensis, pyinstaller, wix, makeappx or signtool on PATH and no venv
PyInstaller executable. None required or installed for this work.

### Offline inventory and acceptance

Kept the M28 entry point unchanged. Its explicit selection excludes
the new Windows file. Run the focused command separately in a fresh
PowerShell session. All timings below are stopwatch wall times around
commands, excluding approval and shell startup. Check `$LASTEXITCODE`
after each. No suite counts from blocked attempts are added.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -B -c "import pytest,tempfile,pathlib; t=tempfile.TemporaryDirectory(); result=pytest.main(['-p','no:cacheprovider','--basetemp',str(pathlib.Path(t.name)/'cases'),'-q','--tb=short','tests/test_windows_package.py']); t.cleanup(); raise SystemExit(result)"
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --private --browser
.\.venv\Scripts\python.exe -IBS .\diagnose.py
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py
$report = .\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py --json | ConvertFrom-Json; $report.python.psobject.Properties.Value | Group-Object scope | Format-Table Name,Count; $report.frontend.psobject.Properties.Value | Group-Object scope | Format-Table Name,Count; $report.application.psobject.Properties.Name.Count; $report.python.psobject.Properties.Value | Group-Object license | Format-Table Name,Count
```

| Command | Observation | Wall time | Exit |
| --- | --- | ---: | ---: |
| Focused Pytest | 73 passed in 4.80 s, including read-only checkout inventory and inert lifecycle fixtures | 6.345 s | 0 |
| M28 full selection, sandbox | V1 provenance Git child exit 128. Private recovery, Pytest, Vitest and Playwright blocked. Plan, Python, frontend dependencies, 19 assets, mock SDK, TypeScript (9.61 s) and ESLint (12.80 s) passed. | 23.966 s | 1 |
| Same command, approved owner context | All selected checks passed. No permissions or Git trust changes. | 74.080 s | 0 |
| Static diagnostic | HEALTHY, nine runtime passes. Gemini and build tools NOT_REQUIRED. | 0.443 s | 0 |
| Inventory | Reference matched, no material packaged | 0.702 s | 0 |
| JSON with scope and license grouping | 76 files, 35 launcher and 17 optional Python entries, 55 production candidates and 225 dev-marked lock entries | 0.998 s | 0 |

An initial JSON grouping with `Select-Object Name,Count` in place of
`Format-Table Name,Count` exited 0 in 0.934 s without rendered counts.
The formatted command above confirmed the counts. No test warnings,
child stderr notices, failures or skips in the successful runs.
Inline Python resolved 18 local links including eight anchors in the
additions. `git diff --check` passed. Git emitted LF to CRLF working-copy
notices during review.

The successful M28 run covered research flags (0.00 s), V1 provenance
(0.66 s), Python (0.05 s), 24 frontend direct pins (0.64 s), assets
(0.05 s), both private recovery pairs (0.09 s), M08 versions (0.09 s),
381 Pytest cases in 18.98 s (30.62 s wall), TypeScript (8.92 s),
zero-warning ESLint (5.50 s), 75 Vitest cases (3.78 s) and five mocked
Playwright workflows (23.31 s). See [M28 commands](#m28-acceptance).
The fixed detector was in place before collection. The M28 test
selection, launcher, security contracts and UI were unchanged.

Reused accepted build and DEP-02 evidence because frontend sources and
production bytes were preserved. Confirmed installed and locked
minimatch 11.0.31 locally. No rebuild, audit service or dependency
installation. All ten fonts matched installed Fontsource files and
three SVGs matched local public files by byte comparison. The 76-file
application inventory hashed to
`1f7f1bfc49bac7fe1a937f82baf7e10c0f64fb3966d6bd4709906ee0f2667546`.
Full JSON reference
`bfb12eecc4899996579b4d6cf3e4160fec290981e629b007951d077ec77b4044`.
These are prepared checkout identities, without a clean build claim.

### Boundaries and preservation

- Exercised clean creation, duplicate rejection, version and compatibility
  checks, damaged prerequisites, interruption at both rename boundaries,
  explicit rollback, damaged recovery, retirement and removal in fresh
  temporary folders. Verified synthetic history and vault sentinels, path
  identity, Unicode and spaces, junctions, hard links, alternate streams
  and sanitized errors. Private inbox tests used inert bytes and an
  independent synthetic report. No real inbox or provisioning run.
- Inline `.\.venv\Scripts\python.exe -IBS -` compared 14 sorted JSON
  inventories before and after testing. Each relative path mapped to
  size, nanosecond mtime, file ID and SHA-256 or null for metadata-only
  groups. All matched. Metadata only for 12,594 venv, 19,679 node_modules,
  ten dataset, three SQLite and seven model-tree files. Separately hashed
  the two originals, two distinct recovery copies and both metadata files.
  Exact bytes also matched for 19 dist, seven launcher, five benchmark,
  one config, 47 backend, 44 ML, 34 frontend source and nine dependency
  and entry-point files. The sibling workspace, credentials, private
  profile contents and research environment were outside inspection.
- No installation on a real user path, user data removal, rollback of
  real software, detector deserialization, live startup, provider request,
  signing, hosted execution, distribution, push or M30. Project and
  component rights remain unresolved. M19–M21 scientifically incomplete.
  Eligibility NO-GO, training FALSE and independent access FALSE.

## M30 engineering audit

**2026-12-31 IST** · [Bounded engineering PASS](M30_AUDIT.md), security
assurance PARTIAL, independent release exit BLOCKED. See D118.
Documentation only. No new test definitions or runtime changes.

### Checkout and review

`git rev-parse --show-toplevel HEAD`, `git status --short --branch`,
`git remote -v`, `git branch -vv`, `git show-ref --tags -d` and
`git rev-parse origin/main origin/develop/v2.0` identified a clean
`skaqibit/aegis-ai` checkout. Local and remote develop/v2.0 matched
`8c7156ec97a695db6cfdbe99a8e89f5de131368d`. Local main and peeled
v1.0.0 remained `dfb3c2f78db97755bac1d96d6a886108b061c206`.
Annotated tag `a2dc36793544277f0db7faa16bf2e8cc38490e37` matched.
The sandbox could not connect to GitHub on the initial combined
preflight. Its individual Git exit and duration were not captured.
The following read-only retry in approved context took 1.926 s
(command runner wall time), exit 0.

```powershell
git ls-remote origin refs/heads/develop/v2.0 refs/tags/v1.0.0 'refs/tags/v1.0.0^{}'
```

Git 2.56.1.windows.2, Windows x64 CPython 3.12.10, Node 24.22.3 and
npm 11.19.1. Reviewed the [M30 boundaries](M30_AUDIT.md#boundary-review)
against source and selected tests. Public upstream advisory spot check
identified M30-01. No registry audit upload or scanner download.
`git show origin/main:frontend/package-lock.json` confirmed minimatch
11.0.31 on cached origin/main at `f1911ed72908441e46373b50514378886445d0ad`.
V2 retains the `ef48a84` patch. No branch switch.

Inline `.\.venv\Scripts\python.exe -IBS -` compared lock paths, installed
package versions and the npm installation lock's versions, resolved URLs
and integrity fields. All 55 production candidates and 188 of 225
development entries matched. 37 absent entries were optional development
packages. No unregistered package roots found. 274 lock entries have
SHA-512 and six optional bundled WASM subtree entries lack separate
integrity fields. No package tarballs revalidated. Python inventory
covers 35 launcher and 17 optional entries, including wheel metadata.
A local signature check over 264 of 268 tracked files excluded the four
dataset paths. No matches for selected provider, GitHub, AWS, private-key,
project session/manual, credential assignment or URL credential patterns.
No tracked database or joblib path. No history-wide or exhaustive secret
claim. No private values printed.

### Final selected verification

Run from the repository root in separate PowerShell sessions. Timings
use a stopwatch around each command, excluding approval and shell
startup. The focused M29 run overlapped the consolidated run. These
observations are for reproduction, without a performance comparison.

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --private --browser
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'; .\.venv\Scripts\python.exe -B -c "import pytest,tempfile,pathlib; t=tempfile.TemporaryDirectory(); result=pytest.main(['-p','no:cacheprovider','--basetemp',str(pathlib.Path(t.name)/'cases'),'-q','--tb=short','tests/test_windows_package.py']); t.cleanup(); raise SystemExit(result)"
.\.venv\Scripts\python.exe -IBS .\diagnose.py
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py
```

The consolidated selection excludes launcher and pairing tests. Added
one disjoint run of existing isolated cases for ownership, mocked vault,
origin, approval, expiry, revocation and disclosure controls. The detector
constructor was replaced before collection and inference was forbidden.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
@'
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pytest
from backend.app.core.firewall import engine
names = ['credential_lifecycle_and_no_disclosure', 'rejected_arguments_are_private',
         'vault_failures_are_sanitized', 'native_adapter_with_mocked_advapi',
         'concurrent_start_reuse_and_stale_metadata']
with TemporaryDirectory() as tmp, patch.object(engine, 'FrozenDetector') as detector:
    detector.return_value.ready = True
    detector.return_value.detect.side_effect = AssertionError
    result = pytest.main(['-p', 'no:cacheprovider', '--basetemp', str(Path(tmp)/'cases'),
                          '-q', '--tb=no', 'tests/test_pairing.py',
                          *['tests/test_launcher.py::test_' + name for name in names]])
    detector.return_value.detect.assert_not_called()
raise SystemExit(result)
'@ | .\.venv\Scripts\python.exe -B -
```

| Command | Outcome | Wall | Exit |
| --- | --- | ---: | ---: |
| Consolidated, sandbox | V1 provenance Git child exit 128 (0.06 s). Recovery, Pytest, Vitest and Playwright blocked. Plan, Python, direct dependencies, assets, mock SDK, TypeScript (6.84 s) and ESLint (3.17 s) passed | 11.342 s | 1 |
| Consolidated, approved owner context | 381 Pytest in 16.47 s (20.86 s wall), TypeScript 9.03 s, ESLint 5.88 s, 75 Vitest 3.42 s, five mocked Playwright 22.95 s | 64.062 s | 0 |
| Focused M29 | 73 Pytest in 13.59 s | 16.022 s | 0 |
| Diagnostic | HEALTHY, nine runtime passes. Gemini and build tools NOT_REQUIRED | 1.200 s | 0 |
| Inventory | Reference matched, distribution unapproved | 0.857 s | 0 |
| Focused launcher and pairing | 15 Pytest in 2.12 s | 6.001 s | 0 |

Successful verifier prerequisites elapsed 0.00 s plan, 0.66 s V1,
0.05 s Python, 0.66 s frontend (24 direct pins), 0.05 s assets,
0.09 s recovery and 0.09 s mock SDK. No ownership, Git trust or
permission changes. No warnings, child stderr notices or test skips
reported in successful runs. Count only unique cases. **469 Python +
75 Vitest + 5 mocked browser workflows = 549**, including all 534
baseline cases. No standalone repeat of the frontend or backend suites.

### Preservation and limits

Before and after verification, inline `.\.venv\Scripts\python.exe -IBS -`
compared 14 SHA-256 summaries of sorted JSON path maps. All matched.
File size, nanosecond mtime and file ID only for 12,594 venv files,
19,679 node_modules files, ten dataset files, seven model-tree files
and three SQLite files. Separate byte checks covered four private model
files, 19 dist, 34 frontend source, seven launcher, 47 backend, five
benchmark, one plan, 44 ML and nine dependency and entry-point files.
Raw comparisons confirmed [six frozen files](V2_FOUNDATION.md#recovery-inventory),
two separate matching backups and 19 asset pins. The verifier also
matched four Git reports and both model metadata blobs. The 76-file
application digest remains
`1f7f1bfc49bac7fe1a937f82baf7e10c0f64fb3966d6bd4709906ee0f2667546`.
Inventory SHA-256
`bfb12eecc4899996579b4d6cf3e4160fec290981e629b007951d077ec77b4044`.

Reused accepted build evidence. No live application, provider, real
vault, model load, installer, real rollback, release, push or deployment.
No private database rows, dataset examples, sibling workspace or sealed
evaluation inspected. M19–M21 remain incomplete. Eligibility NO-GO,
training FALSE and independent access FALSE.

Inline Python resolved 16 local links including ten anchors in the
additions. `git diff --check` passed. Git reported LF to CRLF notices
for documentation. The sandbox denied creation of `.git/index.lock`
on staging (exit 1). The same explicit selection in approved owner
context passed (exit 0). `git diff --cached --check` passed. Reviewed
only README, ROADMAP, DECISIONS, PROGRESS and M30_AUDIT Markdown changes.

## DEP-03 Starlette remediation

**2026-12-31 IST · PASS** for [M30-01 and its three subentries](M30_AUDIT.md#dep-03-disposition).
Owner authorized a single-package change after the Phase A assessment.
See D119. Clean `develop/v2.0`, HEAD and tracking ref at
`dc50d57a23332a1d959a91699a7ae3c03a592035`.
`git ls-remote origin refs/heads/develop/v2.0` matched (exit 0, 1.235 s
runner wall). Local main and peeled V1 remained `dfb3c2f`, annotated
tag `a2dc367`. The initial Windows inventory matched M29 (exit 0,
1.448 s combined local preflight). Timings below use PowerShell stopwatch
seconds excluding shell startup and approval.

### Wheel evidence and recovery

[PyPI](https://pypi.org/project/starlette/1.11.2/#files) reports Trusted
Publishing and a verified GitHub Actions publish attestation for the wheel,
`Kludex/starlette` commit `2d1424657ace407f5cba93d9678584a42936ea5b`,
workflow `.github/workflows/publish.yml`. Checked SHA-256 locally.
No independent verification of the attestation signature. Reused Phase A
advisory ranges and [candidate metadata](https://pypi.org/pypi/starlette/1.11.2/json).

| Wheel | Bytes | SHA-256 | METADATA SHA-256 |
| --- | ---: | --- | --- |
| `starlette-1.10.0-py3-none-any.whl` | 80,571 | `478c0ab3b4ced6e82719849c118fa406f0278a3499c1a898cd15cd31bdc38ce4` | `82f72dde2c5c3c55d45d9461adce5e30973481f7f3e10b59e497bbc5b8abf598` |
| [starlette-1.11.2-py3-none-any.whl](https://files.pythonhosted.org/packages/4f/c5/fe416a5a1e7666ad242bfe3fc875a3e0bc41636d0dbe55392ea6cabdda36/starlette-1.11.2-py3-none-any.whl) | 81,601 | `90b90d0111f9dee1411d613b4a57efb31e6cd8c3f506efddd5f7b15dd32e1aa1` | `fc72427d1adcb59fb3842d972c461cde6bc48cf37d7d9463b7dc36496a6fefda` |

Inline `.\.venv\Scripts\python.exe -IBS -` used read-only cache lookup,
exclusive temporary files, a direct HTTPS GET of the linked wheel without
redirects, and standard-library ZIP, CSV and digest checks. No other
artifact requested. Both downloads of that one URL returned HTTP 200
and matched the expected size and SHA-256.

| Preparation | Wall | Exit |
| --- | ---: | ---: |
| Verify and preserve cached rollback in sandbox temporary storage | 0.610 | 0 |
| First GET, owner could not write to the sandbox-created folder | 0.629 | 1 |
| Same GET into a fresh owner-created temporary folder | 0.568 | 0 |
| Sandbox listing could not read the owner-only candidate | 0.331 | 1 |
| Preserve verified rollback alongside candidate and list both in owner context | 0.400 | 0 |
| Validate archives and existing installation | 1.145 | 0 |
| Offline replacement after isolation passed | 3.109 | 0 |
| Recheck archives, installed RECORD, wheel content and direct URL hash | 0.567 | 0 |
| Measure both new inventories before updating references | 0.764 | 0 |

No permission changes. All preparation errors preceded installation.
Both archives passed path and member allowlists, case uniqueness, file type,
CRC, RECORD membership, sizes and SHA-256, metadata, pure Python wheel
tags and Python syntax checks. 41 original and 42 candidate entries.
Only `starlette/_version.py` was added to the package tree. No removed
modules or changed dependency declarations. Installed RECORD covered
78 original and 82 replacement files including installer-generated files.
Original RECORD SHA-256
`9aeee440b82c4239bbfa9387594f8f1fe7eb49725d28d63aa625fe10066281df`,
replacement
`2921605e5b3458c13e7bd7858ab024346eba9f9def10a4964fa21e1199f8829a`.

### Commands and focused checks

From the repository root, use separate PowerShell processes. The wheel
variables identify verified temporary copies outside the checkout.
For isolation, `.\.venv\Scripts\python.exe -IB -` rehashed the wheel,
wrote each verified member exclusively below a fresh temporary
`isolated` directory, checked path containment and prepended that directory
to `sys.path`. The same focused harness below ran with `base` set to
that directory first, then with the installed base shown. Standard input
carries the inline scripts. No additional package installation for isolation.

```powershell
@'
from pathlib import Path
base=Path('.venv/Lib/site-packages').resolve()
import sys,os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
for k in list(os.environ):
    if k.startswith(('AEGIS_','GEMINI_','GOOGLE_')): del os.environ[k]
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
sys.path.insert(0,str(Path.cwd()))
import pytest,starlette,fastapi,httpx2
from fastapi.testclient import TestClient
from backend.app.core.firewall import engine,Status
from backend.app.core.firewall.schemas import MLDetectionResult
from backend.app.core.config import Settings
from backend.app.services.gemini import Gemini
from backend.app.api.application import create_app
assert starlette.__version__=='1.11.2' and Path(starlette.__file__).resolve().parent==base/'starlette'
assert issubclass(TestClient,httpx2.Client)
class Fixed:
    ready=True
    def detect(self,text):
        return MLDetectionResult(Status.AVAILABLE,0,0.1,1)
names=['lifespan_docs_and_security','credentials_and_scope','strict_envelope','malformed_and_streamed_body','cors']
cases=['tests/test_backend.py::test_'+n for n in names]+['tests/test_auth.py::test_origin_and_host_boundary_including_session_business_routes']
with TemporaryDirectory() as t, patch.object(engine,'FrozenDetector',Fixed):
    cfg=Settings(api_key='D'*32,database=Path(t)/'probe.db',environment='production')
    app=create_app(cfg,provider=Gemini(False,'',''))
    with TestClient(app) as client:
        assert client.get('/api/v1/health').status_code==200
        for method,path,code in [('GET','/api/v1/health/',404),('POST','/api/v1/health',405),('GET','/api/v1/events',401)]:
            r=client.request(method,path,headers={'Content-Type':'application/json'},follow_redirects=False)
            assert r.status_code==code and r.headers['cache-control']=='no-store'
            assert r.json()['request_id']==r.headers['x-request-id']
    print('PASS',starlette.__version__,fastapi.__version__,httpx2.__version__,'routing and response probes')
    result=pytest.main(['-p','no:cacheprovider','--basetemp',str(Path(t)/'cases'),'-q','--tb=no',*cases])
raise SystemExit(result)
'@ | .\.venv\Scripts\python.exe -IB -
```

Only after the isolated run passed, rechecked both wheel hashes using
`Get-FileHash -Algorithm SHA256` and ran the offline command. Updated
the M06 requirement, measured the candidate references, then changed
only the two inventory constants. The remaining commands below are
post-install checks, including the M28 Python selection without frontend
execution. Used the exact [M30 packaging and launcher commands](#final-selected-verification)
separately with plugin autoload disabled and fresh Pytest temporary roots.

```powershell
.\.venv\Scripts\python.exe -IB -m pip install --no-index --no-deps --no-cache-dir --only-binary=:all: "$VerifiedCandidateWheel"
.\.venv\Scripts\python.exe -IB -m pip check
@'
import sys
sys.path.insert(0,'.')
from scripts import verify_local as v
for check in (v.research,v.release,v.python_environment,v.recovery,v.sdk,v.assets):
    print(check(v.ROOT))
print(v.python_tests(True))
'@ | .\.venv\Scripts\python.exe -IBS -
.\.venv\Scripts\python.exe -IBS .\diagnose.py
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py
```

| Selection | Result | Wall | Exit |
| --- | --- | ---: | ---: |
| Isolated candidate | 27 passed in 4.22 s plus route and response probes | 9.728 | 0 |
| Installed dependency check | No broken requirements | 1.190 | 0 |
| M28 private Python | 381 passed in 15.82 s, including fixed detector and mocked output checks | 21.410 | 0 |
| Installed focused selection | Same 27 passed in 4.02 s plus probes | 8.995 | 0 |
| M29 packaging | 73 passed in 4.62 s | 5.801 | 0 |
| M30 launcher and pairing | 15 passed in 2.09 s | 5.885 | 0 |
| Static diagnostic | HEALTHY, nine runtime passes. Gemini and build tools NOT_REQUIRED | 0.463 | 0 |
| Windows inventory | New reference matched | 0.713 | 0 |
| Raw V1 and production pin checks | Passed before and after | 0.257 / 0.220 | 0 |

**496 distinct Python tests** (381 + 73 + 15 + 27). Counted the
isolated repeat once and excluded inline probes from the total. No
test failures, skips or warnings reported. FastAPI 0.168.1, HTTPX2
2.18.1 TestClient, request handling, strict schema, CORS, origins, auth
and sanitized error paths passed. The 75 Vitest and five mocked browser
passes remain historical M30 evidence only. No new frontend runs.

### Inventories and boundaries

Calculated SHA-256 over sorted JSON using measured `application()` pins,
installed Python metadata, frontend inventory and checked interpreter.
Both actual values matched Phase A projections before repinning.

- 76 application files · `659340916ba8df3c3be385321da0b356fb6c7b7bbe7d6d52fcf4e5f8f42978cf`
- Full reference including 52 Python and 280 frontend entries ·
  `be3f8252d7c92463a748b6a10bcac306a160c89903644b4efefcd5f1dc409063`

All 18 pre/post path inventories matched (final comparison run 10.145 s,
exit 0). Included size, mtime, file ID and content hashes for 12,516
unrelated venv files, launcher, backend, ML, frontend sources, configs,
browser workflows, lockfile, production assets, reports and model pairs.
Metadata only for node_modules, pip and uv caches, dataset tree, model
tree and SQLite. Separate raw checks matched all six frozen V1 files,
two distinct recovery copies and 19 production assets. No live launch,
credential access, model loading, training or sibling workspace access.
Research remains NO-GO, training FALSE and independent access FALSE.

Rollback was unnecessary. For authorized recovery, reverify the cached
1.10.0 wheel above and use the same offline pip flags with that wheel.
Restore the M06 and inventory pins from `dc50d57` together. Require the
original M29 reference, pip check and diagnostic, and reopen M30-01.
Git reported LF to CRLF working-copy notices during review.

## M19-P2 and P3 accepted assessments

Owner accepted both read-only assessments and approved Path C. Prioritize
fewer false positives while preserving recall. Limit claims to supported
evidence. The 4,526 provisional records and 211-row validation candidate
do not establish eligibility. The disabled plan still binds 95 validation
rows. Independent reviewers remain unavailable and no owner annotations
are required. Preserve rights, privacy and all scientific gates.

P3 found zero additional confirmed families. The three large Deniz negative
groups cover 5, 10 and 19 rows. The last has semantic components of 9, 9
and 1. Connectivity cannot establish ancestry. Support remains provisionally
51 positive and 92 negative against 50 and 100. The eight-negative gap is
conditional. Defer repeated assessments until materially new provenance
or qualified independent reviewers become available.

## M19-P4 bootstrap compatibility

**2026-12-31 · PASS for bootstrap compatibility only.** Started with
`git --no-optional-locks status --short --branch -uall` and
`git rev-parse HEAD '@{u}'` on clean develop/v2.0 at
`9afbec50b64833188325a3cc2b98793599f4276d`, matching local upstream.
Owner-context read-only Git checks confirmed a clean detached sibling
at `5c88a683eba7d54ebbc8b908a1446fb3254b8057` before and after.

`git diff HEAD^ HEAD -- requirements-m06.txt scripts/windows_inventory.py`
and inline `.\.venv\Scripts\python.exe -IBS -` checks reconstructed
the M02/M03/M06/M08 pins with `git show` at both DEP-03 and its parent,
plus pip 25.0.1. All 53 installed distribution names and versions matched
the new set exactly. Only Starlette changed. The old `check_workspace()`
rejected the new inventory as expected. Changed only `APP_SHA` in
`scripts/research_env.py`. The same preflight then passed. Both inline
checks exited 0. No dependency changes.

| Application inventory | SHA-256 |
| --- | --- |
| Historical 1.10.0, rejected | `6c1746eaf2436c4c3d675c1abab94a9ba08f2c7415882946524c6cda37f7d9a5` |
| DEP-03 1.11.2, accepted | `1c28d2e6b314a3e0422605b4f39a706b2d0286325fc191f6773fe2136442bec6` |

### Focused regression evidence

From the primary checkout, both runs used the same command.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/test_research_env.py tests/test_research_authorization.py tests/test_research_orchestration.py
```

| Run | Passed | Failed | Skipped | Pytest time | Exit |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial | 117 | 0 | 0 | 13.44 s | 0 |
| Final, adding a mocked worker return and inventory recheck | 118 | 0 | 0 | 9.59 s | 0 |

Synthetic distributions, inert artifact bytes, mocked supervisors and
disposable journals covered drift, interpreter and lock rejection, gates,
changed source identity and preservation of previous evidence.
`git diff --stat` showed only the bootstrap, two test files and four
documents. `git diff --check` passed with Git LF-to-CRLF notices.

### Protected evidence and limits

Inline checks used `research_lifecycle.plan()`, M17 lock and distribution
comparison (55 packages plus pip), and `verify_local.release`, `recovery`,
`assets` and `research`. Six V1 files, two distinct backups and 19 assets
passed. All 169 files under `.research/runs/m19-*` matched before and
after by path, size, mtime, file ID and SHA-256. Rechecked nine O2 journal
filename digests and the recorded specification identity
`6d5abd1fd291a2e497e244bbbfb3f7b831b1d9d89f6e007312a2b9a8ba04c5f9`.
Only the bootstrap source differs from its recorded script set.

Current-code status replay and cross-version resume remain incompatible
by design. No live replay or historical edits. See [D120 and D121](DECISIONS.md#m19-p2-through-p4-2026-12-31)
and [identity limits](RESEARCH_ENVIRONMENT.md#m19-p4-bootstrap-compatibility).
Any future execution requires a new reviewed identity and separate consent.
Skipped unrelated product and frontend tests. No data workflows, annotation,
sealed access, model loading, GPU qualification, training or inference.
Research **NO-GO**, training **FALSE**, independent access **FALSE**.

## FC-02 focused remediation

**31 December 2026 · PASS for authorized scope.** Owner accepted the
[FC-01 report](CONSOLIDATION_AUDIT.md) at
`44c6d7d4d5eff9206b5da8964a97f4becdddc0ac`. Used
`git --no-optional-locks status -sbuall`, `git rev-parse HEAD '@{upstream}' main origin/main v1.0.0 'v1.0.0^{}'`,
`git rev-list --left-right --count 'HEAD...@{upstream}'` and `git worktree list`.
Clean develop/v2.0, 0/0. Owner-context `gh api repos/skaqibit/aegis-ai/branches`
matched V2 and remote main `f1911ed`. Local main and peeled tag stayed
`dfb3c2f`, tag object `a2dc367`. Owner-context
`git --no-optional-locks -C ../AEGIS-AI-research status -sb -unormal`
and `git -C ../AEGIS-AI-research rev-parse HEAD` confirmed clean detached
`5c88a68` before and after. Preflight Windows inventory matched DEP-03
`be3f8252…`. Reused P4 historical journal evidence without replay.

### FC-02 application and verification

[Decisions D122–124](DECISIONS.md#fc-02-2026-12-31). Commit `19a4c1d`
covers application changes with matching assets and M29 pins.
Commit `1adfdea` covers verification. One 30 s monotonic adapter budget,
35 s browser wait and no replay. Installed google-genai 3.11.1 supports
per-call GetModelConfig and GenerateContentConfig HTTP options. Intercepted
SDK requests showed 30 s and 5.5 s read limits with a simulated 24.5 s
lookup. Deadline, interruption, withholding, session expiry, revocation,
privacy and capacity checks passed. No guaranteed cancellation. Scanner
and both Playground paths share eligibility. Developer Hub distinguishes
managed and standalone authentication without advertising production docs.

Ran the following from the primary root. Durations are tool-reported for
test suites, stopwatch wall times for npm and CLI rows. All test rows
exited 0 with zero failures and skips. One pairing case already included
in security was deliberately deselected from the packaging run.

| Selection | Result | Duration |
| --- | --- | ---: |
| Initial SDK and buffered output | 21 passed, all repeated in security | 30.80 s |
| Default / security / private collection only | 304 / 91 / 401 collected, no stderr | 2.06 / 4.28 / 6.48 s |
| Security selection including verifier tests | 91 passed | 30.29 s |
| M29, pairing and five named launcher functions | 87 passed, one deselected | 10.75 s |
| TypeScript | PASS | 16.104 s |
| ESLint, initial and after browser test edits | PASS, zero warnings | 20.552 / 9.288 s |
| Vitest | 78 passed in seven files | 1.90 s (7.481 s wall) |
| Staged Chrome Playwright | Three intercepted workflows passed | 33.379 s |
| Production candidate / repeat | PASS including typecheck | 21.553 / 33.088 s |
| Windows inventory / static diagnostic | PASS / HEALTHY, nine runtime passes | 1.250 / 0.850 s |

**259 distinct cases** across 178 Pytest, 78 Vitest and three mocked
Playwright workflows. Collection, repeat checks and static checks add
no cases. No complete acceptance run. The following focused invocations
use the existing environments. Use fresh staging paths for any later build.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
@'
from tempfile import TemporaryDirectory
import pytest
with TemporaryDirectory() as tmp:
    raise SystemExit(pytest.main(["-q","--tb=no","-p","no:cacheprovider","--basetemp",tmp+"/cases","tests/test_generation.py::test_sdk_offline","tests/test_buffered_output.py"]))
'@ | .\.venv\Scripts\python.exe -B -
.\.venv\Scripts\python.exe -IBS -c "import sys;sys.path.insert(0,'.');from scripts import verify_local as v;print(v.sdk(v.ROOT));print(v.python_tests(False,True))"
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
@'
from tempfile import TemporaryDirectory
from unittest.mock import patch
import pytest
from backend.app.core.firewall import engine
names = ['credential_lifecycle_and_no_disclosure','rejected_arguments_are_private',
         'vault_failures_are_sanitized','native_adapter_with_mocked_advapi',
         'concurrent_start_reuse_and_stale_metadata']
with TemporaryDirectory() as tmp, patch.object(engine,'FrozenDetector') as detector, patch('joblib.load',side_effect=AssertionError) as load:
    detector.return_value.ready = True
    detector.return_value.detect.side_effect = AssertionError
    result = pytest.main(['-q','--tb=no','-p','no:cacheprovider','--basetemp',tmp+'/cases',
                          'tests/test_windows_package.py','tests/test_pairing.py',
                          '--deselect=tests/test_pairing.py::test_http_origin_identity_and_manual_flow',
                          *['tests/test_launcher.py::test_'+n for n in names]])
    load.assert_not_called()
    detector.return_value.detect.assert_not_called()
    raise SystemExit(result)
'@ | .\.venv\Scripts\python.exe -B -
```

Collection used the following isolated, collection-only children with
plugin autoload disabled. Neither real inference nor a provider is needed.

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
@'
import subprocess,sys
for mode in ('default','security','private'):
    child = subprocess.run([sys.executable,'-B','-c',"""
import sys,pytest
from unittest.mock import patch
from scripts import verify_local as v
from backend.app.core.firewall import engine
with patch.object(engine,'FrozenDetector',side_effect=AssertionError),patch('joblib.load',side_effect=AssertionError):
    mode=sys.argv[1]
    raise SystemExit(pytest.main(['--collect-only','-q','--tb=no','-p','no:cacheprovider',*v.selection(mode=='private', mode=='security')]))
""",mode],capture_output=True)
    print(mode,child.returncode,child.stdout.decode(errors='replace').splitlines()[-1],len(child.stderr))
    assert child.returncode==0
'@ | .\.venv\Scripts\python.exe -B -
```

Frontend and installation commands, omitting timing wrappers. Browser
previews ran from the isolated candidate directory before promotion.
The lint command was repeated after final browser edits.

```powershell
npm.cmd --offline --ignore-scripts --prefix frontend run typecheck
npm.cmd --offline --ignore-scripts --prefix frontend run lint -- --max-warnings=0
npm.cmd --offline --ignore-scripts --prefix frontend test -- --no-cache --no-fsModuleCache
npm.cmd --offline --ignore-scripts --prefix frontend run build -- --outDir .cache/fc02/candidate/dist
npm.cmd --offline --ignore-scripts --prefix frontend run build -- --outDir .cache/fc02/repeat/dist
Push-Location frontend/.cache/fc02/candidate
try { node.exe --test --test-reporter=tap ../../../e2e/readiness.test.mjs ../../../e2e/input.test.mjs ../../../e2e/coverage.test.mjs; $result=$LASTEXITCODE } finally {Pop-Location}
if($result){exit $result}
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

### FC-02 assets

Inline `.\.venv\Scripts\python.exe -IBS -` checks compared raw file maps
and exact tree membership with `windows_package.verify_tree`. Both fresh
builds agreed byte for byte. Reviewed the four expected changes, entry
references and selected secret patterns. Fifteen entries stayed identical.
Verified the old manifest and tree before a recoverable same-volume rename.
Kept the previous dist and manifest in ignored `.cache/fc02/`.
Verified the active tree against the separate repeat and checked the
previous tree again. Measured the manifest first, then the application
and full structured fingerprints before updating the corresponding pins.

| File or inventory | SHA-256 |
| --- | --- |
| `index.html` | `125678d761f74adb7bbabd19f6c6d4dcf8821e3aa6ff8221301cd7b2061b3c00` |
| `assets/index-B2lFDF_i.js` | `babed4dca4d8ca03bc2324da505876f2932a2f5e93e34923bc17b3edf2767b31` |
| `assets/DecisionPie-COpxIH3W.js` | `5dcb004c1bbfee64951d7cab18c53ba46fd50374eff7b95bc63d2348edf19d56` |
| `assets/translations-BNfMJi6x.js` | `762359fab733605043eaa2457fd847f0ce0cd75a7b7d6f8c6ee26858f6e548e9` |
| `launcher/assets.json` (19 files) | `d15f740a6fc49e1549099b3ef5372d4880defef767b327749f7e621996394667` |
| M29 application (76 files) | `23f8bb3b576f697fe7992e96dd9921ec67d2207a7e55e8fb685259cb7c9068e7` |
| M29 full | `b946ad5abb362a34dece4aeffd56fe135a4697a03c52343c344de07b381e53fe` |

### FC-02 preservation and exceptions

Inline `-IBS` metadata comparisons before and after matched 53 application
and 56 research distributions including pip 25.0.1, 243 installed npm
entries and the unchanged P4 application fingerprint. Starlette remained
1.11.2. The final combined check exited 1 in sandbox (2.447 s wall)
when the verifier's isolated Git child returned 128 on the tag check.
Owner-context retry succeeded (exit 0, 4.079 s including sibling Git).
Verified `release`, `recovery`, `research`, `assets`, M29, both separate
copies and six V1 files. No permission or trust changes. Sandbox Git
index writes were denied. Used owner-context Git staging and local commits.
`git diff --check` passed with existing LF-to-CRLF notices.
An inline `-IBS` check of 40 Markdown files compared 782 relative
references (332 fragments) against project paths and derived heading
anchors. No missing target or likely broken anchor found. This was a
local check without rendering or external URL validation.

FC-SEC-01/02/03 remain open. No pip or lock change, private record access,
journal operation, model loading, scientific execution, live provider,
installer qualification, GitHub change or push. Research NO-GO, training
FALSE, independent access FALSE. Release and distribution blocked.
External deployment unauthorized. FC-03 awaits owner approval.

## FC-03 documentation consolidation

**2027-01-01 · Prepared for owner review (documentation-only).** Started
on clean `develop/v2.0` at `7dd1a25ef1ff182f81b6809546b3bdc1e614f34b`
(tracking `origin/develop/v2.0`). Local `main` and peeled `v1.0.0`
remained at `dfb3c2f`, tag object `a2dc367`, and `origin/main` at
`f1911ed` (with `starlette==1.10.0` verified read-only via `git show`).
Sibling `AEGIS-AI-research` remained clean and detached at `5c88a68`.

### Scope and dispositions

Reconciled `FC-DOC-01` through `FC-DOC-10` without modifying source code,
dependency files, lockfiles, datasets, models, `APP_SHA`, M29 pins,
GitHub settings or historical audit findings. Added `--only-binary=:all:`
to the optional M08 command in [README](../README.md#optional-m08-security-playground)
to match [Install once](../README.md#install-once) (`FC-SEC-03` /
`FC-DOC-09`). Updated [CONSOLIDATION_AUDIT.md](CONSOLIDATION_AUDIT.md)
with the full `FC-DOC-01`–`FC-DOC-10` disposition table.

Changed Markdown files: `README.md`, `docs/ARCHITECTURE.md`,
`docs/BACKEND.md`, `docs/CONSOLIDATION_AUDIT.md`, `docs/LAUNCHER_PLAN.md`,
`docs/M19_INFRASTRUCTURE.md`, `docs/M19_READINESS.md`,
`docs/M30_AUDIT.md`, `docs/PROGRESS.md`, `docs/ROADMAP.md` and
`docs/V2_FOUNDATION.md`.

### Verification

| Check | Result | Exit |
| --- | --- | ---: |
| `.\.venv\Scripts\python.exe -IBS .\diagnose.py` | `HEALTHY` (static checks only; 9 runtime PASS; Gemini and build tools `NOT_REQUIRED`) | 0 |
| `.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py` | M29 reference matched `b946ad5abb362a34dece4aeffd56fe135a4697a03c52343c344de07b381e53fe` | 0 |
| Internal Markdown link and anchor check (40 files) | 814 internal links, 358 fragments, 0 broken (inline `-IBS` Python check) | 0 |
| `git diff --check` | No whitespace errors (LF-to-CRLF working-copy notices only) | 0 |

Read-only preflight also verified live `.venv` `APP_SHA`
`1c28d2e6b314a3e0422605b4f39a706b2d0286325fc191f6773fe2136442bec6`
(53 distributions, `starlette==1.11.2`, `pip==25.0.1`) and research
`.venv-train` `pip 25.0.1` via `-B -m pip --version`.

### Remaining limits and next gates

No tests, builds, installs, upgrades, training, provider requests,
commits, pushes, merges or tags were run. Historical test counts (M30 549,
DEP-03 496, M19-P4 118, FC-02 259) were not re-run. `FC-SEC-01` (pip
25.0.1 advisory exposure), `FC-SEC-02` (public `main` Starlette 1.10.0),
`M30-02`–`M30-06`, `FC-04` and `FC-05` remain open. Research remains
**NO-GO** (`authorized: false`, `independent_access: false`). Public
release and distribution remain **BLOCKED**; external deployment is
**NOT_AUTHORIZED**. Stopped for owner review.

## FC-SEC-01 isolated pip qualification

**2027-01-01 · `QUALIFICATION_PASS` · existing-environment adoption
`PENDING_OWNER_APPROVAL`.** Both accepted environments (`AEGIS-AI\.venv`
and `AEGIS-AI-research\.venv-train`) remain unmodified at CPython `3.12.10`
and `pip 25.0.1`. No `APP_SHA`, M29 pin, requirement, lockfile or Git
history was changed.

### Reassessed advisory scope

The previously recorded `26.2.0` floor is **not sufficient** because
`CVE-2026-133949` / [GHSA-jg88-vh4g-v698](https://github.com/advisories/GHSA-jg88-vh4g-v698)
(Critical, CVSS 9.3, CWE-295; related upstream `certifi`
[GHSA-6q48-6c7w-9gw2](https://github.com/advisories/GHSA-6q48-6c7w-9gw2))
affects `pip < 26.2.2` (fixed `26.2.2`). `CVE-2025-8869` /
[GHSA-4xh5-x5gv-qwph](https://github.com/advisories/GHSA-4xh5-x5gv-qwph)
is corrected to affected `<= 25.2`, fixed `25.3`, Moderate; CPython
`3.12.10` implements PEP 706 (`tarfile.data_filter`) natively, bypassing
pip's `_untar_without_filter` fallback path. All six FC-01 advisories
plus `CVE-2026-133949` are addressed by candidate `pip==26.3.1`
(released `2026-12-10`, vendored `certifi==2026.10.23`).

### Disposable qualification evidence

- Workspace: disposable folder under `%TEMP%`. Not found when checked on
  2027-01-01, so the raw evidence files are unavailable. The results below
  are as reported and have not been re-verified. Re-run before adoption.
- Base Python `BASE_SHA` verified:
  `4d6f5f81a4bca11191c4c7c6b43632694d0a4ce74e068619d8fdc161d469859a`
- Live PyPI metadata (`pypi-pip-26.3.1.json`, `yanked: False`):
  `bba80d3b44d5680a8ed3b8a432778165efa7c5e5e8414a3c5512e0495ca023a6`
- Official wheel `pip-26.3.1-py3-none-any.whl` (`1,951,159` bytes,
  `yanked: False`, uploaded `2026-12-10T06:47:33.919026Z`):
  `5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb`
- Wheel `RECORD` SHA-256 (`513` files):
  `9bf969b69ae09bc2baede12b84a6f5f210f670ad3863b80cae4f19e5b2b80678`
- `m17_resolved.json` (`701,361` bytes):
  `b95b473c57dc0b9399436a263b1981be1c1971165d549e863ed11b96d74e5dd2`
- `qualification_results.json`:
  `5a03615883c31fccf21a8a7511fb3a6c8ef038831dd8d8594c778930ed56f188`

| Test ID | Result | Exit | Detail |
| --- | --- | ---: | --- |
| `T1_version_and_check` | PASS | 0 | `pip 26.3.1` \| `No broken requirements found.` |
| `T2a_binary_only_install_and_cli` | PASS | 0 | Synthetic wheels + `aegis-qual-cli.exe` (`QUAL_CLI_OK 42`) |
| `T2b_binary_only_rejects_sdist` | PASS | 1 *(expected)* | Rejected source tarball under `--only-binary=:all:` |
| `T3a_require_hashes_valid` | PASS | 0 | Installed with matching SHA-256 hashes |
| `T3b_require_hashes_rejects_mismatch` | PASS | 1 *(expected)* | Rejected tampered SHA-256 hash |
| `T4_noop_install_with_legacy_egg_info` | PASS | 0 | `already_satisfied=True`, `pip check` clean (`#14483`) |
| `T5_m17_offline_closure_and_report_schema` | PASS | 0 | Read-only 55-wheel M17 closure vs. `requirements-m17.lock` (`0` mismatches, `report_version=1`) |
| `T6_cleanup_and_pip_check` | PASS | 0 | Clean uninstall + `pip check` |

In-memory `APP_SHA` projection only (no file edited):
current `1c28d2e6b314a3e0422605b4f39a706b2d0286325fc191f6773fe2136442bec6`
(`pip==25.0.1`) → projected
`c212cf101fb5d454c142324bdf400494caca85a2b98167acb53a859fe2457c90`
(`pip==26.3.1`). Adoption in either existing environment remains pending
separate owner approval, caching `pip-25.0.1-py3-none-any.whl` for rollback,
and explicit bootstrap/test updates (preserving cross-version O2 journal
incompatibility).

### Separate Python runtime advisory (`CVE-2026-115557`) — OPEN

CPython `3.12.16` (released `2026-10-25`, source-only per PEP 693 — no
official `python.org` Windows binary installer) added a built-in `ssl`
module denylist rejecting the compromised eMudhra intermediate CA keys.
Both existing environments run CPython `3.12.10` (`< 3.12.16`). Upgrading
`pip` alone does **not** resolve `CVE-2026-115557` at the interpreter
layer. App runtime `requirements-m06.txt:5` already pins
`certifi==2026.11.20` (`>= 2026.10.19`). Any interpreter upgrade requires
a separate runtime-security mission covering `BASE_SHA`, `hosting.PYTHON`,
M29 `INTERPRETER`, `diagnose.py`, research bootstrap and native wheel
compatibility.

### FC-SEC-04 Python runtime planning correction

**2027-01-01 · Read-only release & wheel metadata assessment (no installation).**

- **Python `3.13.18` corrected:** Released `2026-10-25` under PEP 719
  security-fixes-only mode — **source-only**, no official `python.org`
  Windows binary installers (`3.13.17` was the last 3.13 bugfix release
  with binary installers). Removed as an official Windows installer candidate.
- **Option A candidate — Python `3.14.11`:** Released `2026-12-08`
  (no `3.14.12` exists). Latest supported `3.14` maintenance release with
  official Windows binary installers (64-bit, 32-bit, ARM64, embeddable).
  Includes the `CVE-2026-115557` `ssl` denylist fix shipped in `3.14.10`.
- **Live read-only wheel metadata audit (no downloads or installs):**
  - **Application & M08 (`52/52` compatible):** All 35 launcher pins and
    17 optional M08 pins have non-yanked `cp314-cp314-win_amd64`,
    `cp311-abi3-win_amd64` (`cryptography`), or `py3-none-any` wheels on
    PyPI (`0` missing; 11 native: `MarkupSafe`, `PyYAML`, `SQLAlchemy`,
    `cffi`, `charset-normalizer`, `cryptography`, `numpy`, `pydantic_core`,
    `scikit-learn`, `scipy`, `websockets`).
  - **M17 research (`55/55` compatible at metadata level):**
    `torch-2.16.0+cu132-cp314-cp314-win_amd64.whl` is listed on
    `download.pytorch.org/whl/cu132/torch/`. Nine other native packages
    have `cp314`/`abi3` wheels (`hf-xet`, `kernels`, `markupsafe`, `numpy`,
    `pydantic-core`, `pyyaml`, `regex`, `safetensors`, `tokenizers`),
    12 `nvidia-*` packages in `requirements-m17.lock` are Python-minor-independent
    `py3-none-win_amd64` DLL wheels, and 33 are `py3-none-any`.
- **Limits & provenance:** Wheel metadata availability does **not** verify
  runtime behavior, V1 frozen `joblib` deserialization/parity
  (`models/aegis_detector.joblib`, `models/comparison.joblib`), or CUDA
  execution on `3.14.11`. Moving to `3.14.11` would require a **new
  research lock** (new `cp314` wheel hashes), updated `BASE_SHA`,
  `hosting.PYTHON`, M29 `INTERPRETER`, `diagnose.py`, `research_env.py`,
  `research_gpu.py`, `verify_local.py`, and related tests, and would break
  cross-version O2 journal replay. Existing `3.12.10` installations, both
  venvs (`pip 25.0.1`), `APP_SHA`, M29 pins and historical evidence remain
  unchanged pending owner approval.

## FC-SEC-01 local pip adoption, 2027-01-02

- Project .venv upgraded from pip 25.0.1 to 26.3.1. Wheel SHA-256 matched
  5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb.
- pip check: no broken requirements. Pytest: 1095 passed before and after.
- Manual launcher smoke test: login, one scan (REVIEW) and stop worked.
- Open: new virtual environments still start with the older bundled pip.

## FC-SEC-01 new-environment pip setup docs, 2027-01-02

- Updated `README.md` (`### Install once`) and `docs/BACKEND.md`
  (`## Start locally`) with a hash-verified `pip==26.3.1` upgrade block using
  an inline `$env:TEMP` ASCII pin file (removed in `finally`) and
  `--only-binary=:all: --require-hashes --no-deps --upgrade`. No new
  requirements file added.
- Disposable venv verification outside the repository
  (`%TEMP%\aegis-pip-26-3-1-check\.venv`, created from
  `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`,
  Python 3.12.10, starting at `pip 25.0.1`):
  - Sandboxed run failed to reach PyPI (`getaddrinfo failed`) as expected and
    triggered the `$LASTEXITCODE` guard (`pip upgrade failed`, exit 1).
  - Re-ran only the exact PowerShell upgrade block with network access: exit 0,
    uninstalled `pip-25.0.1`, installed `pip-26.3.1` matching SHA-256
    `5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb`,
    `pip --version` reported `pip 26.3.1`, and `Test-Path $pipPin` returned
    `False`.
  - Removed the disposable venv (`Test-Path` returned `False`). Project `.venv`,
    models, databases, scripts, tests and locks were not modified.
- Skipped checks: Pytest, Vitest, Playwright, builds and launcher checks were
  not run for this docs-only change.
- **OPEN:** `scripts/research_env.py` `APP_SHA`
  (`1c28d2e6b314a3e0422605b4f39a706b2d0286325fc191f6773fe2136442bec6`) no longer
  matches the upgraded project `.venv` (`pip 26.3.1`), and
  `scripts/research_env.py` (`APP_SHA`, lines 115 and 208),
  `scripts/research_pilot.py` (line 242), `scripts/research_quality.py`
  (line 101), `tests/test_research_env.py` (lines 23 and 54), and
  `tests/test_verify_local.py` (line 229) still assume `pip 25.0.1`. Left
  unchanged pending separate authorization.
