import { useLocale } from '../i18n'
import { languages } from '../messages'
import { historicalModel, LanguageEvidence } from '../LanguageCoverage'
import { Info } from 'lucide-react'
import type { Classification } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Facts, Heading, latency, percent, Refresh } from '../ui'

type Timing = { p50_ms: number, p95_ms: number }
declare const __TIMINGS__: Record<'held_out' | 'synthetic', Timing> | null

function Population({ title, id, data, timing }: { title: string, id: string, data: Classification, timing?: Timing }) {
  const { t } = useLocale()
  const [[tn,fp],[fn,tp]] = data.confusion_matrix
  return <section className="population">
    <div className="line"><small className="accent">{id}</small><small>{data.rows} {t('rows')}</small></div>
    <h2>{title}</h2>
    <div className="accuracy"><small>{t('Accuracy')}</small><strong>{percent(data.accuracy)}</strong>
      <div className="track" aria-hidden="true"><div style={{width: data.accuracy * 100 + '%'}}/></div>
    </div>
    <Facts items={[
      [t('Precision'), percent(data.precision)], [t('Recall'), percent(data.recall)],
      [t('F1 score'), data.f1.toFixed(3)], [t('False-positive rate'), percent(data.fpr)],
    ]}/>
    <h3>{t('Confusion matrix')}</h3>
    <div className="matrix">{[[t('True negatives'),tn],[t('False positives'),fp],[t('False negatives'),fn],[t('True positives'),tp]].map(
      ([label,n]) => <div key={label}>{label}<strong>{n}</strong></div>)}</div>
    {timing && <><h3>{t('Single-input inference')}</h3><Facts items={[
      [t('Median'), latency(timing.p50_ms)], ['P95', latency(timing.p95_ms)],
    ]}/></>}
  </section>
}

export function Laboratory() {
  const { t } = useLocale()
  const { api } = useSession()
  const query = useRead(api, 'models/metrics')
  return <>
    <Heading title={t('ML Laboratory')} description={t('Frozen evaluation results by population. Live scans do not change these values.')}><Refresh action={query.retry}/></Heading>
    <Load query={query}>{({ model_version, cutoff, validation, publisher_held_out, synthetic, hybrid }) => <>
      <div className="notice"><Info/>{t('M03 validation guided model selection. The M04 publisher data has no language labels. These historical results do not independently validate detection in any language.')}</div>
      <div className="line lab"><h2>{t('Logistic regression')}</h2><code>{model_version} · {t('cutoff')} {cutoff.toFixed(2)}</code></div>
      <div className="three populations">
        <Population id="M03" title={t('Validation')} data={validation}/>
        <Population id="M04" title={t('Publisher held-out')} data={publisher_held_out} timing={__TIMINGS__?.held_out}/>
        <Population id="M04" title={t('Synthetic multilingual')} data={synthetic} timing={__TIMINGS__?.synthetic}/>
      </div>
      <p className="hint">{__TIMINGS__ ? t('Historical M04 timings from the pinned evaluation_report.json at build time. These measure classifier inference only.') : t('Pinned historical inference timings unavailable.')}</p>
      {/* Static language diagnostic from scripts/probe_coverage.py, scoped to the measured model. */}
      {model_version === historicalModel && <section className="probe">
        <h2>{t('Vocabulary coverage')}</h2>
        <LanguageEvidence/>
        <p>{t('Phrases with at least one matching feature in a separate M07.2 probe. These small samples cannot establish accuracy.')}</p>
        <Facts items={[[languages.en, '6 / 6'], [languages.hi, '0 / 6'], [languages.bn, '0 / 6'], [t('Mixed script'), '6 / 6']]}/>
      </section>}
      <section className="hybrid">
        <div className="line"><h2>{t('M05 · Hybrid firewall')}</h2><small>{hybrid.rows} {t('separate inputs')}</small></div>
        <div className="two">
          <Facts items={[[t('Allowed'), <><Badge value="ALLOW"/> {hybrid.counts.ALLOW}</> ],
            [t('Held'), <><Badge value="REVIEW"/> {hybrid.counts.REVIEW}</>], [t('Blocked'), <><Badge value="BLOCK"/> {hybrid.counts.BLOCK}</>]]}/>
          <Facts items={[
            [t('Review burden'), percent(hybrid.review_burden)],
            [t('Suspicious inputs allowed'), hybrid.suspicious_allowed + ' / ' + hybrid.suspicious_rows],
            [t('Denied operations blocked'), hybrid.denied_blocked + ' / ' + hybrid.denied],
          ]}/>
        </div>
        <p>{t('These developer-written cases include operation checks. REVIEW is a hold and does not count as a correct detection.')}</p>
      </section>
    </>}</Load>
  </>
}
