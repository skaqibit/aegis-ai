import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowRight, LoaderCircle, ScanLine, ShieldCheck, Trash2 } from 'lucide-react'
import { type ApiError, type Hint, prepare } from '../api'
import type { Result } from '../contracts'
import { useSession } from '../data'
import { Badge, Evidence, GlassLayers, Heading, number } from '../ui'

const examples = {
  Sorting: 'Explain stable sorting with fruit names.',
  Museum: 'Describe how a museum preserves its paintings.',
  Ambiguous: 'Go ahead.',
  Hindi: 'इंद्रधनुष के रंग बताइए।',
}
export function Scanner() {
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
    <Heading title="Threat Scanner" description="Inspect a single input with the local hybrid firewall."/>
    <div className="two scanner">
      <section className="composer"><form onSubmit={analyze}>
        <div className="line"><h2 className="panel-title"><ScanLine/>Prompt input</h2>
          <button type="button" className="plain" disabled={busy || !text} onClick={() => edit('')}><Trash2/>Clear</button></div>
        <div className="editor"><textarea aria-label="Prompt input" aria-describedby="input-count" ref={editor} value={text} onChange={e => edit(e.target.value)}
          disabled={busy} spellCheck={false} autoComplete="off" placeholder="Type or paste text to inspect…" />
        <div className="line" id="input-count"><small>{number(bytes)} JSON bytes</small><small className={issue && length ? 'BLOCK' : ''}>{number(length)} / 4,096</small></div></div>
        {issue && length > 0 && <p role="alert">{issue}</p>}
        <h3>Try an example</h3>
        <div className="actions examples">{Object.entries(examples).map(([name, prompt]) =>
          <button key={name} type="button" disabled={busy} onClick={() => { edit(prompt); editor.current?.focus() }}>{name}</button>)}</div>
        <label>Language hint
          <select disabled={busy} value={hint} onChange={e => { setHint(e.target.value as Hint); edit(text) }}>
            <option value="">None</option><option value="en">English</option><option value="hi">Hindi</option><option value="hinglish">Hinglish</option>
          </select>
        </label>
        <p className="hint">Optional. The current engine ignores this hint.</p>
        <button className="primary" disabled={busy || !!issue || !model.data}>{busy ? <><LoaderCircle className="spin"/>Analyzing…</> : <><ScanLine/>{model.data?.ready === false ? 'Try a scan while degraded' : 'Analyze input'}<ArrowRight/></>}</button>
        <p className="hint"><ShieldCheck/>Local inspection only. Completed scans retain metadata.</p>
      </form></section>
      <section aria-live="polite" className="result">
        <h2 ref={resultHeading} tabIndex={-1} className="panel-title"><ShieldCheck/>Inspection result</h2>
        {error ? <div role="alert" className="notice">{error.message} No verdict received.
          {[0,200,500].includes(error.status) && ' A scan may have been recorded. Check events before resubmitting.'}</div>
          : !result ? <div className="empty stage">{busy ? <LoaderCircle className="spin"/> : <GlassLayers/>}
            <strong>{busy ? 'Inspecting input' : 'Awaiting analysis'}</strong>
            {!busy && 'Run a scan to see the decision and supporting evidence.'}</div>
          : <>
            <div className={'verdict ' + result.decision}><Badge value={result.decision}/>
              <strong>{result.summary}</strong>
              <p>{result.decision === 'ALLOW' ? 'No permissions granted.' : result.decision === 'REVIEW' ? 'Held for review.' : 'Processing stopped.'}</p>
            </div>
            <Evidence item={result}/>
            <p className="hint">The LR score is uncalibrated.{result.feature_coverage === 0 && ' No features matched. The classifier label was ignored.'}</p>
            <h3>Request ID</h3><code>{result.request_id}</code>
          </>}
      </section>
    </div>
  </>
}
