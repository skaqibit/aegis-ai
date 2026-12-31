import type { Message } from './messages'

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
    this.invalidCursor = code === 'INVALID_CURSOR'
  }
  readonly invalidCursor: boolean
}


export function validateOrigin(port: number) {
  if (!validPort(String(port))) throw new ApiError(400)
  if (launchId !== undefined && (!/^[0-9a-f]{32}$/.test(launchId) ||
    location.origin !== `http://127.0.0.1:${port}`)) throw new ApiError(400)
}

type Options = { body?: string, credential?: string, keepalive?: boolean }

// The adapter shares 30 s between lookup and generation. This separate
// browser wait allows local work too. Aborting it cannot recall a request.
const generationWaitMs = 35_000

// Public generation catches stale tabs. Only native approval or a one-time
// manual code can authorize a launcher login.
export async function send(port: number, route: string, signal: AbortSignal, options: Options = {}) {
  validateOrigin(port)
  const { body, credential, keepalive } = options
  const common = {
    credentials:'omit', cache:'no-store', redirect:'error', referrerPolicy:'no-referrer',
  } as const
  try {
    if (launchId && route !== 'health') {
      const probe = await fetch(baseUrl(port) + '/health', {
        ...common, keepalive, signal: AbortSignal.any([signal, AbortSignal.timeout(3000)]),
      })
      if (probe.status !== 200 || probe.headers.get('X-Aegis-Instance') !== launchId)
        throw new ApiError(0)
    }
    const headers = new Headers()
    if (credential) headers.set('Authorization', 'Bearer ' + credential)
    if (launchId && route !== 'health') headers.set('X-Aegis-Instance', launchId)
    if (body) headers.set('Content-Type', 'application/json')
    const response = await fetch(baseUrl(port) + '/' + route, {
      ...common, headers, method: body ? 'POST' : 'GET', body, keepalive,
      signal: AbortSignal.any([signal, AbortSignal.timeout(route === 'generate' ? generationWaitMs : 12000)]),
    })
    if (launchId && response.headers.get('X-Aegis-Instance') !== launchId) throw new ApiError(0)
    const json: unknown = await response.json().catch(() => null)
    if (response.status !== 200) {
      const error = (json as { error?: { code?: unknown } } | null)?.error
      throw new ApiError(response.status, typeof error?.code === 'string' ? error.code : '')
    }
    return { json, scope: response.headers.get('X-Aegis-Scope') }
  } catch (error) {
    throw error instanceof ApiError ? error : new ApiError(0)
  }
}
