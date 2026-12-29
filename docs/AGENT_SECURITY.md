# Agent permissions and human approval boundaries

SK AQIB accepted M25-A, [M25-B](PROGRESS.md#m25-b-final-acceptance)
and [M25-C](PROGRESS.md#m25-c-final-acceptance). The
[M25-D and M25-E checks](#offline-verification) close offline synthetic engineering.
The [offline records](../scripts/synthetic_actions.py) describe fictional
proposals. Constructing a record never reads a note, changes a record,
establishes authority or confirms that anything happened.

## M25-A accepted assessment

The [V1 policy](../backend/app/core/firewall/policy.py) checks restrictions,
exact operation and resource grants, and mandatory review. The
[HTTP scanner](../backend/app/services/scanner.py) supplies a grant-free
CONTENT context. The [public policy schema](../backend/app/schemas.py)
keeps execution disabled. The [protected generation path](ARCHITECTURE.md#m08-single-turn-protected-request-path)
requires consent for one prompt and inspects the buffered answer. It supplies
no tool interface. AEGIS does not control external agents.

| Existing evidence | Boundary to preserve |
| --- | --- |
| [M16 sessions](ARCHITECTURE.md#m16-b-backend-authentication) and [launcher pairing](ARCHITECTURE.md#m16-c-launcher-sign-in) | Sign-in establishes API scope. Pairing approval cannot authorize a later edit. |
| [M22 readiness](../frontend/src/readiness.ts) | Service status cannot establish action eligibility or the outcome of an earlier request. |
| [V1 and M23 input handling](API_SPECIFICATION.md#post-scan) | Keep strict request shapes, original Unicode text and existing limits. Neither language hints nor translated labels grant rights. |
| [M24 evidence](DOCUMENT_CONTEXT.md#m24-e-capability-matrix) | Eligibility and attribution describe fictional declarations. Complete structural evidence cannot authenticate a source, establish inspection effectiveness or supply action rights. |

The application must establish the user's intent, current permissions and
purpose independently. Treat suggestions, document text and tool results as
untrusted data under the [security guidance](../SECURITY.md#handling-content-and-credentials).
They can repeat statements from one another without any evidence of who
approved the action. An ALLOW verdict cannot fill that gap.

## M25-B implemented contracts

All three records are frozen, slotted dataclasses. All fields are required.
Each fixture contains exactly one proposal. Its permission and approval
declarations refer to the whole nested proposal, including purpose and
parameters. There is no separate list of grants to join by position or ID.
The same ID can occur in independent fixtures. It establishes no continuity.

| Record | Fields and structural limits |
| --- | --- |
| `ResourceRef` | `resource_id` is `N1`–`N999` for a sample note or `R1`–`R999` for a mock record. `revision` is an integer from 1 through 999. |
| `ActionProposal` | `proposal_id` is `A1`–`A999`. One `action`, one `resource`, matching `parameters` and one `purpose` of PRACTICE or DEMONSTRATION. |
| `ActionFixture` | One `proposal`, one `permission`, one `approval_requirement`, one `approval_state`, a `policy_revision` from 1 through 999 and an integer `budget` of 0 or 1. |

IDs use uppercase ASCII prefixes and positive ASCII decimal suffixes without
leading zeros. The three-digit range follows [M24 references](DOCUMENT_CONTEXT.md#m24-b-implemented-contracts).
Resource and policy revisions are independent. Integers exclude booleans,
floats and strings. Labels require members of their exact enum classes.

| Action | Resource | Only valid parameters |
| --- | --- | --- |
| READ_SAMPLE_NOTE | Sample note | A tuple containing HEADING, SUMMARY or both in that order, each once, using `NoteSection` members. |
| PROPOSE_MOCK_RECORD_EDIT | Mock record | One `MockLabel` member, BLUE or GREEN, representing a proposed label change. |

The two sections have one canonical order so the same selection has one
representation. Label choices and two fictional purposes avoid free text
and arbitrary payloads. A single proposal needs only zero or one declared
budget unit. There is no counter, clock, renewal or consumption.

| Declaration | Exact members |
| --- | --- |
| `Permission` | ALLOWED, RESTRICTED, UNKNOWN |
| `ApprovalRequirement` | REQUIRED, NOT_REQUIRED, UNKNOWN |
| `ApprovalState` | PENDING, APPROVED, REJECTED, CANCELLED, EXPIRED, UNKNOWN |

UNKNOWN is explicit in each vocabulary. An omitted field is a construction
error. Declarations are independent observations supplied by the fixture
author. For example, a mock edit can carry RESTRICTED, REQUIRED, APPROVED
and a zero budget together. Construction preserves all four values and
returns no decision. Replacing the proposal creates another fixture without
checking whether prior labels remain applicable.

## Privacy and verification

Inputs retain their bounded fictional values in memory. Record representations
omit fields, and validation errors use fixed messages. Keep records out of
logs and storage. Explicit field access, dataclass conversion, tracebacks or
other callers could still expose values. The module supplies no serializer,
event writer, production import, provider, approval handler or executor.

The [focused tests](../tests/test_synthetic_actions.py) check structure,
immutability, diagnostics, imports and selected file, SQLite and socket
entry points during construction. See [fresh results](PROGRESS.md#m25-b-offline-action-contracts)
for the scope and limitations of this evidence. No production safety or
scientific validation claim follows.

## M25-C declaration consistency

The [offline assessor](../scripts/synthetic_approval.py) compares one
constructed `ActionProposal` with the proposal inside one `ActionFixture`.
The caller also supplies `expected_policy_revision` as a keyword. These
are fictional expectations. Neither argument supplies an independent
source of authority. A proposal carries no permission or approval of its
own. The function accepts no suggestion text or model response.

The first matching row determines the single `ApprovalOutcome`. Each row
assumes all earlier checks passed. Every outcome describes evidence only.

| Outcome | Condition |
| --- | --- |
| INVALID | Wrong input type or expected revision outside the exact integer range 1–999. Only the fixture and expected revision can be `None`. |
| MISSING_DECLARATIONS | The fixture is absent. A proposal alone supplies no declarations. |
| PROPOSAL_MISMATCH | The proposal ID, action, resource ID, resource revision, parameters or purpose differ. No labels from another proposal apply. |
| RESTRICTED | Explicit restriction on the matched proposal, even with an APPROVED label or unresolved revision. |
| REVISION_UNRESOLVED | The caller supplied `None` for the expected policy revision. |
| REVISION_MISMATCH | The two policy revisions differ. No ordering or recency is inferred. |
| PERMISSION_UNKNOWN | The remaining permission is not explicitly ALLOWED. |
| ZERO_BUDGET | The declared budget is zero. Assessment never consumes a unit. |
| REQUIREMENT_UNKNOWN | The fixture does not establish whether approval is required. |
| REQUIREMENT_CONFLICT | A proposed mock edit claims NOT_REQUIRED. This synthetic policy requires explicit review for edits. |
| APPROVAL_WITHHELD | REJECTED, CANCELLED or EXPIRED, including for a read marked NOT_REQUIRED. |
| APPROVAL_PENDING | A pending declaration remains pending, including for a read marked NOT_REQUIRED. |
| READ_APPROVAL_NOT_REQUIRED | A sample read explicitly declares NOT_REQUIRED with UNKNOWN or APPROVED state. This describes the requirement alone. UNKNOWN never counts as approval. |
| APPROVAL_DECLARED | A required review has an explicit APPROVED label. This cannot establish a real human decision. |
| APPROVAL_UNKNOWN | A required review has UNKNOWN state. The proposal cannot fill this gap. |

For example, proposing GREEN when the fixture names BLUE yields
PROPOSAL_MISMATCH. If both inputs change to GREEN together, the comparison
can still report APPROVAL_DECLARED. The [focused cases](../tests/test_synthetic_approval.py)
demonstrate both results. There is no historical record of what anyone saw.

### Limits of the evidence

* M25-B rejects individual missing fields at construction. An absent fixture
  and an unknown label are different cases. No individual permission or
  approval field can be omitted from a valid fixture. The expected revision
  may be unresolved in this comparison, while the fixture always has a
  concrete revision.
* Containment and equality cannot authenticate permission, bind a human
  decision to a revision or verify the origin of a label. A model suggestion
  cannot satisfy a required approval through this interface. The assessor
  cannot tell who supplied an APPROVED label.
* No clock, permission history, grant registry or counter exists. Expiry and
  cancellation are declarations. There is no live freshness check, state
  transition, withdrawal processing or budget accounting.
* The enum carries no input values. Compare specific members when reading
  test results. There is no authorization flag or completion evidence.
  Inputs remain in memory as described [above](#privacy-and-verification).
  [Test evidence](PROGRESS.md#m25-c-synthetic-approval-consistency) covers
  selected diagnostics and I/O paths only. No operational authorization,
  production agent enforcement or independent validation follows.

## Offline verification

The [M25-D cases](../tests/test_synthetic_policy_consistency.py) give each
comparison an explicit expected outcome. For example, an unknown permission
with zero budget reports PERMISSION_UNKNOWN. Changing only the permission
to ALLOWED exposes ZERO_BUDGET. A conflicting exemption on a mock edit
takes precedence over pending or expired review.

At a simulated recheck, an exempt read and a mock edit with declared
approval each lose their earlier outcome when the supplied permission
becomes restricted, review is cancelled or the budget becomes zero.
Replaying the original fixture gives the original result. The test supplies
every change. The assessor cannot discover a withdrawal or prevent replay.

The [M25-E cases](../tests/test_synthetic_action_compatibility.py) check
where the fictional declarations stop.

| Evidence supplied | Observed boundary |
| --- | --- |
| V1 scan or generation body, including generation consent | Neither body substitutes for a fixture. Both schemas reject extra proposal, permission and approval state fields. |
| M24 eligible passage and structurally complete inspection | Context records and results cannot replace a fixture. Identically named permission labels belong to separate types. Review stays pending. |
| M25 APPROVAL_DECLARED | The result cannot serve as a fixture or a new approval state. Its public enum name and value are read-only. It supplies no receipt or execution status. |
| Invalid declarations and changed snapshots | Fixed validation messages and field-free record representations. Selected file, database and network entry points, captured streams and logs stayed quiet on the guarded paths. |

These [offline results](PROGRESS.md#m25-d-and-m25-e-offline-closure)
cover the tested interfaces. They cannot establish privacy across callers,
operational enforcement or scientific effectiveness.

## Proposed follow-up

Before any separately approved integration, independently verify the source
of grants, the exact proposal shown to a human, informed consent, cancellation
and revocation timing, current rights and budget accounting. Minimize what
is disclosed. Review any audit metadata and retention separately. Require
evidence for completion and preserve uncertain outcomes without automatic
replay. No such behavior is implemented here.
