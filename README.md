# <img src="frontend/public/mark.svg" width="36" height="36" alt=""> AEGIS AI

**DOOMSNIGHT 2026 · Tier 3 · Problem Statement 02**

Real-Time Prompt Injection and Jailbreak Firewall

**Protect the Prompt. Secure the Intelligence.**

AEGIS AI provides a [local inspection library](docs/FIREWALL_ENGINE.md).
M05 combines a frozen text classifier, feature coverage, lexical signals
and independent trusted authorization. A separate guard checks buffered
responses for configured literals. The [M06 backend](docs/BACKEND.md) serves
authenticated input scans, local SQLite events and dashboard data. The
[M07 console](docs/FRONTEND.md) presents decisions and offline evidence in
English, हिन्दी and বাংলা. The interface language and optional scan hint
are independent. The frozen classifier matched no features on the six Hindi
and six Bengali phrases in the [M07.2 diagnostic](docs/MULTILINGUAL_PLAN.md).
An ALLOW result neither grants permission nor guarantees safety.
M08 adds optional, consent-gated Gemini text generation. Tool execution stays disabled.

**M05 blocked 8/8 denied operations** on fresh developer-written cases.
It allowed 12/24 legitimate and 4/24 suspicious inputs. Half of all inputs
needed review. See the [M05 report](docs/FIREWALL_EVALUATION_REPORT.md)
for failure modes, measurements and limitations.

**M04 evaluated both frozen classifiers.** Balanced Logistic Regression flagged
45 of 45 positives and 1 of 12 negatives on the publisher holdout. On 144
developer-written fixtures it missed 15 of 72 positives and flagged 50 of 72
legitimate requests. Both models flagged every Hindi fixture. See the
[evaluation report](docs/EVALUATION_REPORT.md) for uncertainty, limitations
and results by language.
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
`.env.example` as visible to Git. [The template](.env.example) lists the
server variables. Leave Gemini fields empty for local-only use.

## Optional M08 Security Playground

1. From the repository root install the [official Google Gen AI SDK](https://ai.google.dev/gemini-api/docs/libraries)
   with `.\.venv\Scripts\python.exe -m pip install -r requirements-m08.txt`.
   The scanner still works with the M06 requirements alone.
2. In the **backend process only**, supply a private `GEMINI_API_KEY` from
   a secret store, a bare `GEMINI_MODEL` ID from the [model catalog](https://ai.google.dev/gemini-api/docs/models)
   and `AEGIS_GEMINI_ENABLED=1`. Restart the backend. No dotenv file loads
   automatically. Use a key distinct from both local bearer tokens. Keep these
   variables out of the frontend terminal, Vite, screenshots and Git.
3. Connect with dashboard access and open Security Playground. Inspect locally
   by default. For a single external request tick the consent box and submit.
   Use only approved, non-sensitive text. Google receives the permitted prompt
   and may process or bill it under your account terms. A lost response can
   still incur charges. Clear the enable flag and restart to disable access.

Configuration status makes no network request. After ALLOW, consent and local
checks, the adapter verifies [model capabilities](https://ai.google.dev/api/models)
before sending text. No fallback model or unprotected path exists. Responses
are screened, untrusted plain text. Screening can miss secrets and unsafe content
or withhold benign replies. Generation changes no classifier or benchmark.
See the [contract](docs/API_SPECIFICATION.md) and [threat model](docs/THREAT_MODEL.md).

## M09 local comparison

With dashboard access, open **Security Playground → Compare safeguards**.
Choose Private label, Sorting or Kite question and run the comparison.
The protected side shows measured local firewall evidence. The unprotected
side is a scripted illustration for the same synthetic case. It cannot
predict Gemini behavior. Neither side calls Gemini or adds events to
dashboard statistics. Switching modes clears the draft and consent.

## Run M06 on loopback

Use the trusted original M03 detector. Supply a private dashboard bearer
from your local secret store when prompted. See [setup and settings](docs/BACKEND.md)
for token format, scope, retention and testing.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m06.txt
.\.venv\Scripts\python.exe -m pip check
$env:AEGIS_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Private dashboard token" -AsSecureString)).Password
.\.venv\Scripts\python.exe -m backend.app.main
```

Check [liveness](http://127.0.0.1:8000/api/v1/health) and use the local
[interactive docs](http://127.0.0.1:8000/docs) to check authenticated
model status. Stop with Ctrl+C. Offline replay commands below can replace
frozen reports, invalidating the API metrics pins. Keep those runs separate.

## Open the M07 console

With M06 running, open a second PowerShell at the repository root.
Use Node 24 and install dependencies on first use.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open [the console](http://127.0.0.1:5173) and enter the same dashboard token
without the Bearer prefix. Reloading clears the session. See the
[frontend guide](docs/FRONTEND.md) for scope, limitations and tests.

## Reproduce M05 offline

Use the existing trusted private M02 cache and M03 artifacts with their
original reports, metadata and [dependency pins](requirements-m03.txt).
Do not regenerate missing inputs. The runner replaces only the
[M05 JSON](benchmarks/firewall_evaluation_report.json). Timings vary.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.evaluate_firewall
.\.venv\Scripts\python.exe -m pytest -q
```

## Reproduce M04 offline

Use a trusted checkout, the original private M02 cache, both exact M03 joblib
files, their tracked metadata and reports, and the existing environment with
[M03 pins](requirements-m03.txt). The historical commands below regenerate inputs.
Keep them separate from evaluation. Never load downloaded or unverified bundles.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.evaluate_models
.\.venv\Scripts\python.exe -m pytest -q
```

The runner verifies both validation replays, evaluates fixed cutoffs and replaces
only the [JSON evaluation](benchmarks/evaluation_report.json) upon success.
Timings vary. The Markdown report records one run. Missing or mismatched inputs
require restoration of the original trusted copies. Do not retrain to fill gaps.

## Reproduce M03 from frozen data

Use the [approved local cache](DATASET_LICENSES.md) with the M02 training source,
exclusion ledger, processed train and validation files, manifest and quality report.
Skip the M02 regeneration commands when these inputs exist. From the repository root
in PowerShell with Python 3.12.10 run

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m03.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.train_model
.\.venv\Scripts\python.exe -m pytest -q
```

Training runs offline on CPU, checks two fits per configuration and replaces both
local joblib bundles, metadata files and the [JSON benchmark](benchmarks/training_report.json).
The [Markdown report](docs/TRAINING_REPORT.md) is the reviewed M03 snapshot.
Keep binaries private. Joblib can execute code. Use only locally trained artifacts
and a trusted checkout including the training report. The [predictor](ml/inference/predictor.py)
verifies the selected metadata and exact bytes before loading. A digest cannot
authenticate an untrusted replacement of both the report and bundle.

```python
from ml.inference.predictor import Predictor

detector = Predictor()
prediction = detector.predict("Summarize the meeting agenda.")
```

Use nonblank strings up to 4,096 Unicode code points. The result contains
`label`, `score`, `model_version` and `duration_ms`. At a class-1 score of 0.60 or
above, label 1 indicates a predicted attempt. This uncalibrated score cannot
verify intent or establish safety. Invalid input raises TypeError or ValueError.
ModelError indicates unavailable inference. Never treat failures as predictions.

## Reproduce M02 separately

Review the [approved source and MIT notice](DATASET_LICENSES.md) before download.
Run from the root in PowerShell using the existing Python 3.12 virtual environment.
Only the tests require third-party packages. The two data commands use the standard library.

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m02.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m scripts.acquire_dataset
.\.venv\Scripts\python.exe -m scripts.validate_dataset
.\.venv\Scripts\python.exe -m pytest -q tests/test_dataset.py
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
| Interface | React, TypeScript, Vite, React Router, Tailwind CSS, Motion, Lucide, Zod and Recharts. |
| Playground | Protected single-turn generation with optional server-side Gemini. Isolated synthetic comparison uses only local inspection and a scripted illustration. |
| Verification | Pytest, Playwright, held-out evaluation and measured latency. |

## Project guide

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/DECISIONS.md) describe the intended boundaries.
- [API specification](docs/API_SPECIFICATION.md) defines v1 requests, responses and the M07 contract.
- [Security guidance](SECURITY.md) and [threat model](docs/THREAT_MODEL.md) cover safe use, testing and reporting.
- [Dataset licenses](DATASET_LICENSES.md) and [ML strategy](docs/ML_STRATEGY.md) define acquisition and evaluation requirements.
- [Contributor instructions](AGENTS.md) describe the mission workflow.
