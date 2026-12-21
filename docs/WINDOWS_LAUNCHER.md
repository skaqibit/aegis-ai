# AEGIS AI · Windows launcher

Owner and Developer — SK AQIB (0xAqib) · Independent Personal Project

Use a trusted local checkout and a private Windows desktop. This is a
single-operator development launcher. No elevation, execution-policy change,
background service, package installation or network lookup is required at launch.

## Start, sign in and stop

1. Complete [one-time setup](../README.md#install-once) in the repository
   root. Use the existing Python 3.12.10 virtual environment, trusted v1
   detector and matching production build. The launcher runs without Node
   after the build. No Gemini account is required.
2. Double-click **Start-AEGIS.cmd**. Keep the window open. Wait for
   **AEGIS ready** and check Gemini state. The browser should open at the
   exact printed `http://127.0.0.1:<port>/`. If desktop dispatch fails,
   open that address manually while this launcher is running.
3. Check the address and the live launcher window. Press **R** there to
   reveal the temporary dashboard bearer in a Windows dialog. Type its 32
   hex characters into **Bearer token**, close the dialog and choose
   **Connect to console**. Avoid clipboard history, screen sharing, browser
   password saving, screenshots and network traces. Never enter a Gemini
   key in the browser. Disconnect or reload to clear the in-memory login.
   R can show the same bearer again during this run.
4. **Status-AEGIS.cmd** reports local supervisor state. A repeated Start
   during startup leaves the original in charge. When ready, Start requests
   a fresh verification and browser open by that owner. It cannot change
   ports, replace credentials or toggle offline mode on a running instance.
5. Finish requests, disconnect and close the tab. Double-click
   **Stop-AEGIS.cmd** or press **Q** in the original window. Ctrl+C also
   requests shutdown. Wait for stopped status before restarting. Closing
   just the browser leaves AEGIS running. A new runtime invalidates the
   previous dashboard credential. Never reuse an old tab after exit or crash.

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

Each generation still needs a dashboard bearer, fresh local inspection and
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
| Login or scope error | Close stale tabs, check the running address, use R and reconnect. Failed dashboard scope checks restrict navigation. Restart if the bearer may have leaked. |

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
Disconnect alone does not revoke a bearer server-side.
