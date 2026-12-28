import { useLocale } from './i18n'
import { explanations, usableScore } from './reasons'
import { useId, type ReactNode } from 'react'
import { CircleCheck, CirclePause, OctagonX, RefreshCw, ChevronDown, Braces, Cpu, ListChecks } from 'lucide-react'
import type { Decision, EventRow, Result } from './contracts'

export const number = (value: number) => value.toLocaleString('en-US')
export const latency = (ms: number | null) => ms === null ? '—' : ms.toFixed(2) + ' ms'
export const percent = (value: number) => (value * 100).toFixed(1) + '%'
export const icons = { ALLOW: CircleCheck, REVIEW: CirclePause, BLOCK: OctagonX }

export function Brand() {
  return <div className="brand" role="img" aria-label="AEGIS AI">
    <i className="mark" aria-hidden="true"/><span aria-hidden="true"/>
  </div>
}

// Repeated outlines form a shallow, offset relief of the same monogram.
export function Monogram({ large = false }: { large?: boolean }) {
  const id = useId()
  const count = large ? 17 : 6
  return <svg className="lens" viewBox="-7 -4 67 58" fill="none" aria-hidden="true">
    <defs>
      <path id={id} d="M0 43 18 5H30L48 43H36L32 34 24 41 16 34 12 43Z"/>
      <clipPath id={id + '-cut'}>
        <path clipRule="evenodd" d="M-7-4H60V54H-7ZM17 24 19 30 24 34 29 30 31 24Z"/>
      </clipPath>
    </defs>
    <g clipPath={'url(#' + id + '-cut)'}>
      {Array.from({ length: count }, (_, i) => {
        const depth = (count - i) / count
        return <use key={i} href={'#' + id}
          transform={`translate(${depth * (large ? 10 : 5)} ${depth * (large ? 8 : 4)})`}
          stroke="currentColor" strokeWidth={large ? .14 : .32} opacity={.18 + .56 * (1-depth)}/>
      })}
    </g>
    <path fill="currentColor" fillRule="evenodd" d="M0 43 18 5H30L48 43H36L32 34 24 41 16 34 12 43ZM17 24 19 30 24 34 29 30 31 24Z"/>
  </svg>
}

export function Heading({ title, description, children }: { title: string, description: string, children?: ReactNode }) {
  return <div className="heading"><div><h1>{title}</h1><p>{description}</p></div>{children}</div>
}

export function Refresh({ action }: { action: () => void }) {
  const { t } = useLocale()
  return <button onClick={action}><RefreshCw />{t('Refresh')}</button>
}

export function InputCount({ length, bytes, issue }: { length: number, bytes: number, issue: string }) {
  const { t } = useLocale()
  return <div id="input-count">
    <div className="line">
      <small className={issue && length ? 'BLOCK' : ''}>{number(length)} / 4,096 {t('code points')}</small>
      <small>{number(bytes)} {t('JSON bytes')}</small>
    </div>
    <p>{t('One visible character can use several Unicode code points. Bytes include the full JSON body in UTF-8.')}</p>
  </div>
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
    <div className="detectors">
      <div><Cpu/><span>{t('ML detector')}<b className={uncovered ? 'HIGH' : ''}>{t(item.detector_status)}</b></span></div>
      <div><ListChecks/><span>{t('Rule detector')}<b>{t(item.heuristic_status)}</b></span></div>
    </div>
    {scan && <div className={'coverage' + (uncovered ? ' uncovered' : '')}>
      <div className="line">
        <div>{t('Nonzero TF-IDF features')}<b>{scan.feature_coverage ?? '—'}</b></div>
        <div>{t('LR score')}<b data-testid="score">{usableScore(scan)?.toFixed(4) ?? '—'}</b></div>
      </div>
      <p>{uncovered ? t('No features matched. The classifier label was ignored. Only rules, context and policy inform this result.')
        : scan.feature_coverage === null ? t('Feature coverage unavailable. No score shown.')
        : <>{t('A feature match can cover just part of the text, especially when languages are mixed.')} {t('Uncalibrated LR score. It does not measure the probability of harm.')}</>}</p>
    </div>}
    <h3>{t('Decision evidence')}</h3>
    <ol aria-label={t('Reason codes')} className="reasons">{item.reason_codes.map(code =>
      <li key={code}><p>{explanations[code][language]}</p><code>{code}</code></li>)}</ol>
    <div className="versions"><span>{t('Model')} <code>{item.model_version}</code></span>
      <span>{t('Policy')} <code>v{item.policy_version}</code></span></div>
    <details className="technical">
      <summary><Braces/>{t('Technical details')}<ChevronDown/></summary>
      <h3>{t('Signal categories')}</h3>
      <div className="codes">{item.signal_categories.map(code => <code key={code}>{code}</code>)}{!item.signal_categories.length && t('None')}</div>
      <Facts items={[
        [t('Risk level'), <span className={item.risk}>{t(item.risk)}</span>],
        [t('Processing time'), latency(item.latency_ms)],
        [t('Engine'), item.engine_version], [t('Input length'), number(item.input_length)],
        ...(scan ? [[t('Request ID'), scan.request_id] as [string, string]] : []),
      ]}/>
    </details>
  </>
}
