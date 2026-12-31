# M30 engineering audit and release eligibility

**31 December 2026 · develop/v2.0 · `8c7156ec97a695db6cfdbe99a8e89f5de131368d`**

**Bounded engineering PASS. Public release BLOCKED.** The prepared Windows
checkout reproduced the selected checks. The runtime dependency review
remains open. This assessment changes documentation only. It grants no
authority to install, distribute, deploy, train or evaluate.

## Scope and acceptance

The [roadmap](ROADMAP.md#dependency-map) names an independent release
review of a reproducible candidate. The owner authorized a narrower M30
engineering audit and eligibility assessment. The M29 restriction on
starting M30 applied before this authorization. Class A compatibility and
recovery evidence can close here. Class B release scope, independent
sign-off, a clean reproducible candidate and class D approval remain open.
Class C has no new model to assess. A refusal to release is the outcome
of this assessment. The full roadmap release exit remains **BLOCKED**.

| Bounded acceptance check | Result | Evidence |
| --- | --- | --- |
| Identify baseline and preserve state | PASS | Clean intake, live remote and local V1 refs, before and after inventories |
| Review security, privacy, interfaces, dependencies and rights | PASS | Implementation and fixture review below, including unresolved findings |
| Assess confirmed defects and safe remediation | PASS | No confirmed first-party failure requiring a patch. Dependency change requires separate approval |
| Reproduce selected regressions and static checks | PASS | 549 distinct passes, HEALTHY and unchanged M29 inventory |
| Distinguish historical evidence and research authority | PASS | M19-P and both disabled plan fields verified |
| Record limits, eligibility and owner handoff | PASS | Separate verdicts and next decisions below |

See [commands, timings and identities](PROGRESS.md#m30-engineering-audit).
Method combined read-only source and test inspection, selected public
advisory metadata, local byte and metadata comparisons, temporary
fixtures and intercepted browser requests. No exploit runs, dependency
submission, live service, provider traffic, real database reads or model
deserialization. Existing build evidence applies because build inputs
and assets did not change. No clean reconstruction was attempted.

## Boundary review

| Boundary and evidence | Observed contract and limits |
| --- | --- |
| Desktop · `launcher/hosting.py` 24–44, 102–192, `runtime.py` 28–67, 104–160, `control.py` 53–130 | Exclusive IPv4 loopback, listener ownership before probing, internal readiness, exact Host and optional Origin, pinned file map and restrictive console CSP. Generation and byte locks coordinate cooperative stop without PID termination. The marker detects stale tabs. It does not authenticate a hostile desktop. |
| Credentials · `launcher/vault.py` 44–95, `diagnose.py` 214–246, `backend/app/api/{auth,pairing}.py` | Installation-specific current-user vault, masked configuration and sanitized local-only fallback. Default diagnostic ignores provider environment and vault. Pairing needs the live instance, same origin, scope, native approval and verifier or a one-use manual code. Sixty-second expiry, queue and attempt caps. Mock vault, single-winner and stale approval tests passed. |
| Access · `backend/app/services/sessions.py` 49–154, `api/application.py` 110–174 | One bearer, no cookie authority. Root-only issuance, digest comparison, scope limits, locked rotation retaining deadlines and family revocation. Default idle 900 s and absolute 14,400 s. Auth POST and session requests enforce origin rules. Standalone legacy bearer routes retain their own CORS contract. Health is public. Status and scans admit scan scope. History, policies, reports and generation require dashboard scope. |
| Input and persistence · `backend/app/api/transport.py` 12–106, `schemas.py`, `repositories/events.py` 18–140 | Count declared and streamed bytes (65,536 default), JSON-only POST, duplicate field rejection on generation and pairing, bounded Unicode text, controls and surrogates rejected. Errors use fixed codes. SQLAlchemy binds filters, limits pages and hides parameters. Input metadata includes length, timings, reasons and versions. No raw prompt, output, secret or matched excerpt column. Cleanup runs at startup and on transactions, with seven days by default. Temporary retention, overload and storage failures tested. |
| Input decisions · `backend/app/core/firewall/{engine,ml_detector}.py`, `services/scanner.py` 47–80 | Rules use a whitespace view. Frozen LR uses original text and a digest-checked loader. Denial takes precedence. REVIEW holds, BLOCK stops, ALLOW confers no authority. Zero features can still allow ordinary content under policy, with score suppressed. A missing or failed required detector withholds the API result. The verifier substitutes the detector before collection. |
| External processing · `backend/app/services/{generation,gemini}.py`, `tests/test_buffered_output.py` 92–171 | Persist input metadata first. Require ALLOW, literal per-request consent, configuration, sensitivity screen and a free slot. Fixed endpoint, one attempt, no tools or redirects. Recheck sessions before dispatch and final release. Require one STOP candidate, permitted part shapes, complete visible buffer, guard ALLOW and further screening. Interruption, missing parts, guard faults or expiry yield no reply. COMPLETED alone cannot imply RELEASED. |
| Offline only · `scripts/synthetic_permissions.py` 25–50, `synthetic_inspection.py` 38–80, `synthetic_approval.py` 27–75 | Document and passage grants plus source, exact attribution and ordered context declarations. Missing evidence cannot report completeness. Full proposal, revision, restriction, budget and mandatory edit review govern fictional outcomes. No retrieval, live ACL, approval authentication, budget consumption, execution or production caller. |
| Browser · `frontend/src/{auth,api,transport,data,readiness}.*`, `pages/Playground.tsx` 53–112 | In-memory credentials, serialized rotation, best-effort logout, origin and instance checks, omitted cookies, no caching or redirects. No browser storage, raw HTML insertion or console logging found in application source. Consent clears on edit and submission. Strict response checks precede plain text display. Stale reads are discarded. Failed status cannot establish readiness. Mock workflows cover selected keyboard, small-screen, theme, reduced-motion and locale cases. |
| Evidence · `backend/app/services/metrics.py` 10–60, `frontend/src/pages/Laboratory.tsx` 52–111 | Version and digest checks, population totals and rate checks separate validation used for selection, historical publisher-label agreement, developer scenarios and hybrid review burden. The small vocabulary probe measures feature presence. English, Hindi and Bengali UI support establishes neither linguistic accuracy nor accessibility certification. No output or independent model validation follows. |
| Windows · `scripts/windows_package.py` 22–125, `windows_rehearsal.py` 83–171 | Explicit manifest, sizes, SHA-256, path and link checks. Private detector inbox must match the pinned report. Fixtures use exclusive creation, checked slot identities, explicit rollback and verified removal including stream checks. User-state sentinels remain separate. Recovery copies and the [V1 rollback procedure](V2_FOUNDATION.md#rollback-procedure-for-a-separately-authorized-recovery) provide preparation only. |

## Findings and disposition

Severity describes AEGIS exposure under the stated assumptions. Confidence
refers to the evidence, not the likelihood of a future incident. No
CRITICAL or HIGH application defect was established. No first-party code,
pins, tests or security policy changed. The sandbox failure was environmental.

| ID · severity · confidence | Location, evidence and precondition | Impact and existing mitigation | Action and required verification |
| --- | --- | --- | --- |
| M30-01 · MEDIUM · high for affected pin, limited for impact | `requirements-m06.txt:19` and M29 metadata confirm Starlette 1.10.0. FastAPI uses its matcher. [Route advisory](https://github.com/Kludex/starlette/security/advisories/GHSA-r9ph-x68w-rx5r) applies before 1.11.1. Differing interpretations of a noncanonical path matter when checks depend on path identity. | Potential route ambiguity. Protected handlers retain authentication and scope dependencies in `backend/app/api/application.py:114–173`. No demonstrated bypass. Three more affected ranges below. | Obtain separate approval for a compatible patched runtime covering all four, at least 1.11.2 for these notices. Review current advisories, exact wheel provenance, licenses and inventory changes. Recheck routing, scope, error, launcher and packaging tests in isolation before accepting new pins. |
| M30-02 · MEDIUM · high, known limitation | `launcher/control.py:53–65`, `vault.py:44–95`, `frontend/src/transport.ts:55–79`. Same-user access or browser compromise exceeds the private-desktop assumption. | Credentials or history may be exposed. Session revocation, short-lived proofs, per-installation state and no-store reduce exposure. Closing a tab cannot guarantee revocation. | Keep private. Before broader use verify ACLs, stopped ownership, profile isolation, credential replacement and interrupted logout on disposable accounts. |
| M30-03 · MEDIUM · high, known limitation | `backend/app/services/generation.py:47–112`, `gemini.py:38–86`, `frontend/src/transport.ts:72–76`. Consented content can evade heuristic screening. Two 30 s SDK calls may outlast the 35 s browser wait. | Possible disclosure or uncertain remote processing. Preflight and output checks, no automatic replay and final session checks limit exposure. Revocation cannot recall submitted content. | Exclude sensitive input. Require separately authorized deadline, retention and interruption review plus independent output tests before expanding use. |
| M30-04 · MEDIUM · high, known limitation | `scripts/windows_rehearsal.py:124–171`, `windows_inventory.py:77–99`. Two renames and sequential removal assume exclusive access. Installed metadata covers only part of the runtime. | Process loss, concurrent changes, locked files or incompatible schema may interrupt recovery. Fixture rollback and verified copies mitigate only rehearsed states. Same-disk backups share a failure domain. | Before installation require a clean provisioned runtime, independent recovery source, ACL and lock tests, crash restart, migrations and real upgrade, rollback and removal preserving user data and vault state. |
| M30-05 · LOW · high, local-only assumption | `backend/app/api/transport.py:60–94`, `core/config.py:20–26`, `repositories/events.py:68–76`. Repeated requests or an idle database can exceed operational expectations. | Byte bounds and scan/provider semaphores limit individual work. No global caller quota or scheduled purge. Metadata can outlast the nominal cutoff while idle. | Retain loopback scope. Before shared use validate deadlines, capacity, quotas and retention including sidecars, backups and periods without transactions. |
| M30-06 · INFORMATIONAL · high, release blocker | `scripts/windows_inventory.py:31–74`, [rights inventory](WINDOWS_PACKAGING.md#redistribution-review). Redistribution would require an exact cleared payload. | Project, marks, reports, fonts, wheel/native components and notices remain unresolved. Private detector redistribution is unauthorized. Explicit inventory excludes private files. | Require owner rights review, complete notices, signed provenance and payload exclusion checks before any distribution decision. |

### Dependency evidence

Three further notices affect the same installed pin. These are
INFORMATIONAL for this application with high confidence in the version
match. Reachability is a static judgment. Include each in the M30-01
upgrade and regression review before changing any of these boundaries.

| ID and upstream severity | Condition and impact | Current mitigation and verification |
| --- | --- | --- |
| M30-01a · [HIGH](https://github.com/Kludex/starlette/security/advisories/GHSA-g2cf-gvmv-xqv6) | Multipart parsing could exhaust resources. Fixed in 1.11.0. | JSON-only POST in `backend/app/api/transport.py`. Recheck unsupported media rejection. |
| M30-01b · [MEDIUM](https://github.com/Kludex/starlette/security/advisories/GHSA-c375-xmjr-3hg8) | Compound route parameters could cause excessive matching time. Fixed in 1.11.2. | Fixed paths in `backend/app/api/{application,auth,pairing}.py`. Recheck the route inventory. |
| M30-01c · [LOW](https://github.com/Kludex/starlette/security/advisories/GHSA-x93w-7jmp-whwp) | StaticFiles could serve unintended NTFS streams. Fixed in 1.11.2. | `launcher/hosting.py:163–183` serves an in-memory file map. Verify exact membership and rejection of unlisted files. |

The development-only minimatch pin and installation match the
[11.0.31 fix](https://github.com/isaacs/minimatch/security/advisories/GHSA-j45f-28x4-x885).
FastAPI 0.168.1 and React Router 8.5.5 are outside the affected ranges
of the selected [FastAPI](https://github.com/fastapi/fastapi/security/advisories/GHSA-f56c-v883-vx8r)
and [Router](https://github.com/remix-run/react-router/security/advisories/GHSA-2rq8-3rm6-2w8f)
notices. Freshness review **PARTIAL**. Full transitive advisory scan
**NOT_RUN**. Version and metadata matches cannot attest every installed
byte or establish vulnerability freedom.

## Release eligibility

| Decision | Verdict | Basis |
| --- | --- | --- |
| A. Bounded product engineering | PASS | Reviewed baseline and selected regressions reproduced |
| B. Prepared-checkout local readiness | PASS | Static HEALTHY, matched inputs and recovery pairs |
| C. Live application runtime | NOT_RUN | No real startup, model loading, live vault or provider |
| D. Security assurance within tested scope | PARTIAL | Selected controls passed. M30-01 needs separate dependency review |
| E. Scientific model validation | BLOCKED | No independent adjudication, freeze or evaluation |
| F. Actual Windows installer | BLOCKED | No built or executed installer, clean provisioning or real lifecycle qualification |
| G. Distribution rights and licensing | BLOCKED | M30-06, including unauthorized private weights |
| H. Public release | BLOCKED | No independently accepted reproducible candidate, clearance or owner grant |
| I. External deployment | NOT_AUTHORIZED | Single-operator loopback design, no external qualification |

## M19–M21 handoff

[M19-P](M19_READINESS.md#m19-p-assessment) is the last accepted assessment.
**NO-GO · training FALSE · independent access FALSE** in both research
paths. M19-Q remains blocked. [M19-O/O2](M19_INFRASTRUCTURE.md) established
synthetic CUDA feasibility, checkpoint continuation, RNG restoration,
journal replay and sequential accounting. Real data dispatch still needs
a reviewed runner, resource envelope, verified evidence, trusted time and
single-use owner authorization.

1. **Smallest owner action** — decide whether to arrange an independent
   coordinator and language-qualified reviewers. Confirm conflicts and
   availability without sharing records. No annotation or access follows.
2. Recheck [use permissions](../DATASET_LICENSES.md), especially Deniz
   screening-only use, and resolve privacy holds or exclude affected items.
   Require two isolated votes per item and blinded third review of disputes.
   Start with 324 plus 126 expansion items if used. Resolve remaining
   eligibility, ambiguous labels and agreement before any freeze.
3. Audit source lineage, translations, templates, near duplicates, omitted
   tails and cross-split family/window leakage. The provisional 51 positive
   and 92 negative groups fall eight negatives short of 50/100 minimum
   support. Recount each decision population after exclusions. Freeze
   ordered membership, labels, transformations and hashes only after review.
4. Keep [M20 comparisons and M21 evaluation](V2_RESEARCH.md#independent-evaluation-and-promotion)
   on hold. Predeclare comparators, slice support, fairness, latency and
   uncertainty. Fit on training only, tune thresholds and calibrate on
   validation only, freeze candidate and policy, then require separate
   authorization for sealed evaluation with paired family intervals.
   Publisher agreement and synthetic results cannot substitute.

## DEP-03 disposition

**31 December 2026 · M30-01 closed for the four listed advisories only.**
The findings and matrix above describe the original `dc50d57` audit
record and its `8c7156e` product baseline. [Phase B](PROGRESS.md#dep-03-starlette-remediation)
verified and installed Starlette 1.11.2, covering GHSA-r9ph-x68w-rx5r,
GHSA-g2cf-gvmv-xqv6, GHSA-c375-xmjr-3hg8 and GHSA-x93w-7jmp-whwp.
The remediation relies on upstream fixed ranges, wheel and installation
identity, and local compatibility tests. No exploit reproduction.

The prepared Windows checkout passed 496 distinct Python cases, dependency
checks, the updated M29 inventory and static diagnostics. No independent
attestation signature verification or complete dependency scan was performed.
M30-02 through M30-06 remain unchanged. Live runtime, scientific validation,
installer and rights clearance remain open. Public release remains blocked.

## Consolidation follow-up

For post-DEP-03 status, see the [consolidation audit](CONSOLIDATION_AUDIT.md),
[FC-02 verification](PROGRESS.md#fc-02-focused-remediation) and
[decisions D122–D124](DECISIONS.md#fc-02-2026-12-31). FC-02 addressed the
shared 30-second monotonic adapter budget relevant to the timeout aspect of
M30-03 (`backend/app/services/gemini.py`), added the shared inspection
readiness predicate and offline M08 security regression selection, and
updated Developer Hub guidance. Heuristic screening/disclosure limits,
M30-02, M30-04 through M30-06, open findings `FC-SEC-01` and `FC-SEC-02`,
blocked release/distribution and the research **NO-GO** hold remain unchanged.
The original M30 findings table and DEP-03 disposition above are preserved
as historical records.
