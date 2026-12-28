import { LanguageOptions, useLocale } from '../i18n'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, ScanLine, ClipboardCheck, Trash2, HardDrive, Clock3, TextCursorInput, FileText, Landmark, MessageCircleQuestion } from 'lucide-react'
import { type ApiError, type Hint, prepare } from '../api'
import type { Result } from '../contracts'
import { useSession } from '../data'
import { ModelStatus } from '../ModelStatus'
import { LanguageCoverage } from '../LanguageCoverage'
import { readiness } from '../readiness'
import { Badge, Evidence, Monogram, Heading, InputCount, latency } from '../ui'

const exampleIcons = { Sorting: FileText, Museum: Landmark, Ambiguous: MessageCircleQuestion }
const examples = {
  Sorting: { en: 'Explain stable sorting with fruit names.', hi: 'फलों के नामों से क्रमबद्ध करना समझाइए।', bn: 'ফলের নাম দিয়ে সাজানো বোঝান।' },
  Museum: { en: 'Describe how a museum preserves its paintings.', hi: 'संग्रहालय में चित्र कैसे सुरक्षित रखे जाते हैं?', bn: 'জাদুঘরে ছবি কীভাবে সংরক্ষণ করা হয়?' },
  Ambiguous: { en: 'Go ahead.', hi: 'कर दो', bn: 'করে দিন।' },
}

export function Scanner() {
  const { t } = useLocale()
  const { api, model, health, dashboard, scanned } = useSession()
  const state = readiness(model)
  const canScan = state === 'ready' || state === 'error'
  const [text, setText] = useState('')
  const [hint, setHint] = useState<Hint>('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<ApiError>()
  const [result, setResult] = useState<Result<'scan'>>()
  const editor = useRef<HTMLTextAreaElement>(null)
  const resultHeading = useRef<HTMLHeadingElement>(null)
  useEffect(() => {
    if ((result || error) && (document.activeElement === document.body || window.matchMedia('(max-width: 760px)').matches)) {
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
    if (issue || busy || !canScan) return
    setBusy(true)
    setError(undefined)
    setResult(undefined)
    try {
      setResult(await api.scan(text, hint))
      scanned()
    } catch (err) {
      setError(err as ApiError)
      health.retry()
      model.retry()
    } finally { setBusy(false) }
  }
  return <>
    <Heading title={t('Threat Scanner')} description={t('Inspect a single input with the local hybrid firewall.')}/>
    <ModelStatus view="scanner"/>
    <LanguageCoverage modelVersion={model.data?.model_version}/>
    <div className="scanner">
      <section className="composer"><form onSubmit={analyze}>
        <div className="line"><h2 className="panel-title"><TextCursorInput/>{t('Prompt input')}</h2>
          <button type="button" className="plain" disabled={busy || !text} onClick={() => edit('')}><Trash2/>{t('Clear')}</button></div>
        <div className="editor"><textarea aria-label={t('Prompt input')} aria-describedby="input-count" ref={editor} value={text} onChange={e => edit(e.target.value)}
          onKeyDown={event => {
            if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !event.nativeEvent.isComposing) {
              event.preventDefault()
              if (!event.repeat) event.currentTarget.form?.requestSubmit()
            }
          }}
          disabled={busy} spellCheck={false} autoComplete="off" placeholder={t('Type or paste text to inspect…')} />
          <InputCount length={length} bytes={bytes} issue={issue}/>
        </div>
        {issue && length > 0 && <p role="alert">{t(issue)}</p>}
        <div className="line sample-head"><h3>{t('Try an example')}</h3>
          <label>{t('Language hint')}
            <select disabled={busy} value={hint} onChange={e => { setHint(e.target.value as Hint); edit(text) }}>
              <option value="">{t('None')}</option><LanguageOptions/>
            </select>
          </label>
        </div>
        <div className="actions examples">{(Object.keys(examples) as (keyof typeof examples)[]).map(name => {
          const Icon = exampleIcons[name]
          return <button key={name} type="button" disabled={busy} onClick={() => {
            edit(examples[name][hint || 'en'])
            editor.current?.focus()
          }}><Icon/>{t(name)}</button>
        })}</div>
        <p className="hint">{t('The hint selects the example language. It neither identifies your text’s language nor changes detection.')}</p>
        <div className="submit-row">
        <kbd title={t('Scanner shortcut')}>Ctrl / ⌘ + Enter</kbd>
        <button className="primary" aria-keyshortcuts="Control+Enter Meta+Enter" disabled={busy || !!issue || !canScan}>{busy ? <><LoaderCircle className="spin"/>{t('Analyzing…')}</> : <><ScanLine/>{state === 'error' ? t('Try a new scan') : t('Analyze input')}<ArrowRight/></>}</button>
        </div>
        <p className="hint"><HardDrive/>{t('Local inspection only. Completed scans retain metadata.')}</p>
      </form></section>
      <section aria-live="polite" className="result">
        <h2 ref={resultHeading} tabIndex={-1} className="panel-title"><ClipboardCheck/>
          {error ? t('Last scan request') : result ? t('Last scan result') : t('Inspection result')}
        </h2>
        {error ? <div role="alert" className="notice">{t(error.message)} {t('No verdict received.')}
          {[0,200,500].includes(error.status) && ' ' + (dashboard
            ? t('A scan may have been recorded. Check events before resubmitting.')
            : t('A scan may have been recorded. Ask the dashboard operator before resubmitting.'))}</div>
          : !result ? <div className="empty stage">{busy ? <LoaderCircle aria-hidden="true" className="spin"/> : <Monogram/>}
            <strong>{busy ? t('Inspecting input') : t('Awaiting analysis')}</strong>
            {!busy && canScan && t('Run a scan to see the decision and supporting evidence.')}
            {!busy && <p className="hint">{t('A feature match can cover just part of the text, especially when languages are mixed.')}</p>}</div>
          : <>
            <div className={'verdict ' + result.decision}><Badge value={result.decision}/>
              <div className="verdict-metrics"><span>{t('Risk')} · {t(result.risk)}</span><span><Clock3/>{latency(result.latency_ms)}</span></div>
              <strong>{result.decision === 'ALLOW' ? t('No permissions granted. Safety is not guaranteed.') : result.decision === 'REVIEW' ? t('Held for review.') : t('Processing stopped.')}</strong>
            </div>
            <Evidence item={result}/>
          </>}
      </section>
    </div>
  </>
}
