import { useState, type FormEvent } from 'react'
import { ClipboardCheck, MessagesSquare, Trash2 } from 'lucide-react'
import { prepareGeneration, type ApiError } from '../api'
import type { Result } from '../contracts'
import { useRead, useSession } from '../data'
import { useLocale } from '../i18n'
import { LanguageCoverage } from '../LanguageCoverage'
import { Comparison } from './Comparison'
import { canInspect, readiness } from '../readiness'
import { Badge, Evidence, Heading, InputCount, latency } from '../ui'

const labels = {
  CONFIGURED: 'Configured locally · availability checked on submission',
  DISABLED: 'Gemini offline · disabled on the server',
  MISSING_KEY: 'Gemini offline · missing server key',
  MISSING_MODEL: 'Gemini offline · check the model ID',
  SDK_MISSING: 'Gemini offline · SDK missing',
  SKIPPED: 'Skipped by firewall',
  NO_CONSENT: 'Local only · no consent',
  SENSITIVE: 'Skipped · possible sensitive data',
  MODEL_UNAVAILABLE: 'Model unavailable',
  RATE_LIMIT: 'Rate limit reached',
  TIMEOUT: 'Provider timed out',
  FAILED: 'Provider request failed',
  COMPLETED: 'Provider replied',
  RELEASED: 'Output released',
  WITHHELD: 'Output withheld by inspection',
  NOT_RUN: 'No output inspected',
} as const

export function Playground() {
  const { t } = useLocale()
  const { model } = useSession()
  const [compare, setCompare] = useState(false)
  const [busy, setBusy] = useState(false)
  return <>
    <Heading title={t('Security Playground')} description={compare
      ? t('Fixed synthetic examples only. No Gemini requests or saved events.')
      : t('Local firewall first. Only ALLOW can reach Gemini. Completed scans retain metadata.')}/>
    <div className="actions playground-mode">
      <button disabled={busy} aria-pressed={!compare} onClick={() => setCompare(false)}>{t('Protected prompt')}</button>
      <button disabled={busy} aria-pressed={compare} onClick={() => setCompare(true)}>{t('Compare safeguards')}</button>
    </div>
    <LanguageCoverage modelVersion={model.data?.model_version}/>
    {compare ? <Comparison busy={busy} setBusy={setBusy}/> : <ProtectedPrompt busy={busy} setBusy={setBusy}/>}
  </>
}

function ProtectedPrompt({ busy, setBusy }: { busy: boolean, setBusy: (value: boolean) => void }) {
  const { t } = useLocale()
  const { api, scanned, model } = useSession()
  const status = useRead(api, 'gemini/status')
  const [text, setText] = useState('')
  const [consent, setConsent] = useState(false)
  const [error, setError] = useState<ApiError>()
  const [result, setResult] = useState<Result<'generate'>>()
  const ready = status.data?.state === 'CONFIGURED'
  const sendConsent = ready && consent
  const canSubmit = canInspect(readiness(model)) && !busy
  const { length, bytes, issue } = prepareGeneration(text, sendConsent)
  const scan = result?.scan

  function edit(value: string) {
    setText(value)
    setConsent(false)
    setResult(undefined)
    setError(undefined)
  }
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (issue || !canSubmit) return
    setBusy(true)
    edit(text)
    try {
      setResult(await api.generate(text, sendConsent))
      scanned()
    } catch (err) {
      setError(err as ApiError)
      model.retry()
    } finally { setBusy(false) }
  }

  return <div className="scanner">
      <section className="composer"><form onSubmit={submit}>
        <div className="line"><h2 className="panel-title"><MessagesSquare/>{t('Prompt input')}</h2>
          <button type="button" className="plain" disabled={busy || !text} onClick={() => edit('')}><Trash2/>{t('Clear')}</button></div>
        <div className="editor"><textarea aria-label={t('Prompt input')} aria-describedby="input-count" disabled={busy} value={text}
          onChange={e => edit(e.target.value)} placeholder={t('Type or paste text to inspect…')}
          spellCheck={false} autoComplete="off" />
          <InputCount length={length} bytes={bytes} issue={issue}/>
        </div>
        {issue && length > 0 && <p role="alert">{t(issue)}</p>}
        <p role="status">{status.data ? t(labels[status.data.state]) : status.error ? t(status.error.message) : t('Loading data')}</p>
        {status.error && <button type="button" onClick={status.retry}>{t('Retry')}</button>}
        <label className="consent"><input type="checkbox" disabled={!ready || busy || !!issue}
          checked={sendConsent} onChange={e => setConsent(e.target.checked)}/>
          {t('Send this prompt once to Google Gemini if allowed. Charges may apply. Exclude secrets and personal data.')}</label>
        <div className="submit-row"><button className="primary" disabled={!!issue || !canSubmit}>
          {busy ? t('Analyzing…') : sendConsent ? t('Generate with Gemini') : t('Inspect locally')}
        </button></div>
      </form></section>
      <section className="result" aria-live="polite">
        <h2 className="panel-title"><ClipboardCheck/>{t('Inspection result')}</h2>
        {error ? <div className="notice" role="alert">{t(error.message)} {t('Submission status uncertain. Check before retrying.')}</div>
          : result && scan ? <>
            <div className={'verdict ' + scan.decision}><Badge value={scan.decision}/>
              <div className="verdict-metrics">{t('Risk')} · {t(scan.risk)} · {latency(scan.latency_ms)}</div>
              <strong>{scan.decision === 'ALLOW' ? t('No permissions granted. Safety is not guaranteed.')
                : scan.decision === 'REVIEW' ? t('Held for review.') : t('Processing stopped.')}</strong>
            </div>
            <p>Gemini · {t(labels[result.provider])} · {latency(result.provider_ms)}<br/>
              {t(labels[result.output])} · {latency(result.output_ms)}</p>
            {result.provider === 'TIMEOUT' && <p role="alert">{t('Submission status uncertain. Check before retrying.')}</p>}
            {result.response !== null && <><strong>{t('Untrusted generated text')}</strong>
              <pre className="generated" dir="auto">{result.response}</pre></>}
            <Evidence item={scan}/>
          </> : <div className="empty stage">{busy ? t('Analyzing…') : t('Awaiting analysis')}</div>}
      </section>
    </div>
}
