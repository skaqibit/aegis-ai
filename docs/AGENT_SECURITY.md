# Agent permissions and human approval boundaries

SK AQIB accepted the M25-A assessment. M25-B is eligible for owner review.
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

## Proposed follow-up

Each phase requires separate owner authorization.

* **M25-C** would specify synthetic policy precedence, exact grants and
  action-specific human approval. Resolve withdrawal, expiry, cancellation,
  changed parameters, policy revisions and budget semantics before evaluating
  any proposal. Unknown rights must never qualify. Keep denials effective.
* **M25-D** would check independent expected decisions, including changed
  declarations at a simulated reauthorization point and exhausted budgets.
  Keep any M24 composition in tests. No action should execute.
* **M25-E** would review diagnostic privacy, compatibility, isolation and
  protected inventories. Keep simulated eligibility distinct from completion.

Before any separately approved integration, independently verify the source
of grants, the exact proposal shown to a human, informed consent, cancellation
and revocation timing, current rights and budget accounting. Minimize what
is disclosed. Review any audit metadata and retention separately. Require
evidence for completion and preserve uncertain outcomes without automatic
replay. No such behavior is implemented here.
