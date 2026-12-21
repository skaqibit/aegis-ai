import type { Language, Message } from './messages'
import { contracts, type Result, type Route } from './contracts'

export const baseUrl = (port: number) => `http://127.0.0.1:${port}/api/v1`
// Launcher pages are tied to the serving origin. This public generation ID
// detects stale tabs after restart. It grants no access.
export const launchId = typeof document === 'undefined' ? undefined :
  document.querySelector<HTMLMetaElement>('meta[name="aegis-instance"]')?.content

export function initialApiPort() {
  return launchId === undefined ? 8000 : Number(location.port)
}
export function validPort(value: string) {
  return /^[1-9]\d{0,4}$/.test(value) && Number(value) <= 65535
}

export type Hint = '' | Language
export function prepare(text: string, hint: Hint) {
  const body = JSON.stringify(hint ? { text, language_hint: hint } : { text })
  const length = Array.from(text).length
  const bytes = new TextEncoder().encode(body).length
  // Match backend.app.core.firewall.normalization, including unpaired surrogates.
  const invalid = Array.from(text).some(c => {
    const n = c.codePointAt(0)!
    return (n < 32 && ![9, 10, 13].includes(n)) || (n >= 127 && n <= 159) ||
      (n >= 0xd800 && n <= 0xdfff)
  })
  const issue: Message | '' = length > 4096 ? 'Limit exceeded. Shorten the input to 4,096 characters.'
    : invalid ? 'Remove invalid control characters or incomplete Unicode pairs.'
    : !text.trim() ? 'Enter nonblank text.'
    : bytes > 65536 ? 'The encoded request exceeds 65,536 bytes.' : ''
  return { body, length, bytes, issue }
}

const messages: Record<number, Message> = {
  400: 'Invalid request. Check the submitted fields.',
  401: 'Invalid or expired credential. Enter a valid local bearer token.',
  403: 'This credential does not have dashboard access.',
  413: 'Request exceeds the server byte limit. Shorten the input.',
  415: 'The server requires JSON.',
  422: 'Request validation failed. Check the input.',
  429: 'Scanner busy. Wait a moment before trying again.',
  503: 'Service unavailable. Check the local backend.',
}
const specific: Record<string, Message> = {
  INVALID_CURSOR: 'This page expired. Refresh to restart at the newest events.',
  DETECTOR_UNAVAILABLE: 'Detector unavailable. Check model readiness.',
  STORAGE_UNAVAILABLE: 'Event storage unavailable. Check the local database.',
  REPORTS_UNAVAILABLE: 'Evaluation reports unavailable. Check the pinned snapshots.',
}
export class ApiError extends Error {
  declare readonly message: Message
  constructor(readonly status: number, code = '') {
    super(Object.hasOwn(specific, code) ? specific[code] : messages[status] ??
      (status === 0 ? 'Local API unreachable. Check the backend, port and allowed origin.'
        : status === 200 ? 'Unexpected API response. Data unavailable.' : 'API request failed.'))
  }
}

// The token stays inside this session. No cookies, redirects, caching or automatic retries.
export function client(port: number, credential = '', rejected?: (status: number) => void) {
  if (!validPort(String(port))) throw new ApiError(400)
  if (launchId !== undefined && (!/^[0-9a-f]{32}$/.test(launchId) ||
    location.origin !== `http://127.0.0.1:${port}`)) throw new ApiError(400)
  const lifetime = new AbortController()
  async function request<K extends Route>(route: K, body?: string, cursor?: string): Promise<Result<K>> {
    const headers = new Headers()
    if (route !== 'health') headers.set('Authorization', 'Bearer ' + credential)
    if (body) headers.set('Content-Type', 'application/json')
    const query = route === 'events' ? '?limit=10' + (cursor ? '&cursor=' + encodeURIComponent(cursor) : '') : ''
    try {
      if (launchId && route !== 'health') {
        const probe = await fetch(baseUrl(port) + '/health', {
          credentials: 'omit', cache: 'no-store', redirect: 'error', referrerPolicy: 'no-referrer',
          signal: AbortSignal.any([lifetime.signal, AbortSignal.timeout(3000)]),
        })
        if (probe.status !== 200 || probe.headers.get('X-Aegis-Instance') !== launchId) {
          throw new ApiError(0)
        }
      }
      const response = await fetch(baseUrl(port) + '/' + route + query, {
        headers, method: body ? 'POST' : 'GET', body, credentials: 'omit',
        cache: 'no-store', redirect: 'error', referrerPolicy: 'no-referrer',
        signal: AbortSignal.any([lifetime.signal, AbortSignal.timeout(route === 'generate' ? 35000 : 12000)]),
      })
      if (launchId && response.headers.get('X-Aegis-Instance') !== launchId) throw new ApiError(0)
      const json = await response.json().catch(() => null)
      if (response.status !== 200) {
        if (!lifetime.signal.aborted && (response.status === 401 || response.status === 403)) {
          rejected?.(response.status)
        }
        throw new ApiError(response.status, json?.error?.code)
      }
      const parsed = contracts[route].safeParse(json)
      if (!parsed.success) throw new ApiError(200)
      return parsed.data as Result<K>
    } catch (e) {
      throw e instanceof ApiError ? e : new ApiError(0)
    }
  }
  return {
    port,
    close() { credential = ''; lifetime.abort() },
    read: <K extends Exclude<Route, 'scan' | 'generate' | 'comparison'>>(route: K, cursor?: string) => request(route, undefined, cursor),
    compare: async (id: Result<'comparison'>['case']) => {
      const result = await request('comparison', JSON.stringify({ case: id }))
      if (result.case !== id) throw new ApiError(200)
      return result
    },
    generate: async (text: string, consent: boolean) => {
      if (prepare(text, '').issue) throw new ApiError(422)
      const result = await request('generate', JSON.stringify({ text, consent }))
      if (!consent && result.provider_ms !== null) throw new ApiError(200)
      return result
    },
    scan: (text: string, hint: Hint) => {
      const { body, issue } = prepare(text, hint)
      if (issue) throw new ApiError(422)
      return request('scan', body)
    },
  }
}
export type Api = ReturnType<typeof client>
