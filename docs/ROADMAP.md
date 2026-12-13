# Mission roadmap

Work on one mission at a time. Record evidence and unresolved issues in
[progress](PROGRESS.md) before advancing. Only M01 is in scope for this recovery.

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

If a check fails, document the failure and resolve it within the mission or record
the blocker. Keep planned metrics separate from observed results.
