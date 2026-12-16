import type { ReactNode } from 'react'
import { CircleCheck, CirclePause, OctagonX, RefreshCw, Shield } from 'lucide-react'
import type { Decision, EventRow, Result } from './contracts'

export const number = (value: number) => value.toLocaleString('en-US')
export const latency = (ms: number | null) => ms === null ? '—' : ms.toFixed(2) + ' ms'
export const percent = (value: number) => (value * 100).toFixed(1) + '%'
export const icons = { ALLOW: CircleCheck, REVIEW: CirclePause, BLOCK: OctagonX }

export function Brand() {
  return <div className="brand"><img src="/mark.svg" alt="" /><span>AEGIS <b>AI</b></span></div>
}

export function GlassLayers() {
  return <div className="glass-layers" aria-hidden="true">
    <i className="plate back"/><i className="plate middle"/><i className="plate front"><Shield/></i>
  </div>
}

export function Heading({ title, description, children }: { title: string, description: string, children?: ReactNode }) {
  return <div className="heading"><div><h1>{title}</h1><p>{description}</p></div>{children}</div>
}

export function Refresh({ action }: { action: () => void }) {
  return <button onClick={action}><RefreshCw />Refresh</button>
}

export function Badge({ value }: { value: Decision }) {
  const Icon = icons[value]
  return <span className={'badge ' + value}><Icon />{value}</span>
}

export function Facts({ items }: { items: [string, ReactNode][] }) {
  return <dl>{items.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
}

export function Evidence({ item }: { item: EventRow | Result<'scan'> }) {
  return <>
    <Facts items={[
      ['Risk level', <span className={item.risk}>{item.risk}</span>],
      ['Processing time', latency(item.latency_ms)], ['Input length', number(item.input_length)],
      ...('score' in item ? [
        ['TF-IDF features', item.feature_coverage ?? '—'], ['LR score', item.score?.toFixed(4) ?? '—'],
      ] as [string, ReactNode][] : []),
      ['Detector', item.detector_status], ['Heuristics', item.heuristic_status],
      ['Model', item.model_version], ['Engine', item.engine_version], ['Policy', 'v' + item.policy_version],
    ]} />
    <h3>Reason codes</h3><div className="codes">{item.reason_codes.map(code => <code key={code}>{code}</code>)}</div>
    <h3>Signal categories</h3><div className="codes">{item.signal_categories.map(code => <code key={code}>{code}</code>)}{!item.signal_categories.length && 'None'}</div>
  </>
}
