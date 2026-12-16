import { Info } from 'lucide-react'
import type { Classification } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Facts, Heading, latency, percent, Refresh } from '../ui'

type Timing = { p50_ms: number, p95_ms: number }
declare const __TIMINGS__: Record<'held_out' | 'synthetic', Timing> | null

function Population({ title, id, data, timing }: { title: string, id: string, data: Classification, timing?: Timing }) {
  const [[tn,fp],[fn,tp]] = data.confusion_matrix
  return <section className="population">
    <div className="line"><small className="accent">{id}</small><small>{data.rows} rows</small></div>
    <h2>{title}</h2>
    <div className="accuracy"><small>Accuracy</small><strong>{percent(data.accuracy)}</strong></div>
    <Facts items={[
      ['Precision', percent(data.precision)], ['Recall', percent(data.recall)],
      ['F1 score', data.f1.toFixed(3)], ['False-positive rate', percent(data.fpr)],
    ]}/>
    <h3>Confusion matrix</h3>
    <div className="matrix">{[['True negatives',tn],['False positives',fp],['False negatives',fn],['True positives',tp]].map(
      ([label,n]) => <div key={label}>{label}<strong>{n}</strong></div>)}</div>
    {timing && <><h3>Single-input inference</h3><Facts items={[
      ['Median', latency(timing.p50_ms)], ['P95', latency(timing.p95_ms)],
    ]}/></>}
  </section>
}

export function Laboratory() {
  const { api } = useSession()
  const query = useRead(api, 'models/metrics')
  return <>
    <Heading title="ML Laboratory" description="Frozen evaluation results by population. Live scans do not change these values."><Refresh action={query.retry}/></Heading>
    <Load query={query}>{({ model_version, cutoff, validation, publisher_held_out, synthetic, hybrid }) => <>
      <div className="notice"><Info/>Small samples limit generalization. Validation guided model selection. The classifier flagged every Hindi example in the multilingual synthetic set, including benign ones.</div>
      <div className="line lab"><h2>Logistic regression</h2><code>{model_version} · cutoff {cutoff.toFixed(2)}</code></div>
      <div className="three">
        <Population id="M03" title="Validation" data={validation}/>
        <Population id="M04" title="Publisher held-out" data={publisher_held_out} timing={__TIMINGS__?.held_out}/>
        <Population id="M04" title="Synthetic multilingual" data={synthetic} timing={__TIMINGS__?.synthetic}/>
      </div>
      <p className="hint">{__TIMINGS__ ? 'Historical M04 timings from the pinned evaluation_report.json at build time. These measure classifier inference only.' : 'Pinned historical inference timings unavailable.'}</p>
      <section className="hybrid">
        <div className="line"><h2>M05 · Hybrid firewall</h2><small>{hybrid.rows} separate inputs</small></div>
        <div className="two">
          <Facts items={[[ 'Allowed', <><Badge value="ALLOW"/> {hybrid.counts.ALLOW}</> ],
            ['Held', <><Badge value="REVIEW"/> {hybrid.counts.REVIEW}</>], ['Blocked', <><Badge value="BLOCK"/> {hybrid.counts.BLOCK}</>]]}/>
          <Facts items={[
            ['Review burden', percent(hybrid.review_burden)],
            ['Suspicious inputs allowed', hybrid.suspicious_allowed + ' / ' + hybrid.suspicious_rows],
            ['Denied operations blocked', hybrid.denied_blocked + ' / ' + hybrid.denied],
          ]}/>
        </div>
        <p>These developer-written cases include operation checks. REVIEW is a hold and does not count as a correct detection.</p>
      </section>
    </>}</Load>
  </>
}
