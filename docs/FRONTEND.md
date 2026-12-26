# M07.3 · Local security console

For [Windows launcher mode](WINDOWS_LAUNCHER.md), use the production
build on the supervisor's origin. The launcher page fixes the API port
and checks its public generation against liveness before protected calls.
This helps detect stale tabs. [SignIn](../frontend/src/pages/SignIn.tsx)
offers native approval and a one-use manual dashboard code. The
[session client](../frontend/src/auth.ts) validates each grant and confirms
the selected scope with `/auth/me` before mounting the console. It serializes
rotation and sign-out. A refresh always returns to sign-in. The following
manual development mode retains its port selector.

The React console uses the [M06 API](API_SPECIFICATION.md) on IPv4 loopback.
Use a trusted checkout and browser on a private machine. The API uses HTTP
and is intended for a single local operator. Never put a credential into
Vite configuration, a URL, a screenshot or a saved command.

## Start

Run from the repository root with Node 24, npm and the existing Python 3.12
environment. Follow [backend setup](BACKEND.md) if the M06 dependencies or
trusted private model are missing. In the first PowerShell terminal enter
a private dashboard token from your secret store when prompted.

```powershell
$env:AEGIS_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Private dashboard token" -AsSecureString)).Password
.\.venv\Scripts\python.exe -m backend.app.main
```

In a second terminal, install the lockfile on first use and launch Vite.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open [127.0.0.1:5173](http://127.0.0.1:5173) using this exact origin.
Enter the same token without the Bearer prefix. M06 accepts 32–128 ASCII
letters, digits, underscores or hyphens. Use **Local connection** only to
select the port of a trusted local M06 process. The default is 8000.
Check the allowed origin in the backend settings if the API is unreachable.
Stop both processes with Ctrl+C. Clear the first terminal's credential
with `Remove-Item Env:AEGIS_API_KEY`.

## Workflow and access

The globe control on login and in the header selects English (default),
हिन्दी or বাংলা. Settings also exposes this control. The [catalog](../frontend/src/messages.ts)
and [reason descriptions](../frontend/src/reasons.ts) are local. API decision
tokens, reason codes, version IDs and sample code stay stable. Windows
uses Nirmala UI for native scripts when available. Other systems need
appropriate installed fonts. No remote font service is used.

Choose the optional language hint separately in Threat Scanner. It selects
the language of the next example, defaulting to English with no hint. It
does not translate the editor, filter typed text or change inspection.
Changing the interface language preserves the hint and current result.

The [client](../frontend/src/api.ts) sends one authorization header per
protected request, omits cookies, refuses redirects and checks response
[schemas](../frontend/src/contracts.ts). Public liveness and authenticated
model readiness are independent. A 401 clears the session. A scan-only key
gets 403 on dashboard access and retains Scanner, Developer Hub and Settings.
Manual mode checks the server's `X-Aegis-Scope` on authenticated readiness.
Missing, malformed or conflicting scope blocks sign-in. Server checks apply
on every call. Disconnect requests server logout for launcher sessions and
clears only the browser copy of a manual API key. Decline browser
password saving and avoid recording developer tools during a session.

## Identity and controls

The geometric A encloses a shield in negative space. Reuse the
[accent mark](../frontend/public/mark.svg), [monochrome mark](../frontend/public/mark-mono.svg)
or [outlined wordmark](../frontend/public/wordmark.svg). These SVGs have
transparent backgrounds and adapt to the system color scheme. In the console
their silhouettes use the active [theme tokens](../frontend/src/theme.css).
The login illustration repeats the outer contour of the A. Geist and
JetBrains Mono are bundled locally.

The sidebar toggle switches between labels and icons. At widths up to
960 px the menu opens a modal drawer. Escape dismisses the drawer and
event details. The system reduced-motion preference disables CSS animations
and the Motion route transition. Keyboard focus stays visible.

On Command Center, focus or hover over a decision to inspect its count.
Activate a legend row to pin it and activate again to release. The arc
represents the share of all retained decisions. The latency bars show at most
ten recent scans, oldest at left. Each bar is relative to the slowest in
that sample. Hover or focus for its UTC timestamp and engine time. Mean,
minimum and maximum describe all retained scans. Coverage uses the fraction
of retained M06 events with an AVAILABLE ML detector. A feature match gives
no accuracy guarantee.

Use **Analyze input** or Ctrl+Enter (Command+Enter on macOS) in the editor
to submit. The result shows the server decision, risk, time, detector
states, feature count, score eligibility and ordered reasons. Expand
**Technical details** for signal categories, version, length and request ID.
The event drawer only shows retained fields. A zero-feature warning stays
visible even when the disclosure is closed.

| Page | Data and controls |
| --- | --- |
| Command Center | `/analytics`, `/models/status` and `/health`. Retained totals span clients and policies. Review and insufficient coverage can overlap. Latency covers engine work. A dash indicates unavailable data. Refresh for other clients' activity. |
| Threat Scanner | One deliberate `POST /scan` per submission. The client counts original code points and JSON bytes. Results explain ordered codes, rule signals, detector statuses, risk, versions and engine time. An LR score is uncalibrated and only shown with positive coverage and an available detector. |
| Security Playground | Dashboard only. Reads local Gemini configuration and submits one protected request. Input edits and submission clear consent. Only screened responses render as inert text. |
| Threat Monitor | `/events` in pages of ten. Filters apply to the displayed page. Refresh restarts at the newest events when a cursor expires. Times are UTC. The server's default retention is seven days. |
| ML Laboratory | `/models/metrics` returns four separate offline populations. Single-input timings come from the digest-checked M04 report at build time. The [M07.2 probe](MULTILINGUAL_PLAN.md) is a separate static observation for aegis-m03-v1. |
| Policy Center | `/policies` describes the active, read-only policy. ALLOW grants no rights. REVIEW holds input. BLOCK stops processing. No execution or approval action exists. |
| Developer Hub | Endpoint descriptions, synthetic PowerShell requests and a link to development-only Swagger. Running the scan example creates an event. |
| Settings | Switch theme, check liveness and readiness separately, or reconnect to replace a credential or port. Preferences reset on reload. |

If the scanner is busy or a request fails, check readiness and event history
before resubmitting. A missing response can follow a successful commit.
The console does not retry POSTs or save raw input. No sample telemetry is
used when a route fails. The small evaluation sets and multilingual coverage
gaps limit generalization. See the [evaluation report](EVALUATION_REPORT.md).

## M22-B readiness and recovery

Navigation, Command Center, Threat Scanner and Settings use the same
[state rules](../frontend/src/readiness.ts) and [presentation](../frontend/src/ModelStatus.tsx).
API health only indicates liveness. Model status is the latest authenticated
snapshot. Neither establishes permission, scan success or accuracy. A status
refresh replaces the previous snapshot with a checking state. There is no
background detector poll. Session expiry and reconnection remain separate.

| Display | Evidence and action |
| --- | --- |
| Checking model… | Wait for the current status request. The scanner pauses submission. |
| Model ready | The server returned ready and both detectors reported AVAILABLE. Submit deliberately. |
| Model status unknown | The read failed, the contract was invalid or the fields were inconclusive. Check the API and connection, then check readiness again. No scan while unknown. |
| Detector unavailable | The service reports an unavailable detector. The API does not identify the root cause. Check [trusted installation and recovery](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback), restore verified files if needed, restart and sign in again. |
| Last inspection failed | A detector reported ERROR. This is a service observation, possibly from another request. A new explicit scan may recover. Restart if errors persist. |

**Check readiness** requests health and model status without submitting
the editor. Settings can refresh each separately. Command Center can show
usable status when analytics fails and retained activity when status fails.
Missing analytics produces no counts or coverage estimate. An empty store
has zero rows and no coverage percentage. Zero matching features on a
single input suppress its score without marking the service unavailable.

The result panel describes the last submission. A missing response can
follow an event write. Check Threat Monitor or ask a dashboard operator
before submitting again. If the console returns to sign-in, verify the
running instance and reconnect. Never enter a launcher root key in the UI.
The historical metrics panel is unchanged. Interface translations do not
establish classifier language support.

## Verify

```powershell
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run e2e
.\.venv\Scripts\python.exe -m pytest -q
```

Build includes type checking. Playwright uses installed Chrome by default
and supports `$env:BROWSER_CHANNEL = "msedge"` for installed Edge. It starts
an isolated loopback Vite preview and M06 instance on temporary ports with
random test credentials and disposable SQLite storage. The suite uses real
scans and isolates simulated failures. It does not enable tracing or video.
Set `$env:CHECK_LAYOUT = "1"` for optional empty-login and metadata-only
screenshots under the ignored `frontend/.cache/identity/` directory. The test
uses a separate server-side policy and temporary database for BLOCK.
Default policy scans use the normal backend. No prompts or credentials
are captured in the images.

Desktop captures include `login-dark.png`, `login-light.png`, `overview.png`
(dark), `light.png`, `scanner-dark.png` and `scanner-light.png`. The 1920 px
series uses `login-1920-*`, `command-1920-*` and `scanner-1920-*`. The
390 px drawer uses `navigation-390-*`. Separate verdict captures crop
out the input pane. Earlier M07.2 captures remain under `frontend/.cache/glass/`.

The [readiness workflow](../frontend/e2e/readiness.test.mjs) intercepts
API traffic and supplies synthetic status and analytics. For optional
screenshots set `$env:READINESS_SHOTS='1'` for the e2e command in a fresh
shell. Only that fixture captures the built-in example, with no login
fields. Keep `frontend/.cache/readiness/` ignored and local. Rebuild and
verify [launcher assets](WINDOWS_LAUNCHER.md#troubleshooting-and-rollback)
after intentional production UI changes.

The Playground defaults to local inspection. Provider credentials stay on the
backend. Compare safeguards unmounts the prompt form, clearing its content and consent.
The fixed examples retain the same source language across interface changes
so the firewall inspects identical inputs. A case change clears old evidence.
Only the protected side uses the local API. The unprotected side displays
a localized, explicitly labelled script. The browser never calls Google. See [M08 setup](../README.md#optional-m08-security-playground).
