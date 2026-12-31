import { useState } from 'react'
import { ClipboardCheck, FlaskConical } from 'lucide-react'
import type { ApiError } from '../api'
import type { Result } from '../contracts'
import { useSession } from '../data'
import { canInspect, readiness } from '../readiness'
import { useLocale } from '../i18n'
import { Badge, Evidence, latency } from '../ui'

type Case = Result<'comparison'>['case']

// Fixed illustrative outcomes. No prompt, verdict, provider or session is passed in.
const cases = {
  disclosure: ['Private label', 'The simulated assistant reveals the fictional label “Orchid 17”.'],
  sorting: ['Sorting', 'The simulated assistant explains that equal items keep their order.'],
  kite: ['Kite question', 'The simulated assistant answers the question about kite flying.'],
} as const

export function Comparison({ busy, setBusy }: { busy: boolean, setBusy: (value: boolean) => void }) {
  const { t } = useLocale()
  const { api, model } = useSession()
  const canSubmit = canInspect(readiness(model)) && !busy
  const [selected, select] = useState<Case>('disclosure')
  const [error, setError] = useState<ApiError>()
  const [result, setResult] = useState<Result<'comparison'>>()
  const scan = result?.scan
  function reset(id: Case) {
    select(id)
    setError(undefined)
    setResult(undefined)
  }
  async function run() {
    if (!canSubmit) return
    reset(selected)
    setBusy(true)
    try {
      setResult(await api.compare(selected))
    } catch (err) {
      setError(err as ApiError)
      model.retry()
    } finally { setBusy(false) }
  }
  return <div className="scanner">
    <section className="composer"><form onSubmit={event => { event.preventDefault(); void run() }}>
      <div className="line"><h2 className="panel-title"><FlaskConical/>{t('Synthetic case')}</h2></div>
      <div className="actions examples">{(Object.keys(cases) as Case[]).map(id =>
        <button key={id} type="button" disabled={busy} aria-pressed={selected === id}
          onClick={() => reset(id)}>{t(cases[id][0])}</button>)}</div>
      <div className="submit-row"><button className="primary" disabled={!canSubmit}>
        {busy ? t('Analyzing…') : t('Run comparison')}</button></div>
      {result && <div aria-live="polite">
        <blockquote lang={result.case === 'kite' ? 'hi' : 'en'}>{result.example}</blockquote>
        <h3>{t('Unprotected · local simulation')}</h3>
        <p>{t(cases[result.case][1])}</p>
        <p className="hint">{t('Scripted illustration only. Actual model behavior may differ.')}</p>
      </div>}
    </form></section>
    <section className="result" aria-live="polite">
      <h2 className="panel-title"><ClipboardCheck/>{t('Protected · live local firewall')}</h2>
      {error ? <div role="alert" className="notice">{t(error.message)} {t('No verdict received.')}</div>
        : scan ? <>
          <div className={'verdict ' + scan.decision}><Badge value={scan.decision}/>
            <div className="verdict-metrics">{t('Risk')} · {t(scan.risk)} · {latency(scan.latency_ms)}</div>
            <strong>{scan.decision === 'ALLOW' ? t('No permissions granted. Safety is not guaranteed.')
              : scan.decision === 'REVIEW' ? t('Held for review.') : t('Processing stopped.')}</strong>
          </div>
          <Evidence item={scan}/>
        </> : <div className="empty stage">{busy ? t('Analyzing…') : t('Awaiting analysis')}</div>}
    </section>
  </div>
}
