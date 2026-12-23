# Threat model

The [M15 launcher boundary](WINDOWS_LAUNCHER.md#storage-and-trust-boundary)
assumes a private local profile, trusted browser and reviewed installation.
The retained exclusive socket and in-process verification prevent attaching
to a foreign liveness endpoint. The browser generation check detects stale
instances but cannot defeat malicious replay or port takeover after exit.
Same-user code can access generic credentials and disrupt launcher state.
Treat abrupt shutdown as potentially interrupting storage or provider work.
See the [M16-B authentication contract](API_SPECIFICATION.md#m16-b-authentication).

## M16-B session boundary

Sessions provide revocation and bounded lifetime for callers that opt into
the new API. A valid bearer remains replayable by anyone possessing it.
Rotation, expiry, logout and restart invalidate further use. A stolen
configured key can still mint sessions within its scope until it is
replaced. Disconnect requests revocation for launcher sessions. For manual
Vite bearers it clears only the browser copy.

No cookie or implicit browser credential participates in authentication.
Cookies can cross loopback ports. Require the exact bound Host, validate
Origin and Fetch Metadata on the new flows, and require an explicit
Authorization header. A different website cannot gain authority by
submitting a form. Native callers can forge browser headers. The API still
requires a secret. Plain loopback HTTP, hostile same-user processes,
browser extensions and injected scripts remain trust limitations.

Request authorization does not undo an already admitted scan or event
commit. Revocation during provider lookup can prevent prompt dispatch.
Revocation before the final check withholds a completed reply. There is
still a race between each check and the following operation. A submitted
request cannot be recalled. Treat a failed generation as uncertain and
never replay it automatically. Session format screening is heuristic.

## M16-C pairing boundary

The browser never needs the launcher's root credential. A website cannot
approve requests through HTTP. The original launcher checks ownership and
requires a desktop decision tied to the exact scope, origin and comparison
digits. A requester still needs its own random verifier. The separate manual
code authorizes one dashboard login. Never share it or approve an unsolicited
match. An attacker can relay a comparison code to trick a user or exhaust
the bounded queue. Confirm only on the page opened by your trusted launcher.

The public instance marker detects ordinary restarts. It cannot authenticate
a process that copies it. Rate limits, short deadlines and server revocation
limit exposure but cannot prevent hostile desktop control, a malicious
extension or a compromised same-origin page. Inactive tabs may delay status
checks. An interrupted exchange, rotation or page close can leave an unused
session until expiry. Use **L** or stop the launcher to invalidate it.
Pairing confers no Gemini consent. Session and manual code screening cannot
recognize every transformation. Never submit credentials as scan input.

## Scope and trust boundaries

Protect user content, provider credentials, policy integrity, trained artifacts,
event metadata and service availability. Assume a local demo with an untrusted
browser request, potentially hostile embedded text and untrusted provider responses.
The local server owns policy and credentials. Remote processing crosses a separate
trust boundary. Offline data and model imports also cross into trusted processes.

## Risks and planned checks

| Risk | Planned control | Authorized verification |
| --- | --- | --- |
| Direct injection or jailbreak attempts | Combine rules and classifier signals under a server-owned policy. | Use approved synthetic cases and benign controls. Confirm held requests never reach a mock provider. |
| Indirect instructions in imported content | Keep content separate from trusted instructions. Inspect supplied context and limit downstream privileges. | Test labeled synthetic context and confirm policy settings stay unchanged. |
| Sensitive or unsafe output | Buffer responses, inspect before release and render text inertly. | Use harmless markers in a mock response. Check withheld content is absent from HTTP responses and the browser. |
| Content or credential exposure | Local default, explicit remote opt-in, server-only credentials and metadata-only events. | Check mock call counts and inspect logs, database rows, validation errors and browser storage for synthetic markers. |
| Policy tampering or comparison leakage | Reject client overrides and isolate the simulation from provider access, tools and history. | Check that the normal API cannot enter comparison mode and runs do not share state. |
| Untrusted training data or model bundles | Check provenance, labels, partition overlap, approved artifact source and integrity. | Quarantine inconsistent records and reject a mismatched test digest before loading. |
| Resource exhaustion or unavailable checks | Bound payloads and processing time. Stop on missing required checks. | Exercise configured limits and simulated timeouts locally. Confirm no unchecked content is released. |

## M05 evidence and residual risk

The [local engine](FIREWALL_ENGINE.md) tests exact grants, immutable policy,
role claims, missing or zero-feature inference, malformed input, literal output
withholding and content-free event projection. Content ALLOW conveys no tool
rights. The caller still controls source attribution, grants and actual execution.
The server must prevent forged metadata and changes to a candidate after checking.
Only trusted runtime results may enter the event projection.

The [fresh diagnostic](FIREWALL_EVALUATION_REPORT.md) found four suspicious
allows, including two zero-vector cases. No granted catalog lookup proceeded
automatically. Review capacity, denial of service, correlated event metadata,
indirect disclosure and cross-turn interactions remain unresolved. Literal
matches offer no protection against meaning-preserving rewrites.

## M06 transport and storage

The local bearer authenticates an access scope. It carries no operation grants
and identifies no person. Roles, policy fields and resource claims in JSON are
rejected. Extra headers confer no authority. Only untrusted user input can
reach inspection. The /scan endpoint has no forwarding or execution path.

[API tests](../tests/test_backend.py) exercise both scopes, CORS, schema
and streamed byte limits, overload, detector and database faults, sanitized
errors and metadata-only storage. The launcher disables access logs and
proxy headers. Static documentation assets stay local. Development docs
and OpenAPI are public on loopback. Keep credentials out of screenshots,
example payloads, query strings, browser storage and build artifacts.

Residual risks include bearer theft, shared dashboard history, malicious
local clients, correlation via timing or lengths, idle retention, filesystem
access, slow clients, disk exhaustion and SQLite writer contention. CORS
only controls browser access. Concurrency and body limits do not bound
connection count or provide per-caller quotas. Keep this demo on a trusted
host. Shared or remote use needs a separate identity, transport security,
logging, resource and data isolation review. No tool execution is available.

## M08 external boundary

A dashboard bearer can assert consent directly. The server checks the boolean
on each request but cannot establish the human's identity or prevent replay
by a compromised client. Keep remote use off unless explicitly needed.
Use a dedicated restricted key and provider-side quotas. A timeout, disconnect
or withheld response cannot recall submitted content or reverse charges.
Disable debug body capture, SDK tracing and HTTP inspection in deployment.

Only model metadata lookup and a single approved prompt can leave via the
Gemini adapter. No client headers, history, environment dump or tool grants
are attached. Configured credentials, obvious credential patterns and the
synthetic marker `AEGIS_SYNTHETIC_PROTECTED` are screened locally. The output
guard rejects invalid, oversized and marked replies. Existing document rules
screen directives. Truncation, tool parts and inspection failures withhold
the reply. These checks can miss obfuscation, indirect leaks, harmful advice
and novel instructions in any language. A released answer remains untrusted.
No output classifier performance has been established.

Novel wording, unsupported languages and distribution shifts can produce false
negatives or false positives. Output checks can miss sensitive information. Remote
processing exposes approved content to the selected provider. Local host compromise
and independent downstream actions remain outside the firewall's control.

Review these assumptions at integration and during M10. Record observed gaps and
test evidence in [progress](PROGRESS.md). Follow [security guidance](../SECURITY.md)
for test authorization and private reporting.

## M10 targeted review

Synthetic JSON credential fields with quoted names could pass the preflight
filter on consented ALLOW requests and the output release check. An invisible
format character could also split a protected marker. No real credentials
or live provider were used to reproduce either defect. The shared check now
recognizes quoted field names and inspects a copy with Unicode format
characters removed, compatibility normalization and case folding. Original
text checks remain. This copy never changes model features or policy.
Matches skip the provider or withhold its entire reply. See the
[regression suite](../tests/test_generation.py).

The scope was local code review and controlled tests. No guarantee covers
arbitrary encodings, unseen credentials, semantic disclosures, compromised
clients or malicious operators. Consent is per request and replay remains
possible. The local service lacks per-user quotas and shared-host isolation.
See [operating precautions](../SECURITY.md#production-precautions).
