import type { Language, Message } from './messages'
import { contracts, eventPageSize, type EventRow, type Result, type Route } from './contracts'
import { ApiError, launchId, send, validateOrigin } from './transport'
import { scopeSchema, session } from './auth'
export { ApiError, baseUrl, launchId, initialApiPort, validPort } from './transport'

export type Hint = '' | Language
export type EventQuery = {
  decision?: EventRow['decision'] | ''
  risk?: EventRow['risk'] | ''
  start?: string
  end?: string
  q?: string
  cursor?: string
}

function historyQuery(params: EventQuery = {}) {
  const search = new URLSearchParams({ limit: String(eventPageSize), include_counts: 'true' })
  for (const key of ['decision', 'risk', 'q', 'cursor', 'start', 'end'] as const) {
    const value = params[key]
    if (value) search.set(key, value)
  }
  return '?' + search
}

export function prepare(text: string, hint: Hint) {
  return prepareBody(hint ? { text, language_hint: hint } : { text })
}

export function prepareGeneration(text: string, consent: boolean) {
  return prepareBody({ text, consent })
}

function prepareBody(payload: { text: string, language_hint?: Language } | { text: string, consent: boolean }) {
  const { text } = payload
  const body = JSON.stringify(payload)
  const points = Array.from(text)
  const length = points.length
  const bytes = new TextEncoder().encode(body).length
  // Match the server's control and surrogate exclusions. Keep the existing JS blank check.
  const invalid = points.some(c => {
    const n = c.codePointAt(0)!
    return (n < 32 && ![9, 10, 13].includes(n)) || (n >= 127 && n <= 159) ||
      (n >= 0xd800 && n <= 0xdfff)
  })
  const issue: Message | '' = length > 4096 ? 'Shorten the input to 4,096 Unicode code points or fewer.'
    : invalid ? 'Remove invalid control characters or incomplete Unicode pairs.'
    : !text.trim() ? 'Enter nonblank text.'
    : bytes > 65536 ? 'The JSON body exceeds the default limit of 65,536 bytes.' : ''
  return { body, length, bytes, issue }
}

export function client(port: number, credential = '', rejected?: (status: number) => void) {
  validateOrigin(port)
  const lifetime = new AbortController()
  const managed = launchId && credential ? session(port, credential, lifetime.signal) : undefined
  if (managed) credential = ''
  let closing = false

  async function fetchData(route: string, body?: string) {
    if (closing) throw new ApiError(401)
    try {
      if (route === 'health') return await send(port, route, lifetime.signal)
      if (managed) return await managed.run(route, body)
      return await send(port, route, lifetime.signal, { body, credential })
    } catch (error) {
      if (!closing && error instanceof ApiError &&
        (error.status === 401 || error.status === 403 || (launchId && error.status === 0))) {
        rejected?.(error.status)
      }
      throw error
    }
  }

  async function request<K extends Route>(route: K, body?: string, params?: EventQuery): Promise<Result<K>> {
    const query = route === 'events' ? historyQuery(params) : ''
    const { json } = await fetchData(route + query, body)
    const parsed = contracts[route].safeParse(json)
    if (!parsed.success) throw new ApiError(200)
    return parsed.data as Result<K>
  }

  function close() {
    closing = true
    credential = ''
    managed?.clear()
    lifetime.abort()
  }
  return {
    port, close, managed: !!managed,
    async identify() {
      if (managed) return managed.check()
      const { json, scope } = await fetchData('models/status')
      const parsed = scopeSchema.safeParse(scope)
      if (!parsed.success || !contracts['models/status'].safeParse(json).success) throw new ApiError(200)
      return { scope:parsed.data, seconds:null }
    },
    async logout(keepalive = false) {
      closing = true
      try { await managed?.logout(keepalive) }
      finally { close() }
    },
    read: <K extends Exclude<Route, 'scan' | 'generate' | 'comparison'>>(route: K, params?: EventQuery) => request(route, undefined, params),
    compare: async (id: Result<'comparison'>['case']) => {
      const result = await request('comparison', JSON.stringify({ case: id }))
      if (result.case !== id) throw new ApiError(200)
      return result
    },
    generate: async (text: string, consent: boolean) => {
      const { body, issue } = prepareGeneration(text, consent)
      if (issue) throw new ApiError(422)
      const result = await request('generate', body)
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
