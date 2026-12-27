import { useLocale } from '../i18n'
import { lazy, Suspense, useMemo, useRef, useState } from 'react'
import type { EventQuery } from '../api'
import { ArrowRight, Activity, Cpu, Info, ChevronDown, ChartNoAxesColumn, ChartPie, ChevronLeft, ChevronRight, Clock3, Database, ListFilter, ScanLine, X } from 'lucide-react'
import { Link } from 'react-router'
import { decision, risk, type EventRow, type Result } from '../contracts'
import { Load, useRead, useSession } from '../data'
import { ModelStatus } from '../ModelStatus'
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
    {filtered ? t('No retained events match these filters.') : <>{t('No retained events yet.')}<Link to="/scanner">{t('Run a scan')}<ArrowRight/></Link></>}</div>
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
  const [pinned, setPinned] = useState<number>()
  const [hover, setActive] = useState<number>()
  const series = decision.options.map(name => ({ name, value: data.decisions[name] }))
  const active = hover ?? pinned
  const selected = active === undefined ? undefined : series[active]
  const count = number(selected?.value ?? data.total_scans)
  return <section className="decision-panel">
      <div className="line"><h2 className="panel-title"><ChartPie/>{t('Decision distribution')}</h2>
        <small>{t('Across retained scans')}</small>
      </div>
      <div className="donut">
        <div className="pie">
          <svg className="arc" viewBox="0 0 264 142" fill="none" aria-hidden="true">
            <path d="M22 132a110 110 0 0 1 220 0" stroke="var(--track)" strokeWidth="32"/>
            <path d="M46 132a86 86 0 0 1 172 0" stroke="var(--muted)" strokeWidth="4" strokeDasharray="1 5"/>
          </svg>
          {data.total_scans > 0 && <Suspense fallback={null}>
            <DecisionPie series={series} active={active} setActive={setActive}/>
          </Suspense>}
          <div className="pie-label">
            <strong className={selected?.name} style={{fontSize: Math.min(42, 218 / count.length)}}>{count}</strong>
            {selected?.name ?? t('Total scans')}
          </div>
        </div>
        <div className="decision-list">
          <div className="legend-head"><span>{t('Verdict')}</span><span>{t('Scans')}</span><span>{t('Share')}</span></div>
          {series.map(({name, value}, i) => {
            const Icon = icons[name]
            return <button className="legend" key={name} aria-pressed={pinned === i}
              onClick={() => setPinned(pinned === i ? undefined : i)}
              onMouseEnter={() => setActive(i)} onMouseLeave={() => setActive(undefined)}
              onFocus={e => { if (e.target.matches(':focus-visible')) setActive(i) }}
              onBlur={() => setActive(undefined)}>
              <span className={'legend-label ' + name}><Icon/>{name}</span><strong>{number(value)}</strong>
              <b>{data.total_scans ? percent(value / data.total_scans) : '—'}</b>
            </button>
          })}
        </div>
      </div>
      {!data.total_scans && <p className="first-scan">{t('No scans to analyze yet. Run your first scan to populate this view.')}</p>}
      <Latency data={data}/>
    </section>
}

function RiskPanel({ data }: { data: Result<'analytics'> }) {
  const { t } = useLocale()
  return <section className="risk-panel"><h2 className="panel-title"><ChartNoAxesColumn/>{t('Risk distribution')}</h2>
      <div className="bars">{risk.options.map(level => {
        const count = data.risk_distribution[level]
        return <div key={level}><div className="line"><span>{t(level).toLowerCase()}</span>
          <b>{number(count)} <small>{data.total_scans ? percent(count / data.total_scans) : '—'}</small></b></div>
          <div className="track"><div className={level} style={{width: (count/(data.total_scans || 1) * 100) + '%'}}/></div></div>
      })}</div>
    </section>
}

function Latency({ data }: { data: Result<'analytics'> }) {
  const { t, language } = useLocale()
  const recent = data.recent_activity.slice().reverse()
  const [index, setIndex] = useState<number>()
  const current = index === undefined ? undefined : recent[index]
  const high = Math.max(0, ...recent.map(item => item.latency_ms))
  return <div className="latency">
    <div><span className="panel-title"><Clock3/>{t('Mean latency')}</span>
      <strong>{latency(data.latency.mean_ms)}</strong>
    </div>
    <div className="extremes">
      <span>{t('Min')} <b>{latency(data.latency.min_ms)}</b></span>
      <span>{t('Max')} <b>{latency(data.latency.max_ms)}</b></span>
    </div>
    {recent.length > 0 && <div className="samples">
      <div className="columns">{recent.map((item,i) => {
        const label = stamp(item.timestamp, language) + ' UTC · ' + latency(item.latency_ms)
        return <button key={item.event_id} aria-label={label} aria-pressed={index === i}
          onMouseEnter={() => setIndex(i)} onMouseLeave={() => setIndex(undefined)}
          onFocus={() => setIndex(i)} onBlur={() => setIndex(undefined)}
          onClick={() => setIndex(i)}>
          <i style={{ height: (high ? item.latency_ms / high * 100 : 0) + '%' }}/>
        </button>
      })}</div>
      <small>{current ? latency(current.latency_ms) : t('Most recent') + ' · ' + recent.length}</small>
      {current && <div role="tooltip">{stamp(current.timestamp, language)} UTC</div>}
    </div>}
  </div>
}

function Coverage({ data }: { data: Result<'analytics'> }) {
  const { t } = useLocale()
  const covered = data.detector_status_distribution.AVAILABLE
  const fraction = data.total_scans ? covered / data.total_scans : null
  const help = t('Retained scans with one or more matched TF-IDF features. Coverage does not measure accuracy.')
  return <>
    <div className="coverage-meter">
      <div className="line"><span>{t('Scans with ML features')}
        <span className="help" tabIndex={0} role="img" aria-label={help}><Info/><span role="tooltip">{help}</span></span>
      </span><b>{fraction === null ? '—' : percent(fraction)}</b></div>
      <div className="track"><div style={{width: (fraction ?? 0) * 100 + '%'}}/></div>
      <small>{t('{covered} of {total} retained scans · Coverage is not accuracy.')
        .replace('{covered}', number(covered)).replace('{total}', number(data.total_scans))}</small>
      <div className="line"><span>{t('No ML coverage')}</span><b>{number(data.detector_status_distribution.INSUFFICIENT_COVERAGE)}</b></div>
    </div>
    <details><summary><Activity/>{t('Detector status by scan')}<ChevronDown/></summary>
      <Facts items={Object.entries(data.detector_status_distribution).map(
        ([label, value]) => [t(label as keyof typeof data.detector_status_distribution).replaceAll('_', ' ').toLowerCase(), number(value)]
      )}/>
    </details>
  </>
}

export function Dashboard() {
  const { t } = useLocale()
  const { analytics, refresh } = useSession()
  return <>
    <Heading title={t('Command Center')} description={t('Security overview across all retained scans.')}>
      <div className="actions"><Refresh action={refresh}/><Link className="primary" to="/scanner"><ScanLine/>{t('New scan')}</Link></div>
    </Heading>
    <div className="dashboard">
      <div className="stack">
        {analytics.error && <h2>{t('Retained analytics unavailable')}</h2>}
        <Load query={analytics}>{data => <>
          <Distribution data={data}/>
          <section className="events"><div className="line"><h2>{t('Recent events')}</h2><Link to="/monitor">{t('View monitor')}<ArrowRight/></Link></div>
            <Events items={data.recent_activity.slice(0,5)}/>
          </section>
        </>}</Load>
      </div>
      <div className="stack">
        <section className="readiness">
          <h2 className="panel-title"><Cpu/>{t('System readiness')}</h2>
          <ModelStatus view="panel"/>
          {analytics.data && <Coverage data={analytics.data}/>}
        </section>
        {analytics.data && <RiskPanel data={analytics.data}/>}
      </div>
    </div>
  </>
}

const emptyFilters = { decision: '', risk: '', start: '', end: '', q: '' } as const
type Filters = Required<Omit<EventQuery, 'cursor'>>

// Interpret the wall clock fields as UTC regardless of the browser's timezone.
const utc = (value: string) => value ? value + (value.length === 16 ? ':00Z' : 'Z') : undefined

export function Monitor() {
  const { t, language } = useLocale()
  const { api, refresh } = useSession()
  const [cursors, setCursors] = useState<string[]>([])
  const [draft, setDraft] = useState<Filters>(emptyFilters)
  const [applied, setApplied] = useState<Filters>(emptyFilters)
  const cursor = cursors.at(-1)
  const params = useMemo(() => ({
    ...applied, start: utc(applied.start), end: utc(applied.end), cursor,
  }), [applied, cursor])
  const query = useRead(api, 'events', 0, params)
  const dirty = Object.entries(draft).some(([field, value]) => value !== applied[field as keyof Filters])
  const badRange = !!draft.start && !!draft.end && draft.start >= draft.end
  const badSearch = /[^!-~]/.test(draft.q)
  const apply = (filters: Filters) => {
    setDraft(filters)
    setApplied(filters)
    setCursors([])
    query.retry()
  }
  const restart = () => {
    setCursors([])
    query.retry()
  }
  const format = (n: number) => n.toLocaleString(language)
  const page = query.data
  const next = page?.next_cursor
  return <>
    <Heading title={t('Threat Monitor')} description={t('Retained event metadata, newest first. No prompt content is stored.')}>
      <Refresh action={() => { restart(); refresh() }}/>
    </Heading>
    <section className="events">
      <form className="filters" autoComplete="off" onSubmit={e => {
        e.preventDefault()
        if (!badRange && !badSearch) apply(draft)
      }}>
        <div className="line">
          <strong className="panel-title"><ListFilter/>{t('Filter retained events')}</strong>
          <button type="button" className="plain" onClick={() => apply(emptyFilters)}>{t('Clear filters')}</button>
        </div>
        <div className="filter-fields">
          <label>{t('Decision')}
            <select aria-label={t('Decision')} value={draft.decision} onChange={e => setDraft({ ...draft, decision: e.target.value as Filters['decision'] })}>
              <option value="">{t('All decisions')}</option>{decision.options.map(d => <option key={d}>{d}</option>)}
            </select>
          </label>
          <label>{t('Risk')}
            <select aria-label={t('Risk')} value={draft.risk} onChange={e => setDraft({ ...draft, risk: e.target.value as Filters['risk'] })}>
              <option value="">{t('All risks')}</option>{risk.options.map(d => <option key={d} value={d}>{t(d)}</option>)}
            </select>
          </label>
          <label>{t('Event ID, model or engine version')}
            <input type="search" maxLength={64} spellCheck={false} value={draft.q} aria-invalid={badSearch}
              onChange={e => setDraft({ ...draft, q: e.target.value })}/>
          </label>
          <label>{t('From (UTC)')}
            <input type="datetime-local" max="9999-12-31T23:59" value={draft.start} aria-invalid={badRange}
              onChange={e => setDraft({ ...draft, start: e.target.value })}/>
          </label>
          <label>{t('Before (UTC)')}
            <input type="datetime-local" max="9999-12-31T23:59" value={draft.end} aria-invalid={badRange}
              onChange={e => setDraft({ ...draft, end: e.target.value })}/>
          </label>
          <button className="primary" type="submit">{t('Apply filters')}</button>
        </div>
        {badRange || badSearch ? <p role="alert">{badRange
          ? t('The end time must be later than the start time.')
          : t('Use printable ASCII characters without spaces.')}</p>
          : dirty && <small role="status">{t('Apply filters to update results.')}</small>}
      </form>
      <Load query={query.error?.invalidCursor ? { ...query, retry: restart } : query}>{data => <>
        <div className="history-summary" role="status" aria-atomic="true">
          <span>{t('Total retained')} <b>{format(data.total_retained)}</b></span>
          <span>{t('Matching events')} <b>{format(data.total_matching)}</b></span>
          {data.items.length > 0 && <span>{t('Showing {first}–{last}')
            .replace('{first}', format(data.preceding + 1)).replace('{last}', format(data.preceding + data.items.length))}</span>}
        </div>
        {!data.items.length && data.total_matching > 0
          ? <div className="empty">{t('No older matches remain. Refresh to start again.')}</div>
          : <Events items={data.items} filtered={data.total_retained > 0}/>}
      </>}</Load>
      <div className="line pagination">
        <small>{t('Page {page}').replace('{page}', format(cursors.length + 1))}</small>
        <div className="actions">
          <button aria-label={t('Previous page')} disabled={!cursor || !page || dirty}
            onClick={() => setCursors(cursors.slice(0,-1))}><ChevronLeft/></button>
          <button aria-label={t('Next page')} disabled={!next || dirty}
            onClick={() => next && setCursors([...cursors,next])}><ChevronRight/></button>
        </div>
      </div>
    </section>
  </>
}
