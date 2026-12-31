# Windows packaging readiness

**Scope on 2026-12-31** · Offline M29 engineering on the prepared
`ef48a84` Windows x64 checkout. The [evidence](PROGRESS.md#m29-windows-packaging)
covers a read-only inventory and synthetic file operations. There is no
installable product, public detector, signing step or release approval.

## Selected architecture

Use a stable, private, per-user directory on local fixed NTFS. Keep the
[Windows launcher](WINDOWS_LAUNCHER.md), its four CMD entry points and
the prebuilt UI. The launcher starts one Python process with FastAPI and
Uvicorn on an exclusive IPv4 loopback socket. Keep exact Host and Origin
checks, browser approval, expiry, revocation, readiness and owned shutdown.
No elevation, firewall rule, service, registry edit, public listener, new
network client, startup repair or package manager is needed for the checks.

| Approach | Assessment |
| --- | --- |
| Explicit application folder and owner-prepared prerequisites | Selected for rehearsal. Reuses launcher paths and security checks. Can compare exact bytes before switching. Requires local private preparation. |
| Movable ZIP or copy of the whole checkout | A move changes the installation ID. Copying the checkout risks private inclusions. The venv references base Python. A clone lacks the detector. |
| MSI, MSIX or conventional installer | Could provide registration and servicing. Needs a separately reviewed payload, authoring tools, signing, install context and clean-machine tests. No such integration exists. |
| Frozen Python or embedded runtime | Adds native library, module discovery, interpreter-path, servicing and redistribution work. Would need to reconcile the exact venv and package checks. |
| Electron, Tauri or a second server | Adds runtime or build dependencies without solving provisioning, trust or state identity. The existing browser already uses the launcher's origin. |

Use a private Windows desktop, PowerShell 5.1, x64 CPython 3.12.10,
the trusted local base installation, its checkout `.venv`, the exact
M02 → M03 → M06 chain and the reviewed dist files. The M29 inventory
also requires the optional M08 metadata and installed frontend production
candidates. Node, npm, Git and Chrome are verification tools here.
[Prepared launch](../README.md#prerequisites) has fewer requirements.
Only the observed Windows build and file layout were exercised. Other
OS builds, ARM, removable, network, redirected and shared installations,
long paths, different wheel builds and portable environments are unqualified.

### Ownership for a future installation

| Location | Owner and policy |
| --- | --- |
| User's local Programs folder, private AEGIS parent, fixed child `app` | Application-owned code, CMD, reports, metadata and verified UI. Treat as immutable between authorized replacements. Keep sibling staging and previous copies private on the same volume. |
| `app/.venv` | Owner-prepared runtime at its final location. Never package the checkout environment. Verify base Python, native imports and pins there before acceptance. Do not assume a renamed venv will work. |
| `app/models/aegis_detector.joblib` | Private operator provisioning only. Preserve original and recovery media separately. A future installer must distinguish operator-owned material from disposable application copies. |
| Profile local application data under `AEGIS-AI/<installation-id>` | User-owned events, SQLite sidecars and launcher control. Never include in staging or removal. Keep existing manual databases separate. |
| Windows Credential Manager `AEGIS-AI/Gemini/<installation-id>` | Existing current-user record only. No migration, lookup, plaintext fallback, key arguments or deletion during packaging. |

The ID uses the resolved case-normalized path. A stable final path keeps
the ID through replacement. A first move from a source checkout would
select a separate history and record. Never silently transfer either.
Use private inherited permissions. A real rollout must check ACLs, free
space for both copies, runtime and user-data compatibility, exclusive
maintenance access and stopped ownership before switching. Do not run a
staged or previous copy against live state.

## Read-only checks

From the trusted checkout choose the summary or the detailed JSON inventory.

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py --json
```

Exit 0 means the requested check matched. Exit 1 blocks use on missing,
changed or unverifiable inputs. Exit 2 means invalid arguments. Check
`$LASTEXITCODE` immediately. On failure verify the reviewed revision,
line endings, runtime, lock and assets. Preserve unexplained differences.
Do not regenerate pins from suspect inputs. The diagnostic and the
[local verifier](LOCAL_VERIFICATION.md) remain separate.

[Inventory code](../scripts/windows_inventory.py) uses the diagnostic's
source list, explicit support files and 19 enumerated assets. It checks
the raw asset manifest and npm lock before using their paths, exact dist
membership, raw SHA-256 and size, the venv redirector, Python versions
and entry files, wheel metadata, and production-candidate npm versions.
The JSON includes the 76 measured application inputs, separate interpreter
identity, 52 Python entries and 280 lock entries. Its reference digest is
SHA-256 of the parsed object serialized by Python 3.12
`json.dumps(report, sort_keys=True).encode()`. Printed indentation differs.
The application subset uses the same convention. No private files are
part of that list. The inventory grants no copying authority.
It omits complete base-runtime, DLL and wheel byte verification, signing,
source-to-build reproduction and license clearance. A trusted checker and
reviewed reference are prerequisites.

FC-02 reproduced the changed bundle twice in separate output directories
on the same prepared Windows host. See the [recorded digests](PROGRESS.md#fc-02-assets).
Exact reconstruction still depends on checkout line endings, the Python
redirector and wheel metadata, the existing npm lock and installed packages,
the build tool versions and the pinned aggregate report. The launcher
normalizes text assets, while this inventory checks the actual files.
A matching local build leaves clean provisioning, crash recovery, concurrent
updates, ACL enforcement and independent restore unqualified.

### Private detector procedure

For a separately supplied source, the owner selects a dedicated absolute
local directory containing exactly one regular file named
`aegis_detector.joblib`. Do not point at the existing models or backup
folders. The optional command below assumes the owner has already set
`$OwnerInbox` to that directory. It performs only a read.

```powershell
.\.venv\Scripts\python.exe -IBS .\scripts\windows_inventory.py --check-detector "$OwnerInbox"
```

The [checker](../scripts/windows_package.py) first requires the accepted
inventory. It binds the selected metadata to the independently pinned V1
training report, then checks the expected name, length and SHA-256.
A comparison file, extra entry, link, redirected ancestor, missing input
or changed digest blocks the check. There is no discovery, fetch, fallback,
model loading or training. Success establishes byte agreement only.
It cannot prove a supplier's identity, safety of deserialization,
redistribution rights, accuracy or runtime suitability.

Keep the owner source untouched. A future authorized provisioning step
would copy verified bytes exclusively into a private staging tree, verify
again after copying and at the final location, and require normal launcher
checks. Only the inert fixture copy was exercised. The real V1 originals
and backups were checked separately by M28. Use the
[authorized recovery procedure](V2_FOUNDATION.md#rollback-procedure-for-a-separately-authorized-recovery)
if the originals are unavailable. Never substitute the comparison model.

## Lifecycle rehearsal and recovery

[Rehearsal code](../scripts/windows_rehearsal.py) has no installer CLI.
The [tests](../tests/test_windows_package.py) create a fresh child with
a recorded directory identity. Only a small catalog of inert substitutes
can match. The runtime and detector copies in these tests are disposable
fixture files. No real venv is moved. User state and owner inputs are siblings.

1. **Install** into an empty rehearsal. Verify the exact source tree,
   separate Python substitute and private inbox. Create directories and
   files exclusively, recheck the complete staged tree, then rename to
   `app`. Reject an existing installation or unexplained entry.
2. **Upgrade** only from the expected intact revision to a higher positive
   integer revision with compatibility level 1. Verify new staging first.
   Rename `app` to `previous`, then `staged` to `app`. Keep the verified
   prior tree until explicit retirement. This convention exercises ordering
   and a compatibility gate. It defines no production migration support.
3. **Recover** using the table below. Recheck all ownership and contents
   before retiring a known copy. An unknown, partial or changed tree
   requires investigation. Never overwrite it or merge files.
4. **Uninstall** only a lone verified application. Reject extra entries,
   aliases, case collisions, reparse points, hard links, changed bytes
   and named NTFS streams before removal. Unlink listed files and remove
   empty owned folders only. The test harness owns the outer temporary
   directory. There is no data purge mode. User-data destruction or
   credential removal requires a separate explicit owner decision.

| Observed state | Rehearsed action |
| --- | --- |
| Old app and complete staged tree | Old copy remains usable as a fixture. Verify both and retire staging explicitly before retry. |
| Previous and staged, no app | Validate prior revision and restore its directory name. Preserve staging for review. |
| New app and previous | For explicit rollback verify both, move the newer copy aside to staging and restore the previous copy. For acceptance verify both before retiring previous. |
| Missing or damaged recovery material | Stop. Preserve active and remaining files. Seek a verified independent source. |

Two renames leave a gap. These tests inject failures in one process under
exclusive access. They do not establish crash durability, safe restart
after process loss, concurrent-writer resistance, handling of open Windows
handles, atomic multi-file removal, schema rollback or ACL enforcement.
A same-user attacker can race path checks. An interrupted write or removal
can require manual review. Never apply these routines to real installations.
A real rollback also needs an independent archive, stopped launcher,
verified compatible runtime, protected user data, isolated readiness and
shutdown evidence. Same-disk recovery copies cannot prove disaster recovery.

## Redistribution review

No complete payload has confirmed clearance. Classifications below refer
to the local evidence and upstream texts. Resolve terms for the exact
candidate, retain notices and obtain owner approval before any sharing.

| Evidence | Status and outstanding work |
| --- | --- |
| Project source, reports and three SVG marks | No project-wide grant located. All three SVGs match the local public-source files. Obtain explicit project, artwork, branding and report permissions. A public path or repository grants no packaging decision. |
| Python 3.12.10 | External prerequisite. Local base LICENSE.txt exists. [PSF terms](https://docs.python.org/3.12/license.html) condition redistribution on retaining the agreement and copyright, with change summaries for derivatives. Review every included component separately. |
| 35 mandatory Python pins and 17 optional SDK pins | JSON records declared terms and METADATA hashes. Keep MIT, BSD, PSF and other applicable texts, attribution and disclaimers. Resolve generic BSD labels and license alternatives against actual wheels. For [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) retain license and applicable notices and flag modifications. Check [MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/) covered certifi content, notices and applicable source availability. Pytest is currently launcher-required. |
| Native and vendored components | NumPy and SciPy notices identify OpenBLAS, LAPACK and GCC runtime exception terms. A Microsoft runtime DLL is present in installed libraries. Verify exact binaries, source obligations, exception applicability, Microsoft rights, bundled web resources and certificate material before bundling. No native redistribution approved. |
| Frontend lock | 55 non-dev entries including type packages, with 39 MIT, 12 ISC, two OFL, one BSD-3-Clause and one combined MIT/ISC/BSD entry. Bundle composition still needs review. React's [MIT](https://opensource.org/license/mit) and Lucide's ISC text explicitly allow conditional redistribution. Retain copyright and permission notices, Lucide's separate Feather MIT attribution, BSD conditions and disclaimers, and all applicable victory-vendor notices. |
| Fonts | Five Geist and five JetBrains Mono WOFF2 files matched installed Fontsource bytes. Both packages are 5.3.1. [OFL 1.1](https://openfontlicense.org/open-font-license-official-text/) permits conditional bundling. Include the respective 2024 Geist and 2020 JetBrains Mono Project Authors notices and OFL text, preserve font licensing and check reserved names for modifications. No standalone font sale. |
| Development and packaging tools | 225 dev-marked lock entries including minimatch 11.0.31. Exclude node_modules, Node, npm, build and test tooling from application files. Review emitted helpers and Tailwind CSS output even when tooling is dev-only. No new packager or redistributable selected. |
| V1 and other models | Original and comparison binaries and both backups are private. The [ai-mitra register](../DATASET_LICENSES.md#approved-for-local-use--ai-mitra) and Tathagata Mitra notice do not approve releasing weights or rows. Recheck underlying rights. Later datasets have separate restrictions. No third-party weights, SDK credentials, research inputs or outputs included or cleared. |

A future request needs a named payload and target, verified rights and
notice set, trusted runtime supply, authorized private provisioning plan,
a disposable Windows environment for real lifecycle tests, independent
security and compatibility review, and an explicit release decision.
No deployment, signing, distribution or M30 work follows from these checks.
M19–M21 remain scientifically incomplete. Research stays NO-GO, training
FALSE and independent evaluation access FALSE.
