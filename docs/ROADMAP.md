# Mission roadmap

Work on one mission at a time. Record evidence and unresolved issues in
[progress](PROGRESS.md) before advancing. A roadmap entry is a plan.
Each implementation phase requires separate authorization.

## V1 mission record

| ID | Mission | Exit evidence |
| --- | --- | --- |
| M01 | Repository foundation | Working Git and local Python, preserved structure, complete documentation, ignored private paths and visible placeholder template. |
| M02 | Dataset acquisition and validation | License decisions before retrieval, approved source manifests, checksums, schema and label checks, duplicate groups and split audit. |
| M03 | ML training pipeline | Reproducible train-only feature fitting, Logistic Regression and Linear SVM bundles, version metadata and tests. |
| M04 | Model evaluation and benchmarking | Held-out metrics, error analysis, measured latency and reproducible run records for both classifiers. |
| M05 | Hybrid security engine | Tested rules, ML integration, configurable policy precedence, explanations and input/output enforcement. |
| M06 | FastAPI backend | Validated endpoints, sanitized failures, SQLAlchemy and SQLite event handling, retention controls and Pytest coverage. |
| M07 | Premium React frontend | Accessible, responsive TypeScript interface for inspection, decisions, policy visibility, event summaries and playground views. |
| M08 | Gemini integration | Optional server adapter, explicit opt-in, mocked failure tests and verified local-only operation. |
| M09 | Full-stack integration | End-to-end protected flow, isolated comparison, output withholding and browser tests. |
| M10 | Security audit and testing | Authorized defensive review, privacy checks, Pytest and Playwright results, integrated latency measurements and documented residual risks. |
| M11 | Deployment and documentation | Reproducible setup, configuration, operational limits, recovery instructions and deployment smoke check. |
| M12 | PPT and demo preparation | Presentation and rehearsed synthetic demo with measured results, limitations and attributions. |
| M13 | Final submission verification | Clean setup and test evidence, artifact and secret review, licensing check and submission checklist. |

The progress log records M01–M11. M12 and M13 were planned. No M14 scope
or M12–M14 verification evidence was located in that log. Leave those
outcomes unverified unless contemporary evidence becomes available.
The [v1.0.0 baseline](V2_FOUNDATION.md) is independently identified by Git and file digests.

## AEGIS AI 2.0 · proposed sequence

M15 Phase A was the accepted read-only audit. Phase B established the
[engineering foundation](V2_FOUNDATION.md). Phase C implements the
[Windows launcher](WINDOWS_LAUNCHER.md). See [verification limits](PROGRESS.md).
M16-B adds server-managed sessions. M16-C connects them to explicit
[launcher approval](WINDOWS_LAUNCHER.md#start-sign-in-and-stop) without
browser persistence. [M16-D final acceptance](PROGRESS.md#m16-d-final-acceptance)
records 12 owner-reported Windows checks and the focused integrity review.
The earlier automated run covered rotation and absolute expiry. Desktop
testing confirmed continuity and idle sign-out. M16 was committed at
`5c88a68`. See the [research protocol](V2_RESEARCH.md) for M17–M23.

| ID | Mission | Exit evidence |
| --- | --- | --- |
| M15 | Engineering foundation and Windows launcher | B verifies branch, private recovery copies, ignore rules and plans. C separately proves owned startup, protected key setup, offline readiness and clean shutdown. |
| M16 | Authentication and sessions | Explicit scope, expiry, revocation, rotation, origin and CSRF tests, retained v1 client compatibility. |
| M17 | Isolated GPU environment | Accepted. [Setup](RESEARCH_ENVIRONMENT.md), 55 locked wheels, 17 synthetic checks passed on SM 8.6. |
| M18 | Dataset governance and expansion | [Quality screen](M18_QUALITY.md) and [blinded packets](LABEL_REVIEW.md) prepared. Human adjudication, semantic review and label freeze remain open. |
| M19 | Reproducible classifier pipeline | [Pilot](M19_PILOT.md), comparator and [G–J infrastructure](M19_INFRASTRUCTURE.md) verified within bounded scope. Full training blocked on quality, support, runner review and authorization. |
| M20 | Model comparisons | BERT-base, multilingual DistilBERT and multilingual BERT in order, with resource and quality comparisons. |
| M21 | Independent evaluation | Validation-only threshold selection and calibration, frozen candidate, held-out results with confidence intervals. |
| M22 | Hybrid policy evaluation | Fresh scenarios measure review burden and suspicious allows separately. Denials and required reviews hold. |
| M23 | Multilingual validation · scientific exit open | Independent native review and per-language, script and mixed-language error bounds on fresh data. [Product engineering accepted and closed](#m23-product-closure). |
| M24 | Indirect injection and RAG | Retrieval ACLs, trusted provenance, passage and assembled-context inspection tested on isolated synthetic cases. |
| M25 | Agent boundaries | [Offline engineering closed](#m25-agent-boundaries) for fictional proposals, declarations and simulated rechecks. Live grants, reauthorization and budget enforcement remain open. |
| M26 | Output safety | [Offline engineering closed](#m26-buffered-output). Independent evaluation of clean releases, disclosures, incomplete replies and guard faults remains open. |
| M27 | Research console | [Laboratory product engineering closed](#m27-laboratory). Version-aware detector evidence, population-specific metrics and clear separation from live events. |
| M28 | MLOps and continuous integration | [Local engineering closed](#m28-local-verification). Hosted execution, promotion and an actual rollback rehearsal remain open. |
| M29 | Windows packaging | Clean-install, upgrade, removal and recovery checks on a supported Windows target. [Offline fixture evidence](#m29-windows-packaging) only. |
| M30 | Independent release review | Security review, licensing and compatibility evidence, reproducible release candidate and explicit release decision. [Bounded engineering audit complete](#m30-engineering-audit). Independent release exit blocked. |

If a check fails, document the failure and resolve it within the mission or record
the blocker. Keep planned metrics separate from observed results.

## M23 product closure

M23-A through M23-E completed the [product scope](PROGRESS.md#m23-e-integration-closure)
for V1 input handling, localized result explanations and compatibility
checks. The [capability matrix and follow-ups](MULTILINGUAL_PLAN.md#m23-e-capability-boundaries)
separate this work from scientific validation. Research eligibility remains
NO-GO. Training authorization and independent evaluation access remain FALSE.

## M24 document context

The owner accepted the [M24-A assessment](DOCUMENT_CONTEXT.md#m24-a-accepted-assessment)
along with the [M24-B contracts](DOCUMENT_CONTEXT.md#m24-b-implemented-contracts)
and [M24-C evaluator](DOCUMENT_CONTEXT.md#m24-c-reference-evaluator)
(`e3bdfd4`, `de87623`). The owner also accepted the
[M24-D validator](DOCUMENT_CONTEXT.md#m24-d-synthetic-inspection-evidence)
and its documentation (`9a91d27`, `b36f078`). Acceptance of
[M24-E](PROGRESS.md#m24-e-privacy-and-compatibility) closes M24 offline synthetic engineering. The
[capability matrix](DOCUMENT_CONTEXT.md#m24-e-capability-matrix) separates
verified synthetic behavior from production readiness and independent
validation. Both broader gates remain open. Later work needs separate approval.

## M25 agent boundaries

SK AQIB accepted the [M25-A assessment](AGENT_SECURITY.md#m25-a-accepted-assessment).
The [M25-B fictional contracts](AGENT_SECURITY.md#m25-b-implemented-contracts)
were [accepted](PROGRESS.md#m25-b-final-acceptance) at `5fe8170` and `2eef30b`.
The [M25-C declaration assessment](AGENT_SECURITY.md#m25-c-declaration-consistency)
was [accepted](PROGRESS.md#m25-c-final-acceptance) at `eaab66d` and `96965ba`.
[M25-D and M25-E](PROGRESS.md#m25-d-and-m25-e-offline-closure) close
offline synthetic engineering for consistency, privacy and compatibility.
The [verified boundaries](AGENT_SECURITY.md#offline-verification) leave
production integration, human approval, execution and scientific validation open.

SK AQIB accepted the closure commits `e9ef300` and `35b4a47`.

## M26 buffered output

The [final verification](PROGRESS.md#m26-final-verification) closes
class A of the [dependency map](#dependency-map) after
[M26-R](PROGRESS.md#m26-r-session-reporting) corrected session duration
reporting without changing expiration or release policy.
The tests cover [buffered release and withholding](ARCHITECTURE.md#m26-buffered-output-verification),
interruption, guard faults, session expiry and retained metadata using
mocked responses. Live conditions and independent output evaluation remain
unverified. Output ML and changes to release policy require separate review.

SK AQIB confirmed acceptance and push of M26 including M26-R at `72c857d`.

## M27 Laboratory

[Engineering verification](PROGRESS.md#m27-verification) covers the
[existing Laboratory](FRONTEND.md#m27-laboratory-evidence) on the V1
stack. The service snapshot, frozen input populations and research
decision remain separate. New models, evidence, activation and scientific
claims remain gated. Research eligibility NO-GO. Training and independent
evaluation authorization FALSE.

SK AQIB accepted M27 and confirmed the push through `27e5a2e`.

## M28 local verification

The [local verifier](LOCAL_VERIFICATION.md) checks fixture regressions,
release provenance and the prepared frontend. Private recovery and
mocked browser checks are explicit selections. [Acceptance](PROGRESS.md#m28-acceptance)
covers the existing Windows checkout. Hosted workflows, publication,
promotion and recovery execution remain separate decisions.

For separately authorized M29 planning, establish distribution rights,
identify the supported Windows target and define handling of private
detector files and user data. Require clean-install, upgrade, uninstall
and isolated recovery evidence before a packaging decision.

## M29 Windows packaging

[M29 verification](PROGRESS.md#m29-windows-packaging) covers the class A
offline checks on Windows x64 with inert files and a prepared checkout.
The [design and inventory](WINDOWS_PACKAGING.md) identify unresolved
rights and prerequisites. Actual installer compatibility, live recovery
and a distribution decision remain open. Class D still requires rights
clearance and explicit consent. M29 authorized neither release nor M30.

## M30 engineering audit

The owner subsequently authorized the [bounded assessment](M30_AUDIT.md).
[Verification](PROGRESS.md#m30-engineering-audit) reproduced the prepared
checkout evidence. [DEP-03](M30_AUDIT.md#dep-03-disposition) subsequently
closed M30-01 for four Starlette advisories on that checkout.
A reproducible release candidate, independent review, installer
qualification, rights clearance and owner release approval remain open.
No public release or external deployment. M19-P remains NO-GO with both
authorization flags FALSE.

## Final consolidation

The owner accepted [FC-01](CONSOLIDATION_AUDIT.md) at `44c6d7d`.
[FC-02](PROGRESS.md#fc-02-focused-remediation) covers bounded deadline,
readiness, Developer Hub, security verification and inventory work. Keep
installer qualification and public main maintenance separately controlled.
FC-03 documentation consolidation (including installation safeguard
reconciliation for `FC-SEC-03` / `FC-DOC-09`) is prepared for owner
review; see [CONSOLIDATION_AUDIT.md](CONSOLIDATION_AUDIT.md#remaining-gates).
FC-04 (repository governance and fixture-only CI), FC-05 (consolidated
candidate evaluation), `FC-SEC-01` and `FC-SEC-02` remain separate and
unstarted. Each phase needs authorization. Preserve the feature freeze
and research hold.

## M22-A coordinated tracks

**Assessment only, 2026-12-26 (historical planning snapshot).** The
historical identifiers and exit criteria above still apply. Subsequent
engineering records closed scoped portions of Track B in M22-E, M23–M29,
M30, DEP-03 and FC-02 above. Product work can proceed on the trusted V1
stack after separate scope approval. It does not complete M22 policy
evaluation or authorize later milestones. See the [source inventory](ARCHITECTURE.md#m22-a-product-assessment).

**Track A · Scientific research on hold.** M15–M18 engineering evidence
stands within its recorded scope. M19-O/O2 qualified synthetic engineering.
[M19-P](M19_READINESS.md#m19-p-assessment) accepted the assessment.
The owner accepted P2 and P3 and chose Path C to reduce false positives
while preserving recall. P4 restored [bootstrap compatibility](RESEARCH_ENVIRONMENT.md#m19-p4-bootstrap-compatibility).
Resume scientific review only with materially new lineage evidence or
confirmed qualified independent reviewers. No further review of unchanged
metadata or mandatory owner annotation is planned. Reopening review
does not authorize fitting.
Exploratory and independently validated eligibility remain **NO-GO**.
Training and independent access remain false. Manual annotation is
postponed. Keep M19-Q blocked pending scientific eligibility and explicit
owner authorization. Retain rights, privacy, independent adjudication,
family separation and support, immutable freeze, resource, runner and
single-use consent gates. M20 comparisons and dependent M21 evaluation
remain on hold. Neither operational counts nor product tests qualify a model.

**Track B · Proposed product work.** Prioritize actionable V1 status,
then offline setup diagnostics, then useful retained-event filtering.
These solve separate operator problems without changing detection.
Sequence by value and dependency cost. None requires completing Track A.
No implementation has started.

### Dependency map

**A** can use V1 or isolated fixtures. **B** combines independent work
with research-dependent outcomes. **C** waits for the applicable scientific
gates. **D** needs a distinct owner decision for the named action, even
after technical checks. Classes apply to individual parts of each row.
All future work still requires mission authorization. Effort is an estimate
in focused solo engineering days for the implementable portion only.
Exclude reviewer availability, research runs, procurement and release lead
time. The rows are alternatives for planning, not additional commitments.

| Mission and current state | Dependencies and user benefit | Minimum acceptance evidence and limits | Days |
| --- | --- | --- | ---: |
| M22 · V1 rules and policy shipped, M05 diagnostics available | **A** explain decisions and verify fixed policy cases. **B** full policy evaluation. **C** candidate comparison requires M21 evidence and fresh scenarios. **D** policy changes. | Synthetic tests preserve denials and required reviews. Use no live prompts. Later quantify legitimate holds and suspicious allows separately. REVIEW earns no detection credit. | 3–5 |
| M23 · EN/HI/BN interface and historical probes | **A** translated and accessible workflows. **B** language coverage analysis. **C** validated claims require qualified independent review and supported populations. | Exercise each locale and mixed-script layout on synthetic input. Require fresh per-script error intervals before claims. No traffic collection or language inference from a UI hint. | 2–4 |
| M24 · Document context rules, no retrieval service | **A** synthetic passage and assembled-context fixtures with provenance and access checks. **B** effectiveness studies. **D** connecting any real corpus. | Show unauthorized material stays excluded and incomplete inspection holds. Use isolated invented records. No live retrieval or protection claim. | 5–9 |
| M25 · Trusted operation policy, no agent executor | **A** simulated argument validation, grants, budgets and reauthorization for predictable permission handling. **D** any real execution. | Demonstrate denial, review, revocation and exhaustion without tools, credentials or side effects. An ALLOW cannot mint authority. | 5–9 |
| M26 · Buffered output guard exists | **A** mocked clean release and withholding paths. **B** independent output study. **C** output ML needs separate validated output evidence. **D** provider or release-policy changes. | Mock interruption, partial reply, guard fault and expired session. No content persistence. Input metrics cannot validate output safety. | 3–5 |
| M27 · ML Laboratory shows frozen evidence | **A** clarify runtime and historical provenance. **B** version-aware console. **C** new results require approved artifacts and populations. **D** activation. | Missing reports stay unavailable. Preserve historical values, scope and denominators. Never read private runs into the UI. | 3–5 |
| M28 · Local suites and build scripts, no tracked Actions workflow | **A** repeatable fixture-only verification. **B** candidate promotion checks. **C** promotion evidence follows evaluation. **D** hosted automation or promotion. | Clean build, typed contracts, malformed response and failure tests. Mark private checks separately. No credentials, prompts or private binaries in runners, caches or logs. | 3–6 |
| M29 · Windows source launcher, private detector required | **A** offline installation checks and recovery guidance. **D** distributing any package requires rights review and owner consent. | Test clean install, missing or changed assets, upgrade, removal and rollback on Windows. Preserve private storage by explicit choice. No self-contained scanning claim for a clone. | 3–6 |
| M30 · Historical baseline only, no reviewed V2 release | **A** assemble V1 compatibility and rollback evidence. **B** review depends on release scope. **C** any new model requires its own acceptance. **D** release decision. | Independent security, rights, privacy and compatibility review of a reproducible candidate. Keep private material out. No release on missing evidence. | 2–4 |

### Three proposed packages

**1. M22-B recommendation · Make V1 readiness actionable (3–5 days).**
Give the operator an answer to “Can I inspect this input, and what should
I do next?” using the existing health and model status responses.

- **Scope and dependencies.** Use the existing typed queries in
  `frontend/src/data.tsx`. Share one status mapping and component across
  navigation, Command Center, Threat Scanner and Settings. Update their
  labels, messages and existing CSS tokens. Keep the dashboard model
  panel independent of analytics. Label retained feature coverage with
  its denominator and separate it from process health and detector state.
- **User outcome.** Show checking, status unavailable, detector unavailable,
  last inspection error and ready states with consistent recovery text.
  Offer a GET-only refresh. For an unavailable model explain verified
  restore and restart. For a recoverable detector error preserve the
  explicit user-initiated retry scan. Never submit on refresh. Keep a
  zero-feature result local to that input and suppress its score.
- **Acceptance.** Vitest covers state precedence, malformed responses,
  translations and unknown states. Playwright independently fails analytics
  and model status, verifies partial availability, empty history, recovery,
  no POST replay, no privileged reads for scan scope and correct keyboard
  behavior. Verify warnings without color or hover. A successful health
  check alone never displays model readiness. A failed read never shows
  stale success. Preserve verdicts, reason order and sign-out behavior.
- **Exclude** API, policy, classifier, Playground, report and storage
  changes. No new polling, telemetry, model selector or research metrics.

**2. Offline setup diagnostics (3–4 days).** Let a Windows operator find
the missing prerequisite before Start, even when no console can open.

- **Scope and dependencies.** Propose one local read-only check using
  `aegis.py` and `launcher/hosting.py` validations, plus entry-point
  guidance for a missing interpreter. Cover Python and package versions,
  trusted detector bytes, matching metadata and production UI manifest.
  Update README and the Windows runbook with actionable recovery by
  category. Keep the supervisor Status command distinct.
- **Acceptance.** Pytest with temporary fixtures plus Windows CLI checks
  for missing interpreter, dependency drift, missing or mismatched model,
  damaged build and known good installation. Require nonzero failure,
  sanitized guidance and no state creation, network, vault access,
  deserialization, browser or server start. Passing means static
  prerequisites checked. Actual readiness still requires normal Start.
- **Exclude** repair, installation, downloads, repinning, packaging,
  credential setup and any change to startup checks. No dependence on
  package 1 beyond using the intended build manifest.

**3. Filter retained events across pages (4–6 days).** Help a dashboard
operator find earlier reviews without paging through unrelated rows.

- **Scope and dependencies.** Extend the existing dashboard-only events
  GET with optional decision and risk enums. Apply both before the limit
  in the SQLite repository. Preserve timestamp/ID ordering and unfiltered
  response compatibility. Update PageQuery, FastAPI handler, API spec,
  TypeScript query construction and cache keys, Monitor controls and
  translations. Reset cursor history on a filter change. Make expired
  cursors recoverable from the newest matching page.
- **Acceptance.** Pytest checks combined filters, ties, invalid fields,
  access denial, retention expiry and unchanged metadata projections.
  On a fixed fixture spanning three pages, return every matching ID once
  and no others. Vitest and Playwright cover paging both ways, old
  responses arriving late, clear filters, empty store versus no matches,
  expiry recovery and mobile details. State that concurrent changes can
  alter the retained view. Global analytics remain unfiltered.
- **Exclude** content search, user identifiers, exports, schema migration,
  retention changes, model scoring and collection of extra event fields.

For either UI package require typecheck, lint, Vitest, production build
and relevant Playwright console and launcher flows. Check both themes,
three locales, keyboard focus, reduced motion, zoom and phone/desktop
widths. Include negative paths using synthetic fixtures and mocked
providers. Review the clean build and [launcher asset pins](WINDOWS_LAUNCHER.md)
before accepting changed assets. Record skipped private tests explicitly.
Keep broader automation, Developer Hub cleanup and distribution outside
these packages. The immediate owner decision is limited to package 1.
