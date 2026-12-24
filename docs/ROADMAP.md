# Mission roadmap

Work on one mission at a time. Record evidence and unresolved issues in
[progress](PROGRESS.md) before advancing. A roadmap entry is a plan.
Each implementation phase requires separate authorization.

## V1 mission record

| ID | Mission | Exit evidence |
| --- | --- | --- |
| M01 | Repository foundation | Working Git and local Python, preserved structure, complete documentation, ignored private paths and visible placeholder template. |
| M02 | Dataset acquisition and validation | License decisions before retrieval, approved source manifests, checksums, schema and label checks, duplicate groups and split audit. |
| M03 | ML training pipeline | Reproducible train-only feature fitting, Logistic Regression and Linear SVM bundles, version metadata and tests. |
| M04 | Model evaluation and benchmarking | Held-out metrics, error analysis, measured latency and reproducible run records for both classifiers. |
| M05 | Hybrid security engine | Tested rules, ML integration, configurable policy precedence, explanations and input/output enforcement. |
| M06 | FastAPI backend | Validated endpoints, sanitized failures, SQLAlchemy and SQLite event handling, retention controls and Pytest coverage. |
| M07 | Premium React frontend | Accessible, responsive TypeScript interface for inspection, decisions, policy visibility, event summaries and playground views. |
| M08 | Gemini integration | Optional server adapter, explicit opt-in, mocked failure tests and verified local-only operation. |
| M09 | Full-stack integration | End-to-end protected flow, isolated comparison, output withholding and browser tests. |
| M10 | Security audit and testing | Authorized defensive review, privacy checks, Pytest and Playwright results, integrated latency measurements and documented residual risks. |
| M11 | Deployment and documentation | Reproducible setup, configuration, operational limits, recovery instructions and deployment smoke check. |
| M12 | PPT and demo preparation | Presentation and rehearsed synthetic demo with measured results, limitations and attributions. |
| M13 | Final submission verification | Clean setup and test evidence, artifact and secret review, licensing check and submission checklist. |

The progress log records M01–M11. M12 and M13 were planned. No M14 scope
or M12–M14 verification evidence was located in that log. Leave those
outcomes unverified unless contemporary evidence becomes available.
The [v1.0.0 baseline](V2_FOUNDATION.md) is independently identified by Git and file digests.

## AEGIS AI 2.0 · proposed sequence

M15 Phase A was the accepted read-only audit. Phase B established the
[engineering foundation](V2_FOUNDATION.md). Phase C implements the
[Windows launcher](WINDOWS_LAUNCHER.md). See [verification limits](PROGRESS.md).
M16-B adds server-managed sessions. M16-C connects them to explicit
[launcher approval](WINDOWS_LAUNCHER.md#start-sign-in-and-stop) without
browser persistence. [M16-D final acceptance](PROGRESS.md#m16-d-final-acceptance)
records 12 owner-reported Windows checks and the focused integrity review.
The earlier automated run covered rotation and absolute expiry. Desktop
testing confirmed continuity and idle sign-out. M16 was committed at
`5c88a68`. See the [research protocol](V2_RESEARCH.md) for M17–M23.

| ID | Mission | Exit evidence |
| --- | --- | --- |
| M15 | Engineering foundation and Windows launcher | B verifies branch, private recovery copies, ignore rules and plans. C separately proves owned startup, protected key setup, offline readiness and clean shutdown. |
| M16 | Authentication and sessions | Explicit scope, expiry, revocation, rotation, origin and CSRF tests, retained v1 client compatibility. |
| M17 | Isolated GPU environment | Accepted. [Setup](RESEARCH_ENVIRONMENT.md), 55 locked wheels, 17 synthetic checks passed on SM 8.6. |
| M18 | Dataset governance and expansion | [Quality screen](M18_QUALITY.md) and [blinded packets](LABEL_REVIEW.md) prepared. Human adjudication, semantic review and label freeze remain open. |
| M19 | Reproducible classifier pipeline | [Pilot](M19_PILOT.md), comparator and [G–J infrastructure](M19_INFRASTRUCTURE.md) verified within bounded scope. Full training blocked on quality, support, runner review and authorization. |
| M20 | Model comparisons | BERT-base, multilingual DistilBERT and multilingual BERT in order, with resource and quality comparisons. |
| M21 | Independent evaluation | Validation-only threshold selection and calibration, frozen candidate, held-out results with confidence intervals. |
| M22 | Hybrid policy evaluation | Fresh scenarios measure review burden and suspicious allows separately. Denials and required reviews hold. |
| M23 | Multilingual validation | Independent native review and per-language, script and mixed-language error bounds on fresh data. |
| M24 | Indirect injection and RAG | Retrieval ACLs, trusted provenance, passage and assembled-context inspection tested on isolated synthetic cases. |
| M25 | Agent boundaries | Simulated tool calls require exact grants, argument checks, execution-time reauthorization and bounded budgets. |
| M26 | Output safety | Independent output evaluation covers clean releases, disclosures, incomplete replies and guard faults. |
| M27 | Research console | Version-aware detector evidence, population-specific metrics and clear separation from live events. |
| M28 | MLOps and continuous integration | Reproducible checks without production secrets, provenance verification, controlled promotion and tested rollback. |
| M29 | Windows packaging | Clean-install, upgrade, removal and recovery checks on a supported Windows target. |
| M30 | Independent release review | Security review, licensing and compatibility evidence, reproducible release candidate and explicit release decision. |

If a check fails, document the failure and resolve it within the mission or record
the blocker. Keep planned metrics separate from observed results.
