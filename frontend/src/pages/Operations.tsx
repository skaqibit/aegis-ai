import { lazy, Suspense, useRef, useState } from 'react'
import { ArrowRight, ChartNoAxesColumn, ChartPie, ChevronLeft, ChevronRight, Clock3, Database, ListFilter, ScanLine, X } from 'lucide-react'
import { Link } from 'react-router'
import { decision, risk, type EventRow, type Result } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { Badge, Evidence, Facts, Heading, Refresh, icons, latency, number, percent } from '../ui'

const DecisionPie = lazy(() => import('../DecisionPie'))
const stamp = (iso: string) => new Date(iso).toLocaleString('en-GB', {
  month: 'short', day: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit', timeZone: 'UTC',
})
function Events({ items, filtered = false }: { items: EventRow[], filtered?: boolean }) {
  const [row, setRow] = useState<EventRow>()
  const dialog = useRef<HTMLDialogElement>(null)
  if (!items.length) return <div className="empty"><Database/>
    {filtered ? 'No matching events on this page.' : <>No retained events yet.<Link to="/scanner">Run a scan <ArrowRight/></Link></>}</div>
  return <>
    <table>
      <thead><tr><th>Time (UTC)</th><th>Decision</th><th>Risk</th><th>Detector</th><th>Latency</th><th><span className="sr-only">Inspect</span></th></tr></thead>
      <tbody>{items.map(event => <tr key={event.event_id}>
        <td><time dateTime={event.timestamp}>{stamp(event.timestamp)}</time></td>
        <td><Badge value={event.decision}/></td>
        <td><span className={event.risk}>{event.risk}</span></td>
        <td>{event.detector_status.replaceAll('_', ' ')}</td>
        <td>{latency(event.latency_ms)}</td>
        <td><button className="icon inspect" aria-label={'View event ' + event.event_id} onClick={() => {
          setRow(event)
          dialog.current?.showModal()
        }}><ChevronRight/></button></td>
      </tr>)}</tbody>
    </table>
    <dialog ref={dialog} className="detail" aria-label="Event details">
      <div className="line"><h2>Event details</h2><button className="icon" aria-label="Close details" onClick={() => dialog.current?.close()}><X/></button></div>
      {row && <><Badge value={row.decision}/><p>{stamp(row.timestamp)} UTC</p>
        <code>{row.event_id}</code><Evidence item={row}/></>}
    </dialog>
  </>
}

function Distribution({ data }: { data: Result<'analytics'> }) {
  const [active, setActive] = useState<number>()
  const series = decision.options.map(name => ({ name, value: data.decisions[name] }))
  const selected = active === undefined ? undefined : series[active]
  return <div className="two distribution">
    <section className="decision-panel">
      <h2 className="panel-title"><ChartPie/>Decision distribution</h2>
      <div className="donut">
        <div className="pie">
          {data.total_scans > 0 && <Suspense fallback={null}>
            <DecisionPie series={series} active={active} setActive={setActive}/>
          </Suspense>}
          <div className="pie-label"><strong>{number(selected?.value ?? data.total_scans)}</strong>{selected?.name ?? 'Total scans'}</div>
        </div>
        <div className="decision-list">
          <div className="legend-head"><span>Verdict</span><span>Scans</span><span>Share</span></div>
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
    <section className="risk-panel"><h2 className="panel-title"><ChartNoAxesColumn/>Risk distribution</h2>
      <div className="bars">{risk.options.map(level => {
        const count = data.risk_distribution[level]
        return <div key={level}><div className="line"><span>{level.toLowerCase()}</span>
          <b>{number(count)} <small>{data.total_scans ? percent(count / data.total_scans) : '—'}</small></b></div>
          <div className="track"><div className={level} style={{width: (count/(data.total_scans || 1) * 100) + '%'}}/></div></div>
      })}</div>
    </section>
  </div>
}

export function Dashboard() {
  const { analytics, model, refresh } = useSession()
  return <>
    <Heading title="Command Center" description="Security overview across all retained scans.">
      <div className="actions"><Refresh action={refresh}/><Link className="primary" to="/scanner"><ScanLine/>New scan</Link></div>
    </Heading>
    <Load query={analytics}>{data => <>
      <Distribution data={data}/>
      <section className="strip">
        <div className="panel-title"><Clock3/>Engine latency</div>
        <span>Min <b>{latency(data.latency.min_ms)}</b></span>
        <span>Mean <b>{latency(data.latency.mean_ms)}</b></span>
        <span>Max <b>{latency(data.latency.max_ms)}</b></span>
      </section>
      <section className="events"><div className="line"><h2>Recent events</h2><Link to="/monitor">View monitor <ArrowRight/></Link></div>
        <Events items={data.recent_activity.slice(0,5)}/>
      </section>
      <div className="two">
        <section><h2>System readiness</h2><Load query={model}>{m => <Facts items={[
          ['Model', m.model_version], ['Ready', m.ready ? 'Yes' : 'No'], ['Detector', m.detector_status],
          ['Heuristics', m.heuristic_status], ['Engine', m.engine_version],
        ]}/>}</Load></section>
        <section><h2>Detector status by scan</h2><Facts items={Object.entries(data.detector_status_distribution).map(
          ([label, value]) => [label.replaceAll('_', ' ').toLowerCase(), number(value)]
        )}/></section>
      </div>
    </>}</Load>
  </>
}

export function Monitor() {
  const { api, refresh } = useSession()
  const [cursors, setCursors] = useState<string[]>([])
  const [choice, setChoice] = useState('')
  const [level, setLevel] = useState('')
  const query = useRead(api, 'events', 0, cursors.at(-1))
  return <>
    <Heading title="Threat Monitor" description="Retained event metadata, newest first. No prompt content is stored.">
      <Refresh action={() => { setCursors([]); query.retry(); refresh() }}/>
    </Heading>
    <section className="events">
      <div className="filters"><strong className="panel-title"><ListFilter/>Filter this page</strong>
        <select aria-label="Decision" value={choice} onChange={e => setChoice(e.target.value)}>
          <option value="">All decisions</option>{decision.options.map(d => <option key={d}>{d}</option>)}
        </select>
        <select aria-label="Risk" value={level} onChange={e => setLevel(e.target.value)}>
          <option value="">All risks</option>{risk.options.map(d => <option key={d}>{d}</option>)}
        </select>
      </div>
      <Load query={query}>{page => {
        const next = page.next_cursor
        const items = page.items.filter(row => (!choice || row.decision === choice) && (!level || row.risk === level))
        return <>
          <Events items={items} filtered={!!page.items.length}/>
          <div className="line pagination"><small>Page {cursors.length + 1} · {items.length} of {page.items.length} shown</small>
            <div className="actions">
              <button aria-label="Previous page" disabled={!cursors.length} onClick={() => setCursors(cursors.slice(0,-1))}><ChevronLeft/></button>
              <button aria-label="Next page" disabled={!next} onClick={() => next && setCursors([...cursors,next])}><ChevronRight/></button>
            </div>
          </div>
        </>
      }}</Load>
    </section>
  </>
}
