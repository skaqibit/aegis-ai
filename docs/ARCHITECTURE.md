# Architecture

The [M05 library and component diagram](FIREWALL_ENGINE.md) cover local input
inspection, server-authoritative operation policy, output inspection and
event projection. All transport, storage, provider and UI work remains planned.

## Protected request path

1. The React client submits text to FastAPI. The server validates the schema and size,
   assigns a request ID and selects a trusted, versioned policy. Text cannot override policy.
2. The engine keeps the input in memory. It derives a normalized view for rule checks
   and applies the frozen ML pipeline using the same preprocessing as training.
   Word and character TF-IDF features feed Logistic Regression.
3. Evaluate trusted restrictions and exact grants independently. Preserve
   denials and required reviews. Combine rules, context, nonzero coverage and
   advisory LR evidence under explicit decision precedence. Only `allow` can
   advance within existing permissions. Return safe reasons and version IDs.
   A review holds the request without saving its text.
4. Inspection alone ends here. For generation, a provider adapter uses a local fixture
   by default. Gemini requires explicit opt-in and server configuration. The provider
   receives only the approved text needed for the request.
5. Buffer the entire response in memory. Apply output rules for potential disclosures
   and unsafe content before release. Enable ML on outputs only after separate validation
   for that use. Withhold any response that fails or skips required inspection.
6. Write minimal decision metadata through SQLAlchemy to local SQLite. Return the decision
   and, only when allowed, the screened output. Never stream unchecked tokens to the client.

If a required detector, policy or provider fails, return a sanitized error and stop
that request. Never fall back to the unprotected path. See the [API draft](API_SPECIFICATION.md).

## Responsibilities

| Location | Responsibility |
| --- | --- |
| `frontend/` | React, TypeScript and Vite. Tailwind CSS and shadcn/ui for controls, Motion for transitions, Lucide for icons and Recharts for measured event summaries. |
| `backend/` | Python 3.12 and FastAPI transport, inspection, policy, provider adapters and event persistence behind separate interfaces. |
| `ml/`, `datasets/`, `models/` | Offline data validation, training and evaluation. Keep local data and versioned model bundles separate from runtime code. |
| `benchmarks/`, `tests/`, `scripts/` | Reproducible measurements, Pytest and Playwright checks, and developer utilities. |
| `demo/`, `presentation/`, `docs/` | Authorized synthetic scenarios, submission materials and project records. |

## Isolation and storage

The demo compares the same synthetic case in two independent runs. The protected run
uses the normal inspection path. The unprotected run uses only a local simulator in
an isolated context with no provider credentials, network, tools, shared history or
production records. The production interface exposes no switch to disable inspection.

The current event includes generated ID, timestamp, direction, decision, risk,
reasons, detector statuses, categories, input length, elapsed time and policy
and engine versions. Exclude
content and user identifiers. Define retention, deletion and local access controls
before enabling persistent logging. Verify that exception paths follow the same rules.

The serving process loads only reviewed, integrity-checked model bundles. Training
is offline and does not consume live events. See [ML strategy](ML_STRATEGY.md).
