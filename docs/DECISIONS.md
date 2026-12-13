# Architecture decisions

The M01 records capture design direction. Implementation and validation remain in
their assigned [missions](ROADMAP.md). Add a dated record when a decision changes
and reference any entry it supersedes.

| ID | Decision | Rationale and consequence |
| --- | --- | --- |
| D01 | Run inspection locally in Python 3.12 with FastAPI. Keep Gemini optional behind a server adapter. | Local inspection can work without provider credentials. Remote use needs consent, configuration and separate failure handling. |
| D02 | Combine rules with word and character TF-IDF and Logistic Regression. Compare Linear SVM. | Sparse features support a reproducible baseline. Thresholds, error rates and latency require measurements on independent data. |
| D03 | Separate policy from scoring and inspect both directions. | Versioned policy and reason codes make decisions reviewable. Buffering output adds latency and requires bounds. |
| D04 | Store only minimal event metadata locally with SQLAlchemy and SQLite. | Local summaries need no external database. Content-free records limit incident reconstruction, and retention still needs enforcement. |
| D05 | Build the UI with React, TypeScript and Vite. Keep policy enforcement server-side. | A typed UI can present decisions and charts while the server remains authoritative. Contract tests must cover both sides. |
| D06 | Isolate the unprotected playground using synthetic local simulation. | Comparison stays independent of live providers and tools. Simulated behavior must be labeled and cannot establish real provider behavior. |
| D07 | Require license review before acquisition and group-aware splits before training. | Provenance and partition audits support defensible evaluation. Unsuitable sources may need exclusion. |

## Open implementation choices

- M02–M04 determine eligible sources, split sizes, score thresholds and evaluation findings.
- M05–M06 finalize policy configuration, resource limits, local access controls and event retention.
- M08 defines provider configuration and consent behavior. An empty template keeps remote use disabled.
