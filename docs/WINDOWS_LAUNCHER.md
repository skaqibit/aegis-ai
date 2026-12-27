# AEGIS AI · Windows launcher

Owner and Developer — SK AQIB (0xAqib) · Independent Personal Project

Use a trusted local checkout and a private Windows desktop. This is a
single-operator development launcher. No elevation, execution-policy change,
background service, package installation or network lookup is required at launch.

## Offline installation check

From the trusted checkout root in Windows PowerShell 5.1, choose one command.
Read `$LASTEXITCODE` immediately afterwards.

```powershell
.\.venv\Scripts\python.exe -IBS .\diagnose.py
.\.venv\Scripts\python.exe -IBS .\diagnose.py --json
.\.venv\Scripts\python.exe -IBS .\diagnose.py --environment --json
```

Use `-IBS` to isolate Python, suppress bytecode writes and skip site startup
hooks. If the interpreter cannot run, there is no diagnostic exit code.
Check the [exact Windows setup](../README.md#prerequisites) and the original
base Python installation before using the command. Do not substitute another
environment to claim readiness. A missing or damaged launcher helper can
produce a single `diagnostics` UNKNOWN result. Restore the trusted source first.

The command checks the prepared local installation without contacting a
service, changing credentials, writing files, loading models, starting the
app or invoking build tools. It performs no repair. **Status-AEGIS.cmd**
checks supervisor ownership and can create control files. Use Start separately
after resolving failures and wait for authenticated readiness. After sign-in,
use the existing detector status and explicit refresh. Never replay an
uncertain scan automatically.

| Exit | State | What to do |
| --- | --- | --- |
| 0 | HEALTHY | Required static checks passed. Continue with normal Start. |
| 1 | DEGRADED | Required checks passed. Resolve the optional warning or use `start --offline` for local operation. |
| 2 | UNUSABLE | At least one required check failed or could not be verified. Stop and investigate that installation or configuration. |
| 3 | Invalid command | See `--help`. No report. Never supply credentials as arguments. |

JSON contains `state`, `exit_code` and an ordered `checks` array. Each entry has
`id`, `category`, `status`, `explanation` and `recovery` (empty if no action).
`PASS` means the stated check succeeded. `FAIL` indicates a required problem.
`UNKNOWN` means insufficient evidence. Every `runtime` check must pass.
`WARNING` flags an optional problem. `NOT_REQUIRED` excludes an unused feature
or development tool from the runtime decision. A required failure or unknown
takes precedence over optional warnings.

| Check IDs | Scope and recovery |
| --- | --- |
| `python`, `interpreter`, `application` | Windows Python 3.12.10, checkout executable, basic venv configuration and required source inventory. Check the original local checkout and base installation. File presence cannot establish source integrity. |
| `dependencies` | Start requires all 35 M02, M03 and M06 pins, including Pytest. Diagnostics inspect standard Windows wheel metadata and package entry files without importing installed packages. Check the first flagged package and the complete pin chain. Native libraries, alternate layouts and import success need separate verification. |
| `frontend` | Verify all assets listed in the trusted manifest using the launcher's size, path, normalization and digest checks. Restore the matching production build. Only a rebuild needs Node and npm. Never change pins to silence a failure. |
| `detector.metadata`, `detector.artifact` | See the recovery procedure below. Both must pass. |
| `storage` | Check the SQLite driver, local profile or existing parent and control/database path attributes. Missing first-run files are normal. Windows access hints cannot prove ACLs, disk space, locks, database health or write success. Start alone initializes the database and may run retention. Keep existing files private and intact. |
| `configuration` | Launcher defaults ignore shell credentials. Only `--environment` checks the optional scan credential format and separation from the provider key. An invalid scan credential blocks this mode. Use a valid separate credential or the offline mode. Manual API configuration is outside this check. |
| `gemini` (optional) | No vault access. With `--environment`, check provider settings locally and the SDK entry file if enabled. Absent settings are fine. Missing or malformed requested settings can degrade provider use. No claim of valid remote credentials, SDK compatibility or consent. |
| `build_tools` (development) | Node, npm and Git are unnecessary for a prepared launch. The command skips PATH discovery. CUDA and private research inputs are outside setup. |

### Detector recovery

The private `models/aegis_detector.joblib` must match the size and SHA-256
in the selected training record. The check verifies the reviewed V1 training
report digest with CRLF normalized to LF and compares its selected metadata
with `models/model_metadata.json`. A missing record, unsupported snapshot
or inconsistent metadata leaves any present detector **unverified**.
Missing bytes and a size or digest mismatch are separate failures.
No pickle or joblib is opened for deserialization. Static agreement cannot
establish scientific validity, live inference or publisher identity.

Stop on failure. Preserve suspect files. Follow the [separately authorized
recovery procedure](V2_FOUNDATION.md#rollback-procedure-for-a-separately-authorized-recovery)
using the reviewed inventory and a trusted private archive. A checksum
generated beside an unknown file cannot establish trust. Never substitute
the offline comparison model, retrain, repin or download a replacement.
A fresh clone lacks the private bytes. No approved public distribution
channel is provided. Without an authorized original, scanning stays blocked.
Recheck the prepared installation before restarting.

**Sharing reports.** Review output privately. Share only necessary check IDs,
statuses and sanitized recommendations. Even configuration presence can
be sensitive. Omit shell history, environment dumps, paths, database data,
screenshots, pairing codes, prompts and keys. Nothing is uploaded.

## Start, sign in and stop

1. Complete [one-time setup](../README.md#install-once) in the repository
   root. Use the existing Python 3.12.10 virtual environment, trusted v1
   detector and matching production build. The launcher runs without Node
   after the build. No Gemini account is required.
2. Double-click **Start-AEGIS.cmd**. Keep the window open. Wait for
   **AEGIS ready** and check Gemini state. The browser should open at the
   exact printed `http://127.0.0.1:<port>/`. If desktop dispatch fails,
   open that address manually while this launcher is running.
3. Select **Dashboard** or **Scan only** and choose **Sign in with AEGIS
   Launcher**. Focus the original launcher console and press **A**. It
   presents the oldest waiting request. Compare the exact origin including
   port, requested access and all eight digits with your browser. Choose
   **Yes** within 60 seconds only if you initiated that request and all
   three match. Otherwise choose **No** (default). Never approve a code
   sent by another person. Cancel or retry with a new request if uncertain.
4. **Status-AEGIS.cmd** reports local supervisor state. A repeated Start
   during startup leaves the original in charge. When ready, Start requests
   a fresh verification and browser open by that owner. It cannot change
   ports, replace credentials or toggle offline mode on a running instance.
5. Finish requests, choose **Settings → Sign out** and close the tab. Double-click
   **Stop-AEGIS.cmd** or press **Q** in the original window. Ctrl+C also
   requests shutdown. Wait for stopped status before restarting. Closing
   just the browser leaves AEGIS running. A new runtime invalidates the
   previous dashboard credential. Never reuse an old tab after exit or crash.

### Manual fallback and recovery

- For a dashboard session, choose **Manual sign-in**, press **M** in the
  launcher, verify the address and type the full one-use code into the
  masked field. Close the dialog and choose **Connect to console** within
  60 seconds. Issuing another code invalidates the previous one. Three
  incorrect submissions invalidate the current code. Use **A** for scan only.
- **R** in the running launcher reveals the per-run root key for trusted
  API clients only. Never enter it or a Gemini key into a browser. Avoid
  clipboard history, screen sharing, password saving, screenshots and
  network traces. Close each native dialog before another private action.
  A dialog can remain visible after its request expires.
- **L** and **Yes** cancel pending approvals and manual codes and revoke
  all sessions, including those for API clients. Root keys remain valid.
  Use this after an ambiguous logout, a lost tab or a capacity error.
  Wait a minute for the sign-in rate limit. Restart for a new root key.
  A tab can show old data until its next status check. Never leave it unattended.
- The sidebar disconnect button also signs out. Reloading drops the
  in-memory credential. The browser attempts logout on page exit but may
  interrupt it. Three sessions per scope can coexist. After 15 minutes
  without an admitted scan, comparison or generation, or after four hours
  total, sign in again. Reading data and automatic rotation do not extend
  those limits. Settings shows estimated minutes to the earlier deadline.

### M16-C manual Windows acceptance

Use a private Windows desktop, current Chrome or Edge and the reviewed build.
Use a clean test profile with no provider configured for the double-click
check. Otherwise start with the offline command below to skip Credential
Manager. Use synthetic input only. A scan writes normal event metadata.
Record pass/fail only. Never capture secrets, prompts or responses.

1. Start, confirm **Gemini DISABLED** and check the printed address.
   Opening the page and starting a second time must not authorize either tab.
   Close the extra tab. No root token field should appear.
2. Request dashboard access. Press **A** and choose **No**. Verify denial.
   Request again, cancel in the browser and verify that **A** cannot approve
   it. Start another request, wait over 60 seconds and verify it cannot work.
3. Request again, match all three values and approve. Verify **Model ready**,
   the Command Center and **Settings → Server session**. Inspect a synthetic
   sentence locally in Security Playground without consent. Expect local only.
   Sign out and use Back. Protected content must stay inaccessible.
4. Pair with **Scan only**. Verify Scanner works and Security Playground,
   events and dashboard navigation are unavailable. Reload. Expect sign-in.
5. Use the **M** fallback above and verify dashboard access. Sign out.
   Try that same code again while still within 60 seconds. Expect denial.
   If the attempt expired, repeat the check with a fresh code.
6. Sign in on two tabs independently. Confirm **L** in the launcher.
   Bring each tab to the foreground. Expect sign-in within the next healthy
   status interval (normally 15 seconds). Wait a minute if rate-limited.
7. Pair again. Leave Settings in the foreground without activity. Check
   continued access past ten minutes, an expiry warning near the end and
   sign-out after 15 minutes. Do not inspect tokens to verify rotation.
8. Sign in and keep the tab open for this restart test only. Stop with **Q**,
   verify stopped status and start again. The old tab must lose access.
   Close it, pair on the new page and sign out. Stop with **Stop-AEGIS.cmd**.

### Optional Gemini setup

Use **Configure-AEGIS.cmd** in a private interactive console. It reports
absent, enabled or disabled without displaying the key. Press Enter at the
menu to leave unchanged. Stop the server before changing settings.

- **S** sets or replaces the record. Enter the bare model ID beginning with
  `gemini-`, then the key at the masked prompt. Esc cancels key entry.
  Type **ENABLE** for consent-gated availability or press Enter for disabled.
  Type **SAVE** to approve persistence. A different answer cancels the write.
- **E** or **D** and **SAVE** enables or disables a saved record. Disabled
  records remain stored. **R** then **REMOVE** deletes the local record.
  Reopen Configure to check state after a failure. Local removal or
  replacement cannot revoke a key at Google. Revoke compromised keys there.
- Restart to apply changes. Default Start reads this installation's record
  again. Missing or inaccessible settings leave local scanning available.
  CONFIGURED indicates local prerequisites only. SDK_MISSING means the
  optional SDK is unavailable. No launch or setup action validates a key
  remotely. Never submit confidential material to check provider access.

Each generation still needs dashboard authorization, fresh local inspection and
event commit, ALLOW, explicit consent on that request, sensitive-content
checks and provider admission. Replies remain buffered and inspected.
A browser timeout or Stop cannot recall a submitted prompt or charges.
Avoid automatic retries. A saved key confers no consent.

### Explicit PowerShell modes

From the repository root, after stopping any running copy, choose one start
command. Use the Python commands for automation without the CMD pause.

```powershell
.\.venv\Scripts\python.exe -IB .\aegis.py start --offline
.\.venv\Scripts\python.exe -IB .\aegis.py start --environment
.\.venv\Scripts\python.exe -IB .\aegis.py start --port 8123
.\.venv\Scripts\python.exe -IB .\aegis.py status
.\.venv\Scripts\python.exe -IB .\aegis.py stop
.\.venv\Scripts\python.exe -IB .\aegis.py configure
```

`--offline` skips Credential Manager and disables Gemini. The mutually
exclusive `--environment` bypasses storage and accepts only provider
settings `GEMINI_API_KEY`, `GEMINI_MODEL`, `AEGIS_GEMINI_ENABLED=1` and
optional independent `AEGIS_SCAN_KEY` from the calling environment.
Never put secrets in arguments, scripts or shell history. Keep the parent
shell private. The launcher filters its own environment before dispatching
the browser. It cannot scrub a parent shell or existing browser. It ignores
`AEGIS_API_KEY` and generates a fresh dashboard bearer in every mode.
Use the [manual workflow](../README.md#manual-v1-compatibility-mode) for
other v1 environment options or Vite development.

## Storage and trust boundary

The installation ID is the first 32 hex characters of SHA-256 over the
case-normalized resolved checkout path in UTF-8. Moving the checkout
selects a different record and history. Remove unwanted records from
the old checkout before moving it.

- Windows Credential Manager holds a generic current-user record named
  `AEGIS-AI/Gemini/<installation-id>`, with local machine persistence.
  Only that exact target is read or updated. Key, model and enable flag
  share one record. Changes are read back. No plaintext fallback or
  launcher-managed encrypted file. The Windows account controls access.
- The profile's local application data folder contains
  `AEGIS-AI/<installation-id>/`. Its `events.sqlite3` uses the existing
  metadata retention policy and is separate from the manual database.
  `control.lock` and `instance` coordinate the launcher. Neither contains
  a bearer, provider key, prompt, PID or command. Keep inherited profile
  permissions private. Do not share or redirect this directory.
- A malicious process running as the same user, an administrator, compromised
  checkout, browser extension, screen capture or memory dump can defeat
  these controls. Python cannot guarantee erasure of every secret copy.
  The native dialog is visible to the desktop. No clipboard handoff is
  required. No system-wide protection, TLS or multi-user isolation is claimed.

## How ownership and readiness work

The supervisor checks the explicit interpreter and core package pins.
Windows byte-range locks serialize control changes and reserve one owner
per installation. Only the lock holder acts on requests for its random
generation. State without a live lock is stale. Status is a snapshot of
that protocol, never authorization to kill a PID. The owner verifies the
model against metadata and training evidence. The serving loader checks
its own pins. The verified static files are retained in memory.

One Python process runs one Uvicorn thread for the built UI and production
FastAPI app. It retains an exclusive IPv4 loopback socket from bind through
serving. Port 0 lets Windows choose. A fixed port must be 1024–65535.
There is no separate frontend port, service subprocess or public stop API.
Only the exact Host and, if present, same Origin are accepted. A restrictive
content security policy limits browser loads.

Startup checks the serving socket handle and address, then public liveness
and the exact console entry over loopback without redirects or proxies.
Authenticated readiness runs through the real v1 route on the same app
object in memory. It requires ready detector and heuristics plus expected
model and engine versions. No secret is sent to a probed port. Ownership
is checked again before signaling readiness. Browser requests check the
same origin and a public generation marker to detect stale tabs. This
marker can be copied. It cannot authenticate a hostile local replacement
after port reuse. Keep the launcher running and use a trusted browser.

Startup has a 45-second worker deadline, with an 8-second readiness check.
Control lock acquisition waits up to 2 seconds. Stop signals the owner,
allows up to 10 seconds for Uvicorn to drain work and waits for cleanup.
At 15 seconds the supervisor can force its own runtime to exit. Stop waits
up to 18 seconds for the target generation, subject to control lock waits.
A forced exit, console close or OS crash can interrupt transactions or
provider requests. The OS releases locks and sockets. The next operation
discards stale state. No separate backend or Vite child can be orphaned.
Browser windows and unrelated manual servers may remain open.

## Troubleshooting and rollback

| Symptom | Action |
| --- | --- |
| Missing interpreter or pins | Check the exact checkout, Python version, requirements and pip check. Repair the prepared environment separately. |
| Missing or unverified UI | Run `npm.cmd --prefix frontend run build` using the trusted lockfile and documented versions. Check source and toolchain differences if pins still fail. |
| Detector or readiness failure | Stop. Check [frozen file recovery](V2_FOUNDATION.md), profile access, available disk space and runtime pins. Never substitute an unknown joblib or delete an event database. |
| Port conflict | Leave the other application alone. Retry with the default or `--port 0`. Existing manual ports 8000 and 5173 are unnecessary. |
| Busy, stopping or unverified control | Wait and retry Status. Check the original console. Use Q there. Never kill by PID, port or file contents. |
| Store error | Check the Windows account and Credential Manager. Use offline mode. If a malformed entry prevents setup, review only this exact target in Windows Credential Manager. |
| Login or scope error | Close stale tabs, check the running address and request fresh approval. A failed scope check blocks sign-in. Use L for uncertain session state. Restart if the API key may have leaked. |

After intentional frontend changes, review the clean build before updating
[the asset manifest](../launcher/assets.json). Keys are relative POSIX
paths under `frontend/dist`. Values are lowercase SHA-256 of WOFF2 bytes
or text with CRLF normalized to LF. Unlisted assets are never served.
Never repin an unexplained mismatch. Recheck the build from the root with

```powershell
.\.venv\Scripts\python.exe -B -c "from pathlib import Path; from launcher.hosting import console_files; print(len(console_files(Path.cwd(), '0'*32)), 'assets verified')"
```

For rollback stop the launcher, confirm stopped, close old tabs, optionally
remove the remembered record and use manual v1 startup with its own
database. For release recovery follow [the foundation procedure](V2_FOUNDATION.md)
in a separate checkout. Preserve current local data and release references.
See [test evidence](PROGRESS.md) and the [M16 session review](LAUNCHER_PLAN.md#m16-session-boundary).
For M16-C rollback, stop and close tabs before using a separately verified
M16-B checkout at `ad2c823` with its matching frontend build and model.
Never mix the two versions' manifests or copy private profile data.
