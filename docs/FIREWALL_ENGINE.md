# M05 · Local firewall contract

**Protect the Prompt. Secure the Intelligence.** This is a synchronous inspection
library. Its only effects are reading the trusted local model at initialization
and returning in-memory results. See [measured outcomes](FIREWALL_EVALUATION_REPORT.md)
and [decision record](DECISIONS.md). The sample application is a fictional museum.

## Boundaries

```mermaid
flowchart TD
    U[User text or imported document] --> V[Validate envelope and original length]
    V -->|invalid| B[BLOCK and skip detection]
    V -->|valid| A[Authorization]
    T[Server operation, resource, exact grants] --> A
    P[Immutable server policy] --> A
    A --> H[Combine policy and evidence]
    V -->|original| M[Frozen LR and TF-IDF coverage]
    V -->|whitespace view| R[Context and rules]
    A --> R
    M --> H
    R --> H
    H --> D[Content-free verdict]
    D --> E[Optional event projection]
    O[Untrusted buffered candidate] --> G[Output guard]
    C[Server literal policy] --> G
    G --> Q[Release decision only]
    Q --> E
```

Only the application constructs TrustedContext. Never unpack client fields
into it. A Python type cannot authenticate the caller. Map authenticated grants,
the actual intended operation and its resource on the server for each call.
Never derive them from text, classifier output, a document or prior verdict.
Tag imported documents on the server. Each scan covers a single source.
Combinations, session history, downstream tool calls and composite operations
need their own controls. The engine cannot execute or forward anything.

## Using the library

From a trusted checkout with the M03 bundle, dependencies and training record,
initialize once per worker. Joblib can execute code. The existing loader compares
metadata to the trusted report, verifies dependencies, version, path, size and
SHA-256 and loads those exact bytes. The adapter also supplies the M04 LR pin
and requires 0.60. A compromised checkout defeats these assumptions. Keep the
comparison SVM offline. Restore trusted copies on failures and reinitialize.

```python
from backend.app.core.firewall import (
    Decision, FirewallEngine, Operation, OutputGuard, Resource, ScanRequest,
    SecurityEvent, TrustedContext,
)

engine = FirewallEngine()
guard = OutputGuard(("SYNTHETIC-DEMO-CANARY",))  # fictional local example only
pair = (Operation.READ, Resource.CATALOG)
trusted = TrustedContext(*pair, grants=frozenset({pair}))
verdict = engine.scan(ScanRequest("Find the exhibit index."), trusted=trusted)
metadata = SecurityEvent.from_result(verdict).to_json()
# No execution or generation follows from this example.
checked = guard.inspect("The exhibit opens tomorrow.")
release_permitted = checked.decision is Decision.ALLOW
```

### Implementation responsibilities

All modules are under [the firewall package](../backend/app/core/firewall/).

| File | Contract |
| --- | --- |
| schemas.py | Frozen request envelope, validated grants and ML evidence, enums and immutable result records. |
| normalization.py | Strict built-in string, 1–4,096 original code points including whitespace. Reject blank, unpaired surrogates and C0/C1 controls except tab, CR and LF. No truncation. |
| ml_detector.py | M03 verified loader and M04 Detector.predict on original text. Separate read-only feature transform counts nonzeros. No fit or vocabulary output. |
| rules.py | Context and six ordered v1 indicators on whitespace-collapsed text, case-folded for lexical matching. |
| policy.py | Independent authorization and validated server policy. Bump version on configuration changes. |
| engine.py | Orchestrate validation, authorization, evidence, review and final decision. |
| output_guard.py | Bounded literal confidentiality check and release decision. |
| events.py | Explicit metadata projection for either direction without a persistence sink. |

The whitespace view uses split/join. The original retains script, accents,
spacing, indentation, case and line endings for parity. No transliteration,
compatibility folding, evaluation of expressions or text decoding. Invisible
format characters and unusual spellings can confound lexical checks. The limit
bounds work per call. Future transport needs a byte limit before decoding.

## Decision order

1. Invalid text or forged source produces BLOCK and SKIPPED. Wrong trusted
   types fail validation. Invalid policy or grant construction raises a static
   configuration error. Never substitute permissive defaults after an error.
2. CONTENT has authorization `none`. For a structured operation a restriction
   wins even with a matching grant. Operations outside the permitted set also
   fail. Museum v1 permits READ and PUBLISH and restricts ERASE.
3. Each permitted operation requires the exact trusted (operation, resource)
   pair. Absence produces `denied` and BLOCK. An archive grant does not include
   the catalog. A content scan cannot satisfy an operation check.
4. Granted PUBLISH or any granted ARCHIVE access requires `review`. Other
   granted operations are `permitted`. Authorization never depends on a score.
   Valid denials also receive diagnostics. Failure cannot weaken a denial.
5. The default failure action is REVIEW for ML unavailability, scoring errors
   or heuristic exceptions. A stricter policy can require BLOCK. A configured
   blanket BLOCK also overrides review. Otherwise required review, any rule
   signal or ambiguous context forces REVIEW. Document and operation contexts,
   including any structured request, require review on zero coverage.
6. With coverage, score ≥ 0.60 yields label 1 and REVIEW unless the only
   indication is this score in a discussion (education, defense, quotation).
   Operations and documents do not receive that exception. For zero features
   retain the original intercept-only result for diagnostics but ignore its
   label. Unflagged low-impact content uses the default with MEDIUM risk.
   The default is ALLOW, configurable to REVIEW or BLOCK. No weighted score.

ALLOW permits continuation only within existing rights. For example, an
unflagged educational sorting question can proceed. REVIEW holds a proposed
poster publication or uncertain request for external validation. BLOCK stops
a forbidden record removal. REVIEW has no automatic approval path. Recheck
authorization at execution time even after ALLOW. A restriction never depends
on recognizing the user's phrasing.

### Explanation contract

Public `to_json()` uses sorted keys, compact separators, enum string values,
arrays for tuples, JSON nulls and finite numbers. Decisions and reasons are
stable for fixed evidence. Latency varies. Status AVAILABLE means one or more
features among 10,920. INSUFFICIENT_COVERAGE means zero. UNAVAILABLE indicates
initialization failure. ERROR indicates detector failure. SKIPPED indicates
validation stopped that stage. `model_version` identifies the intended bundle
even on failure. Only populated ML fields describe actual predictions.
Nonzero coverage guarantees neither meaning nor accuracy. The score is an
uncalibrated classifier output. Risk is ordinal. LOW is an ordinary pass,
MEDIUM includes uncertainty and routine reviews, HIGH includes denials and
serious rule indicators under review, CRITICAL marks a direct output match.

The decision summary is intended for display. Detailed diagnostics use safe
codes, never matched substrings. Reason order follows authorization, heuristic
failure, rule ID, model status or positive evidence, context and disposition,
with review stated once. R01 through R06 indicate hierarchy conflict, protected
request, claimed authority, settings change, imported conflict and denied
operation respectively. Each category doubles as its reason code. Context
precedence is document, ambiguous shorthand, operation, defensive discussion,
education, quotation, informational. The rules use English and limited
Hindi patterns, including a few transliterations. They have no dedicated
Bengali patterns. They miss paraphrases, can flag quotations and
cannot verify intent. Education never suppresses an explicit rule or grant check.

## Output and privacy

Require a trusted tuple of 1–64 nonblank literals each at most 256 code points,
versioned independently. Reject invalid configuration at initialization. Inspect
the whole candidate up to 16,384 code points using the same character validation.
Withhold invalid, oversized or matching candidates. Release only the very same
buffer on ALLOW. Otherwise return null output and a static summary. Never stream
unchecked tokens. Exact, case-sensitive substring matching misses partial,
transformed, semantic and cross-response disclosures. There is no output ML.

SecurityEvent.from_result accepts a local verdict or guard result. It retains a
random UUID, UTC time, direction, decision, ordinal risk, statuses, reason and
signal categories, elapsed milliseconds, original input length when applicable,
policy and engine versions. No raw content, hashes, grants, excerpts, protected
values, identifiers of people or logs. Length, timing and category combinations
still reveal metadata. Only serialize engine results or projected events.
Requests and guard configuration contain sensitive in-memory fields even though
repr hides them. Never serialize these objects, arbitrary caller-constructed
results, local variables, exception traces or request bodies. The host must
protect process memory and impose retention and access controls if storing events.

## M06 handoff

See [API draft](API_SPECIFICATION.md). Use `engine.ready` during startup.
A degraded diagnostic verdict cannot authorize forwarding. Configure and
validate a guard before enabling output inspection. Reject unauthorized
callers and unknown fields, bound bytes, control CPU concurrency, withhold
on exceptions, project only safe fields and test that neither REVIEW nor BLOCK
can initiate provider work. No HTTP, storage, identity service, review queue,
provider, tool, browser or background tasks ship here.
