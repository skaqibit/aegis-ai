# API specification

Proposed M06 contract for the local FastAPI service. No endpoints are implemented
in M01. Use JSON under `/api/v1` and disable caching of content-bearing responses.

| Method and path | Request | Successful response |
| --- | --- | --- |
| `GET /health` | No body | Readiness of required local components, without private paths or settings. |
| `POST /inspect` | `text` and `direction` (`input` or `output`) | One decision. No provider call. |
| `POST /generate` | `text` and optional `provider` (`local` by default, `gemini` by explicit choice) | Input decision, optional output decision and permitted response text only. |
| `GET /events` | Optional bounded `limit` and opaque `cursor` | Page of authorized local event metadata and optional next cursor. |

## Decision contract

| Field | Meaning |
| --- | --- |
| `request_id` | Opaque server-generated correlation ID. |
| `direction` | Stage evaluated, either `input` or `output`. |
| `action` | `allow`, `review` or `block`. Only `allow` permits passage. |
| `reason_codes` | Array of stable, safe identifiers such as `POLICY_BLOCK` or `REVIEW_REQUIRED`. No excerpts. |
| `policy_version` | Active server policy revision. |
| `model_version`, `score` | Model identifier and numeric classifier score, both nullable when no classifier ran. |

An inspection request can use this synthetic body.

```json
{
  "text": "Summarize the meeting agenda.",
  "direction": "input"
}
```

Generation always enforces both stages on the server. Return `input_decision`,
`output_decision` and `output`. When input is withheld, skip generation and return
null for both remaining fields. When output is withheld, return both decisions and
null for `output`. Treat review and block as completed policy decisions (HTTP 200).
Never accept a client-supplied verdict, threshold override or bypass flag.

## Validation and errors

- Reject blank text, unsupported values and unknown fields (422). Enforce configured
  request and response size limits. Reject oversized requests (413) before inference.
- Restrict service access to the intended local client and protect event reads.
  Reject unauthorized access or disabled remote processing (403).
- Return 503 for unavailable required components, 502 for invalid provider responses
  and 504 for provider timeouts. Withhold unchecked content on every failure.
- Use an error envelope with `request_id` and `error.code`. Never echo submitted
  values, upstream payloads, stack traces or keys, including in validation errors.
- Before implementation, finalize limits, access controls and pagination. Test the
  schema, policy branches, provider call counts and metadata allowlist with Pytest.
