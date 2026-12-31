# M15 Phase C · Secure one-click Windows launcher

**Phase B proposal retained for comparison.** Follow the
[implemented Phase C guide](WINDOWS_LAUNCHER.md) for operation and
[D40–D43](DECISIONS.md) for final choices. The supervisor owns one
in-process server and its exclusive socket. This removes the proposed
child handshake and process tree. Only optional Gemini configuration
persists in Credential Manager. Dashboard bearers are generated per run
and revealed on demand. The following plan describes the original options.

## Trust and compatibility

Assume a private Windows account, trusted installation, browser and local
operator. Treat unrelated listeners, web origins, stale instance records,
environment variables and provider replies as untrusted. Protect both
bearers, the Gemini key, prompt and reply buffers, process control and event
metadata. A compromised Windows account, browser extension or installation
can still defeat local protections. See [SECURITY.md](../SECURITY.md).

Preserve the [manual v1 startup](../README.md), optional scan key,
[ten API routes](API_SPECIFICATION.md), strict scopes, loopback binding,
metadata retention, detector pins and production docs restrictions.
Do not enable a public shutdown route or a login bypass. Keep development
Vite available separately. Do not install dependencies, rebuild, download,
train, change execution policy or request administrator privileges at launch.

## Implementation order

### 1. Provision operator settings once

- Offer a local setup action with masked entry. Default to local-only scanning.
  Let the operator skip Gemini entirely. Record the non-secret model ID and
  enable preference separately. Validate the existing bare model ID format.
- Prefer Windows Credential Manager generic credentials scoped to the current
  user and local machine persistence. Use separate names per installation
  and purpose for the optional Gemini key, dashboard bearer and optional
  scanner bearer. Validate distinctness and the current bearer format.
  A remembered dashboard bearer configures the server. The operator retains
  their own password-manager copy for normal browser login.
- An alternative requires review of current-user DPAPI, private file ACLs,
  atomic replacement, account recovery and deletion. Exclude machine-wide
  decryption and automatic plaintext fallbacks. Decide on one storage adapter
  before shipping. Test with a fake store before disposable Windows entries.
- Support explicit replacement and removal without revealing the old value.
  Verify successful storage before discarding the setup buffer. Restart to
  rotate the active configuration. Treat removal and disabling separately.
  Removing a local copy cannot revoke a provider key at its issuer.
- If the dashboard secret is unavailable, stop before serving and offer
  setup or the existing manual path. Missing optional credentials keep their
  capabilities disabled. A saved Gemini key alone never enables generation.
  Setup and status checks send no provider requests.

### 2. Supervise a single trusted instance

1. Resolve the installation from the trusted launcher location. Verify the
   expected interpreter, application entry point, reviewed build manifest
   and asset hashes, original model pins and private writable database location.
   Reject unexpected path redirection and stale or missing assets. Avoid PATH
   lookup for the interpreter. Use the existing installation without upgrading it.
2. Acquire a per-user, per-installation single-instance lock. Associate an
   access-controlled local control channel with the running supervisor.
   A lock, port, PID file or HTTP response alone cannot authenticate a peer.
   Validate the channel peer's Windows user, process identity, start time and
   trusted executable/installation before accepting any command.
3. On a second launch, ask the verified supervisor to reopen the owned UI.
   If startup is in progress, show bounded waiting. On conflicting or
   unverifiable state, fail closed with a local diagnostic. Recover an abandoned
   lock only after OS-backed ownership checks. Never terminate by image name or port.
4. Start one backend child with a retained Windows process handle, a private
   inherited control pipe and a minimal environment. Restrict handle inheritance
   to the required ends. Keep secrets out of arguments, files, global environment
   changes, standard streams, exception text, logs and browser subprocesses.
   Prefer that the backend reads the selected credentials directly from the
   vault into validated settings. Preserve environment-based setup for manual v1.
5. In launcher mode, prefer serving the reviewed production frontend and
   `/api/v1` on one exclusively bound `127.0.0.1` listener. The owned process
   binds before reporting readiness and retains that socket. Avoid a probe
   followed by closing and rebinding. If the configured port is occupied,
   stop with a safe diagnostic. Never send credentials to the current listener,
   silently adopt it, or kill it. Alternative ports require explicit configuration.
6. Keep API paths ahead of static routes. Limit serving to reviewed build
   assets, restrict Host and Origin, reject traversal, apply frontend CSP,
   and preserve API no-store behavior. Keep development port selection
   separate. Verify same-origin client behavior with the actual build.

### 3. Prove ownership, then readiness

Use a fresh random challenge over the private inherited channel for each
launch. Require the retained live child to answer on that channel after
successful bind. Correlate the reported address, process ID and creation
time with the retained handle and the OS listener owner. Keep the channel
private and alive. A public health endpoint alone is never proof of identity.

| Gate | Success evidence | Failure action |
| --- | --- | --- |
| Ownership | Live child handle, private handshake and matching exclusive listener | Abort before any credentialed HTTP or browser launch |
| Liveness | Local `GET /api/v1/health` returns the expected JSON on the owned socket | Bound retries with a total startup deadline and check child exit |
| Readiness | In-process scanner status via the private channel reports ready with expected model and engine versions. Store initialization succeeded. | Report degraded state locally. Keep scanning unavailable and offer safe shutdown |
| UI | Same owned service returns the expected entry and assets | Stop launch and report build repair instructions |
| Browser | Recheck ownership immediately before opening the exact loopback origin | On browser failure show the verified address and retain a stop control |

Use a monotonic deadline, bounded backoff and no proxy, redirects or
credentialed polling of unknown services. An HTTP 200 with `ready=false`
fails readiness. No startup scans, event writes from probes or Gemini calls.
Use disposable credentials to test the real authenticated status route
in integration. Ordinary browser authentication remains unchanged.

Open the default browser using a credential-free URL only after all gates.
Do not send credentials through query strings, fragments, clipboard,
HTML, JavaScript configuration, browser storage or launch logs. If the
backend dies, invalidate launcher state and warn the operator to close
the stale tab. Loopback rebinding after a crash remains a browser trust
risk. Avoid automatic credential resubmission or silent reconnect.

### 4. Preserve the Gemini boundary

Loading a credential, opening the browser and checking readiness confer no
permission to transmit content. Preserve a fresh local inspection and
metadata commit, dashboard authorization, ALLOW, strict per-request consent,
enabled configuration, secret screening and provider admission before any
remote model lookup. A missing check, REVIEW or BLOCK prevents provider use.
Keep response buffering, inspection and withholding before inert rendering.

Do not replay submissions after startup, timeout, restart or browser failure.
A disconnect cannot recall a submitted prompt or guarantee that charges
were avoided. The v1 adapter sets a 30-second HTTP timeout for each of two
sequential calls. The browser allows 35 seconds for generation and the
historical architecture text mentions 12 seconds per call. Review a shared
deadline separately. Never infer completion from a browser timeout.
*(Historical M15 design note: [FC-02 D122](DECISIONS.md#fc-02-2026-12-31)
and the [API contract](API_SPECIFICATION.md#m08-protected-generation)
subsequently implemented a single shared 30-second monotonic adapter budget
while retaining the 35-second browser wait.)*

### 5. Stop and recover safely

Provide a local Stop action through the verified supervisor. Browser close
or disconnect alone does not prove operator intent to stop the service.

- Reject new work, signal graceful Uvicorn exit through private IPC and
  allow bounded draining. Never release incompletely inspected output.
- Wait for lifespan cleanup, SQLite pool disposal, child exit and port release.
  Close handles, discard transient state and release the lock last. Keep
  operator data and explicitly remembered credentials intact.
- On partial startup failure unwind only owned resources in reverse order.
  Evaluate a Windows Job Object for orphan containment. Restrict any
  last-resort termination to the retained owned child after a bounded grace
  period and explicit warning about incomplete requests or database work.
- If ownership becomes uncertain, stop issuing process commands and report
  recovery steps. Preserve unrelated listeners, existing files and credentials.

## Phase C exit tests

Use temporary databases, synthetic inputs, isolated ports, fake vaults
and provider doubles. Keep external networking disabled. Record commands,
results, skipped checks and outstanding risks in [progress](PROGRESS.md).

| Exercise | Required observation |
| --- | --- |
| First launch, skip provider, stored setup, rotation and removal | No routine provider re-entry after opt-in, no plaintext fallback or setup traffic |
| Missing vault, wrong account, invalid model, missing build, corrupt detector or failed database | Bounded, sanitized failure or documented offline degradation |
| Occupied port with convincing health JSON, forged or stale instance, child exit during handshake | No bearer sent, no browser launch, no unrelated process stopped |
| Concurrent double launch, relaunch after crash, delayed readiness, missing browser | At most one owned listener, controlled retry and deterministic recovery |
| Dashboard, scanner, invalid, reload and disconnect | Existing 401/403 boundaries, memory-only login and no persistent browser session |
| Disabled, absent consent, REVIEW, BLOCK, guard fault and successful mock generation | Zero disallowed calls, no unsafe release, no replay, metadata-only persistence |
| Stop while idle, scanning or awaiting a provider, then restart | Clean owned shutdown and no orphan process, locked database or duplicate submission |
| Pytest, Vitest, lint, typecheck, build and Playwright | Existing v1 workflows pass alongside launcher-specific checks. Recheck release pins |

Review sanitized failure paths and process inheritance without recording
secret values, headers, prompts or responses. Keep the manual startup path
available for rollback. Defer packaging and distribution to M29.

## M16 session boundary

Propose an explicit authenticated scope endpoint. Phase C restricts the
UI to scanner navigation unless the analytics check succeeds. Enforce
permissions on every backend request and preserve scan-only bearer clients.

Evaluate short-lived in-memory credentials against opaque server-side
sessions. Default to restart invalidation, enforce idle and absolute expiry,
rotate on sign-in or privilege changes and revoke on logout. Test replay,
fixation, concurrent tabs, expired sessions and vault rotation. Require
separate opt-in and review for any remembered browser session. Never retain
Gemini consent across requests.

Before adopting cookies, review transport, HttpOnly, Secure and SameSite
behavior, CSRF tokens, exact Host and Origin validation and session isolation.
Loopback cookies can cross ports. A shared machine or remote deployment
requires a separate identity and TLS review. Keep long-lived bearers out
of browser storage.
