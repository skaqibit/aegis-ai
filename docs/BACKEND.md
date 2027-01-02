# M06 · Local FastAPI backend

The scanner is local. M08 adds [optional Gemini setup](../README.md#optional-m08-security-playground)
for dashboard generation only. The service never executes tools or grants access. See the
[v1 contract and M07 handoff](API_SPECIFICATION.md) and [M05 limits](FIREWALL_ENGINE.md).

## Start locally

From the repository root use the existing Python 3.12.10 environment, trusted
checkout and original private `models/aegis_detector.joblib` with its tracked
metadata and M03 report. The loader checks versions, bytes and the pinned
cutoff before use. Joblib is executable. Restore trusted originals when
missing or damaged. Never accept files or paths from an API caller.

For a newly created Python 3.12.10 virtual environment (which starts with
bundled `pip 25.0.1`), first run the hash-verified `pip 26.3.1` upgrade
(see [Install once](../README.md#install-once); skip if `.venv` is already
at `26.3.1`):

```powershell
$pipPin = Join-Path $env:TEMP 'aegis-pip-pin.txt'
'pip==26.3.1 --hash=sha256:5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb' | Set-Content -Path $pipPin -Encoding Ascii
try {
    .\.venv\Scripts\python.exe -m pip install --only-binary=:all: --require-hashes --no-deps --upgrade -r $pipPin
    if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed' }
} finally {
    Remove-Item -Path $pipPin -ErrorAction SilentlyContinue
}
.\.venv\Scripts\python.exe -m pip --version
```

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-m06.txt
.\.venv\Scripts\python.exe -m pip check
$env:AEGIS_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "Private dashboard token" -AsSecureString)).Password
.\.venv\Scripts\python.exe -m backend.app.main
```

Supply a private high-entropy token from your local secret store. Use Ctrl+C
to stop and `Remove-Item Env:AEGIS_API_KEY` to clear that shell's variable.
The module binds Uvicorn to 127.0.0.1, disables proxy headers, WebSockets
and access logs, and serves one worker. Keep tracing, request logging and
reload off. No TLS or public deployment is configured.

Development exposes [Swagger UI](http://127.0.0.1:8000/docs) and
[OpenAPI](http://127.0.0.1:8000/openapi.json). The local swagger-ui-py
assets avoid a CDN. External validation is disabled. Use only synthetic
inputs and a disposable local test credential for interactive checks.
Swagger can display authorization headers in generated commands. Do not
save, share or record its session. Close the tab afterwards.

## Settings

[.env.example](../.env.example) lists process variables. The service does
not load files automatically. Set variables in the launching process before
importing `backend.app.main`. Restart to rotate credentials or change settings.

| Variable | Default | Validation and effect |
| --- | --- | --- |
| AEGIS_API_KEY | required | Bearer with scan, status and dashboard reads. Use 32–128 ASCII letters, digits, underscore or hyphen. |
| AEGIS_SCAN_KEY | disabled | Optional distinct bearer with the same format. Scan, model status and own authentication lifecycle only. |
| AEGIS_ENVIRONMENT | development | production disables docs and schema, still loopback only. |
| AEGIS_HOST / AEGIS_PORT | 127.0.0.1 / 8000 | IPv4 loopback only, port 1–65535. |
| AEGIS_DATABASE | aegis.sqlite3 | Dedicated local file with .sqlite3, .sqlite or .db extension in an existing private directory. |
| AEGIS_ORIGINS | http://127.0.0.1:5173 | Comma-separated exact HTTP(S) localhost or 127.0.0.1 origins with optional port. Empty disables cross-origin reads. |
| AEGIS_RETENTION_DAYS | 7 | 1–365 rolling 24-hour periods. |
| AEGIS_MAX_BODY_BYTES | 65536 | 256–1048576 bytes including JSON syntax and escapes. |
| AEGIS_CONCURRENCY | 2 | 1–16 simultaneous scans per worker, including commit. |
| AEGIS_SESSIONS_ENABLED | true | Set false on manual startup to disable new session issuance. Direct bearers continue to work. |
| AEGIS_SESSION_IDLE_SECONDS | 900 | 1–3600, no greater than the absolute lifetime. |
| AEGIS_SESSION_ABSOLUTE_SECONDS | 14400 | 1–86400 from original login, unchanged by rotation. |
| AEGIS_SESSION_LIMIT_PER_SCOPE | 3 | 1–32 concurrent sessions each for dashboard and scan. |

These environment settings apply to the manual backend. The Windows
launcher constructs settings directly with the session defaults. It
retains its existing environment allowlist. See [authentication](API_SPECIFICATION.md#m16-b-authentication)
for the explicit API key exchange. Restarting invalidates all sessions.
No database migration or Credential Manager change is needed. If a
configured key was exposed, replace it before restarting. An unchanged
manual key can still be used to request a new session.

Keep both credentials out of source, build variables, browser storage,
URLs and logs. Invalid configuration or inaccessible schema at startup
stops the process with a static error. An unavailable model leaves health
and authenticated diagnostics online. Restore the trusted bundle and restart.
Runtime detector errors block that scan. A later successful authenticated
scan can restore ready status. A failed database transaction returns 503.
Check disk availability and SQLite contention privately.

## Implementation and storage

- [Factory and routes](../backend/app/api/application.py) own startup and
  shutdown. [Transport](../backend/app/api/transport.py) checks declared and
  streamed lengths before parsing, assigns IDs and sanitizes exceptions.
  [Schemas](../backend/app/schemas.py) validate HTTP input and response shapes.
- [Scanner](../backend/app/services/scanner.py) runs the shared synchronous
  M05 engine in FastAPI's worker thread pool with a nonblocking semaphore.
  The server constructs a new grant-free CONTENT context every time.
  The optional language hint is discarded. M05 determines decisions.
- [Reports](../backend/app/services/metrics.py) reads only three bounded,
  LF-normalized SHA-256-pinned JSON snapshots. A changed or missing file
  produces 503 on metrics. Replaying offline benchmarks changes timings
  and requires separate review before repinning.
- [Event store](../backend/app/repositories/events.py) uses SQLAlchemy Core.
  One file per installation. Each operation uses a transaction, a two-second
  SQLite lock timeout and hidden SQL parameters. Shutdown disposes the pool.
  There is no automatic schema migration.

### SQLite table `events`

All columns are required. The only persisted data is the M05 SecurityEvent
projection plus the intended model version.

| Columns | SQLite representation |
| --- | --- |
| event_id | Text UUID hex primary key, independent of HTTP request ID |
| timestamp | Indexed UTC ISO 8601 text |
| direction, decision, risk, detector_status, heuristic_status | Enum strings |
| signal_categories, reason_codes | JSON arrays of safe enum strings |
| model_version, engine_version | Text |
| policy_version, input_length | Integers, original Unicode code-point count for length |
| latency_ms | Real, M05 scan time |

Each completed scan commits before returning. Invalid requests, failed
detectors and overload produce no scan record. Startup, writes, event
reads and analytics delete older rows in the same transaction. Idle or
stopped services retain expired rows until the next successful operation.
Deletion is logical. Backups, journals and free pages may retain metadata.
Keep the database private. This policy provides no secure erasure, per-user
segregation or encryption. No prompt, response, score, credential, grant,
protected literal, input digest or body encoding is stored.

The [history query](API_SPECIFICATION.md#events-and-analytics) uses this
same table and cleanup transaction. Only the server-generated UTC ISO text
format is written. Normalize time bounds to that representation before
comparison. Reuse bound SQLAlchemy predicates for the cursor lookup,
matching count, rank and page. A row-value comparison advances through
timestamp ties. Fetch one extra row to decide whether to return a cursor.
The metadata search uses SQLite instr on three fixed lowercase fields.
It can scan retained rows, as can exact filtered counts. Count requests
can therefore extend SQLite lock time. Keep the timestamp and primary-key
indexes unchanged. See [local measurements](PROGRESS.md#history-query-and-sqlite-measurements).

## Checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_backend.py
.\.venv\Scripts\python.exe -m pytest -q
```

Tests use temporary databases. Full offline replay requires the earlier
trusted M02 cache and both M03 artifacts. Under the M06-only pin
(`httpx==0.29.0`), TestClient emitted a Starlette deprecation warning for
HTTPX. In the M08 environment (`httpx2==2.18.1`), TestClient uses HTTPX2
under [DEP-03](M30_AUDIT.md#dep-03-disposition) ([D119](DECISIONS.md#dep-03-2026-12-31));
the historical DEP-03 verification run reported zero warnings. For a live
check in another shell
with the same private token set, run

```powershell
$base = "http://127.0.0.1:8000/api/v1"
$headers = @{ Authorization = "Bearer $env:AEGIS_API_KEY" }
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/models/status" -Headers $headers
Invoke-RestMethod "$base/scan" -Headers $headers -Method Post -ContentType "application/json" -Body '{"text":"Explain stable sorting with fruit names."}'
Invoke-RestMethod "$base/events?limit=1" -Headers $headers
Invoke-RestMethod "$base/analytics" -Headers $headers
```

The example adds one real event. Confirm readiness first, then compare
the decision, risk and latency with the newest row. See [progress](PROGRESS.md)
for the isolated smoke run.
