# AEGIS AI

**DOOMSNIGHT 2026 · Tier 3 · Problem Statement 02**

Real-Time Prompt Injection and Jailbreak Firewall

AEGIS AI is a planned local-first firewall for LLM applications. It will inspect
input before a model call and screen the response before releasing it. A configurable
policy will combine rules and a text classifier, then explain each decision with
reason codes. Some attacks may pass inspection and some legitimate requests may be blocked.

**M02 prepares a local dataset.** The [quality report](docs/DATASET_REPORT.md)
records 629 training, 52 validation and 57 reserved test rows. No model training,
application implementation or performance evaluation has taken place.
See [progress](docs/PROGRESS.md) for verification and [the roadmap](docs/ROADMAP.md)
for mission boundaries.

## Check the local environment

Run these checks from the repository root in PowerShell with the existing Python 3.12 environment.

```powershell
git status
git branch --show-current
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip --version
git check-ignore -v -- .env .venv/
git ls-files --others --cached --exclude-standard -- .env.example
```

The last two commands should identify the private paths as ignored and list
`.env.example` as visible to Git. M01 needs no API key or dependency installation.
[The template](.env.example) contains empty fields reserved for the optional Gemini
integration. Leave them empty for local use. Use `npm.cmd` on Windows for future frontend work.

## Reproduce M02

Review the [approved source and MIT notice](DATASET_LICENSES.md) before download.
Run from the root in PowerShell using the existing Python 3.12 virtual environment.
Only the tests require third-party packages. The two data commands use the standard library.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m02.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.acquire_dataset
.\.venv\Scripts\python.exe -m scripts.validate_dataset
.\.venv\Scripts\python.exe -m pytest -q
git check-ignore -- datasets/raw/train.jsonl datasets/processed/test.jsonl
```

Only the first retrieval needs public Hugging Face access. Acquisition checks size,
Git blob ID and SHA-256 and reuses verified files. Add `--offline` to require a
populated cache. A mismatch stops processing. Inspect the cache privately and
move any damaged file aside before retrying. Do not disable integrity checks.
The [source manifest](datasets/metadata/manifest.json) uses the raw files' write
times in UTC. Fresh retrievals change these timestamps.

Validation runs offline and regenerates the local UTF-8 JSONL files in
`datasets/processed/` (train, validation, test and exclusions), the
[JSON report](benchmarks/dataset_report.json) and [Markdown report](docs/DATASET_REPORT.md).
Use only outputs from a successful run. Compare split SHA-256 digests against the
reviewed JSON report before fitting. Keep both raw and processed directories private.
See [ML strategy](docs/ML_STRATEGY.md) for the schema, exclusions and evaluation limits.

## Planned system

| Area | Design |
| --- | --- |
| Inspection | Rules plus Logistic Regression with word and character TF-IDF features. Compare a Linear SVM on the same splits. |
| Service | Python 3.12, FastAPI, SQLAlchemy and local SQLite for minimal event metadata. |
| Interface | React, TypeScript, Vite, Tailwind CSS, shadcn/ui, Motion, Lucide and Recharts. |
| Playground | Isolated protected and unprotected runs with synthetic examples. Gemini is optional and server-side. |
| Verification | Pytest, Playwright, held-out evaluation and measured latency. |

## Project guide

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/DECISIONS.md) describe the intended boundaries.
- [API specification](docs/API_SPECIFICATION.md) defines proposed request and response shapes.
- [Security guidance](SECURITY.md) and [threat model](docs/THREAT_MODEL.md) cover safe use, testing and reporting.
- [Dataset licenses](DATASET_LICENSES.md) and [ML strategy](docs/ML_STRATEGY.md) define acquisition and evaluation requirements.
- [Contributor instructions](AGENTS.md) describe the mission workflow.
