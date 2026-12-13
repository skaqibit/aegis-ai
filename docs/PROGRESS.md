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
