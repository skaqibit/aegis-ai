# Architecture

The [M05 library and component diagram](FIREWALL_ENGINE.md) cover local input
inspection, server-authoritative operation policy, output inspection and
event projection. [M06](BACKEND.md) implements local transport and persistence.
The [React console](FRONTEND.md) consumes the original ten loopback routes
plus the M16-B authentication and M16-C launcher pairing routes described
below. Local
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

For issue, rotation and status, [M26-R](PROGRESS.md#m26-r-session-reporting)
caps each rounded-up remaining duration at its configured interval.
Floating-point subtraction can otherwise add a second to the reported
limit. Only precise monotonic deadlines govern expiration and renewal.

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
   No history, system secrets, tools, redirects or automatic retries. Under
   [FC-02 D122](DECISIONS.md#fc-02-2026-12-31), the adapter shares one
   30-second monotonic budget from entry across SDK setup, model lookup and
   generation (with a 1,024-token output limit), passing remaining whole
   milliseconds per call. Synchronous I/O can overrun a phase, and a local
   timeout cannot recall a submitted prompt. The browser retains a 35-second
   request wait and does not replay.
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
| `frontend/` | React, TypeScript and Vite. Local controls in [ui.tsx](../frontend/src/ui.tsx), CSS tokens, Tailwind integration, Motion for transitions, Lucide for icons and Recharts for measured event summaries. |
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

## M22-A product assessment

Source review at `2656a68`. The [two-track roadmap](ROADMAP.md#m22-a-coordinated-tracks)
proposes work. No new behavior or rendered browser results are reported here.

### Live boundaries

| Boundary | Implemented responsibility and dependency |
| --- | --- |
| Windows entry | [Hosting](../launcher/hosting.py) checks runtime pins, private detector and listed build assets. [Runtime](../launcher/runtime.py) verifies the owned loopback service before opening the console. Production pairing and manual API bearer access have different sign-in and shutdown semantics, described above. |
| API | [FastAPI factory](../backend/app/api/application.py) owns store, scanner, generation and session lifetimes. Public health reports process liveness. Authenticated model status reports initialization and last detector states. Scan scope can inspect content. Dashboard access gates events, metrics, policy, comparison and generation. Transport and validation failures use bounded errors. |
| Inference | [FrozenDetector](../backend/app/core/firewall/ml_detector.py) pins balanced TF-IDF logistic regression at 0.60. [Loader](../ml/inference/predictor.py) checks tracked training record, metadata, dependencies, size and SHA-256 before loading the same bytes, then checks pipeline shape and fitted state. SVM remains offline. |
| Decision | [Engine](../backend/app/core/firewall/engine.py) combines rules on a normalized view with evidence on original text. [Policy](../backend/app/core/firewall/policy.py) validates immutable server settings and checks restrictions, grants and mandatory reviews independently. HTTP supplies only content context. ALLOW confers no rights. |
| Service and persistence | [Scanner](../backend/app/services/scanner.py) bounds concurrency, rejects unavailable detectors and persists only the projected event before returning a regular scan. Zero features suppress the score for that input without marking the service unavailable. [SQLite store](../backend/app/repositories/events.py) uses SQLAlchemy transactions, newest-first cursor pages and retention at startup and on access (default seven days). Expiry can invalidate a cursor. |
| Provider | [Generation](../backend/app/services/generation.py) commits input metadata even for local-only inspection. It requires ALLOW, consent, configuration, sensitivity checks and capacity before sending. Session grants are rechecked at dispatch and release. Only eligible buffered output passes the guard. No output history. Fixed comparison stays local and nonpersistent. |
| UI contract | [Pydantic schemas](../backend/app/schemas.py) feed the [v1 API](API_SPECIFICATION.md). The [client](../frontend/src/api.ts) validates results against [strict Zod schemas](../frontend/src/contracts.ts). Ordered codes map to local explanations. The browser cannot override policy. |

### Console inventory and source findings

Historical snapshot from source review at `2656a68`. Subsequent work in
[M22-E retained history](#m22-e-retained-history) and
[FC-02](CONSOLIDATION_AUDIT.md#dispositions) (`D123`) updated Monitor
filtering, shared readiness handling and Developer Hub guidance.

[Hash routing](../frontend/src/main.tsx) exposes Scanner, Developer Hub and
Settings to both scopes. The remaining pages require dashboard access.
Navigation filtering supplements server enforcement. These are findings
from source. Layout, contrast, focus behavior and assistive technology
outcomes still need rendered checks for any proposed change.

| Surface | Current behavior | Opportunity |
| --- | --- | --- |
| [Command Center](../frontend/src/pages/Operations.tsx) | Decision and risk charts, engine latency, coverage and recent activity. The entire dashboard including readiness sits under the analytics loader. | Show current detector state independently above retained activity. An analytics error can currently hide the panel even when status succeeds. |
| [Threat Scanner](../frontend/src/pages/Scanner.tsx) | Local input checks, localized examples, verdict, reason codes and uncalibrated score. Submission requires status data. Any false readiness gets the same degraded retry label. | Distinguish no status, unavailable model and recoverable last error. Offer a local status retry near the input. Keep per-input coverage separate. |
| [Threat Monitor](../frontend/src/pages/Operations.tsx) | Ten rows per request, details dialog, decision and risk filters applied to the current page only. | Allow finding matches across retained pages. Provide a direct reset for expired cursors. Avoid reissuing the same invalid cursor. |
| [Security Playground](../frontend/src/pages/Playground.tsx) | Local inspection or explicit single-turn Gemini consent, reset on edit. Fixed cases pair real local results with scripted illustrations. | Keep provider configuration distinct from availability, consent and release. Preserve uncertain-submission warnings and never replay POSTs. |
| [ML Laboratory](../frontend/src/pages/Laboratory.tsx) | [Pinned reports](../backend/app/services/metrics.py) separate M03 validation, M04 publisher and synthetic samples and M05 hybrid diagnostics. [Vite](../frontend/vite.config.ts) embeds optional historical timings. | Keep historical scope visible even when runtime status fails. No live accuracy, synthetic CUDA scores or future model placeholders. |
| [Policy Center](../frontend/src/pages/System.tsx) | Read-only ID, version, defaults, failure decision and execution flag. | Preserve the distinction between internal policy failure handling and a withheld API verdict. Check policy combinations and reason parity in tests before extending the summary. |
| Developer Hub | Core route list, PowerShell example and unconditional FastAPI docs link. The factory enables local docs only in development. | Label manual and hosted instructions separately. Avoid promising production Swagger access. Point developers to the complete auth and pairing contract. |
| Settings | Endpoint, scope, session, theme, language and separate status reads. Model readiness uses Yes/No while navigation uses ready/degraded. | Share the same translated state labels and recovery action. Keep sign-out distinct from clearing a manual bearer. |

**Interaction and maintenance.** Keep the [theme tokens](../frontend/src/theme.css),
shared headings, badges, facts and evidence, skip link, reduced motion and
English, Hindi and Bengali catalogs. These locales describe UI support only.
Use one typed status component and one mapping of safe errors to recovery
actions. [Load](../frontend/src/data.tsx) handles loading, alert and retry.
Empty history, no matches and unavailable data need distinct messages.
Keep unknown responses unavailable. Do not expose backend exception details.
The [transport](../frontend/src/transport.ts) distinguishes detector,
storage, report and cursor errors. A generic retry is appropriate for a
failed read, while an expired cursor needs a reset and an uncertain write
needs an explicit warning. Preserve separate session expiry handling.

Route changes scroll but do not explicitly focus the new heading. Coverage
help uses hover/focus. [Responsive rules](../frontend/src/operations.css)
hide the detector column at narrow widths and some intermediate dashboard
widths. Test touch access to explanations, keyboard navigation and focus
return, screen reader announcements, narrow screens, zoom and translated
labels. Keep critical instructions visible without hover or color alone.
Prefer consistent spacing and action placement to adding another panel.

### Future model boundary (proposal only)

1. Keep V1 active and immutable. Separate a typed inference adapter from
   policy, storage and presentation. Inputs carry text and explicit bounds.
   Results carry detector ID/version, status, coverage or hold reason,
   optional score with defined semantics and decision evidence. A window
   count cannot populate a TF-IDF field. Keep authorization server-owned.
2. Bind capability metadata to a reviewed manifest with supported tasks,
   population and language evidence, limits, preprocessing, artifact and
   tokenizer hashes, dependency versions, label map, threshold policy,
   evaluation provenance and rollback target. A version string alone
   cannot establish readiness. Verify trusted pins and compatibility
   before use. Never discover models by loading arbitrary files.
3. Preserve v1 responses for existing clients. Unknown fields can fail
   strict parsing. Use a separately versioned contract for new capabilities,
   update API spec, Python and TypeScript validators and translations
   together, and prove historical event and benchmark readability.
   Distinguish missing, incompatible, disabled and failed detectors.
   Withhold affected verdicts on required failures. No silent substitution.
4. Require [scientific acceptance and promotion evidence](V2_RESEARCH.md),
   rights, offline parity, target CPU costs, controlled rollback rehearsal
   and a separate owner activation decision. Keep future results keyed
   by exact model, protocol and population. Never rewrite M03–M05 reports
   or consume local events as labels.

### Installation and verification

The [Windows setup](../README.md#install-once) uses Python 3.12.10,
M06 scanner requirements or the M08 superset, pip checks, Node 24,
the npm lock and a production build. Node is unnecessary at launch.
A clone lacks the private detector. Manual API diagnostics can remain
available while scans fail. The launcher stops before serving an
unverified installation. Current Start checks already reject missing
or damaged files. Status reports supervisor state.

For a future offline install, prepare a reviewed per-platform wheel
inventory with hashes and notices, plus a verified static build or an
offline npm cache matched to the lock. Test installation without network
on a clean supported machine. Require a separately authorized private
archive for the exact V1 binary, verified against [release pins](V2_FOUNDATION.md)
before loading. Preserve both loader and launcher checks. Never repin
unknown bytes. If unavailable, stop and explain recovery. Sharing code,
dependencies, fonts or weights requires review of the applicable rights
and notices. Keep private weights, data, events, credentials and research
outputs out of distributable packages. Rehearse upgrades, rollback and
removal with explicit retention choices before any distribution.

**Existing test seams.** Pytest covers firewall, API, storage, mocked
generation, sessions, pairing and launcher behavior. Vitest covers API,
auth and language logic. [Console](../frontend/e2e/console.test.mjs)
and [launcher](../frontend/e2e/launcher.test.mjs) use Playwright.
Separate fixture-only build checks from trusted Windows checks that need
private assets. A clean clone cannot stand in for the latter. No tracked
GitHub Actions workflow was found. No suites were run for this assessment.

## M22-E retained history

The [Monitor](FRONTEND.md#m22-e-retained-event-history) now reads the
[counted event page](API_SPECIFICATION.md#events-and-analytics) through
the existing dashboard dependency. The page-only behavior above describes
the M22-A assessment. Only the server filters retained metadata. One
SQLite transaction covers cleanup, cursor validation, optional population
counts and the ordered page. The browser holds that page and a stack of
cursor IDs for backward navigation. Event details reuse the authorized
row. There is no additional event store or history access for scan scope.

Global analytics and model readiness keep independent reads. Historical
report consumers do not use query results. See [D87–D88](DECISIONS.md#m22-e-2026-12-27)
and the [storage tradeoffs](BACKEND.md#sqlite-table-events).

## M24 offline document contracts

The [M24-A assessment](DOCUMENT_CONTEXT.md#m24-a-accepted-assessment)
distinguishes the engine's single-source document support from HTTP user
input. [M24-B](DOCUMENT_CONTEXT.md#m24-b-implemented-contracts) keeps
fictional provenance, untrusted text and declared permission records in
an offline module. The [M24-C evaluator](DOCUMENT_CONTEXT.md#m24-c-reference-evaluator)
returns eligible references and exclusion counts. The
[M24-D validator](DOCUMENT_CONTEXT.md#m24-d-synthetic-inspection-evidence)
calls that evaluator and checks simulated evidence for each eligible
passage and the ordered context. It returns a single structural outcome
without assembling text or running a detector. [M24-E tests](DOCUMENT_CONTEXT.md#m24-e-capability-matrix)
pass eligible metadata between the modules. Fictional text remains in the
input fixture, including excluded passages. No orchestration layer was
added. These offline modules have no production caller, storage, provider
or authorization role. The
[future requirements](DOCUMENT_CONTEXT.md#future-requirements-and-acceptance)
remain outside the serving architecture.

## M25 offline action contracts

The [accepted assessment](AGENT_SECURITY.md#m25-a-accepted-assessment)
separates API access, content inspection and action authority. The
[M25-B records](AGENT_SECURITY.md#m25-b-implemented-contracts) group one
fictional proposal with independent permission, approval, policy revision
and budget declarations. Their constructors validate shape only. They
have no production caller, M24 dependency, policy evaluator, storage or
execution path. V1 execution remains disabled.

The [M25-C comparison](AGENT_SECURITY.md#m25-c-declaration-consistency)
uses the accepted records and a separately supplied expected policy
revision. It reports one enum describing fictional declarations. A match
cannot authenticate a human decision or identify a label copied to a
changed proposal. No application path calls the assessor. It has no
clock, retained state, audit writer or access to real resources.

[M25-D and M25-E](AGENT_SECURITY.md#offline-verification) compose
snapshots, V1 request schemas and M24 evidence only in tests. Each
comparison uses the supplied declarations afresh. A previous result
cannot act as a new declaration. No serving interface changed. The
[buffered output path](#m08-single-turn-protected-request-path) remains
independent of this comparison.

## M26 buffered output verification

The [generation contract](API_SPECIFICATION.md#m08-protected-generation)
separates the input verdict, provider status and output disposition.
The [scanner](../backend/app/services/scanner.py) commits input metadata
before provider admission. An ALLOW still requires dashboard access,
consent on that request, local configuration and sensitivity checks,
and available capacity. Review or block skips the provider. Consent
does not carry forward.

| Boundary | Behavior in the existing path |
| --- | --- |
| [Adapter](../backend/app/services/gemini.py) | Accepts one candidate with STOP and content. It checks the parts and joins visible text in order, omitting parts marked as thoughts. No prefix is streamed. |
| [Output guard](../backend/app/core/firewall/output_guard.py) | Checks valid nonblank text, a limit of 16,384 characters and configured literals. Its result contains no reply text. |
| [Generation service](../backend/app/services/generation.py) | Requires an explicit guard ALLOW, clear sensitivity checks and no document-rule signals. An inspection exception withholds the buffer. No output ML runs. |
| [Session check](#m16-b-backend-authentication) | A session must still be current at the final check. Expiry there returns 401 without the reply. It cannot recall submitted input or undo the scan event. |

In the [mocked cases](../tests/test_buffered_output.py), a normal adapter
return with missing completion information, truncation or unusable content
produced COMPLETED and WITHHELD. COMPLETED alone says nothing about the
availability of text. An interrupted generation call instead produced
TIMEOUT or FAILED with NOT_RUN. Only RELEASED included visible text.
An inspection timing can exist even when the adapter returned no text.

The [Playground](../frontend/src/pages/Playground.tsx) clears consent on
edit and submission, displays provider and output states separately and
renders returned text as untrusted plain text. Request errors warn that
submission status may be uncertain. A browser timeout cannot establish
whether the backend finished. Do not automatically replay a request.

The generation result omits response text from its representation.
Explicit serialization includes released text for the requesting client.
Keep the buffer, HTTP bodies and exceptions out of logs. The
[event store](BACKEND.md#sqlite-table-events) retains input metadata
with a seven-day default. It has no output history. The
[offline evidence](PROGRESS.md#m26-buffered-output-engineering) covers
selected diagnostics and temporary storage. It cannot establish memory
erasure, provider retention, live delivery or detection effectiveness.

## M27 Laboratory evidence boundaries

The dashboard-only [Laboratory](../frontend/src/pages/Laboratory.tsx)
reads the existing session status snapshot and the independent
[metrics query](API_SPECIFICATION.md#metrics-and-policies). Status describes
the service at the last read. It cannot identify a model for all past
events. The page joins no analytics, event rows or generation outcomes.
Refresh retries only the two GETs. Each query discards stale results.

The [metrics service](../backend/app/services/metrics.py) checks three
report digests and projects the selected classifier and hybrid aggregates.
After the existing strict client validation, the page requires the
historical version and checks matrix totals, rate denominators and
hybrid counts. The service remains the source of report identity and
values. The client cannot authenticate arbitrary replacement reports.
[Build-time timings](../frontend/vite.config.ts) and the fixed probe
appear only alongside supported V1 evidence. A missing timing pin
leaves the classifier counts intact.

[M19-P](M19_READINESS.md#m19-p-assessment) supplies static research
guidance. M19-O/O2 synthetic infrastructure checks and M24–M26 regression
cases verify engineering behavior. Proposed experiments remain inactive.
No independently adjudicated scientific results are available here.
Any change in eligibility needs a reviewed update to the guidance.
The console reads no research workspace and grants no authority.
