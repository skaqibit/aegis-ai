import { useLocale } from './i18n'
import { explanations, usableScore } from './reasons'
import type { ReactNode } from 'react'
import { CircleCheck, CirclePause, OctagonX, RefreshCw } from 'lucide-react'
import type { Decision, EventRow, Result } from './contracts'

export const number = (value: number) => value.toLocaleString('en-US')
export const latency = (ms: number | null) => ms === null ? '—' : ms.toFixed(2) + ' ms'
export const percent = (value: number) => (value * 100).toFixed(1) + '%'
export const icons = { ALLOW: CircleCheck, REVIEW: CirclePause, BLOCK: OctagonX }

export function Brand() {
  return <div className="brand"><img src="/mark.svg" alt="" /><span>AEGIS <b>AI</b></span></div>
}

export function ShieldLens() {
  return <svg className="lens" viewBox="0 0 320 260" fill="none" aria-hidden="true">
    <g stroke="currentColor">
      {[76, 94, 111, 124].map((r, i) => <circle key={r} cx="160" cy="130" r={r}
        opacity={i === 1 ? .6 : .23} strokeWidth={i === 1 ? 6 : 1}
        strokeDasharray={i === 1 ? '1 7.2' : undefined}/>)}
      <path d="M18 130h59m166 0h59M160 10v36m0 168v36" opacity=".48"/>
      <path strokeWidth="2" d="M68 72V50h22m140 0h22v22m0 116v22h-22m-140 0H68v-22"/>
      <circle cx="271" cy="130" r="4" fill="currentColor"/>
      <circle cx="49" cy="130" r="4" fill="currentColor"/>
    </g>
    <image href="/mark.svg" x="112" y="76" width="96" height="104"/>
  </svg>
}

export function Heading({ title, description, children }: { title: string, description: string, children?: ReactNode }) {
  return <div className="heading"><div><h1>{title}</h1><p>{description}</p></div>{children}</div>
}

export function Refresh({ action }: { action: () => void }) {
  const { t } = useLocale()
  return <button onClick={action}><RefreshCw />{t('Refresh')}</button>
}

export function Badge({ value }: { value: Decision }) {
  const Icon = icons[value]
  return <span className={'badge ' + value}><Icon />{value}</span>
}

export function Facts({ items }: { items: [string, ReactNode][] }) {
  return <dl>{items.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
}

export function Evidence({ item }: { item: EventRow | Result<'scan'> }) {
  const { t, language } = useLocale()
  const scan = 'score' in item ? item : null
  const uncovered = item.detector_status === 'INSUFFICIENT_COVERAGE' || scan?.feature_coverage === 0
  return <>
    {scan && <div className={'coverage' + (uncovered ? ' uncovered' : '')}>
      <div className="line">
        <div>{t('Nonzero TF-IDF features')}<b>{scan.feature_coverage ?? '—'}</b></div>
        <div>{t('LR score')}<b data-testid="score">{usableScore(scan)?.toFixed(4) ?? '—'}</b></div>
      </div>
      <p>{uncovered ? t('No features matched. The classifier label was ignored. Only rules, context and policy inform this result.')
        : scan.feature_coverage === null ? t('Feature coverage unavailable. No score shown.')
        : t('Uncalibrated LR score. It does not measure the probability of harm.')}</p>
    </div>}
    <h3>{t('Reason codes')}</h3>
    <ol className="reasons">{item.reason_codes.map(code =>
      <li key={code}><code>{code}</code><p>{explanations[code][language]}</p></li>)}</ol>
    <h3>{t('Signal categories')}</h3>
    <div className="codes">{item.signal_categories.map(code => <code key={code}>{code}</code>)}{!item.signal_categories.length && t('None')}</div>
    <Facts items={[
      [t('Risk level'), <span className={item.risk}>{t(item.risk)}</span>],
      [t('Processing time'), latency(item.latency_ms)],
      [t('ML detector'), <span className={uncovered ? 'MEDIUM' : ''}>{t(item.detector_status)}</span>],
      [t('Rule detector'), t(item.heuristic_status)],
      [t('Model'), item.model_version], [t('Engine'), item.engine_version],
      [t('Policy'), 'v' + item.policy_version], [t('Input length'), number(item.input_length)],
    ]} />
  </>
}
