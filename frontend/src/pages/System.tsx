import { ArrowUpRight, KeyRound, LogOut, Moon, Sun } from 'lucide-react'
import { baseUrl } from '../api'
import type { Route } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Facts, Heading, Refresh } from '../ui'

export function Policy() {
  const { api } = useSession()
  const query = useRead(api, 'policies')
  return <>
    <Heading title="Policy Center" description="Read-only policy enforced by the local backend."><Refresh action={query.retry}/></Heading>
    <div className="two">
      <section><h2>Active policy</h2><Load query={query}>{p => <Facts items={[
        ['Identifier', p.policy_id], ['Version', 'v' + p.policy_version],
        ['Default decision', <Badge value={p.default_decision}/>], ['Detector failure', <Badge value={p.failure_decision}/>],
        ['Execution', p.execution_enabled ? 'Enabled' : 'Disabled'],
      ]}/>}</Load>
        <p>Detector failure is an internal rule. The API withholds the verdict on a detector error.</p></section>
      <section><h2>Decision guide</h2>
        <div className="guide"><Badge value="ALLOW"/><p>Content may continue within existing permissions. This grants no rights.</p>
          <Badge value="REVIEW"/><p>Hold the input for review. The API cannot approve it.</p>
          <Badge value="BLOCK"/><p>Stop processing. The client cannot override this decision.</p></div>
      </section>
    </div>
  </>
}

const endpoints: Record<Route, string> = {
  health: 'Public liveness. Returns status only.',
  'models/status': 'Model readiness, detector and heuristic status, and versions.',
  scan: 'Send text and an optional language_hint. Returns the decision, risk, summary, ordered codes, feature count, score and engine latency.',
  events: 'Pass limit (1–100) and the previous next_cursor as cursor. A null cursor ends the list.',
  analytics: 'Retained totals, decision, risk and detector counts, engine latency and recent events.',
  'models/metrics': 'Offline validation, held-out, synthetic and hybrid results.',
  policies: 'Policy ID, version, default and failure decisions and execution flag.',
}
export function Developer() {
  const { api } = useSession()
  const base = baseUrl(api.port)
  return <>
    <Heading title="Developer Hub" description="Local REST API · v1">
      <a className="button" target="_blank" rel="noreferrer" href={new URL('/docs',base).href}>FastAPI docs <ArrowUpRight/></a>
    </Heading>
    <section><h2>Authentication</h2>
      <p>Supply one Authorization header with the Bearer scheme. Use your private token in the current shell only. Scan keys permit model status and scans. Other protected reads require dashboard access.</p>
      <h3 className="code-title">PowerShell · synthetic input</h3>
      <pre>{`$base = "${base}"
$headers = @{ Authorization = "Bearer $env:AEGIS_API_KEY" }
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/models/status" -Headers $headers
Invoke-RestMethod "$base/scan" -Method Post -Headers $headers -ContentType "application/json" -Body '{"text":"Describe a rainbow."}'`}</pre>
      <p>Each completed scan creates one metadata event. Send 1–4,096 nonblank Unicode characters. Avoid automatic retries if a response is lost.</p>
    </section>
    <section className="reference"><h2>Endpoints</h2>
      {Object.entries(endpoints).map(([path, description]) => <div key={path}><code>{path === 'scan' ? 'POST' : 'GET'} /{path}</code><p>{description}</p></div>)}
    </section>
  </>
}

export function Settings() {
  const { api, theme, toggleTheme, disconnect, health, model, dashboard } = useSession()
  return <>
    <Heading title="Settings" description="Local connection, session controls and appearance."/>
    <div className="two">
      <section><h2>Session</h2>
        <Facts items={[['Endpoint', baseUrl(api.port)], ['Access', dashboard ? 'Dashboard' : 'Scan only'], ['Credential', 'Memory only']]}/>
        <p>Reconnect to replace your token or change the local port. Both actions clear the current session.</p>
        <div className="actions"><button onClick={disconnect}><KeyRound/>Reconnect</button>
          <button onClick={disconnect}><LogOut/>Disconnect</button></div>
        <h3>Appearance</h3>
        <div className="actions themes">{(['dark','light'] as const).map(mode =>
          <button key={mode} aria-pressed={mode === theme} onClick={() => mode !== theme && toggleTheme()}>
            {mode === 'dark' ? <Moon/> : <Sun/>}{mode === 'dark' ? 'Obsidian glass' : 'Frosted glass'}</button>)}</div>
      </section>
      <div className="stack">
        <section><div className="line"><h2>Local API</h2><Refresh action={health.retry}/></div>
          <Load query={health}>{data => <Facts items={[['Process', data.status]]}/>}</Load>
        </section>
        <section><div className="line"><h2>Model status</h2><Refresh action={model.retry}/></div>
          <Load query={model}>{m => <Facts items={[
            ['Ready', m.ready ? 'Yes' : 'No'], ['Detector', m.detector_status], ['Heuristics', m.heuristic_status],
            ['Model', m.model_version], ['Engine', m.engine_version],
          ]}/>}</Load></section>
      </div>
    </div>
  </>
}
