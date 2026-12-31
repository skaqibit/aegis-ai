# Local engineering verification

Run [verify_local.py](../scripts/verify_local.py) from the repository root
in Windows PowerShell 5.1 using a trusted checkout and its existing tools.
Choose one command for the scope you need.

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --browser
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --security
.\.venv\Scripts\python.exe -IBS .\scripts\verify_local.py --private --browser
```

Check `$LASTEXITCODE` immediately. The default runs no browser or private
file checks. Choose at most one of `--security` and `--private`.
`--browser` works with any selection. A requested option becomes
required for that invocation. No install, fetch, build, launcher start,
model load, training, evaluation or release operation is included.

| Selection | Prerequisites and scope |
| --- | --- |
| Required | Windows Python 3.12.10 in `.venv`, the [M06 chain](../requirements-m06.txt), local Git with the annotated v1.0.0 tag and release objects, tracked public evidence and the existing M19 plan. Default Pytest selection includes nine M25 fixture files and the [verifier tests](../tests/test_verify_local.py), 304 cases at FC-02 collection. |
| Required frontend | Node and npm on PATH, installed [frontend pins](../frontend/package.json) and matching production assets. Verified here with Node 24.22.3 and npm 11.19.1. Compares direct packages to the lock and installed versions, runs TypeScript, ESLint with zero warnings allowed and Vitest with both caches disabled. |
| `--browser` | Installed Chrome in a standard Windows location and loopback preview support. Runs only Laboratory, coverage, history, input and readiness. Requests are intercepted. The real-detector console and launcher workflows are excluded. |
| `--security` | Requires the [M08 pins](../requirements-m08.txt) for offline SDK tests. Selects security and verifier tests only for Pytest, 91 cases at FC-02. Covers authorization, sessions, docs boundaries, M10 screening, consent, deadline and buffered release. No private artifact prerequisite. |
| `--private` | Local main at V1, both original binaries and both separate backups, plus M08. Includes default, security and additional local cases, 401 at FC-02 collection. |

All selections install a fixed detector before collection and forbid
joblib loading. Some private HTTP fixtures still check detector file presence.
Run through the verifier. Direct discovery can start a real detector.
The full selection intentionally requires verified recovery material.
Never substitute a placeholder, copy private binaries into CI or loosen
Git ownership checks. A missing interpreter prevents the script from
starting. Check the [prepared installation](../README.md#prerequisites)
first. If Git rejects the checkout, return to its trusted owner context.

## Reading results

- **PASS** means that check completed within its stated scope.
- **MISSING** identifies an absent prerequisite. **FAIL** covers a
  mismatch, execution error, timeout or unverifiable result.
- **NOT_RUN** distinguishes an unrequested option from work blocked
  by an earlier check. Independent checks continue.
- Exit **0** requires all selected checks to pass. Exit **1** means a
  failure occurred, even if prerequisites were also missing. Exit **2**
  indicates missing or blocked work without another failure, or invalid
  CLI usage. A child command has a 180-second timeout.

The runner passes a limited system environment, disables Pytest plugin
autoload, uses fresh temporary test storage and captures child output in
memory. It reports counts and times without replaying raw errors. A stderr
notice signals suppressed output. Consult the relevant focused command
locally with synthetic data and review failures privately. Update selections,
count floors and summary parsers together if test infrastructure changes.
Do not substitute unrestricted Pytest discovery or the complete e2e script.

For M29 acceptance also run the [separate Windows packaging checks](PROGRESS.md#m29-windows-packaging).
They require NTFS and the reviewed M29 inventory including optional wheel
metadata. See the [dependency change checklist](CONSOLIDATION_AUDIT.md#dependency-change-checklist).

## Evidence and private release checks

The local [release identity](V2_FOUNDATION.md#verified-release) binds the
annotated tag and peeled commit. Four aggregate reports and two model
metadata files must match their Git blobs byte for byte, including line
endings. The tests check the [serving projection](../backend/app/services/metrics.py),
selected and comparison metadata, M04 report identity and M05 engine
identity. The M03 model version is separate from the report and engine
versions. [Population limits](FRONTEND.md#m27-laboratory-evidence) still
apply. These checks produce no scientific metrics.

The [launcher](../launcher/hosting.py) verifies WOFF2 bytes and normalizes
CRLF for text. The verifier additionally rejects unlisted dist files.
It assumes a reviewed asset manifest. It cannot establish source-to-build
reproducibility from matching bytes alone. If assets are missing, review
the [build procedure](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback)
separately. Never update a digest to make a failing check pass.

Run the separate installation diagnostic on the prepared private machine.

```powershell
.\.venv\Scripts\python.exe -IBS .\diagnose.py
```

HEALTHY covers static launcher prerequisites. The private verifier checks
both artifacts and both backups by size, SHA-256 and separate file identity
using the pinned training record. An absent or mismatched pair blocks full
verification. It never writes a replacement. Neither check proves that a
restored application will start or that its predictions are valid.

[M19-P](M19_READINESS.md#m19-p-assessment) remains NO-GO. The runner
requires literal false for training authorization and independent access
in the tracked plan. It cannot grant approval or assess other research
gates. No private research inputs are needed.

## Hosted design

No tracked hosted workflow was found. This design is inactive and untested.

1. Require separate approval of the runner image, trusted source revision
   and permissions. Use an isolated Windows job with read-only source,
   verified local V1 tag objects, LF public reports and reviewed tools.
   Supply the M06 environment and locked frontend dependencies separately.
2. Establish the matching clean production build in an isolated workspace
   and verify it against the reviewed manifest. Run the default command
   with `--browser` only where Chrome and loopback previews are allowed.
   Report missing prerequisites explicitly. Keep the private selection
   and private installation diagnostic on the owner machine.
3. Retain revision, tool versions, aggregate counts, times and reviewed
   digests only. Exclude credentials, private binaries, databases, datasets,
   prompts, raw logs, traces and browser captures from jobs and caches.
   Require manual review of differences. Grant no publish or deploy rights.

## Manual release and rollback

A release decision needs a reviewed candidate revision, dependency and
artifact provenance, matching assets, applicable test evidence, distribution
rights, private setup instructions and a verified recovery source. Obtain
explicit owner authorization before promotion. Candidate model acceptance
and scientific validation remain separate. A successful check grants no
promotion rights.

Before a separately approved rollback, preserve the current checkout,
private state and logs under the existing privacy rules. Confirm the target
release identity and compatible runtime, metadata, UI and archive. Follow
the [separate-checkout procedure](V2_FOUNDATION.md#rollback-procedure-for-a-separately-authorized-recovery)
and [launcher rollback guidance](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback).
Stop on missing evidence, redirects or digest drift. Require isolated
startup and shutdown evidence before switching back. Same-disk copies
cannot establish disaster recovery. No real rollback, clean installation
or hosted execution was demonstrated in [M28](PROGRESS.md#m28-acceptance).
