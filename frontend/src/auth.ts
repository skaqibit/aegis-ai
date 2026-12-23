import { z } from 'zod'
import { ApiError, launchId, send } from './transport'

export const scopeSchema = z.enum(['dashboard', 'scan'])
export type Scope = z.infer<typeof scopeSchema>
const status = z.strictObject({
  authenticated: z.literal(true), authentication_type: z.literal('session'), scope: scopeSchema,
  idle_remaining_seconds: z.int().positive().max(3600),
  absolute_remaining_seconds: z.int().positive().max(86400),
})
const grant = status.extend({ token: z.string().regex(/^ags1\.[0-9a-f]{64}$/) })
const ticket = z.strictObject({
  request_id: z.string().regex(/^[0-9a-f]{32}$/), code: z.string().regex(/^\d{8}$/), scope: scopeSchema,
})
const pending = z.strictObject({ approved: z.boolean() })
const revoked = z.strictObject({ revoked: z.literal(true) })

function checked<T>(schema: z.ZodType<T>, json: unknown) {
  const parsed = schema.safeParse(json)
  if (!parsed.success) throw new ApiError(200)
  return parsed.data
}

function hex(bytes: Uint8Array) {
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('')
}

export async function pairingProof() {
  const verifier = hex(crypto.getRandomValues(new Uint8Array(32)))
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier))
  return { verifier, challenge: hex(new Uint8Array(digest)) }
}

async function pairRequest(action: 'start'|'status'|'cancel'|'claim'|'manual', data: object, signal: AbortSignal) {
  if (!launchId) throw new ApiError(403)
  return (await send(Number(location.port), 'auth/pair/' + action, signal,
    { body:JSON.stringify(data) })).json
}

export async function manual(code: string, signal: AbortSignal) {
  const value = checked(grant, await pairRequest('manual', { code }, signal))
  if (value.scope !== 'dashboard') throw new ApiError(403)
  return value.token
}

export async function pair(scope: Scope, stop: AbortSignal, show: (code: string) => void) {
  const { challenge, verifier } = await pairingProof()
  const signal = AbortSignal.any([stop, AbortSignal.timeout(60000)])
  const item = checked(ticket, await pairRequest('start', { challenge, scope }, signal))
  if (item.scope !== scope) throw new ApiError(403)
  const proof = { request_id:item.request_id, verifier }
  let submitted = false
  try {
    show(item.code.slice(0,4) + ' ' + item.code.slice(4))
    while (!signal.aborted) {
      await new Promise<void>(resolve => {
        function finish() {
          clearTimeout(timer)
          signal.removeEventListener('abort', finish)
          resolve()
        }
        const timer = setTimeout(finish, 1000)
        signal.addEventListener('abort', finish, { once:true })
      })
      if (signal.aborted) break
      const reply = await pairRequest('status', { request_id:item.request_id }, signal)
      if (checked(pending, reply).approved) {
        submitted = true
        const value = checked(grant, await pairRequest('claim', proof, signal))
        if (value.scope !== scope) throw new ApiError(403)
        return value.token
      }
    }
    throw new ApiError(401)
  } finally {
    if (!submitted) void pairRequest('cancel', proof, AbortSignal.timeout(3000)).catch(() => {})
  }
}

// The session secret stays in this closure. Only one rotation may be in
// progress. Never rotate beneath an in-flight scan or generation request.
export function session(port: number, initial: string, signal: AbortSignal) {
  let credential = initial
  let scope: Scope | undefined
  let rotation: Promise<void> | undefined
  let lastRotation = Date.now()
  let operations = 0
  let closing = false

  function verify(info: z.infer<typeof status>) {
    if (scope && scope !== info.scope) throw new ApiError(403)
    scope = info.scope
    return { scope, seconds: Math.min(info.idle_remaining_seconds, info.absolute_remaining_seconds) }
  }

  async function rotate() {
    const reply = await send(port, 'auth/rotate', signal, { credential, body:'{}' })
    const fresh = checked(grant, reply.json)
    verify(fresh)
    if (signal.aborted) throw new ApiError(401)
    credential = fresh.token
    lastRotation = Date.now()
  }

  async function run(route: string, body?: string) {
    if (rotation) await rotation
    if (closing || signal.aborted) throw new ApiError(401)
    operations++
    try {
      return await send(port, route, signal, { body, credential })
    } finally {
      operations--
    }
  }

  return {
    run,
    async check() {
      if (!closing && !rotation && !operations && scope && Date.now() - lastRotation >= 600000) {
        rotation = rotate().finally(() => { rotation = undefined })
      }
      const reply = await run('auth/me')
      return verify(checked(status, reply.json))
    },
    clear() { closing = true; credential = '' },
    async logout(keepalive: boolean) {
      closing = true
      if (rotation) await rotation
      const value = credential
      credential = ''
      if (!value) throw new ApiError(401)
      const response = await send(port, 'auth/logout', AbortSignal.timeout(5000),
        { credential:value, body:'{}', keepalive })
      checked(revoked, response.json)
    },
  }
}
