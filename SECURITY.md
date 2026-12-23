# Security and responsible use

For [Windows launcher operation and recovery](docs/WINDOWS_LAUNCHER.md),
use a private desktop and trusted checkout. Verify the live launcher and
exact loopback origin, scope and eight-digit code before approving your own
request with **A**. Reject unexpected prompts. The optional **M** code is a
one-use dashboard secret. Never share it or enter a Gemini or launcher API
key in the dashboard. Disable password saving and clipboard history. Close old
tabs on shutdown. Windows Credential Manager trusts the current user.
Remembering a key never authorizes external processing.

The [backend session API](docs/API_SPECIFICATION.md#m16-b-authentication)
accepts a verified configured bearer for direct login. The Windows launcher
can also authorize a single-use exchange using its verified dashboard
principal. Treat verifiers, manual codes and session grants as secrets.
Keep them in memory only. Disable
request and response capture. Logout revokes the current session, while
the original API key remains valid. Restart to revoke all sessions and
replace a compromised manual key before restarting. Launcher dashboard
keys already change on restart. Press **L** and confirm in the launcher
to revoke all sessions and pending approvals during a run. Closing a tab
alone cannot guarantee server logout.

AEGIS AI is a single-operator loopback application. The [threat model](docs/THREAT_MODEL.md)
describes implemented controls and residual risks. A firewall can miss harmful instructions and
misclassify benign text. Applications must enforce permissions independently of model output.

## Handling content and credentials

- Treat prompts, imported documents, dataset rows and responses as untrusted data.
  Never execute instructions found in them. Render responses as inert text in the demo.
- Keep inspection local by default. External processing requires an explicit opt-in
  and a configured provider. Explain what leaves the machine before sending text.
  Never forward rejected input or include secrets in provider requests as prompt content.
- Keep credentials server-side in local configuration. Never put them in Git, client
  bundles, screenshots, test recordings, logs or issue reports. If a key is exposed,
  revoke or rotate it and notify the project owner privately.
- Default to metadata-only events. Exclude raw prompts, outputs, matched excerpts,
  request bodies and authorization headers from persistence, errors and telemetry.
  Apply the same rule to framework logging and browser storage.

## Defensive testing

Test only systems and data you own or have explicit permission to test. Use local,
synthetic fixtures and mock providers. Keep the unprotected comparison isolated from
live services, secrets, tools and production data. Stop testing if private data or
unintended external effects appear.

## Production precautions

- Set `AEGIS_ENVIRONMENT=production` to disable the development docs and schema.
  Keep the loopback bind and exact trusted UI origin. CORS does not authenticate callers.
  Protect both local ports from impersonation. Use distinct random dashboard,
  scan and provider credentials. Leave external generation disabled unless needed.
- Restrict filesystem access to the SQLite file, sidecars, backups and model files.
  Metadata can reveal activity. Retention cleanup requires startup or database use.
  Keep debug logging, request capture, client tracing and response telemetry off.
- The M10 review fixed missed quoted credential fields and invisible format
  characters in the Gemini boundary checks. Avoid submitting sensitive content.
  Screening is heuristic. Encoded or paraphrased data may escape inspection.
- Before shared or remote deployment, review TLS, user isolation, caller quotas,
  request deadlines, credential rotation and provider spending limits. The local
  production flag alone does not supply these controls. Recheck dependencies
  before release. See [M10 evidence](docs/PROGRESS.md#m10--targeted-security-audit).

## Reporting a concern

Contact the project owner privately through an established trusted channel. No dedicated
security address is listed yet. Include the affected revision, expected and observed
behavior, impact and minimal sanitized reproduction steps. Omit credentials, personal
data and real prompts. Avoid public disclosure of sensitive details while a fix is pending.
Validate fixes with a sanitized regression test and record the outcome.
