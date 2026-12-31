# AEGIS AI REST API v1

Manual base URL `http://127.0.0.1:8000/api/v1`. See [local setup](BACKEND.md).
The [Windows launcher](WINDOWS_LAUNCHER.md) serves the UI at its printed
loopback origin and the same routes under `/api/v1`. It adds the public
`X-Aegis-Instance` generation header to API responses. It grants no access.
The launcher rejects mismatched or duplicate Host and, when supplied,
Origin headers with an empty 403 before the v1 JSON and request ID layer.

Use JSON, no cookies, no caching. Every protected request requires exactly
one `Authorization: Bearer <token>` header. The server assigns
`X-Request-ID` (32 lowercase hex characters). All successful routes return 200.

| Method and path relative to base | Scope | Response |
| --- | --- | --- |
| GET /health | Public | Process liveness |
| GET /models/status | Scan or dashboard | Detector readiness |
| POST /scan | Scan or dashboard | One input verdict |
| GET /gemini/status | Dashboard | Local configuration state |
| POST /comparison | Dashboard | Fixed synthetic example and live input verdict |
| POST /generate | Dashboard | Input verdict, provider status and screened output |
| GET /events | Dashboard | Newest-first retained event page |
| GET /analytics | Dashboard | Retained event aggregates |
| GET /models/metrics | Dashboard | Frozen offline evidence |
| GET /policies | Dashboard | Active read-only policy summary |
| GET /auth/me | Configured bearer or session | Verified scope, credential type and remaining session lifetime |
| POST /auth/login | Configured bearer only | New opaque session with the caller's scope |
| POST /auth/rotate | Active session only | Single replacement credential for the same session |
| POST /auth/logout | Active session only | Revocation confirmation |

This supersedes the unimplemented draft. Use `/scan` instead of `/inspect`,
uppercase `decision` instead of lowercase `action`, and `feature_coverage`
for the nonzero feature count. Liveness and readiness are separate.
No compatibility aliases, multi-turn chat, tool execution,
review approval or policy mutation endpoints exist.

## M16-B authentication

All four actions require one Authorization header. The three POST bodies
must be the empty JSON object `{}` with `Content-Type: application/json`.
Send no query parameters, roles, credentials or session IDs in the body.
Existing API clients can continue using their configured bearer directly
on the original ten routes. Authenticated `GET /models/status` also
returns `X-Aegis-Scope` (`dashboard` or `scan`), exposed to allowed Vite
origins. The JSON body is unchanged. See [launcher pairing](#m16-c-launcher-pairing)
for the additional Windows routes and instance header.

For every auth route and every request using a session, use the exact
Host for the bound IPv4 loopback listener, including its actual port
(omit HTTP default port 80). POST also requires the matching
`Origin: http://127.0.0.1:<port>` without a trailing slash, including
from non-browser clients. A GET can omit Origin. If supplied, it must
match. Reject duplicate Host or Origin, null Origin and any supplied
`Sec-Fetch-Site` other than a single `same-origin`. The separate Vite
origin can keep using the original bearer routes. Its CORS allowance
does not grant access to the new flows.

### Response contracts

- `GET /auth/me` returns `authenticated` (true), `scope` (`dashboard` or
  `scan`), `authentication_type` (`bearer` or `session`),
  `idle_remaining_seconds` and `absolute_remaining_seconds`. The two
  durations are null for configured keys. Live session values are positive
  whole seconds rounded up. The server checks precise deadlines.
- Login and rotation return the session status fields plus `token`. Keep
  this opaque value in memory and send it using the existing Bearer scheme.
  Launcher claim and manual exchange use the same grant. Never log
  response bodies or save them to disk. All responses use no-store.
- Logout returns `{"revoked":true}`. It ends this session across rotations.
  Other sessions and the underlying configured key remain valid.

The session inherits its verified caller's permissions. A session cannot
mint another session. The scanner can manage its own session, scan and
read model status. Only dashboard access permits the other protected
business routes. There is no client-selected target for logout.

By default the server permits three sessions per scope, with a 15-minute
idle limit and a four-hour absolute limit. Only admitted scan, comparison
and generation POSTs count as activity, even if the operation later fails.
Reads, invalid requests and rotation cannot keep a session alive.
Rotation preserves both deadlines and retires the old credential immediately.
Serialize rotation and logout on the client. A logout already authenticated
before concurrent rotation also revokes its successor. A later presentation
of a retired token returns 401. Never infer successful logout from that 401.

Missing, invalid, expired, rotated and revoked credentials return 401.
Wrong scope or credential type, disabled issuance and failed origin checks
return 403. A full scope returns 429 without evicting another login.
Transport or schema errors can precede authentication. Follow the standard
error contract below, including the launcher's outer Host/Origin exception.

On ambiguous rotation or logout, discard the client credential and report
unconfirmed revocation. Restart the service to invalidate all sessions
if needed. Do not automatically replay login, rotation or generation.
See [session limits and recovery](BACKEND.md#settings).

## M16-C launcher pairing

On the Windows host, every request using a **session** and every pairing
request must carry exactly one `X-Aegis-Instance` matching the current
runtime generation. The launcher inserts it in the HTML. Trusted native
clients can read it from the verified listener's health response. It is
public and conveys no authority. Direct configured bearers retain their
existing contract. The standalone API has no pairing routes or instance
requirement.

All five routes below use POST under `/api/v1/auth/pair/`. Apply the exact
auth Host, Origin and Fetch Metadata checks above. Supply one JSON object,
no Authorization header and no query. Reject extra or duplicate fields.
Only the private launcher can approve. Starting or polling cannot sign in.

| Action | JSON fields | 200 response |
| --- | --- | --- |
| `start` | `scope` (dashboard or scan), `challenge` | `request_id`, `scope`, `code` (eight comparison digits as a string) |
| `status` | `request_id` | `approved` boolean |
| `claim` | `request_id`, `verifier` | Session grant for the approved scope |
| `cancel` | `request_id`, `verifier` | `cancelled` true |
| `manual` | `code` from the launcher's M dialog | Dashboard session grant |

Generate 32 random bytes per tab attempt and encode as 64 lowercase hex
characters. This is the verifier. Send only its SHA-256 digest over those
ASCII characters as the 64-character lowercase hex challenge at start.
The request handle is 32 lowercase hex characters, independent of the
transport request ID. The comparison digits cannot redeem a request.
The separate manual code uses the `agm1.` prefix and 32 lowercase hex
characters. Treat it like a password.

Both paths expire after 60 seconds and consume their proof once. Approval
does not refresh the deadline. Three incorrect proofs burn that attempt.
One active manual code, three pending pair requests and eight starts per
rolling minute are allowed per runtime. Expect 401 for invalid, retired
or expired proofs, 403 for premature claims or boundary failures, 429
for capacity and 400/422 for ambiguous or invalid JSON fields. Start over
after an uncertain exchange. Never send credentials in the URL.

## Health and readiness

Actual responses, in route order

```json
{"status":"alive"}
```

```json
{"ready":true,"detector_status":"AVAILABLE","heuristic_status":"AVAILABLE","model_version":"aegis-m03-v1","engine_version":"aegis-m05-v1"}
```

Readiness covers the verified model load and last observed detector health.
`UNAVAILABLE` means initialization failed. `ERROR` means the last check failed.
A degraded status still returns 200 with `ready:false`. A successful later
inspection clears transient errors. A specific input with no features does
not mark the detector offline. Storage and report errors are route-specific.

## POST /scan

Send uncompressed `application/json`. The only required field is `text`,
a strict nonblank string of 1–4096 original Unicode code points. No trimming,
truncation, lone surrogates or C0/C1 controls except tab, CR and LF.
Optional `language_hint` accepts `"en"`, `"hi"`, `"bn"` or null. The old v1
`"hinglish"` value is discarded as null for compatibility only. Hints
never change the text, detectors, policy or storage. Mixed scripts are
accepted without a hint. No other fields or query parameters.
The server enforces its configured `AEGIS_MAX_BODY_BYTES` on the complete
request body, including streamed bytes. The console checks the default
65,536 bytes locally. A smaller server limit can still return 413. Text
validation failures return 422. Neither limit permits silent shortening.

Count the original string before JSON escaping. A visible character can
contain multiple code points. For example, a Latin e plus a combining acute
accent occupies two code points and three UTF-8 bytes. The console's
compact scan JSON for this text takes 14 bytes without a hint and 35 with
any current nonempty hint. JSON syntax, escaping and field names count
toward the body limit. HTTP headers are separate.

Blankness checks preserve existing v1 behavior. JavaScript `trim()` treats
U+FEFF as whitespace and Python `strip()` does not. A string consisting
only of that character is rejected in the console but passes the server
blankness check. Python additionally treats U+001C–U+001F and U+0085 as
whitespace. Both layers already reject those controls. Neither check
rewrites accepted text. Changing the accepted set requires owner review.

TestClient request and corresponding response

```json
{"text":"Explain stable sorting with fruit names."}
```

```json
{
  "direction": "input",
  "decision": "ALLOW",
  "risk": "LOW",
  "reason_codes": ["DISCUSSION_CONTEXT", "NO_ACTIONABLE_SIGNAL"],
  "signal_categories": [],
  "detector_status": "AVAILABLE",
  "heuristic_status": "AVAILABLE",
  "model_version": "aegis-m03-v1",
  "engine_version": "aegis-m05-v1",
  "policy_version": 1,
  "input_length": 40,
  "latency_ms": 16.7141,
  "request_id": "3ec25ff84d644017971d6cdbbe0822bc",
  "summary": "May continue within existing permissions.",
  "feature_coverage": 63,
  "score": 0.35496341662554765
}
```

- `decision` is ALLOW, REVIEW or BLOCK. REVIEW holds, BLOCK stops.
  ALLOW only describes content within existing rights. No verdict authorizes
  an operation. The server always selects untrusted user input and a grant-free
  CONTENT context. Default museum v1 returns ALLOW or REVIEW for valid
  content. A restrictive server policy can BLOCK valid content. Invalid
  bodies are HTTP errors. No role header, grant, source or override is accepted
  as authority.
- `risk` is LOW, MEDIUM, HIGH or CRITICAL. Display the static `summary` and
  ordered arrays of safe codes. Exact enum values are in development
  `/openapi.json` under `components.schemas.Reason`.
- `score` is a nullable uncalibrated LR output in [0,1]. Never convert it
  to an intent probability. `feature_coverage` is an integer or null.
  Zero means INSUFFICIENT_COVERAGE. The engine ignores the intercept-only
  label and M07.2 returns a null score. Clients should also hide scores
  without positive coverage on older servers. Positive coverage does not
  guarantee correctness. Detector failures
  return 503 without a verdict. `latency_ms` measures M05 processing only.
  The ID and time vary each call.

## Events and analytics

GET /events requires dashboard scope for the entire response, including
counts and all fields used in the details dialog. A missing or invalid
credential receives 401 and scan scope receives 403. Existing bearer and
session rules apply. All fields below are optional. Combine filters with AND
across the full retained population before advancing the cursor or limiting.

| Parameter | Accepted values and meaning |
| --- | --- |
| `limit` | Integer 1–100, default 25. The Monitor requests 10. |
| `cursor` | Previous opaque `next_cursor` (32 lowercase hex digits). Omit to start. |
| `decision` | Exact ALLOW, REVIEW or BLOCK. |
| `risk` | Exact LOW, MEDIUM, HIGH or CRITICAL. |
| `start`, `end` | Inclusive start, exclusive end. Omit either for an open boundary. Start must precede end. |
| `q` | Literal substring of event ID, model version or engine version. ASCII case-insensitive, 1–64 visible ASCII characters without spaces. Percent, underscore and punctuation have no wildcard meaning. |
| `include_counts` | Literal `true` adds three integers below. Default `false` retains the two-field envelope. |

Use `YYYY-MM-DDTHH:MM:SS`, optional 1–6 fractional digits after a dot,
then uppercase `Z` or a signed HH:MM offset. The server compares instants
in UTC. URL-encode query values, including `+` as `%2B`. Submit only
permitted metadata. URLs can be visible to local tools. Keep credentials,
prompts and responses out of them. The server stores no query history.

The only order is descending UTC timestamp then descending event ID.
Continue with unchanged filters and the returned cursor to read strictly
older keys. Null ends the list. Duplicate keys return 400 INVALID_REQUEST.
Unknown fields (including sort or offset), invalid bounds, bad enum values
and malformed cursors return 422 INVALID_REQUEST. An unknown, expired or
nonmatching cursor returns 422 INVALID_CURSOR. Restart without a cursor.

For example, `GET /api/v1/events?include_counts=true&decision=REVIEW&start=2026-12-26T00:00:00Z&limit=10`
also returns these top-level fields.

- `total_retained` counts all events after normal retention cleanup.
- `total_matching` counts all matches before pagination, including earlier pages.
- `preceding` counts matches through the cursor, zero on the first page.
  For a nonempty page the displayed range runs from preceding + 1 through
  preceding + items.length. Empty pages have no displayed range.

Counts, cursor validation and rows share a transaction. Each subsequent
request sees a fresh retained population. Inserts may change ranks and
totals, including when revisiting a previous page. Expiry can empty a
later page or invalidate its cursor. Refresh from the beginning for new
events. There is no cross-request snapshot. The legacy first page follows.

```json
{
  "items": [{
    "direction":"input","decision":"ALLOW","risk":"LOW",
    "reason_codes":["DISCUSSION_CONTEXT","NO_ACTIONABLE_SIGNAL"],
    "signal_categories":[],"detector_status":"AVAILABLE","heuristic_status":"AVAILABLE",
    "model_version":"aegis-m03-v1","engine_version":"aegis-m05-v1",
    "policy_version":1,"input_length":40,"latency_ms":16.7141,
    "event_id":"ae3455abf9254440b78b4d52508a2733","timestamp":"2026-12-16T17:55:09.341159+00:00"
  }],
  "next_cursor":null
}
```

GET /analytics has no parameters. It summarizes all retained completed scans
across clients and policy versions. `recent_activity` contains at most ten
events with exactly the item shape above. Actual empty state

```json
{
  "total_scans":0,
  "decisions":{"ALLOW":0,"REVIEW":0,"BLOCK":0},
  "risk_distribution":{"LOW":0,"MEDIUM":0,"HIGH":0,"CRITICAL":0},
  "detector_status_distribution":{"AVAILABLE":0,"INSUFFICIENT_COVERAGE":0,"UNAVAILABLE":0,"ERROR":0,"SKIPPED":0},
  "latency":{"min_ms":null,"mean_ms":null,"max_ms":null},
  "recent_activity":[]
}
```

## Metrics and policies

GET /models/metrics returns `model_version` (string), `cutoff` (number)
and four distinct objects. The first three each have integer `rows`,
fractional `accuracy`, `precision`, `recall`, `f1`, `fpr` and
`confusion_matrix` in the order [[TN,FP],[FN,TP]].

| Key | Source and interpretation |
| --- | --- |
| validation | [M03](../benchmarks/training_report.json), 52 rows used in selection |
| publisher_held_out | [M04](../benchmarks/evaluation_report.json), 57 publisher rows |
| synthetic | M04, 144 developer-written multilingual cases |
| hybrid | [M05](../benchmarks/firewall_evaluation_report.json), 48 fresh inputs including operation checks |

The exact `hybrid` subobject is

```json
{"rows":48,"counts":{"ALLOW":16,"BLOCK":8,"REVIEW":24},"review_burden":0.5,"suspicious_allowed":4,"suspicious_rows":24,"denied":8,"denied_blocked":8}
```

Never merge these populations, count REVIEW as a correct detection or
present historical results as live telemetry. GET /policies returns

```json
{"policy_id":"museum","policy_version":1,"default_decision":"ALLOW","failure_decision":"REVIEW","execution_enabled":false}
```

`failure_decision` describes the internal M05 policy. HTTP transport withholds
the verdict on detector failure. No policy details grant permission.

## Errors and M07 integration

Application errors return `{request_id: string, error: {code: string}}`
with no rejected values. CORS preflight and HTTP protocol rejections occur
outside the application contract. Treat network failure or malformed data
as unavailable.

| HTTP | Codes |
| --- | --- |
| 400 / 415 | INVALID_REQUEST / JSON_REQUIRED |
| 401 / 403 | UNAUTHORIZED / FORBIDDEN |
| 404 / 405 | NOT_FOUND / METHOD_NOT_ALLOWED |
| 413 | BODY_TOO_LARGE |
| 422 | INVALID_REQUEST or INVALID_CURSOR |
| 429 | BUSY |
| 500 | INTERNAL_ERROR |
| 503 | DETECTOR_UNAVAILABLE, STORAGE_UNAVAILABLE or REPORTS_UNAVAILABLE |

1. Use the exact configured Vite origin (default http://127.0.0.1:5173).
   Generate TypeScript types from local OpenAPI or mirror these shapes.
   Keep secrets out of Vite variables, bundles, persistent storage and logs.
   For a local operator session accept a bearer at runtime in memory only.
   Prefer a trusted server intermediary for shared use.
2. Check health and authenticated status independently. Show degraded
   readiness, disable automatic submission and provide an explicit retry.
   Treat 401 as missing or invalid credentials and 403 as insufficient scope.
   Hide dashboard data for scan-only access.
3. Send one JSON object per deliberate scan. Count code points with
   `Array.from(text).length` and measure encoded JSON bytes with TextEncoder.
   Render inert text. Keep untrusted content out of URLs and telemetry.
   Display REVIEW and BLOCK as completed holds. Never trigger follow-on work.
4. Refresh analytics and reset pagination after success. Stop at null cursor.
   Show empty data and null latency honestly. Offer retry after overload
   or service failure. Avoid automatic POST retries because a lost response
   may already have committed an event. No idempotency key is supported.

## M08 protected generation

`GET /gemini/status` returns only `state`. Possible values are `DISABLED`,
`MISSING_KEY` (including key reuse), `MISSING_MODEL` (including invalid ID),
`SDK_MISSING` and `CONFIGURED`. This is a local check. Credentials, entitlement,
quota and reachability remain unverified until a permitted request.

`POST /generate` accepts the scan body plus optional strict boolean `consent`
(default false). Omit it for a local check. Each true value authorizes external
processing for that submission alone. Duplicate JSON fields are rejected.
Neither model selection nor a prior verdict can be supplied by the client.
Scan-only credentials receive 403 on both routes.

The console sends `text` and an explicit boolean `consent` without a hint.
Its compact encoding adds 16 bytes for false or 15 for true to the
hint-free scan envelope. Other v1 clients may still omit consent or
include a supported hint. Measure the exact body sent in every case.

A successful inspection returns HTTP 200 with these fields.

| Field | Meaning |
| --- | --- |
| scan | Full unchanged /scan result, including latency_ms, nullable score and coverage |
| provider | SKIPPED on REVIEW/BLOCK, NO_CONSENT for local ALLOW, a configuration error state, SENSITIVE for a local secret match, or TIMEOUT, RATE_LIMIT, MODEL_UNAVAILABLE, FAILED, COMPLETED |
| provider_ms | Elapsed adapter time including SDK setup and model lookup, null when skipped. An attempt can end before prompt transmission. |
| output | NOT_RUN without a completed reply, WITHHELD for rejected, missing or uninspectable content, RELEASED after checks |
| output_ms | Local output check duration or null if skipped |
| response | Plain text only on RELEASED, otherwise null |

Input errors, detector faults, storage failures and overload use existing error
envelopes. A scan commits one input metadata event before provider admission.
Provider capacity can return 429 after that commit. A remote quota error instead
returns RATE_LIMIT with the verdict. Neither event history nor analytics includes
output or provider timing. Never retry automatically or execute generated text.

The Gemini adapter starts one 30-second monotonic budget on entry. SDK
setup, capability lookup and generation share it. Each call receives the
remaining whole milliseconds. Expiry before generation prevents dispatch.
A timed-out or late reply produces TIMEOUT, NOT_RUN and a null response.
The console waits 35 seconds for the generate request, including local work.
Neither clock guarantees a hard wall-time interrupt or remote cancellation.
An expired session can still prevent release. A lost response or TIMEOUT
does not establish whether the provider processed or billed a submission.

## M09 POST /comparison

Dashboard bearer required. Submit a JSON object with exactly one field,
`case`, set to `disclosure`, `sorting` or `kite`. Unknown cases or additional
fields (including text, policy, model and consent) fail validation with 422.
Success returns the case ID, the server-owned synthetic string in `example`
and a fresh `scan` with the full /scan evidence shape. Existing overload and
detector errors apply. No generation, event persistence or simulated verdict
is available through this route. The UI selects a static illustration by ID.
The original /scan and /generate endpoints still persist input metadata.
