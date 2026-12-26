import { Cpu, RefreshCw } from 'lucide-react'
import { useSession } from './data'
import { useLocale } from './i18n'
import { labels, readiness } from './readiness'
import { Facts } from './ui'

export function ModelStatus({ view }: { view: 'navigation' | 'panel' | 'scanner' | 'warning' }) {
  const { t } = useLocale()
  const { model, health } = useSession()
  const state = readiness(model)
  const label = t(labels[state])
  const ready = state === 'ready'
  const checking = state === 'checking'
  const data = model.error ? undefined : model.data
  if (view === 'navigation') return <div className={'node' + (ready ? ' ready' : '')}>
    <Cpu/><div><strong>{label}</strong><small>{data?.model_version ?? '—'}</small></div>
  </div>
  if (view === 'warning' && (ready || checking)) return null

  const panel = view === 'panel'
  const guidance = state === 'unavailable'
    ? t('Check the trusted V1 installation. Restore verified files if needed, restart AEGIS and sign in again.')
    : state === 'error'
      ? t('A detector reported an error. You can try a new scan. If it fails again, restart AEGIS.')
      : state === 'unknown'
        ? model.error ? t(model.error.message) : t('Readiness could not be confirmed. Check the local service and refresh.')
        : null

  return <div className={panel ? 'model-panel' : 'model-strip'}>
    <div className="model-id" role="status" aria-atomic="true">
      <span className={'status' + (ready ? ' up' : '')}>{label}</span>
      {data && <strong>{data.model_version}</strong>}
      {guidance && <p>{guidance}</p>}
    </div>
    {!panel && <button type="button" className="plain" aria-disabled={checking}
      onClick={() => { if (!checking) { health.retry(); model.retry() } }}>
      <RefreshCw/>{t('Check readiness')}
    </button>}
    {panel && data && <Facts items={[
      [t('ML detector'), t(data.detector_status)],
      [t('Rule detector'), t(data.heuristic_status)],
      [t('Engine'), data.engine_version],
    ]}/>}
  </div>
}
