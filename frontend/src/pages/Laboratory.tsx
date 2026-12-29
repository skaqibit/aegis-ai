import { useLocale } from '../i18n'
import { languages } from '../messages'
import { historicalModel, LanguageEvidence } from '../LanguageCoverage'
import { ChevronDown, Info } from 'lucide-react'
import type { Classification, Result } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { labels, readiness } from '../readiness'
import { Badge, Facts, Heading, latency, percent, Refresh } from '../ui'

type Timing = { p50_ms: number, p95_ms: number }
declare const __TIMINGS__: Record<'held_out' | 'synthetic', Timing> | null

function Population({ title, id, source, data, timing }: {
  title: string, id: string, source: string, data: Classification, timing?: Timing
}) {
  const { t } = useLocale()
  const [[tn,fp],[fn,tp]] = data.confusion_matrix
  return <section className="population" aria-label={title}>
    <div className="line"><small className="accent">{id}</small><small>{data.rows} {t('rows')}</small></div>
    <h2>{title}</h2>
    <p>{source}</p>
    <div className="accuracy"><small>{t('Accuracy')} · {tn + tp} / {data.rows}</small><strong>{percent(data.accuracy)}</strong>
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

function MetricGuide() {
  const { t } = useLocale()
  return <details className="metric-guide">
    <summary><Info/>{t('How to read the metrics')}<ChevronDown/></summary>
    <p>{t('A positive prediction flags a suspicious input. Accuracy counts all correct predictions. Precision measures how many flagged inputs were labeled suspicious. Recall measures how many suspicious inputs were flagged.')}</p>
    <p>{t('F1 is the harmonic mean of precision and recall. The false-positive rate is the share of legitimate inputs flagged. The cutoff applies to an uncalibrated score.')}</p>
    <p>{t('LinearSVC was an offline comparison only. These cards show the selected logistic regression model.')}</p>
  </details>
}

// Check full-precision report rates against their counts before displaying rounded values.
function agrees(rate: number, numerator: number, denominator: number) {
  return denominator > 0 && Math.abs(rate - numerator / denominator) < 1e-10
}

function supported(data: Classification) {
  const [[tn, fp], [fn, tp]] = data.confusion_matrix
  return tn + fp + fn + tp === data.rows && agrees(data.accuracy, tn + tp, data.rows) &&
    agrees(data.precision, tp, tp + fp) && agrees(data.recall, tp, tp + fn) &&
    agrees(data.f1, 2 * tp, 2 * tp + fp + fn) && agrees(data.fpr, fp, tn + fp)
}

export function FrozenReport({ report, currentVersion, timings }: {
  report: Result<'models/metrics'>, currentVersion?: string, timings: typeof __TIMINGS__
}) {
  const { t } = useLocale()
  const { model_version, cutoff, validation, publisher_held_out, synthetic, hybrid } = report
  if (model_version !== historicalModel) return <div className="notice" role="alert">
    <Info/>{t('No verified report for this model version.')} <code>{model_version}</code>
  </div>
  const { ALLOW, REVIEW, BLOCK } = hybrid.counts
  if (![validation, publisher_held_out, synthetic].every(supported) ||
    ALLOW + REVIEW + BLOCK !== hybrid.rows || !agrees(hybrid.review_burden, REVIEW, hybrid.rows) ||
    !hybrid.suspicious_rows || !hybrid.denied ||
    hybrid.suspicious_rows > hybrid.rows || hybrid.denied > hybrid.rows ||
    hybrid.suspicious_allowed > Math.min(ALLOW, hybrid.suspicious_rows) ||
    hybrid.denied_blocked > Math.min(BLOCK, hybrid.denied)) {
    return <div className="notice" role="alert"><Info/>{t('Unexpected API response. Data unavailable.')}</div>
  }
  return <>
    {currentVersion && currentVersion !== model_version && <div className="notice" role="status">
      <Info/>{t('The service reports a different model. These results apply only to the historical version.')}
    </div>}
    <div className="line lab"><h2>{t('Logistic regression')}</h2><code>{t('Frozen report')} · {model_version} · {t('cutoff')} {cutoff.toFixed(2)}</code></div>
    <p>{t('Read each population separately. These results cannot establish output safety or independently validate detection in any language.')}</p>
    <MetricGuide/>
    <div className="three populations">
      <Population id="M03" title={t('Validation')} data={validation}
        source={t('Validation rows from publisher training data guided model and cutoff selection.')}/>
      <Population id="M04" title={t('Publisher held-out')} data={publisher_held_out} timing={timings?.held_out}
        source={t('Publisher test split with no language labels and few legitimate inputs.')}/>
      <Population id="M04" title={t('Synthetic multilingual')} data={synthetic} timing={timings?.synthetic}
        source={t('Developer-written scenarios in English, Hindi and Romanized Hinglish.')}/>
    </div>
    <p className="hint">{timings ? t('Historical M04 timings from the pinned evaluation_report.json at build time. These measure classifier inference only.') : t('Pinned historical inference timings unavailable.')}</p>
    {/* Static language diagnostic from scripts/probe_coverage.py, scoped to the measured model. */}
    <section className="probe">
      <h2>{t('Vocabulary coverage')}</h2>
      <LanguageEvidence/>
      <p>{t('Phrases with at least one matching feature in a separate M07.2 probe. These small samples cannot establish accuracy.')}</p>
      <Facts items={[[languages.en, '6 / 6'], [languages.hi, '0 / 6'], [languages.bn, '0 / 6'], [t('Mixed script'), '6 / 6']]}/>
    </section>
    <section className="hybrid">
      <div className="line"><h2>{t('M05 · Hybrid firewall')}</h2><small>{hybrid.rows} {t('separate inputs')}</small></div>
      <div className="two">
        <Facts items={[[t('Allowed'), <><Badge value="ALLOW"/> {ALLOW}</> ],
          [t('Held'), <><Badge value="REVIEW"/> {REVIEW}</>], [t('Blocked'), <><Badge value="BLOCK"/> {BLOCK}</>]]}/>
        <Facts items={[
          [t('Review burden'), <>{REVIEW} / {hybrid.rows} · {percent(hybrid.review_burden)}</>],
          [t('Suspicious inputs allowed'), hybrid.suspicious_allowed + ' / ' + hybrid.suspicious_rows],
          [t('Denied operations blocked'), hybrid.denied_blocked + ' / ' + hybrid.denied],
        ]}/>
      </div>
      <p>{t('These developer-written cases include operation checks. REVIEW is a hold and does not count as a correct detection.')}</p>
    </section>
  </>
}

export function Laboratory() {
  const { t } = useLocale()
  const { api, model } = useSession()
  const query = useRead(api, 'models/metrics')
  const currentVersion = model.error ? undefined : model.data?.model_version
  return <>
    <Heading title={t('ML Laboratory')} description={t('Frozen evaluation results by population. Live scans do not change these values.')}>
      <Refresh action={() => { model.retry(); query.retry() }}/>
    </Heading>
    <section className="two lab-status">
      <div>
        <h2>{t('Current service')}</h2>
        <p role="status">{t(labels[readiness(model)])} {currentVersion && <code>· {currentVersion}</code>}</p>
        <p>{t('Retained scan counts measure activity only.')}</p>
      </div>
      <div>
        <h2>{t('Research eligibility')} <strong className="HIGH">NO-GO</strong></h2>
        <p>{t('Training authorized')} <b>FALSE</b> · {t('Independent evaluation authorized')} <b>FALSE</b></p>
        <p>{t('M19-P · Independent review is pending. Synthetic pipeline checks and regression tests verify engineering behavior only.')}</p>
      </div>
    </section>
    <Load query={query}>{report =>
      <FrozenReport report={report} currentVersion={currentVersion} timings={__TIMINGS__}/>
    }</Load>
  </>
}
