# <img src="frontend/public/mark.svg" width="36" height="36" alt=""> AEGIS AI

**Protect the Prompt. Secure the Intelligence.**

**Owner and Developer** — SK AQIB (0xAqib)

**Development** — Independent Personal Project

An LLM can mistake untrusted text for instructions or disclose information in
a reply. AEGIS AI inspects a prompt locally, explains the risk and holds or
blocks requests under a server-owned policy. Optional Gemini generation adds
a separate output check before any reply reaches the browser.

[Windows launcher](docs/WINDOWS_LAUNCHER.md) · [API](docs/API_SPECIFICATION.md) · [Architecture](docs/ARCHITECTURE.md) · [Security](SECURITY.md) · [Verification record](docs/PROGRESS.md)

## How it works

| Layer | Implementation |
| --- | --- |
| Console | React, TypeScript, Vite, Tailwind CSS, Recharts and Zod. Command Center and Threat Monitor use retained events. Threat Scanner explains one decision. ML Laboratory separates evaluation populations. Policy Center, Developer Hub and Settings expose policy, routes and session state. |
| Loopback API | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy and SQLite. Dashboard credentials grant console access. Scan credentials permit scanning, model status and their own authentication lifecycle. |
| Firewall | Lexical rules, context and a frozen scikit-learn Logistic Regression classifier using word and character TF-IDF. Trusted operation restrictions take precedence. The comparison Linear SVM stays offline. |
| Security Playground | Local inspection by default. Optional Google Gen AI SDK calls require explicit consent and ALLOW. Responses pass through a buffered output guard. Fixed synthetic comparisons never call a provider. |

**ALLOW** grants no rights and cannot guarantee safety. **REVIEW** holds
uncertain requests. **BLOCK** stops processing. REVIEW and BLOCK never invoke Gemini.
No tools execute. The console offers English, हिन्दी and বাংলা interfaces.
You can enter mixed-language Unicode text without a scan hint. Detection
has no independent validation for any language. See the
[language capability matrix](docs/MULTILINGUAL_PLAN.md#m23-e-capability-boundaries).

## Windows quick start

This remains a prepared private checkout. The [M29 packaging guide](docs/WINDOWS_PACKAGING.md)
describes a read-only inventory and isolated Windows lifecycle tests.
No installer, detector download or distribution approval is provided.
The [M30 engineering audit](docs/M30_AUDIT.md) records the verified
checkout and blocked public release. [DEP-03](docs/M30_AUDIT.md#dep-03-disposition)
addresses four Starlette advisories with version 1.11.2. The
[consolidation audit](docs/CONSOLIDATION_AUDIT.md) tracks FC-01/FC-02
evidence and open items (`FC-SEC-01`, `FC-SEC-02`, release blockers and
the research **NO-GO** hold). FC-03 documentation reconciliation awaits
owner review.

### Version identities

These identifiers describe distinct layers and are intentionally separate.

| Layer | Current identifier | Notes |
| --- | --- | --- |
| Development track / branch | `develop/v2.0` | AEGIS AI 2.0 working branch |
| Baseline release tag | `v1.0.0` (`dfb3c2f`, tag `a2dc367`) | Frozen local V1 release reference |
| FastAPI application metadata | `1.0.0` | Declared in `backend/app/api/application.py` |
| Frontend package manifest | `0.7.0` | Declared in `frontend/package.json` |
| Frozen detector / firewall engine | `aegis-m03-v1` / `aegis-m05-v1` | Pinned local V1 model and rules/policy engine |

After [one-time setup](#install-once), double-click **Start-AEGIS.cmd**.
Keep the launcher window open. When the browser opens, check the exact
loopback address against the launcher. Select **Dashboard** or **Scan only**,
choose **Sign in with AEGIS Launcher** and press **A** in the launcher.
Choose **Yes** only for your own request when the origin, access level and
eight digits match. Approval expires after 60 seconds. For manual dashboard
access choose **Manual sign-in** and press **M** for a one-use code.
Never type the **R** API key or a provider key into this page.

**Status-AEGIS.cmd** checks the launcher. **Stop-AEGIS.cmd** requests
shutdown. **Configure-AEGIS.cmd** optionally saves, replaces, disables or
removes Gemini credentials. Local scanning needs no provider. Saving a key
never authorizes a submission. Read the [operator guide](docs/WINDOWS_LAUNCHER.md)
for first-time setup, private login, offline options, recovery and limitations.

### Prerequisites

Use a trusted local checkout on a private Windows machine. Run commands from
the repository root in Windows PowerShell 5.1. A prepared launcher needs
its own `.venv` with Python **3.12.10**, the complete M06 pin chain
(including M02 test packages), application files, a matching production
`frontend/dist`, the private detector and a writable local profile for
control and SQLite. Use a current desktop browser for the console.

Building the UI uses Node and npm (verified with 24.22.3 and 11.19.1).
Git supports checkout and release verification. A prebuilt launch needs
none of these. Gemini and its SDK are optional. CUDA, research environments
and datasets play no part in local launch.

**Required private file** — The original `models/aegis_detector.joblib`
is intentionally excluded from Git. Restore it from a trusted local
archive with the matching tracked metadata and reports. A clone alone can
serve diagnostics but cannot scan. The local dataset and `models/comparison.joblib`
are needed for full offline evaluation and test coverage. Never load unknown
joblib files. They can execute code. Follow [verified recovery](docs/V2_FOUNDATION.md#recovery-inventory).

For contributor checks, see [local engineering verification](docs/LOCAL_VERIFICATION.md).
The default selection uses fixtures and public reports. Full local acceptance
also needs private recovery files and installed Chrome.

### Check a prepared installation offline

```powershell
.\.venv\Scripts\python.exe -IBS .\diagnose.py
$LASTEXITCODE
```

Run this before Start or after a startup failure. Add `--json` for structured
output or `--environment` to check the explicit launcher environment mode.
Exit 0 means healthy static checks, 1 degraded optional functionality,
2 failed or unknown prerequisites and 3 invalid options. If Python itself
is missing, prepare the exact interpreter first. See the [check descriptions
and recovery steps](docs/WINDOWS_LAUNCHER.md#offline-installation-check).
Only normal startup and authenticated status can confirm live readiness.

### Install once

The commands below may need network access. A **fresh offline setup** requires
locally available trusted Python and matching wheels, the reviewed build
or all build inputs, plus authorized private detector bytes. This repository
provides no bundled installer or public detector download.
Use the existing virtual environment. On a new machine create it only if missing.
The pinned M08 set includes the optional SDK and all earlier requirements.
For the scanner alone, `requirements-m06.txt` is sufficient.

```powershell
if (-not (Test-Path .\.venv\Scripts\python.exe)) { py -3.12 -m venv .venv }
.\.venv\Scripts\python.exe --version
$pipPin = Join-Path $env:TEMP 'aegis-pip-pin.txt'
'pip==26.3.1 --hash=sha256:5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb' | Set-Content -Path $pipPin -Encoding Ascii
try {
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes --no-deps --upgrade -r $pipPin
    if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed' }
} finally {
    Remove-Item -Path $pipPin -ErrorAction SilentlyContinue
}
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m08.txt
.\.venv\Scripts\python.exe -m pip check
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
```

Freshly created Python 3.12.10 virtual environments start with an older
bundled `pip` (`25.0.1`), so the hash-verified step above upgrades `pip` to
`26.3.1` first. For offline setup, supply a local trusted
`pip-26.3.1-py3-none-any.whl` matching that SHA-256 (add `--no-index` and
`--find-links <wheel-dir>`). The separate research environment
(`.venv-train`) remains pinned independently.

Stop on any error. The build uses the tracked evaluation report. Keep its
original contents. The launcher verifies the production assets against
`launcher/assets.json`. It performs no install, download or build. Use
Start-AEGIS.cmd after setup or follow the manual workflow below.

## Manual v1 compatibility mode

### Terminal 1 — API

Use a high-entropy dashboard token generated by your password manager, for
example 64 random hexadecimal characters. Allowed characters are ASCII letters,
digits, hyphen and underscore, length 32–128. Enter the same value at login.
These shell settings apply only to this process and its children.

```powershell
$env:AEGIS_ENVIRONMENT = 'production'
$env:AEGIS_PORT = '8000'
$env:AEGIS_ORIGINS = 'http://127.0.0.1:5173'
$env:AEGIS_DATABASE = 'demo.sqlite3'
$env:AEGIS_GEMINI_ENABLED = '0'
$env:AEGIS_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host 'Dashboard token' -AsSecureString)).Password
.\.venv\Scripts\python.exe -m backend.app.main
```

Production mode disables Swagger and OpenAPI. Keep the default loopback host.
The dedicated demo database persists across restarts. For an empty session,
choose a new unused local SQLite filename before starting.

### Terminal 2 — production build preview

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/health'
node.exe .\frontend\node_modules\vite\bin\vite.js preview frontend --host 127.0.0.1 --port 5173 --strictPort
```

Expect `alive`. Open [the console](http://127.0.0.1:5173) using that exact
origin. Enter the token without the Bearer prefix. Confirm **Model ready**
and run the [demo checks](docs/DEMO.md). Liveness alone cannot verify the model.
For development use `npm.cmd --prefix frontend run dev` in place of preview.

Disconnect and press Ctrl+C in each shell to stop. Close the API shell to
clear its environment. See [backend settings](docs/BACKEND.md) and the
[console guide](docs/FRONTEND.md) for ports, roles and recovery.

## Optional M08 Security Playground

1. From the repository root install the [official Google Gen AI SDK](https://ai.google.dev/gemini-api/docs/libraries)
   with `.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m08.txt`.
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

## Verification

Start with the bounded [local engineering verifier](docs/LOCAL_VERIFICATION.md),
which installs a fixed detector before collection and forbids `joblib.load`:

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --security
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --private --browser
```

The default selection uses fixtures and public reports. `--security` adds
offline M08 tests without private files. `--private --browser` requires
local `main` at V1, both original binaries, both separate backups, M08
and installed Chrome. See [docs/LOCAL_VERIFICATION.md](docs/LOCAL_VERIFICATION.md)
for exit codes and suppressed-output handling.

For direct contributor runs on a **prepared private checkout** (direct
Pytest discovery can start a real detector, and the full `e2e` script
exceeds the verifier's mocked subset), run the build before browser checks:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run e2e
```

Optional local timing sample — `.\.venv\Scripts\python.exe -m scripts.measure_local_latency`.
It uses temporary SQLite storage and reports separate engine and in-process
API times. Historical counts and environment-specific results appear in
[progress](docs/PROGRESS.md); do not assume prior counts apply without
re-running the matching selection.

## Measured results and limits

| Population | Observed result |
| --- | --- |
| [Publisher holdout](docs/EVALUATION_REPORT.md), 57 inputs | Logistic Regression flagged 45/45 positives and 1/12 negatives. Only 12 negative cases limit the estimate. |
| [Developer-written synthetic suite](docs/EVALUATION_REPORT.md#model-comparison-and-confusion-matrices), 144 inputs | The same frozen classifier missed 15/72 positives and flagged 50/72 legitimate requests. |
| [Hybrid firewall](docs/FIREWALL_EVALUATION_REPORT.md), 48 scenarios | Blocked all 8 denied operations. Allowed 12/24 legitimate and 4/24 suspicious inputs. Sent 24/48 to review. |
| [Feature probe](docs/MULTILINGUAL_PLAN.md) | All six Hindi and six Bengali phrases matched zero features. No validated general Hindi or Bengali detection claim follows. |

The classifier uses a fixed 0.60 cutoff. Its score is uncalibrated. A scan
with zero features shows a null score and relies on rules, context and policy.
These populations and the operator's individual Gemini observations are separate.
Generation changes no classifier metric.

## Security and privacy

Launcher sign-in keeps a revocable session in tab memory. Use **Settings →
Sign out** before closing. Reload requires a new approval. If in doubt,
press **L** in the launcher and confirm to invalidate all sessions and
pending approvals. The separate manual Vite workflow still uses a configured
bearer. Disconnect clears its browser copy only. See the
[session contract](docs/API_SPECIFICATION.md#m16-b-authentication).
The service persists scan metadata, including timing, length and decisions,
with seven-day default retention. Raw prompts and responses stay out of event
storage. Protect the database, sidecars, backups and machine. Never submit
secrets or enable body tracing. Secret checks can miss disguised content.
Keep private values out of Git, URLs, recordings and frontend configuration.
The [environment template](.env.example) contains placeholders only.

Vite preview and the API are for one local operator. Shared deployment needs
TLS, user isolation, per-user quotas, credential rotation and spending controls.
Review the [threat model](docs/THREAT_MODEL.md) and [security guidance](SECURITY.md).

## Offline reproduction

Use an **isolated copy** of the checkout. These commands replay the
**historical V1 CPU pipeline** only and can replace local data, bundles,
metadata and pinned reports (which also breaks raw-byte release and M29
inventory checks if run in the primary checkout). Preserve LF line endings
for exact-byte digests. Review the [dataset register](DATASET_LICENSES.md)
first. Use the same Python 3.12.10 version and pinned V1 dependencies as
above. Skip already verified stages.

This is separate from the isolated M17 GPU research environment
(`AEGIS-AI-research/.venv-train`, [requirements-m17.lock](requirements-m17.lock)),
documented in [docs/RESEARCH_ENVIRONMENT.md](docs/RESEARCH_ENVIRONMENT.md).
Research training and independent evaluation remain **NO-GO** (`authorized: false`,
`independent_access: false`).

```powershell
.\.venv\Scripts\python.exe -m scripts.acquire_dataset
.\.venv\Scripts\python.exe -m scripts.validate_dataset
.\.venv\Scripts\python.exe -m pytest -q tests/test_dataset.py
```

The first acquisition fetches the pinned public files. Use `--offline` with
a complete verified cache. Check the [manifest](datasets/metadata/manifest.json)
and [split digests](benchmarks/dataset_report.json) before training. Run the following only in that research checkout.

```powershell
.\.venv\Scripts\python.exe -m scripts.train_model
```

The [training report](docs/TRAINING_REPORT.md) describes fitting on training rows
and selecting on validation. Serialized bytes and timestamps can vary. A new
fit may fail the frozen serving pins. Never relax integrity checks to serve it.

To replay historical evaluation, use separate copies of the **original** M02
cache, both trusted M03 bundles, metadata and reports. From that checkout run
`.\.venv\Scripts\python.exe -m scripts.evaluate_models` and
`.\.venv\Scripts\python.exe -m scripts.evaluate_firewall`. These overwrite
evaluation JSON and measured timing can vary. See the [ML strategy](docs/ML_STRATEGY.md)
and [firewall design](docs/FIREWALL_ENGINE.md).

## Attribution and AI assistance

The [original hackathon demo](docs/DEMO.md) was developed for DOOMSNIGHT
2026, Tier 3, Problem Statement 02. Team **VOIDx0** used ai-mitra's
*Prompt Injection Dataset 1.0.0* for local
defensive training and evaluation. The [MIT notice](datasets/metadata/NOTICE.txt)
credits Tathagata Mitra. The [license register](DATASET_LICENSES.md) identifies
the exact revision and approved uses. Keep raw examples, processed rows and
model binaries private. Use only synthetic examples for demonstrations.

OpenAI Codex assisted with implementation, tests, security review and
documentation. The recorded measurements come from project runs and separately
identified manual observations. Gemini is an optional runtime provider.
