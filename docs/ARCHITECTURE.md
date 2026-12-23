# Architecture

The [M05 library and component diagram](FIREWALL_ENGINE.md) cover local input
inspection, server-authoritative operation policy, output inspection and
event projection. [M06](BACKEND.md) implements local transport and persistence.
The [React console](FRONTEND.md) consumes the original ten loopback routes. Local
translations use stable reason codes. The browser never infers a verdict,
changes policy or persists a credential. Only the backend owns the optional Gemini key.

## M15 Windows entry point

The [launcher](WINDOWS_LAUNCHER.md) supervises the production API and
verified static console in one process on one exclusively bound loopback
socket. It verifies readiness before browser launch, keeps control outside
HTTP and uses a separate per-installation event database. The manual M06
path remains available. Launcher startup fails closed on detector failure.

## M16-B backend authentication

The [auth dependency](../backend/app/api/auth.py) resolves one Bearer
header to a server-created [principal](../backend/app/core/auth_models.py).
The same dashboard dependency gates privileged handlers for both configured
keys and sessions. Each FastAPI lifespan owns one thread-safe
[session manager](../backend/app/services/sessions.py). Shutdown clears it.
No storage schema, frontend bundle or launcher state format changed.

1. A verified configured key can request a session with the same scope.
   No client-supplied role or existing session can authorize issuance.
2. A version prefix outside the configured key alphabet separates the two
   credential formats. Session secrets contain 256 random bits. The registry
   retains SHA-256 digests for constant-time comparison, process-local
   session identity, current principal and monotonic deadlines.
3. A lock serializes expiry checks, bounded admission, rotation, activity
   and revocation. Expired records are removed on access. One authenticated
   logout invalidates the entire rotation chain for that login. Revoke-all
   stays internal. No HTTP caller can select another session to revoke.
4. Generation checks a session before provider admission, before the SDK
   lookup and prompt submission, and before releasing the inspected reply.
   No session lock spans storage, model inference or network I/O.

The [API contract](API_SPECIFICATION.md#m16-b-authentication) describes
the four additional routes. Rotation is explicit.

## M16-C launcher sign-in

1. After verified readiness the [supervisor](../launcher/runtime.py)
   attaches one [pairing service](../backend/app/services/pairing.py)
   to the hosted app. It holds a verified dashboard principal. Requests
   require a live owned listener. Shutdown detaches the service and
   invalidates approvals, one-use codes and sessions.
2. The browser commits to a fresh random verifier. Only the original
   console can authorize a matching request through the [native dialog](../launcher/approval.py).
   The server binds the decision to the exact request, scope and deadline.
   Approval alone cannot redeem the ticket. Alternatively the operator
   may issue a one-use manual dashboard code, stored as a digest.
3. The service consumes the matching proof under a lock before calling
   the existing session manager. Its verified principal can narrow access
   to scan. A scan principal cannot grant dashboard access. Launcher
   revoke-all serializes against pairing and clears outstanding requests.
4. The browser confirms the grant against `/auth/me` and the requested
   scope. It checks status about every 15 seconds and on return to the tab.
   After ten minutes it rotates on a check without active requests, holding
   new work until completion. It never replays scans or provider actions.
   Sign-out waits for an ongoing rotation and revokes the successor.
   Exit cleanup is best effort. A fresh page requires a fresh sign-in.

See the [hosted contract](API_SPECIFICATION.md#m16-c-launcher-pairing)
and [operator checks](WINDOWS_LAUNCHER.md#m16-c-manual-windows-acceptance).

## Implemented M06 path

1. Loopback Uvicorn starts the FastAPI lifespan. The factory validates
   settings, initializes SQLite and creates one policy and verified M05
   engine per worker. An unavailable model leaves diagnostics online.
2. Explicit CORS handles browser preflight. ASGI bounds bytes before JSON
   parsing. Bearer scope and strict schemas gate protected handlers.
3. A bounded synchronous scan uses only untrusted text and a server-created
   CONTENT context. Neither the client nor a verdict supplies operation rights.
4. On success SQLAlchemy commits the safe projection. A detector or storage
   failure withholds the result. Event reads and analytics use retained rows.
   Offline metrics come separately from pinned training and evaluation files.
5. Shutdown releases scanner state and disposes the connection pool.

## M08 single-turn protected request path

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
4. The scanner commits input metadata before any external operation. Only
   dashboard /generate requests can continue. [Generation](../backend/app/services/generation.py)
   requires ALLOW, literal true consent, enabled configuration, a local secret
   check and a free provider slot. [Gemini](../backend/app/services/gemini.py)
   checks model support before sending only the original prompt as user content.
   No history, system secrets, tools, redirects or automatic retries. The SDK
   sets a 30-second HTTP timeout per call and a 1,024-token output limit.
   The 35-second browser generation timeout can expire before both calls finish.
5. Buffer the entire response in memory. Apply output rules for potential disclosures
   and unsafe content before release. Enable ML on outputs only after separate validation
   for that use. Withhold any response that fails or skips required inspection.
6. Return the original verdict, timings and only eligible plain text. No
   streaming or output storage. Provider errors leave the input verdict intact.

If a required detector, policy or provider fails, return a sanitized error and stop
that request. Never fall back to the unprotected path. See the [v1 API](API_SPECIFICATION.md).

## Responsibilities

| Location | Responsibility |
| --- | --- |
| `frontend/` | React, TypeScript and Vite. Tailwind CSS and shadcn/ui for controls, Motion for transitions, Lucide for icons and Recharts for measured event summaries. |
| `backend/` | Python 3.12 and FastAPI transport, inspection, policy, provider adapters and event persistence behind separate interfaces. |
| `ml/`, `datasets/`, `models/` | Offline data validation, training and evaluation. Keep local data and versioned model bundles separate from runtime code. |
| `benchmarks/`, `tests/`, `scripts/` | Reproducible measurements, Pytest and Playwright checks, and developer utilities. |
| `demo/`, `presentation/`, `docs/` | Authorized synthetic scenarios, submission materials and project records. |

## Isolation and storage

M09 separates the protected case from the scripted illustration. Dashboard
POST /comparison accepts a case ID only. The scanner resolves fixed text,
runs the same bounded local engine and projects evidence in memory.
Only /scan and /generate save input metadata. Detector readiness remains
shared. The browser maps the case ID to a localized script with no provider,
history, tools, prompt text or network input to the script. It does not
simulate a policy verdict, model timing or external model behavior.
There is no bypass option for user-supplied text.

The current event includes generated ID, timestamp, direction, decision, risk,
reasons, detector statuses, categories, input length, elapsed time and policy
and engine versions. Exclude
content and user identifiers. M06 also records model version. The local dashboard
scope can read retained metadata. Cleanup runs at startup and on store operations.

The serving process loads only reviewed, integrity-checked model bundles. Training
is offline and does not consume live events. See [ML strategy](ML_STRATEGY.md).
