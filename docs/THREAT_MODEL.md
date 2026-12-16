# Threat model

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
reach inspection. The service has no forwarding or execution path.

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
logging, resource and data isolation review. Downstream release remains
outside this service.

Novel wording, unsupported languages and distribution shifts can produce false
negatives or false positives. Output checks can miss sensitive information. Remote
processing exposes approved content to the selected provider. Local host compromise
and independent downstream actions remain outside the firewall's control.

Review these assumptions at integration and during M10. Record observed gaps and
test evidence in [progress](PROGRESS.md). Follow [security guidance](../SECURITY.md)
for test authorization and private reporting.
