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

### M23-B input counters

Threat Scanner and the protected Playground editor describe the same
[input contract](API_SPECIFICATION.md#post-scan) in English, Hindi and
Bengali. The first count uses Unicode code points in the editor value.
A letter with a combining mark or a multi-part emoji can look like one
character and consume several of the 4,096 available code points.
The second count measures UTF-8 bytes of the complete compact JSON body.
The body has a size even before any text is entered. Blank input cannot
be submitted. Changing a hint or consent can change bytes without
changing the text count.

The [client](../frontend/src/api.ts) serializes the final fields before
checking size and passes that string to transport. Scanner omits an
unselected hint. Playground includes the effective one-use consent value,
which resets on edit or submission. The counter describes the current
form. The server can enforce a different byte cap and return 413. Never
automatically replay a failed request.

Accepted text is preserved from the editor through JSON and schema
validation to classifier input. Browser textarea line endings follow
the browser's editor representation. The separate lexical analysis view
can collapse whitespace. No translation, transliteration, Unicode
normalization, mark removal or truncation was added. No content or
language metadata was added to storage. See the [assessment and remaining
limits](MULTILINGUAL_PLAN.md#m23-a-accepted-assessment).

The [Playwright input workflow](../frontend/e2e/input.test.mjs) uses
intercepted API replies, synthetic text, Chromium composition events and
a simulated composing shortcut. With `INPUT_SHOTS=1` it captures the
composer alone in `frontend/.cache/m23-input/`. This exercises browser
behavior without a physical IME, phone or screen reader.

### M23-C interpreting language coverage

The [language disclosure](../frontend/src/LanguageCoverage.tsx) sits above
Threat Scanner and both Playground modes. Press Enter or Space on its
summary to read the limits. A ready model can still miss threats. Check
the full text, especially when languages are mixed. The disclosure uses
the existing model status version and local translation catalog. Missing
versions display a dash. Only a matching `aegis-m03-v1` version shows the
[V1 history](MULTILINGUAL_PLAN.md#m23-c-language-coverage-presentation).
The result keeps its own submitted model version. The disclosure cannot
submit, retry, change consent or affect readiness.

A match may cover one fragment. Zero features suppress the classifier
label and score. Unknown coverage also hides the score. Neither risk
labels nor the uncalibrated LR score measure the probability of harm.
ALLOW gives no additional permissions or guarantee of safety. REVIEW holds
processing for review and BLOCK stops it. A failed inspection supplies
no verdict. Follow [recovery guidance](#m22-b-readiness-and-recovery).

ML Laboratory scopes the same historical guidance to the report version.
It retains separate selection, publisher, synthetic, vocabulary and
hybrid evidence with their original populations. Missing reports stay
unavailable. Settings explains the locale control. Developer Hub describes
the unverified [optional hint](API_SPECIFICATION.md#post-scan). Neither
locale nor hint identifies the language of the text. This presentation
adds no API reads, request fields, language inference, stored content,
browser preferences or event data. See [verification](PROGRESS.md#browser-evidence).

### API client and access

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
| Threat Monitor | [Full retained history](#m22-e-retained-event-history) in pages of ten. Filter on the server before pagination. Times are UTC. Default retention is seven days. |
| ML Laboratory | `/models/metrics` returns four separate offline populations. Single-input timings come from the digest-checked M04 report at build time. The [M07.2 probe](MULTILINGUAL_PLAN.md) is a separate static observation for aegis-m03-v1. |
| Policy Center | `/policies` describes the active, read-only policy. ALLOW grants no rights. REVIEW holds input. BLOCK stops processing. No execution or approval action exists. |
| Developer Hub | Endpoint descriptions and mode-specific credential guidance. Only standalone mode shows the synthetic PowerShell example, which creates one event. Swagger requires a development backend. The UI does not assume it is available or probe it. |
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

Scanner, protected Playground and the local comparison request share the
same submission rule. Only ready or recoverable error permits a deliberate
attempt. A readiness refresh preserves the draft and cannot submit it.
The unprotected comparison remains a fixed local illustration. For Gemini,
the 35-second browser wait and a provider timeout both leave completion
uncertain. [Check the provider contract](API_SPECIFICATION.md) before retrying.

The result panel describes the last submission. A missing response can
follow an event write. Check Threat Monitor or ask a dashboard operator
before submitting again. If the console returns to sign-in, verify the
running instance and reconnect. Never enter a launcher root key in the UI.
The historical metrics panel is unchanged. Interface translations do not
establish classifier language support.

## M22-C AEGIS Cyber Glass

Midnight Emerald and Pearl use the existing dark and light theme values, labelled
Smoked glass and Frosted glass in English Settings. The toggle and locale
are still session preferences. [Theme tokens](../frontend/src/theme.css)
feed the shared controls, shell, operations, inspection and system stylesheets
through [style.css](../frontend/src/style.css). No route or data layer depends
on the choice of theme.

| Tokens in use | Midnight Emerald | Pearl |
| --- | --- | --- |
| Canvas / surface / elevated / input | `#060E0C` / `#132720` / `#1B352B` / `#0B1915` | `#EDF2F8` / `#FFFFFF` / `#F4F9FF` / `#F8FBFF` |
| Text / secondary / primary button text | `#F1F5F3` / `#B8CDC3` / `#051C15` | `#19334C` / `#38546E` / `#FFFFFF` |
| Accent / teal / result tint | `#34D399` / `#14B8A6` / `#14B8A6` | `#005E92` / `#006E78` / `#6848BC` |
| Ambient gradients | `#125D4361` / `#0D454078` | `#A5D8F5` / `#D5C6F2CF` |
| Edge / divider / field outline | `#B8E4D030` / `#C1E6D51F` / `#8EA99C` | `#39678D35` / `#39678D24` / `#526F89` |
| ALLOW / REVIEW / BLOCK chart marks | `#8ED781` / `#FFC364` / `#FF778F` | `#008260` / `#AC6000` / `#CA3052` |
| Corresponding text | `#A4E89C` / `#FFD188` / `#FF99AA` | `#006449` / `#874200` / `#AE173C` |
| Medium risk | `#ABCBF8` | `#005E92` |

The owner selected the dark canvas, glass surface, emerald and teal.
Emerald identifies actions, selection and focus. Leaf green identifies
ready and ALLOW. Amber carries REVIEW and readiness cautions. Red marks
BLOCK and errors. Medium risk uses pale blue to distinguish it from low
risk. Text, decision icons and recovery guidance retain their meanings.
The darker muted color is reserved for outlines and arrows. Secondary
text uses the lighter neutral for contrast. Pearl retains its original
colors, including the Settings thumbnails when viewed in light mode.

The canvas carries three static radial gradients. Panels mix 60% surface
with transparency. The sidebar and secondary controls use 76%. A fine
inner highlight and two shadow depths distinguish panels from floating
surfaces. The rail, header, outer cards and desktop login form can sample
the backdrop at 21 px. Scanner and Playground share one layer per workspace.
Inputs, dialogs and tooltips use opaque bases. Browsers without blur or
the required media features keep opaque bases, as do forced colors and
reduced transparency. Cards use 16 px corners, 12 px on phones, with 10 px
controls. Interaction feedback generally uses 180 ms. Reduced motion
disables CSS transitions and animations. Verdict text appears immediately.

| Page | Visual treatment and preserved meaning |
| --- | --- |
| Command Center | Inset engine latency, separate status label, detector facts and coverage. Retained analytics may fail independently. |
| Threat Scanner | Bordered editor with focus ring, tinted results pane and prominent recovery action. Readiness refresh never submits. |
| Threat Monitor | Stronger filter controls, table headers and metadata rows. Narrow screens stack rows, with details in a scrollable dialog. M22-E supersedes page-only filtering. |
| Security Playground | Grouped mode buttons, explicit consent area and paired panes. The scripted comparison stays labelled. |
| ML Laboratory | Population tags, matrix cells and accuracy bars keep M03, both M04 populations, the separate probe and M05 distinct. No live performance or research eligibility claim. |
| Policy Center | Separate policy facts, failure guidance and labelled decision guide. All policy values remain read-only. |
| Developer Hub | Inset local code sample with wrapping and local overflow handling. Accented endpoint names retain the same documentation and requests. |
| Settings | Matching theme previews and separated session, API and model panels. Scope and logout controls are unchanged. |

### Local glass evidence

Use `$env:GLASS_SHOTS='midnight-emerald'; npm.cmd --prefix frontend run e2e` with
CHECK_LAYOUT and READINESS_SHOTS unset. The [optional sweep](../frontend/e2e/glass.mjs)
reuses the console's disposable synthetic events and pinned historical
reports. It checks all eight pages in both themes at 1440 × 1000,
1280 × 800, 768 × 1024, 640 × 450, 390 × 844 and 320 × 800. The 640 px
case approximates the layout viewport of 200% zoom at 1280 × 900.
Leave the flag unset for routine workflows. Keep the original Graphite
`before/` and `after/` directories and their inventory unchanged.

The final palette review writes 17 files under
`frontend/.cache/glass-ui/midnight-emerald/`. Expand the brace groups below.

| Viewport | Filenames |
| --- | --- |
| 1440 × 1000 | `{command-center,threat-scanner,threat-monitor,security-playground,ml-laboratory,policy-center,developer-hub,settings,focus,analytics-unavailable}-emerald-1440.png` |
| 390 × 844 | `{command-center,threat-scanner,detector-unavailable}-emerald-390.png` |
| 1440 × 1000 | `{threat-scanner,policy-center,settings}-pearl-1440.png` |
| 390 × 844 | `threat-scanner-pearl-390.png` |

#### Original M22-C comparison

Screenshot paths are relative to `frontend/.cache/glass-ui/`. Expand each
brace group independently. Both `before/` and `after/` contain the following
46 files each. Dimensions are CSS viewports. Full-page images can be taller.
The final open-dialog captures use the viewport to show the actual visible area.

| Viewport | Filenames within each directory |
| --- | --- |
| 1440 × 1000 | `{command-center,threat-scanner,threat-monitor,security-playground,ml-laboratory,policy-center,developer-hub,settings}-{graphite,pearl}-1440.png` |
| 1440 × 1000 | `focus-{graphite,pearl}-1440.png`, `analytics-unavailable-pearl-1440.png` |
| 768 × 1024 | `command-center-{graphite,pearl}-768.png` |
| 390 × 844 | `{command-center,threat-scanner,threat-monitor,security-playground,ml-laboratory,policy-center,developer-hub,settings}-{graphite,pearl}-390.png`, `detector-unavailable-pearl-390.png` |
| 320 × 800 | `{hi,bn,drawer,details}-{graphite,pearl}-320.png` |

One additional `after/opaque-pearl-1440.png` at 1440 × 1000 shows the
reduced-transparency fallback. All captures use reduced motion. Keyboard
focus captures show the editor after Tab from Check readiness. See the
[verification log](PROGRESS.md#m22-c--aegis-cyber-glass-2026-12-27)
for sampled contrast, timings and limitations.

## M22-E retained event history

Dashboard operators can apply decision, risk, UTC time and a literal
event ID, model version or engine version fragment together. Use only
metadata in search. The GET URL contains the filters. Avoid secrets or
prompt text. The UI accepts up to 64 visible ASCII characters without
spaces. Times use the entered UTC minute regardless of the browser zone.
From includes the boundary. Before excludes it. To include an entire UTC
day, enter midnight of the following day as Before.

Editing does not issue reads. Apply filters or press Enter in search to
restart at the newest match. Clear filters restores all retained events.
Paging pauses during edits. Refresh restarts with the applied filters and
refreshes dashboard data. Retry repeats a failed read, restarting from
the newest match for an expired cursor. Session rejection returns to sign-in.
Queries and cursor history live only in memory. Read keys include the
filters, cursor and retry revision. Late replies cannot replace a later
selection. No event polling or extra detail fetch.

The [counted response](API_SPECIFICATION.md#events-and-analytics) separates
retained events, matches and the range on screen. Page numbers count the
current navigation steps. Live ranks can move between requests. An empty
store offers a scan. A filter miss keeps the retained count visible.
Command Center independently reads all retained analytics. Readiness
remains independent of either query. Historical laboratory populations
and timings still come from the pinned reports.

The [synthetic history workflow](../frontend/e2e/history.test.mjs) uses
intercepted API traffic. Set `$env:HISTORY_SHOTS='1'` for the e2e command
to capture only this workflow in the ignored `frontend/.cache/history/`
directory with the other capture switches unset.

| View | Local PNG names |
| --- | --- |
| English, 1440 × 1000 | `emerald-en.png`, `pearl-filtered-en.png`, `pearl-no-match.png`, `pearl-error.png` |
| Hindi, Pearl Glass | `pearl-hi-{768,640,390,320,detail}.png` |
| Bengali, Midnight Emerald | `emerald-bn-{768,640,390,320,detail}.png` |

Widths are CSS pixels. The 640 × 450 viewport approximates reflow at
200% on a 1280 × 900 screen. Other narrow views use height 844. The
detail screenshots show the visible dialog at 320 × 844. Other images
capture the full document. Keep credentials and real event history out
of captures.

## M27 Laboratory evidence

Open **ML Laboratory** with dashboard access. **Current service** uses
the shared [readiness states](#m22-b-readiness-and-recovery). **Refresh**
requests status and metrics again. If the service version differs from
the frozen report, read the warning above the classifier. A failed status
read leaves available history visible. A missing report clears the cards
and offers Retry. A different report version, an empty denominator or
inconsistent counts and rates leave the evidence unavailable.

The [report](../frontend/src/pages/Laboratory.tsx) covers balanced
logistic regression `aegis-m03-v1` at 0.60. Use Tab and Enter or Space
on **How to read the metrics** for definitions. Each accuracy bar repeats
the text value. Read the counts and confusion matrix within each group.

| Evidence | Interpretation |
| --- | --- |
| [M03](TRAINING_REPORT.md) | 49/52 correct on validation rows from publisher training data. The same split informed selection and cutoff. |
| [M04 publisher](EVALUATION_REPORT.md#dataset-composition) | 56/57 correct on held-out publisher inputs. Only 12 legitimate rows and no language labels. |
| [M04 synthetic](EVALUATION_REPORT.md#model-comparison-and-confusion-matrices) | 79/144 correct across 48 developer scenarios in three language forms. The classifier flagged 50/72 legitimate inputs. Translations share scenarios. |
| [M07.2](MULTILINGUAL_PLAN.md) | Six phrases per group tested for any vocabulary match. Coverage alone cannot establish accurate classification. |
| [M05](FIREWALL_EVALUATION_REPORT.md#standalone-predictor-and-three-way-decisions) | Museum policy v1 held 24/48 inputs, allowed 4/24 suspicious inputs and blocked 8/8 denied operations. REVIEW earns no detection credit. |

M04 measured two classifiers locally. LinearSVC was an offline comparator
at margin zero. Only the selected model has a [metrics projection](API_SPECIFICATION.md#metrics-and-policies).
Retained events measure activity. These historical populations cannot
establish live performance, output safety or multilingual accuracy.

The M19-P decision stays visible even without a report. Both research
paths remain **NO-GO**. Training and independent evaluation authorization
are **FALSE**. This is a documented decision with no interactive controls.
The [mocked browser workflow](../frontend/e2e/laboratory.test.mjs)
reads only the pinned aggregate projection using the existing Python
environment. See [verification and limits](PROGRESS.md#m27-verification).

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
