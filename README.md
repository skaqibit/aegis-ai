# AEGIS AI

**DOOMSNIGHT 2026 · Tier 3 · Problem Statement 02**

Real-Time Prompt Injection and Jailbreak Firewall

AEGIS AI is a planned local-first firewall for LLM applications. It will inspect
input before a model call and screen the response before releasing it. A configurable
policy will combine rules and a text classifier, then explain each decision with
reason codes. Some attacks may pass inspection and some legitimate requests may be blocked.

**M01 delivers the repository foundation.** There is no runnable application, acquired
dataset, trained model or benchmark result yet. Real-time performance is a goal to measure.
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
