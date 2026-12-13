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

## Residual risk

Novel wording, unsupported languages and distribution shifts can produce false
negatives or false positives. Output checks can miss sensitive information. Remote
processing exposes approved content to the selected provider. Local host compromise
and independent downstream actions remain outside the firewall's control.

Review these assumptions at integration and during M10. Record observed gaps and
test evidence in [progress](PROGRESS.md). Follow [security guidance](../SECURITY.md)
for test authorization and private reporting.
