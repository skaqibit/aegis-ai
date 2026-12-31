# AEGIS AI 2.0 · Engineering foundation

AEGIS AI · Independent Personal Project · Owner and Developer SK AQIB (0xAqib)

M15 Phase B · 21 December 2026 · [Phase C implementation](WINDOWS_LAUNCHER.md)

AEGIS AI 2.0 aims to make local AI security inspection practical for a single
Windows operator and reproducible for researchers. Keep local scanning useful
offline, preserve explicit consent for each Gemini submission and measure
how often useful work is interrupted alongside missed threats. Treat retrieved
text, model outputs and future tool arguments as untrusted. A classifier
decision grants no permissions.

Phase B covers the branch, recovery copies, Git exclusions and designs.
The [roadmap](ROADMAP.md) separates [launcher work](LAUNCHER_PLAN.md),
session management and [research](V2_RESEARCH.md). No runtime, model,
provider, API or authentication behavior changes in this phase.

## Verified release

| Reference | Value at Phase B intake |
| --- | --- |
| Starting branch | Clean `main` tracking the local `origin/main` reference |
| HEAD, main and peeled v1.0.0 | `dfb3c2f78db97755bac1d96d6a886108b061c206` |
| Annotated tag object | `a2dc36793544277f0db7faa16bf2e8cc38490e37` |
| Development branch | `develop/v2.0` created locally at that commit without an upstream |
| Runtime | Python 3.12.10 in `.venv`, Node 24.22.3, Windows PowerShell 5.1 per Phase A |
| Detector and policy | `aegis-m03-v1` balanced LR at 0.60, `aegis-m05-v1` engine, museum policy v1. LinearSVC at margin zero is offline. |

*Post-intake branch history (FC-03):* The table above preserves the
21 December 2026 Phase B intake snapshot. As of FC-03 intake on
`7dd1a25`, `develop/v2.0` tracks `origin/develop/v2.0`. Local `main` and
peeled `v1.0.0` remain fixed at `dfb3c2f78db97755bac1d96d6a886108b061c206`
(annotated tag `a2dc36793544277f0db7faa16bf2e8cc38490e37`). Remote
`origin/main` has moved to `f1911ed72908441e46373b50514378886445d0ad`
(PR #1 minimatch patch) and still pins Starlette `1.10.0` in
`requirements-m06.txt` — tracked separately as open
[FC-SEC-02](CONSOLIDATION_AUDIT.md#dispositions). No public branch
maintenance is performed in FC-03.

The Git reference identifies the release contents. Local checks did not
authenticate an external publisher or fetch remote state. Keep the release
tag and main fixed during development. Base reviewed, mission-specific
branches on `develop/v2.0` as needed. Record changes and verification in
[progress](PROGRESS.md) and [decisions](DECISIONS.md). Require explicit
authorization for commits, integration, pushes and publication.

Treat ignored files as shared state across branch switches in one checkout.
Use a separate checkout for future research. Preserve the existing
[API contract](API_SPECIFICATION.md) for v1 clients. Version incompatible
detector evidence separately and update both the API specification and
strict frontend validators before introducing it.

## Recovery inventory

All sizes and SHA-256 values below refer to **exact bytes** in the verified
baseline. The four tracked reports matched their Git blobs. The metrics
service separately normalizes CRLF to LF for its three serving pins.
The M04 input inventory includes the dataset report. Preserve LF for
reproduction, as some evaluation checks compare raw bytes.

| Path | Bytes | SHA-256 |
| --- | ---: | --- |
| `models/aegis_detector.joblib` | 113558 | `c05b4b3fddf94df6197ff50cbc0ca66d122681c3a66bdc2b0ce6feee63ed8dd4` |
| `models/comparison.joblib` | 113342 | `0cbbe0c7f36a33069467a775f4ea612ec2a6cf10d2a01af2e9eb02708964733a` |
| `benchmarks/dataset_report.json` | 4357 | `2d2d7d01090123e84aab85eb5cee05c717d94b2e820887f6d4cc052a64ae6852` |
| `benchmarks/training_report.json` | 25028 | `feec6d872d208fdbfef1e389c985e5b14abad61036c0a2bc3f1f107422c93c34` |
| `benchmarks/evaluation_report.json` | 132859 | `3eb8fbbe332f33a8397c85114b03f8b6c031df367b87d93dd25f83e624abff5b` |
| `benchmarks/firewall_evaluation_report.json` | 26166 | `eb50b6ad9dc783019594abb556a03a9f32e23eb1dcecd910f5ddc58e95ee1761` |

The local directory `models/backups/v1.0.0/dfb3c2f/` contains only separate
copies of the two joblib files under their original names. Both match the
tracked [LR metadata](../models/model_metadata.json), [SVM metadata](../models/comparison_metadata.json),
[training record](../benchmarks/training_report.json) and [independent pins](../ml/evaluation/models.py).
The existing `/models/*` exclusion covers this directory even on v1.
Keep it private and outside cleanup jobs. Never force-add it. No credentials,
operator databases or dataset caches belong in this backup.

### Read-only recheck

From the repository root in Windows PowerShell 5.1, compare the output to
the trusted table above. A missing file or differing digest stops recovery.

```powershell
git rev-parse refs/heads/main refs/tags/v1.0.0 'refs/tags/v1.0.0^{commit}'
$backup = 'models/backups/v1.0.0/dfb3c2f'
foreach ($name in 'aegis_detector.joblib', 'comparison.joblib') {
    Get-FileHash -Algorithm SHA256 -LiteralPath "models/$name", "$backup/$name" -ErrorAction Stop
}
Get-ChildItem -File -Path benchmarks -Filter '*_report.json' | Get-FileHash -Algorithm SHA256
git diff --exit-code v1.0.0 -- benchmarks models/model_metadata.json models/comparison_metadata.json
```

### Rollback procedure for a separately authorized recovery

1. Stop the affected service gracefully. Keep the current checkout, databases
   and suspect files intact for diagnosis. Record only paths, versions and digests.
2. Verify main, tag object and peeled commit against the known-good inventory.
   Prepare a separate clean local checkout at that commit. Verify its tracked
   metadata, four report hashes and pinned runtime versions. Resolve any line
   ending differences from trusted Git bytes before proceeding.
3. Verify the backup copies against the trusted release pins **before loading**.
   Reject redirected paths, missing files, length or digest differences.
   Joblib can execute code. If either copy fails, stop and obtain a trusted
   original from a separately protected archive. Never repair by repinning.
4. Copy only the verified binaries into the clean checkout's empty
   `models/` destinations using exclusive creation. Abort on any existing
   destination. Recheck hashes and sizes there. Preserve the recovery source.
5. Use isolated temporary storage, disposable credentials and disabled Gemini
   for a local smoke check. Confirm liveness, unauthorized access rejection,
   authenticated detector readiness, frozen metrics, expected ALLOW and REVIEW
   on approved synthetic examples and no provider calls. Check graceful shutdown.
6. Record evidence and obtain approval before redirecting normal use to the
   verified instance. Keep any newer database separate pending schema review.
   If checks fail, keep the instance offline and preserve the failed evidence.

The local backup helps recover from an accidental overwrite. Disk loss,
malicious same-user changes and deletion of ignored files can destroy both
copies. A trusted off-device archive and an end-to-end recovery rehearsal
remain unverified. A fresh Git clone alone cannot recover private binaries.

## Known constraints

- The API authenticates two reusable scopes. Browser disconnect clears the local
  credential while the server still accepts that bearer. See the
  [threat model](THREAT_MODEL.md) and [M16 design](LAUNCHER_PLAN.md#m16-session-boundary).
- SQLite metadata can reveal activity. Cleanup waits for startup or storage
  use. Shared deployment needs identity isolation, migration, transport and
  quota design. Keep v1 on trusted loopback.
- A zero-feature input can receive ALLOW. Sensitive-content and literal output
  checks can miss transformed or indirect disclosures. Keep external use
  optional. Review external eligibility separately before any policy change.
- M04 and M05 data have already been inspected. Their small correlated samples
  cannot establish future generalization. No output classifier, retrieval or
  agent enforcement claim follows from those reports.
