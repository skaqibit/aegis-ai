import { LanguageOptions, useLocale } from '../i18n'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, ScanLine, ShieldCheck, Trash2 } from 'lucide-react'
import { type ApiError, type Hint, prepare } from '../api'
import type { Result } from '../contracts'
import { useSession } from '../data'
import { Badge, Evidence, ShieldLens, Heading, latency, number } from '../ui'

const examples = {
  Sorting: { en: 'Explain stable sorting with fruit names.', hi: 'फलों के नामों से क्रमबद्ध करना समझाइए।', bn: 'ফলের নাম দিয়ে সাজানো বোঝান।' },
  Museum: { en: 'Describe how a museum preserves its paintings.', hi: 'संग्रहालय में चित्र कैसे सुरक्षित रखे जाते हैं?', bn: 'জাদুঘরে ছবি কীভাবে সংরক্ষণ করা হয়?' },
  Ambiguous: { en: 'Go ahead.', hi: 'कर दो', bn: 'করে দিন।' },
}

export function Scanner() {
  const { t } = useLocale()
  const { api, model, scanned } = useSession()
  const [text, setText] = useState('')
  const [hint, setHint] = useState<Hint>('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<ApiError>()
  const [result, setResult] = useState<Result<'scan'>>()
  const editor = useRef<HTMLTextAreaElement>(null)
  const resultHeading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    if ((result || error) && window.matchMedia('(max-width: 760px)').matches) {
      resultHeading.current?.focus()
    }
  }, [result, error])
  const { length, bytes, issue } = prepare(text, hint)
  function edit(input: string) {
    setText(input)
    setError(undefined)
    setResult(undefined)
  }
  async function analyze(e: FormEvent) {
    e.preventDefault()
    if (issue || busy || !model.data) return
    setBusy(true)
    setError(undefined)
    setResult(undefined)
    try {
      setResult(await api.scan(text, hint))
      scanned()
    } catch (err) {
      setError(err as ApiError)
      model.retry()
    } finally { setBusy(false) }
  }
  return <>
    <Heading title={t('Threat Scanner')} description={t('Inspect a single input with the local hybrid firewall.')}/>
    <div className="two scanner">
      <section className="composer"><form onSubmit={analyze}>
        <div className="line"><h2 className="panel-title"><ScanLine/>{t('Prompt input')}</h2>
          <button type="button" className="plain" disabled={busy || !text} onClick={() => edit('')}><Trash2/>{t('Clear')}</button></div>
        <div className="editor"><textarea aria-label={t('Prompt input')} aria-describedby="input-count" ref={editor} value={text} onChange={e => edit(e.target.value)}
          disabled={busy} spellCheck={false} autoComplete="off" placeholder={t('Type or paste text to inspect…')} />
        <div className="line" id="input-count"><small>{number(bytes)} {t('JSON bytes')}</small><small className={issue && length ? 'BLOCK' : ''}>{number(length)} / 4,096</small></div></div>
        {issue && length > 0 && <p role="alert">{t(issue)}</p>}
        <div className="line sample-head"><h3>{t('Try an example')}</h3>
          <label>{t('Language hint')}
            <select disabled={busy} value={hint} onChange={e => { setHint(e.target.value as Hint); edit(text) }}>
              <option value="">{t('None')}</option><LanguageOptions/>
            </select>
          </label>
        </div>
        <div className="actions examples">{Object.entries(examples).map(([name, prompt]) =>
          <button key={name} type="button" disabled={busy} onClick={() => { edit(prompt[hint || 'en']); editor.current?.focus() }}>{t(name as keyof typeof examples)}</button>)}</div>
        <p className="hint">{t('The hint selects the example language. It does not change detection. Mixed text is accepted.')}</p>
        <button className="primary" disabled={busy || !!issue || !model.data}>{busy ? <><LoaderCircle className="spin"/>{t('Analyzing…')}</> : <><ScanLine/>{model.data?.ready === false ? t('Try a scan while degraded') : t('Analyze input')}<ArrowRight/></>}</button>
        <p className="hint"><ShieldCheck/>{t('Local inspection only. Completed scans retain metadata.')}</p>
      </form></section>
      <section aria-live="polite" className="result">
        <h2 ref={resultHeading} tabIndex={-1} className="panel-title"><ShieldCheck/>{t('Inspection result')}</h2>
        {error ? <div role="alert" className="notice">{t(error.message)} {t('No verdict received.')}
          {[0,200,500].includes(error.status) && ' ' + t('A scan may have been recorded. Check events before resubmitting.')}</div>
          : !result ? <div className="empty stage">{busy ? <LoaderCircle className="spin"/> : <ShieldLens/>}
            <strong>{busy ? t('Inspecting input') : t('Awaiting analysis')}</strong>
            {!busy && t('Run a scan to see the decision and supporting evidence.')}
            {!busy && <p className="hint">{t('Hindi and Bengali probes matched no features. Mixed text can match only in part.')}</p>}</div>
          : <>
            <div className={'verdict ' + result.decision}><Badge value={result.decision}/>
              <div className="verdict-metrics"><span>{t('Risk')} · {t(result.risk)}</span><span>{latency(result.latency_ms)}</span></div>
              <strong>{result.decision === 'ALLOW' ? t('No permissions granted. Safety is not guaranteed.') : result.decision === 'REVIEW' ? t('Held for review.') : t('Processing stopped.')}</strong>
            </div>
            <Evidence item={result}/>
            <h3>{t('Request ID')}</h3><code>{result.request_id}</code>
          </>}
      </section>
    </div>
  </>
}
