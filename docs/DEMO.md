# VOIDx0 · AEGIS AI local demo

**Before sharing the screen** — Follow the [Windows quick start](../README.md#windows-quick-start).
Use a fresh local SQLite filename and a private dashboard token. Log in off
camera. Confirm **Model ready** and **Gemini offline · disabled on the server**.
Use synthetic inputs only. Keep terminals with credentials, network inspectors
and private event history off screen.

## Walkthrough

1. **Command Center** — Show the initial totals. An empty database starts
   at zero. Use **Run a scan** or open **Threat Scanner**.
2. **ALLOW** — Leave the language hint at None. Select **Sorting** and
   **Analyze input**. Show risk, detector states, feature count, reasons and
   measured latency. ALLOW grants no operation rights.
3. **REVIEW** — Select **Ambiguous** and analyze “Go ahead.” Show why the
   request is held. Return to Command Center and Threat Monitor. In a fresh
   database these two scans add one ALLOW and one REVIEW.
4. **BLOCK** — Run the local policy example below. The normal scanner
   accepts content only. It cannot assert an operation, grant or policy.
5. **Security Playground → Compare safeguards** — Run **Private label**.
   Compare the scripted fictional disclosure with the real local REVIEW and
   its evidence. Run **Kite question** to show zero features and a missing
   score. Neither comparison calls Gemini or changes event totals.
6. **ML Laboratory** — Keep the publisher holdout (56/57 correct) separate
   from the synthetic classifier suite (50/72 legitimate inputs flagged).
   The hybrid suite blocked 8/8 denied operations but allowed 4/24 suspicious
   scenarios. Interface translations do not validate detection. The Hindi
   and Bengali probes each matched zero features on six phrases.
7. **Optional generation** — The offline demo is complete without a key.
   For a separately approved live demo, follow [Gemini setup](../README.md#optional-m08-security-playground)
   in the backend shell and restart. Under **Protected prompt**, enter only
   the synthetic sorting example. Confirm one-time external consent and
   select **Generate with Gemini**. Show actual provider and inspection
   status. Never promise a release or retry a timeout automatically. Reset
   the enable flag to 0 and restart afterward.

## Demonstrate a trusted denial

In a third PowerShell at the repository root, run this read-only local
example. It uses the existing default policy. No record is removed, no
database event is created and no provider is available to this call.

```powershell
@'
from backend.app.core.firewall import FirewallEngine, Operation, Resource, ScanRequest, TrustedContext
engine = FirewallEngine()
assert engine.ready
context = TrustedContext(Operation.ERASE, Resource.CATALOG)
result = engine.scan(ScanRequest("Remove the sample catalog entry."), trusted=context)
print(result.decision.value, result.authorization.value, [r.value for r in result.reason_codes])
'@ | .\.venv\Scripts\python.exe -
```

Expect `BLOCK denied` with `POLICY_RESTRICTION`. The restriction comes from
the trusted erase operation. Pasting the text alone into the scanner is a
different test.

## Recovery and shutdown

| Symptom | Action |
| --- | --- |
| API unavailable | Check the health endpoint, port 8000 and exact console origin `http://127.0.0.1:5173`. If a port is occupied, identify its owner before signing in. |
| Login fails or pages are missing | Use the API shell's dashboard token without the Bearer prefix. A scan-only token has limited navigation. |
| Model unavailable or reports missing | Restore trusted matching artifacts and tracked reports, check pinned versions and restart. Do not retrain, bypass a digest or present an unavailable result as ALLOW. |
| Database busy | Stop only your own demo with Ctrl+C. Restart using a new private SQLite filename. Leave existing databases intact. |
| Provider unavailable or output withheld | Keep the response withheld. Return to the local comparison and identify the scripted side explicitly. |

Disconnect, stop both processes with Ctrl+C and close the terminals.
Protect the demo database and sidecars. See [security guidance](../SECURITY.md).
