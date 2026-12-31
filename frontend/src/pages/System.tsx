import { LanguagePicker, useLocale } from '../i18n'
import type { Message } from '../messages'
import { KeyRound, LogOut, Moon, Sun, BookOpen, SlidersHorizontal, Code2, Server, Laptop, Cpu } from 'lucide-react'
import { baseUrl } from '../api'
import type { Route } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Facts, Heading, Refresh } from '../ui'
import { ModelStatus } from '../ModelStatus'

export function Policy() {
  const { t } = useLocale()
  const { api } = useSession()
  const query = useRead(api, 'policies')
  return <>
    <Heading title={t('Policy Center')} description={t('Read-only policy enforced by the local backend.')}><Refresh action={query.retry}/></Heading>
    <div className="two policy">
      <section><h2 className="panel-title"><SlidersHorizontal/>{t('Active policy')}</h2><Load query={query}>{p => <Facts items={[
        [t('Identifier'), p.policy_id], [t('Version'), 'v' + p.policy_version],
        [t('Default decision'), <Badge value={p.default_decision}/>], [t('Detector failure'), <Badge value={p.failure_decision}/>],
        [t('Execution'), p.execution_enabled ? t('Enabled') : t('Disabled')],
      ]}/>}</Load>
        <p>{t('Detector failure is an internal rule. The API withholds the verdict on a detector error.')}</p></section>
      <section><h2 className="panel-title"><BookOpen/>{t('Decision guide')}</h2>
        <div className="guide"><Badge value="ALLOW"/><p>{t('Content may continue within existing permissions. This grants no rights.')}</p>
          <Badge value="REVIEW"/><p>{t('Hold the input for review. The API cannot approve it.')}</p>
          <Badge value="BLOCK"/><p>{t('Stop processing. The client cannot override this decision.')}</p></div>
      </section>
    </div>
  </>
}

const endpoints: Record<Route, Message> = {
  health: 'Public liveness. Returns status only.',
  'models/status': 'Model readiness, detector and heuristic status, and versions.',
  'gemini/status': 'Check local Gemini configuration without contacting Google.',
  comparison: 'Inspect a fixed synthetic case without Gemini or event storage.',
  generate: 'Dashboard only. Inspect locally or request generation with explicit consent.',
  scan: 'Send text and an optional language_hint. Returns the decision, risk, summary, ordered codes, feature count, score and engine latency.',
  events: 'Pass limit (1–100) and the previous next_cursor as cursor. A null cursor ends the list.',
  analytics: 'Retained totals, decision, risk and detector counts, engine latency and recent events.',
  'models/metrics': 'Offline validation, held-out, synthetic and hybrid results.',
  policies: 'Policy ID, version, default and failure decisions and execution flag.',
}
export function Developer() {
  const { t } = useLocale()
  const { api } = useSession()
  const base = baseUrl(api.port)
  return <>
    <Heading title={t('Developer Hub')} description={t('Local REST API · v1')}/>
    <div className="developer"><section><h2 className="panel-title"><KeyRound/>{t('Authentication')}</h2>
      <p>{t('Supply one Authorization header with the Bearer scheme. Use your private token in the current shell only. Scan keys permit model status and scans. Other protected reads require dashboard access.')}</p>
      {api.managed ? <p>{t('The launcher disables Swagger. Use launcher approval for this tab. Only API clients use the temporary key revealed by R. Never paste it into the console.')}</p> : <>
      <p>{t('Standalone API clients use the configured bearer. Swagger is available only when the backend runs in development mode.')}</p>
      <h3 className="code-title">{t('PowerShell · synthetic input')}</h3>
      <pre>{`$base = "${base}"
$headers = @{ Authorization = "Bearer $env:AEGIS_API_KEY" }
Invoke-RestMethod "$base/health"
Invoke-RestMethod "$base/models/status" -Headers $headers
Invoke-RestMethod "$base/scan" -Method Post -Headers $headers -ContentType "application/json" -Body '{"text":"Describe a rainbow."}'`}</pre>
      </>}
      <p>{t('Each completed scan creates one metadata event. Send nonblank text of 1–4,096 Unicode code points. Avoid automatic retries if a response is lost.')}</p>
      <h3>{t('Language and detection')}</h3>
      <p>{t('The interface language changes the display only. It does not identify the input language or change the classifier.')}</p>
      <p>{t('Mixed Unicode text needs no language_hint. Optional values en, hi and bn are unverified and do not affect detection or policy. The legacy hinglish value is treated as null.')}</p>
      <p>{t('Accepting text does not establish detection quality. Detection has not been independently validated for any language.')}</p>
    </section>
    <section className="reference"><h2 className="panel-title"><Code2/>{t('Endpoints')}</h2>
      {Object.entries(endpoints).map(([path, description]) => <div key={path}><code>{['scan','generate','comparison'].includes(path) ? 'POST' : 'GET'} /{path}</code><p>{t(description)}</p></div>)}
    </section></div>
  </>
}

export function Settings() {
  const { t } = useLocale()
  const { api, theme, toggleTheme, disconnect, health, model, dashboard, remaining } = useSession()
  return <>
    <Heading title={t('Settings')} description={t('Local connection, session controls and appearance.')}/>
    <div className="two settings">
      <section><h2 className="panel-title"><Laptop/>{t('Session')}</h2>
        <Facts items={[[t('Endpoint'), baseUrl(api.port)], [t('Access'), dashboard ? t('Dashboard') : t('Scan only')], [t('Credential'), t('Memory only')]]}/>
        {api.managed ? <>
          <p>{t('Server session')} · {t('Minutes remaining')} {Math.ceil((remaining ?? 0) / 60)}</p>
          <div className="actions"><button onClick={disconnect}><LogOut/>{t('Sign out')}</button></div>
        </> : <>
          <p>{t('Reconnect to replace your token or change the local port. Both actions clear the current session.')}</p>
          <div className="actions"><button onClick={disconnect}><KeyRound/>{t('Reconnect')}</button>
            <button onClick={disconnect}><LogOut/>{t('Disconnect')}</button></div>
        </>}
        <h3>{t('Interface language')}</h3><LanguagePicker/>
        <p>{t('The interface language changes the display only. It does not identify the input language or change the classifier.')}</p>
        <h3>{t('Appearance')}</h3>
        <div className="actions themes">{(['dark','light'] as const).map(mode =>
          <button key={mode} aria-pressed={mode === theme} onClick={() => mode !== theme && toggleTheme()}>
            <i className={'swatch ' + mode} aria-hidden="true"/>{mode === 'dark' ? <Moon/> : <Sun/>}{mode === 'dark' ? t('Smoked glass') : t('Frosted glass')}</button>)}</div>
      </section>
      <div className="stack">
        <section><div className="line"><h2 className="panel-title"><Server/>{t('Local API')}</h2><Refresh action={health.retry}/></div>
          <Load query={health}>{data => <Facts items={[[t('Process'), data.status]]}/>}</Load>
        </section>
        <section><div className="line"><h2 className="panel-title"><Cpu/>{t('Model status')}</h2><Refresh action={model.retry}/></div>
          <ModelStatus view="panel"/></section>
      </div>
    </div>
  </>
}
