import { useLocale } from './i18n'
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { RefreshCw, TriangleAlert } from 'lucide-react'
import { type Api, ApiError, type EventQuery } from './api'
import type { Result, Route } from './contracts'

export type Query<T> = { data?: T, error?: ApiError, retry: () => void }

export function useRead<K extends Exclude<Route, 'scan' | 'generate' | 'comparison'>>(api: Api, path: K, revision = 0, params?: EventQuery, enabled = true): Query<Result<K>> {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState<{ key: string, data?: Result<K>, error?: ApiError }>()
  const key = JSON.stringify([api.port, path, revision, params, attempt])
  useEffect(() => {
    if (!enabled) return
    let current = true
    api.read(path, params).then(
      data => { if (current) setResult({ key, data }) },
      error => { if (current) setResult({ key, error }) },
    )
    return () => { current = false }
  }, [api, path, params, key, enabled])
  return { ...(enabled && result?.key === key ? result : {}), retry: () => setAttempt(n => n + 1) }
}

export const Session = createContext<{
  api: Api, dashboard: boolean, remaining: number | null, health: Query<Result<'health'>>, model: Query<Result<'models/status'>>,
  analytics: Query<Result<'analytics'>>, refresh: () => void, scanned: () => void,
  disconnect: () => void, theme: string, toggleTheme: () => void
} | null>(null)
export function useSession() {
  const session = useContext(Session)
  if (!session) throw Error('Missing session')
  return session
}

export function Load<T>({ query, children }: { query: Query<T>, children: (data: T) => ReactNode }) {
  const { t } = useLocale()
  if (query.error) return <div className="notice" role="alert"><TriangleAlert />{t(query.error.message)}
    <button onClick={query.retry}><RefreshCw />{t('Retry')}</button></div>
  if (!query.data) return <div className="skeleton" role="status" aria-label={t('Loading data')}><span>{t('Loading data')}…</span></div>
  return children(query.data)
}
