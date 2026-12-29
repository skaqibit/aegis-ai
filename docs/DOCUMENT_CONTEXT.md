# Document context and retrieval boundaries

SK AQIB accepted M24-A through D. The [M24-D validator](#m24-d-synthetic-inspection-evidence)
and its documentation landed in `9a91d27` and `b36f078`.
SK AQIB accepted [M24-E](#m24-e-capability-matrix) and closed M24 offline
synthetic engineering. Production readiness and independent
validation remain open. See the [verification record](PROGRESS.md#m24-e-privacy-and-compatibility).

## M24-A accepted assessment

The [V1 engine](FIREWALL_ENGINE.md#boundaries) distinguishes untrusted user
input, untrusted document content and trusted application metadata.
[Document rules](../backend/app/core/firewall/rules.py) assign document
context and can flag a conflict. Under the [decision order](FIREWALL_ENGINE.md#decision-order),
zero feature coverage requires review for documents unless a stronger
decision applies. The output guard path also uses document rules on a
buffered provider reply. None of these checks establishes source rights.

The [HTTP scanner](../backend/app/services/scanner.py) always constructs
one user-input request with a grant-free CONTENT context. Pasted text has
no document identity. [Scan](API_SPECIFICATION.md#post-scan) accepts up to
4,096 original code points. The configured whole-body limit defaults to
65,536 bytes. A hint grants no authority. Repeating a scan for each passage
would lose source relationships and add separate retained events. The
[fixed comparison](API_SPECIFICATION.md#m09-post-comparison) only accepts
server-defined case IDs. Neither route can inspect a set of sources.

[Sessions](ARCHITECTURE.md#m16-b-backend-authentication) identify a local
API scope. Neither scope establishes document ownership. V1 has no upload,
retrieval service, passage permissions, source registry, verified citations,
assembly budget or inspection accounting across sources. The existing
[generation contract](API_SPECIFICATION.md#m08-protected-generation) covers
one prompt. Existing consent cannot authorize additional retrieved text.
The [threat model](THREAT_MODEL.md#scope-and-trust-boundaries) and
[security guidance](../SECURITY.md#handling-content-and-credentials) apply
to every future source and reply.

## M24-B implemented contracts

[synthetic_context.py](../scripts/synthetic_context.py) uses frozen, slotted
dataclasses, tuples and explicit enums. It imports only the standard library.
Every constructor argument is required. Missing or extra arguments raise
`TypeError`. Invalid values raise `ValueError` with fixed messages. Exact
types are required, including for nested records and enum members. There
is no conversion from strings, booleans, lists or mappings.

| Record | Structural requirements |
| --- | --- |
| `DocumentRef` | ASCII `D` followed by 1–3 decimal digits, first digit nonzero. Integer revision 1–999. |
| `PassageRef` | Exact document reference including revision and a similarly formatted `P` ID. A local passage ID can recur under another document. |
| `Provenance` | The fixture author supplies a document reference and one `Source` member for the guide, bulletin or calendar. Explicit `None` represents missing provenance. |
| `UntrustedPassage` | A passage reference and original text. Text is excluded from the generated representation. No parsing into metadata or permissions. |
| `DocumentPermission` and `PassagePermission` | One reference of the corresponding kind and one explicit `Permission` label, ALLOWED, RESTRICTED or UNKNOWN. No inheritance or resolution. |
| `ContextFixture` | Four tuples for provenance, passages and the two permission collections plus a `Completeness` label, COMPLETE, INCOMPLETE or UNKNOWN. |

Each document ID occurs once per fixture, so two revisions cannot be mixed.
Each passage reference is unique and must match a listed document revision.
Permission references must match each inventory exactly once, independent
of order. Missing labels are invalid. Use UNKNOWN for uncertainty. Empty
collections and documents without passages can represent missing material.
Completeness is a declaration independent of inventory size, provenance and
permissions. Even COMPLETE provides no evidence that material was obtained,
inspected or authorized. The records cannot authenticate their creator.

**Fixture bounds.** At most three documents, six passages, three document
labels and six passage labels. Each passage contains 1–1,024 original
Unicode code points and all passages together at most 4,096, including
restricted and unknown examples. Reject text that is blank under Python
`strip()`, surrogates, DEL and C0/C1 controls except tab, LF and CR. Accepted
text retains whitespace, combining marks and original spelling. No trimming,
normalization or truncation. These small local bounds cover the examples
and boundary tests. They reserve no room for a query, separators or other
assembly overhead and establish no HTTP or provider budget.

### Invented museum fixture

The [test module](../tests/test_synthetic_context.py) owns all example text.
There is no file loader, event sink, export or runtime registration.

| Document and revision | Document label | Passage and subject | Passage label |
| --- | --- | --- | --- |
| D1 v2, museum guide | ALLOWED | P1, gallery hours | ALLOWED |
| D1 v2, museum guide | ALLOWED | P2, accessible entrance | UNKNOWN |
| D2 v1, staff bulletin | RESTRICTED | P1, team meeting | RESTRICTED |
| D3 v1, exhibition calendar | UNKNOWN | P1, paper lantern exhibition | ALLOWED |

The fixture declares INCOMPLETE. Test variants cover missing source,
all completeness labels, mismatched identities, bounds and original Unicode.
The independent labels intentionally express uncertainty at different levels.
The M24-B tests make no eligibility decisions.

## M24-C reference evaluator

[`evaluate(fixture)`](../scripts/synthetic_permissions.py) reads one constructed
`ContextFixture` offline. It returns a frozen `Evaluation` with eligible document
provenance in document order, attribution pairs in passage order and separate
counts of excluded documents and passages. The result contains no passage
text or excluded references. Its representation shows only the two counts.
The evaluator performs no I/O, logging, inspection or storage.

| Declaration | Result for this fixture |
| --- | --- |
| Missing permission row, duplicate or stale reference, invalid label | M24-B rejects construction. No partial result or default grant. Passing a different input type to `evaluate` raises a fixed `TypeError`. |
| Document RESTRICTED or UNKNOWN, or source missing | Exclude the document and all its passages, even when a passage says ALLOWED. |
| Document ALLOWED with a declared source | Include its provenance even if it has no eligible passages. |
| Passage under an eligible document | Require its own ALLOWED. RESTRICTED and UNKNOWN exclude just that passage. |
| Empty inventory | Return empty tuples and zero exclusions. Completeness never changes eligibility or proves inspection. |

Each attribution is a pair of existing `PassageRef` and `Provenance` records.
`result.matches_attribution(passage, declared)` requires that exact pair in
the result. The document ID and revision must agree on both sides, the
local passage ID must belong to that revision and the source must match
the inventory declaration. Permission rows can be reordered. In the M24-B
example only D1 v2 and its P1 qualify, despite P1 recurring elsewhere.

The [fictional tests](../tests/test_synthetic_permissions.py) model withdrawal
by replacing a label with RESTRICTED or UNKNOWN and evaluating again. Use the
new result for new claims. Existing results are snapshots and never expire.
M24-B has one source per document revision and no independent source registry.
A consistently relabeled fixture can pass. Matching establishes internal
consistency only. It cannot authenticate provenance, verify passage content,
establish real access rights or enforce live revocation.

## M24-D synthetic inspection evidence

[`validate(fixture, passages, context)`](../scripts/synthetic_inspection.py)
recomputes M24-C eligibility from a constructed M24-B fixture on every
call. Only eligible passages require evidence. Excluded material and
documents without eligible passages contribute no targets. A declaration
cannot add a target, change permissions or fill a gap in the inventory.
The validator reads references and labels only.

The [fictional examples](../tests/test_synthetic_inspection.py) use two
frozen declarations. Each state is an exact `Inspection` member.
`REPORTED` means the fixture author claims a check occurred.
`NOT_INSPECTED` means a known gap. `UNKNOWN` leaves the check unresolved.
None expresses a detector verdict.

* Supply a tuple of up to six `PassageInspection` rows, one per eligible
  passage for full coverage, in any order. Each pairs the passage with its
  M24-C provenance, including document ID, revision and source. Use an
  empty tuple for no rows.
* Supply one `ContextInspection` for the final context, or `None` if
  absent. Its tuple must equal the ordered M24-C attribution pairs, with
  the same six-passage bound. A partial or reordered tuple describes a
  different context. A final check cannot substitute for individual checks.

Validation checks the declaration types and bounds before accepting
coverage. It returns one `Outcome` member. The first applicable rule wins.

| Outcome | Condition |
| --- | --- |
| `INVALID` | Malformed input, duplicate or conflicting rows, stale, excluded or unrelated claims, mismatched final inventory, or any evidence for an empty eligible inventory. |
| `EMPTY` | No eligible passages and no evidence, regardless of the fixture label. This includes an empty fixture and a fully excluded one. |
| `INCOMPLETE` | Fixture declared INCOMPLETE, any required check absent, or any NOT_INSPECTED. A known gap takes precedence over uncertainty. |
| `STRUCTURALLY_COMPLETE` | Nonempty eligible inventory, fixture declared COMPLETE and every required passage and final check REPORTED with exact references. |
| `UNKNOWN` | No known gap or invalid claim, but the inventory or a check is UNKNOWN. |

M24-B completeness describes the declared inventory independently of
inspection. Full coverage of an INCOMPLETE inventory still yields
`INCOMPLETE`. A COMPLETE inventory with a missing check also yields
`INCOMPLETE`. Neither combination contradicts the inventory declaration.

Result metadata is limited to the outcome. Declaration representations
omit all fields. There is no logging, persistence, detector, text assembly
or external call. M24-B size limits still apply. Ordered references cannot
prove which text was assembled, detect edits under unchanged references
or establish that all expected material was supplied. This check provides
no authenticated evidence, security verdict or permission to execute.

## M24-E capability matrix

The [compatibility tests](../tests/test_synthetic_context_compatibility.py)
construct fictional fixtures, check the exact M24-C result and use its
attribution pairs for simulated M24-D declarations. Only test code joins
these steps. All evidence below comes from local checks.

| Capability | Implemented | Verified within synthetic scope | Not implemented | Not independently validated |
| --- | --- | --- | --- | --- |
| Context contracts | Frozen, bounded inventories | Exact references and size limits, including excluded text | Live ingestion | Coverage of real document formats |
| Declared permissions | Two-level label intersection | Exclusions, empty results and changed rights | Real authorization or live revocation | Enforcement against a real access policy |
| Declared provenance | Revision and source pairs | Old or mismatched pairs rejected | Authenticated provenance | Origin or content integrity |
| Simulated inspection evidence | Passage rows and ordered final references | Missing, conflicting and reordered claims | Actual inspection or authentication of checks | Detector effectiveness |
| Structural completeness | Five reference outcomes | Known gaps, unknowns and empty targets stay distinct | Independent inventory verification | Whether all required material was supplied |
| Privacy boundaries | Metadata-only evaluation and fixed outcomes | Diagnostics, captured output and selected I/O guards | Production handling of retrieved data | End-to-end privacy or security assurance |
| Cross-module compatibility | Test-only composition | Fresh evaluation, immutable snapshots and repeated calls | Runtime orchestration | Production interoperability |
| Production integration | None for M24 | Source search and import checks found no production connection | Live retrieval, enforcement and dispatch | Operational readiness |
| Scientific validation | None for M24 | Only structural assertions and existing input regressions | M24 effectiveness study | Detection, prevention and generalization |

### What stays in memory

`UntrustedPassage.text` intentionally retains the original fictional text,
including excluded passages. Input records also retain their references
and labels. Hiding text from `repr` does not remove it from the object or
make arbitrary serialization private. Keep fixtures out of logs and storage.

The M24-C result contains eligible metadata and exclusion counts only.
Its representation shows counts. M24-D evidence representations hide all
fields and validation returns a single enum member. Tests checked fixed
error messages for invalid values, captured stdout, stderr and log records,
and guarded common file, SQLite and socket entry points during composition.
No calls to the guarded functions occurred. These checks cover the exercised
paths. They cannot certify other callers, tracebacks or third-party logging.

Changing text while retaining the same references leaves the structural
outcome unchanged. Neither a matching pair nor a reported check proves
what content was present, inspected or safe. The V1 checks cover input
contracts and static installation prerequisites only.

## Future requirements and acceptance

These broader requirements remain open and require separate authorization.

| Responsibility | Expected evidence from isolated cases |
| --- | --- |
| The application owns identity, purpose and permissions. The source owner supplies revision and provenance. | Establish access before disclosing material. Compare the eligible set exactly with expected document and passage rights. Exclude restricted, unresolved or revoked material and identifying details. Neither dashboard scope nor ALLOW grants access. |
| Keep application instructions, queries and untrusted passages separate. | Bind each included passage and displayed reference to an authorized source revision. Reject stale evidence after changes. Resolve generated citations against the actual included set. A verified origin never makes content authoritative. |
| The server accounts for authorized expected, obtained, inspected and included material. | A missing required passage or missing final inspection holds the context. Check individual passages and the exact assembled context. Preserve BLOCK and REVIEW. Distinguish an empty eligible set, incomplete context and unavailable inspection without exposing excluded sources. |
| Bound work and report failures honestly. | Exercise count, size, aggregate, concurrency and time limits. Reject excess explicitly. A detector failure yields no successful context verdict. Liveness, model readiness and positive feature coverage cannot establish completeness. Never replay a submission on refresh. |
| Minimize local processing and external disclosure. | Use only necessary material. Require separate disclosure rights and fresh consent for the exact material, recipient and purpose. Changes invalidate consent. Recheck rights before dispatch and release. No external calls without approval. Inspect buffered output and withhold unverifiable replies. |
| Preserve privacy and operational accounting. | Keep content, excerpts, IDs, source locations, fingerprints and grants out of history, errors, logs and browser storage. Start with zero document events. Any future aggregate status or timing fields require privacy review, dashboard controls and a retention decision. Existing SQLite cleanup runs at startup and on use, seven days by default. |
| Preserve product compatibility and explain limits. | Keep v1 shapes and strict [client validators](../frontend/src/contracts.ts), scanner behavior, pairing, startup checks, history and consent unchanged. Version any new interface separately. Show authorized attribution, local or external use, missing checks and limitations in all three UI locales. Verify offline startup without retrieval infrastructure. |

## Proposed M24 sequence

Estimates are focused solo engineering days. B through E are accepted.
F–H remain proposals. B–E total 5–9 days on
synthetic inputs. The optional stages
require separate decisions and exclude reviewer and infrastructure lead time.

| Mission | Dependencies and deliverables | Exit evidence and limits | Days |
| --- | --- | --- | ---: |
| B · Contracts | Accepted A. Typed records and invented fixtures. | Structural checks and isolation only. No access decision. | 1–2 |
| C · Permissions and attribution | Accepted B. Offline checks over fictional rights and revisions. | Exact eligible sets and references, narrower restrictions, unknowns and revocation. No identity service. | 1–2 |
| D · Context inspection | B and C. Bounded declarations for eligible passages and the ordered context. | Check coverage, references, gaps and uncertainty. No actual inspection or effectiveness claim. | 2–3 |
| E · Compatibility closure | D. Offline composition, privacy checks and V1 input regressions. | Check result boundaries, bounded examples, isolation and installation prerequisites. No production retrieval. | 1–2 |
| F · Optional local interface | E and separate API approval. Versioned synthetic interface and localized disclosures. | Strict client, launcher and accessibility checks. Fictional sources only. | 3–5 |
| G · Conditional real source | Approved rights, source infrastructure, identity, lifecycle and privacy review. One bounded connector. | Source-specific access, attribution, revision and deletion evidence. Blocked pending prerequisites and owner approval. | 5–10 provisional |
| H · Independent study | Scientific eligibility, fresh approved material, independent review and frozen protocol. | Population-specific error estimates and uncertainty. Blocked. No general protection claim. | Unknown |

Product checks cannot validate retrieval safety, multilingual detection,
long-context effectiveness or a new threshold. Keep related documents,
passages, revisions and translations together under the
[research protocol](V2_RESEARCH.md). The [scientific gates](ROADMAP.md#m22-a-coordinated-tracks)
remain unchanged. Research eligibility NO-GO. Training authorization and
independent evaluation access FALSE.
