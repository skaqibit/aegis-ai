import { useLocale } from '../i18n'
import { lazy, Suspense, useRef, useState } from 'react'
import { ArrowRight, CirclePause, ScanSearch, BrainCircuit, ChartNoAxesColumn, ChartPie, ChevronLeft, ChevronRight, Clock3, Database, ListFilter, ScanLine, X } from 'lucide-react'
import { Link } from 'react-router'
import { decision, risk, type EventRow, type Result } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Evidence, Facts, Heading, Refresh, icons, latency, number, percent } from '../ui'

const DecisionPie = lazy(() => import('../DecisionPie'))
const stamp = (iso: string, locale: string) => new Date(iso).toLocaleString(locale === 'en' ? 'en-GB' : locale, {
  month: 'short', day: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'UTC',
})
function Events({ items, filtered = false }: { items: EventRow[], filtered?: boolean }) {
  const { t, language } = useLocale()
  const [row, setRow] = useState<EventRow>()
  const dialog = useRef<HTMLDialogElement>(null)
  if (!items.length) return <div className="empty"><Database/>
    {filtered ? t('No matching events on this page.') : <>{t('No retained events yet.')}<Link to="/scanner">{t('Run a scan')}<ArrowRight/></Link></>}</div>
  return <>
    <table>
      <thead><tr><th>{t('Time (UTC)')}</th><th>{t('Decision')}</th><th>{t('Risk')}</th><th>{t('Detector')}</th><th>{t('Latency')}</th><th><span className="sr-only">{t('Inspect')}</span></th></tr></thead>
      <tbody>{items.map(event => <tr key={event.event_id}>
        <td><time dateTime={event.timestamp}>{stamp(event.timestamp, language)}</time></td>
        <td><Badge value={event.decision}/></td>
        <td><span className={event.risk}>{t(event.risk)}</span></td>
        <td>{t(event.detector_status).replaceAll('_', ' ')}</td>
        <td>{latency(event.latency_ms)}</td>
        <td><button className="icon inspect" aria-label={t('View event') + ' ' + event.event_id} onClick={() => {
          setRow(event)
          dialog.current?.showModal()
        }}><ChevronRight/></button></td>
      </tr>)}</tbody>
    </table>
    <dialog ref={dialog} className="detail" aria-label={t('Event details')}>
      <div className="line"><h2>{t('Event details')}</h2><button className="icon" aria-label={t('Close details')} onClick={() => dialog.current?.close()}><X/></button></div>
      {row && <><Badge value={row.decision}/><p>{stamp(row.timestamp, language)} UTC</p>
        <code>{row.event_id}</code><Evidence item={row}/></>}
    </dialog>
  </>
}

function Distribution({ data }: { data: Result<'analytics'> }) {
  const { t } = useLocale()
  const [active, setActive] = useState<number>()
  const series = decision.options.map(name => ({ name, value: data.decisions[name] }))
  const selected = active === undefined ? undefined : series[active]
  return <div className="two distribution">
    <section className="decision-panel">
      <h2 className="panel-title"><ChartPie/>{t('Decision distribution')}</h2>
      <div className="donut">
        <div className="pie">
          {data.total_scans > 0 && <Suspense fallback={null}>
            <DecisionPie series={series} active={active} setActive={setActive}/>
          </Suspense>}
          <div className="pie-label"><strong>{number(selected?.value ?? data.total_scans)}</strong>{selected?.name ?? t('Total scans')}</div>
        </div>
        <div className="decision-list">
          <div className="legend-head"><span>{t('Verdict')}</span><span>{t('Scans')}</span><span>{t('Share')}</span></div>
          {series.map(({name, value}, i) => {
            const Icon = icons[name]
            return <div className="legend" key={name} tabIndex={0}
              onMouseEnter={() => setActive(i)} onMouseLeave={() => setActive(undefined)}
              onFocus={() => setActive(i)} onBlur={() => setActive(undefined)}>
              <span className={'legend-label ' + name}><Icon/>{name}</span><strong>{number(value)}</strong>
              <b>{data.total_scans ? percent(value / data.total_scans) : '—'}</b>
            </div>
          })}
        </div>
      </div>
    </section>
    <section className="risk-panel"><h2 className="panel-title"><ChartNoAxesColumn/>{t('Risk distribution')}</h2>
      <div className="bars">{risk.options.map(level => {
        const count = data.risk_distribution[level]
        return <div key={level}><div className="line"><span>{t(level).toLowerCase()}</span>
          <b>{number(count)} <small>{data.total_scans ? percent(count / data.total_scans) : '—'}</small></b></div>
          <div className="track"><div className={level} style={{width: (count/(data.total_scans || 1) * 100) + '%'}}/></div></div>
      })}</div>
    </section>
  </div>
}

function Overview({ data }: { data: Result<'analytics'> }) {
  const { t } = useLocale()
  const total = data.total_scans
  const uncovered = data.detector_status_distribution.INSUFFICIENT_COVERAGE
  const share = (count: number) => total ? percent(count / total) + ' ' + t('of total') : '—'
  const metrics = [
    { name: t('Total scans'), value: number(total), icon: ScanSearch, detail: t('Across retained scans'), tone: 'accent' },
    { name: t('Needs review'), value: number(data.decisions.REVIEW), icon: CirclePause, detail: share(data.decisions.REVIEW), tone: 'REVIEW' },
    { name: t('No ML coverage'), value: number(uncovered), icon: BrainCircuit, detail: share(uncovered), tone: 'MEDIUM' },
    { name: t('Mean latency'), value: latency(data.latency.mean_ms), icon: Clock3, tone: 'LOW',
      detail: t('Min') + ' ' + latency(data.latency.min_ms) + ' · ' + t('Max') + ' ' + latency(data.latency.max_ms) },
  ]
  return <div className="overview">{metrics.map(({ name, value, icon: Icon, detail, tone }) =>
    <section key={name}><div className="line">{name}<Icon className={tone}/></div>
      <strong>{value}</strong><small>{detail}</small>
    </section>)}</div>
}

export function Dashboard() {
  const { t } = useLocale()
  const { analytics, model, refresh } = useSession()
  return <>
    <Heading title={t('Command Center')} description={t('Security overview across all retained scans.')}>
      <div className="actions"><Refresh action={refresh}/><Link className="primary" to="/scanner"><ScanLine/>{t('New scan')}</Link></div>
    </Heading>
    <Load query={analytics}>{data => <>
      <Overview data={data}/>
      <Distribution data={data}/>
      <section className="events"><div className="line"><h2>{t('Recent events')}</h2><Link to="/monitor">{t('View monitor')}<ArrowRight/></Link></div>
        <Events items={data.recent_activity.slice(0,5)}/>
      </section>
      <div className="two">
        <section><h2>{t('System readiness')}</h2><Load query={model}>{m => <Facts items={[
          [t('Model'), m.model_version], [t('Ready'), m.ready ? t('Yes') : t('No')], [t('Detector'), t(m.detector_status)],
          [t('Heuristics'), t(m.heuristic_status)], [t('Engine'), m.engine_version],
        ]}/>}</Load></section>
        <section><h2>{t('Detector status by scan')}</h2><Facts items={Object.entries(data.detector_status_distribution).map(
          ([label, value]) => [t(label as keyof typeof data.detector_status_distribution).replaceAll('_', ' ').toLowerCase(), number(value)]
        )}/></section>
      </div>
    </>}</Load>
  </>
}

export function Monitor() {
  const { t } = useLocale()
  const { api, refresh } = useSession()
  const [cursors, setCursors] = useState<string[]>([])
  const [choice, setChoice] = useState('')
  const [level, setLevel] = useState('')
  const query = useRead(api, 'events', 0, cursors.at(-1))
  return <>
    <Heading title={t('Threat Monitor')} description={t('Retained event metadata, newest first. No prompt content is stored.')}>
      <Refresh action={() => { setCursors([]); query.retry(); refresh() }}/>
    </Heading>
    <section className="events">
      <div className="filters"><strong className="panel-title"><ListFilter/>{t('Filter this page')}</strong>
        <select aria-label={t('Decision')} value={choice} onChange={e => setChoice(e.target.value)}>
          <option value="">{t('All decisions')}</option>{decision.options.map(d => <option key={d}>{d}</option>)}
        </select>
        <select aria-label={t('Risk')} value={level} onChange={e => setLevel(e.target.value)}>
          <option value="">{t('All risks')}</option>{risk.options.map(d => <option key={d} value={d}>{t(d)}</option>)}
        </select>
      </div>
      <Load query={query}>{page => {
        const next = page.next_cursor
        const items = page.items.filter(row => (!choice || row.decision === choice) && (!level || row.risk === level))
        return <>
          <Events items={items} filtered={!!page.items.length}/>
          <div className="line pagination"><small>{t('Page {page} · {shown} of {total} shown').replace('{page}', String(cursors.length + 1)).replace('{shown}', String(items.length)).replace('{total}', String(page.items.length))}</small>
            <div className="actions">
              <button aria-label={t('Previous page')} disabled={!cursors.length} onClick={() => setCursors(cursors.slice(0,-1))}><ChevronLeft/></button>
              <button aria-label={t('Next page')} disabled={!next} onClick={() => next && setCursors([...cursors,next])}><ChevronRight/></button>
            </div>
          </div>
        </>
      }}</Load>
    </section>
  </>
}
