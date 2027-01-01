# AEGIS AI 2.0 consolidation audit

**31 December 2026 · develop/v2.0 · FC-01 accepted**
at `44c6d7d4d5eff9206b5da8964a97f4becdddc0ac`. The owner's accepted
final FC-01 report controls IDs and scope. This tracked summary preserves
the partial report's installation finding by title and evidence. See
[FC-02 verification](PROGRESS.md#fc-02-focused-remediation) and
[decisions](DECISIONS.md#fc-02-2026-12-31).

## Dispositions

| ID and title | Status after FC-02 | Evidence and next control |
| --- | --- | --- |
| FC-ENG-01 · Inconsistent inspection readiness | RESOLVED | [Shared predicate](../frontend/src/readiness.ts) across Scanner, Playground and Comparison. [Mocked workflow](../frontend/e2e/readiness.test.mjs) covers blocked states, deliberate retry, no replay and synthetic-only comparison. |
| FC-ENG-02 · Developer Hub integration drift | RESOLVED | [Developer Hub](../frontend/src/pages/System.tsx) separates launcher approval from standalone bearer setup. No Swagger link or probe. UI and API tests cover managed and standalone boundaries. |
| FC-ENG-03 · Provider deadline inconsistency | RESOLVED within adapter scope | [Gemini](../backend/app/services/gemini.py) shares one monotonic budget. The [API contract](API_SPECIFICATION.md) retains uncertain remote completion. Independent disclosure assurance remains open. |
| FC-ENG-04 · Incomplete security regression selection | RESOLVED | [Verifier](../scripts/verify_local.py) offers a bounded M08 selection with pre-collection doubles, forbidden deserialization, membership and prerequisite tests. |
| FC-ENG-05 · Overlapping dependency inventories | RESOLVED for coordination | Checklist below and [cross-inventory test](../tests/test_verify_local.py). Trust checks remain independent. |
| FC-ENG-06 · Packaging reconstruction assumptions | PARTIALLY_RESOLVED | [Prepared host assumptions](WINDOWS_PACKAGING.md) documented. No clean installation or real rollback qualification. |
| FC-ENG-07 · Runtime dependency footprint | ACCEPTED_LIMITATION | M02 test packages remain required by launcher validation. Defer separation. |
| FC-ENG-08 · Historical provenance | ACCEPTED_LIMITATION | Preserve frozen model, experiments, decisions and synthetic evidence. |
| FC-SEC-01 · pip advisory exposure | QUALIFICATION_PASS (adoption PENDING_OWNER_APPROVAL) | Both existing environments remain at `pip 25.0.1`. Old floor `26.2.0` is insufficient due to `CVE-2026-133949` / [GHSA-jg88-vh4g-v698](https://github.com/advisories/GHSA-jg88-vh4g-v698) (related `certifi` [GHSA-6q48-6c7w-9gw2](https://github.com/advisories/GHSA-6q48-6c7w-9gw2), fixed `26.2.2`). Isolated Windows Python 3.12.10 qualification of `pip==26.3.1` (`certifi==2026.10.23` vendored) passed all checks including 55-wheel M17 offline closure ([evidence](PROGRESS.md#fc-sec-01-isolated-pip-qualification)). Adoption requires separate owner approval and `APP_SHA`/bootstrap updates. Separate runtime advisory `CVE-2026-115557` (`3.12.10` vs. source-only `3.12.16` / `3.13.18`; Windows installer candidate `3.14.11`) remains OPEN ([planning note](PROGRESS.md#fc-sec-04-python-runtime-planning-correction)). |
| FC-SEC-02 · Public main Starlette pin | OPEN | At FC-01, remote main `f1911ed` pinned 1.10.0 at `requirements-m06.txt:19`. Separate maintenance decision required. Keep local main and v1.0.0 at `dfb3c2f`. |
| FC-SEC-03 · Installation safeguard inconsistency | RESOLVED (pending owner review) | Partial-report ID maps to final FC-DOC-09. Both [Install once](../README.md#install-once) and [Optional M08 Security Playground](../README.md#optional-m08-security-playground) now include `--only-binary=:all:` (FC-03). |

## Historical evidence

- [M10](PROGRESS.md#m10--targeted-security-audit) quoted credential and
  invisible marker cases and [M26-R](PROGRESS.md#m26-r-session-reporting)
  fractional reporting are RESOLVED. Preserve those regression cases.
  M12–M14 outcomes remain NOT_VERIFIED. The earlier M22-A readiness and
  filtering proposals are SUPERSEDED by implemented work.
- DEP-01/02 minimatch remediation is RESOLVED for the evidenced
  [main PR](https://github.com/skaqibit/aegis-ai/pull/1) and V2
  `ef48a84` lock at 11.0.31. Standalone assessment scope remains
  NOT_VERIFIED. [DEP-03](M30_AUDIT.md#dep-03-disposition) resolved M30-01
  and 01a–c for the four named notices on V2 with Starlette 1.11.2.
  Empty alert lists do not establish complete advisory coverage.
- [M30-02 and M30-05](M30_AUDIT.md#findings-and-disposition) remain
  ACCEPTED_LIMITATION for one trusted desktop. User-profile access,
  bearer reuse, lack of global quotas and idle retention remain risks.
  M30-03 is PARTIALLY_RESOLVED. Screening can miss disguised data.
  M30-04 remains OPEN for actual installation and recovery. M30-06 is
  an EXTERNAL_BLOCKER for project and payload rights, notices and private
  weights. Keep the original M30 baseline and evidence unchanged.
- [P4 compatibility](RESEARCH_ENVIRONMENT.md#m19-p4-bootstrap-compatibility)
  is RESOLVED for the accepted application fingerprint only. The 118 tests
  were historical synthetic checks. Old experiment identities cannot resume
  or replay under current source. Preserve journals and accounting.
  [P2/P3](PROGRESS.md#m19-p2-and-p3-accepted-assessments) found no new
  confirmed families. Provisional support 51/92 falls short of 50/100.
  Scientific work remains on hold pending materially new provenance or
  qualified independent review. Training FALSE, independent access FALSE,
  eligibility NO-GO. No sealed access.

## Dependency change checklist

Use only for a separately authorized change. Record old and candidate
identities, scope, provenance, advisory ranges, notices, rollback inputs
and failures before adopting a change.

1. Compare M02 → M03 → M06 → optional M08 includes, direct and transitive
   versions, installed metadata, compatible binary hashes and pip checks.
   Verify [launcher pins](../launcher/hosting.py), [diagnostics](../diagnose.py)
   and [local verification](LOCAL_VERIFICATION.md) in each affected mode.
2. For FC-SEC-01 qualify an isolated Windows Python 3.12.10 installer with
   current advisory review. FC-01 recorded five medium and one low version
   matches for pip 25.0.1, with a shared fixed floor of 26.2.0 for those
   notices. Recheck [index URL handling](https://github.com/advisories/GHSA-qwm4-qh6w-59xr),
   [entry points](https://github.com/advisories/GHSA-wf93-45jw-7689),
   [self-update imports](https://github.com/advisories/GHSA-jp4c-xjxw-mgf9),
   [archive interpretation](https://github.com/advisories/GHSA-58qw-9mgm-455v),
   [path handling](https://github.com/advisories/GHSA-6vgw-5pg2-w6jp)
   and [tar extraction](https://github.com/advisories/GHSA-4xh5-x5gv-qwph).
   Compare resolver reports, binary-only acquisition, offline hash enforcement,
   compatibility and recovery. Do not mutate either accepted environment.
3. Check the independent M17 lock, its hashes and installer assumptions,
   application fingerprint including pip, research bootstrap, pilot and
   quality checks. Any drift needs review. Preserve old identities, reject
   cross-version resume and retain both disabled plan fields.
4. Compare frontend manifest, npm lock, installed versions, URLs, integrity,
   optional platform differences and bundle notices. Stage builds separately.
   Review changed assets before updating `launcher/assets.json`, raw manifest
   pin, M29 application and full inventory. Verify exact membership,
   line endings and prior copy. Never bless an unexplained mismatch.
5. Run affected offline security, launcher, diagnostic and packaging checks.
   Reserve live, independent and distribution checks for explicit authorization.

## Remaining gates

FC-03 documentation consolidation is prepared for owner review at base
`7dd1a25` ([verification record](PROGRESS.md#fc-03-documentation-consolidation)).
No source, dependency, lockfile, model, `APP_SHA`, M29 pin or GitHub
setting changed.

| ID and topic | Disposition (pending owner review) | Location and summary |
| --- | --- | --- |
| FC-DOC-01 · Version identity | RESOLVED | [README](../README.md#version-identities) separates `develop/v2.0`, `v1.0.0`, FastAPI `1.0.0`, frontend `0.7.0`, `aegis-m03-v1` and `aegis-m05-v1`. |
| FC-DOC-02 · Verification | RESOLVED | [README](../README.md#verification) leads with bounded [verify_local.py](LOCAL_VERIFICATION.md) and labels direct Pytest/`e2e` and historical counts accurately. |
| FC-DOC-03 · Reproduction | RESOLVED | [README](../README.md#offline-reproduction) separates isolated V1 CPU replay (LF bytes, V1 pins) from the M17 GPU research environment (`NO-GO`). |
| FC-DOC-04 · Roadmap | RESOLVED | [ROADMAP](ROADMAP.md#final-consolidation) records FC-03 status and marks M22-A tracks as a historical `2026-12-26` planning snapshot. |
| FC-DOC-05 · Architecture | RESOLVED | [ARCHITECTURE](ARCHITECTURE.md#m08-single-turn-protected-request-path) updates route scope, FC-02 `D122` shared 30 s budget and M22-A snapshot note; [LAUNCHER_PLAN](LAUNCHER_PLAN.md) adds a `D122` cross-link. |
| FC-DOC-06 · HTTPX guidance | RESOLVED | [BACKEND](BACKEND.md#checks) distinguishes M06-only `httpx==0.29.0` deprecation warning from M08 `httpx2==2.18.1` under DEP-03 `D119`. |
| FC-DOC-07 · M30 navigation | RESOLVED | [M30_AUDIT](M30_AUDIT.md#consolidation-follow-up) links forward to consolidation and FC-02 while preserving the original audit and DEP-03 records. |
| FC-DOC-08 · Experiment identity | RESOLVED | [M19_INFRASTRUCTURE](M19_INFRASTRUCTURE.md#bootstrap-compatibility-note-m19-p4) and [M19_READINESS](M19_READINESS.md#m19-p-assessment) cross-link M19-P4 `APP_SHA` and O2 replay incompatibility. |
| FC-DOC-09 · Installation (`FC-SEC-03`) | RESOLVED | [README](../README.md#optional-m08-security-playground) adds `--only-binary=:all:` to match `Install once`. |
| FC-DOC-10 · Branch history | RESOLVED | [V2_FOUNDATION](V2_FOUNDATION.md#verified-release) adds post-intake ref tracking (`origin/develop/v2.0`, local `main`/`v1.0.0` at `dfb3c2f`, `origin/main` at `f1911ed` / `FC-SEC-02`). |

FC-04 retains
FC-GH-01–06 covering branch rules, fixture CI, Dependabot scheduling,
metadata, contributions and licensing. FC-01 found two unprotected public
branches, no repository rulesets, two GitHub-managed workflows, no tracked
CI, one fixed Dependabot alert and no open issues or PRs. Code scanning
was NOT_VERIFIED. No settings were changed.

FC-05 requires candidate-specific acceptance. Live operation, independent
security review, clean Windows installation, interruption recovery,
independent restoration and [redistribution rights](WINDOWS_PACKAGING.md#redistribution-review)
remain unqualified. Scientific validation remains blocked. Production
release and public distribution BLOCKED. External deployment NOT AUTHORIZED.
