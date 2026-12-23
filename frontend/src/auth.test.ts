import { createHash, randomBytes } from 'node:crypto'
import { afterEach, expect, it, vi } from 'vitest'
import { pairingProof, session } from './auth'

const info = {
  authenticated:true, authentication_type:'session', scope:'scan',
  idle_remaining_seconds:200, absolute_remaining_seconds:80,
}
const token = () => 'ags1.' + randomBytes(32).toString('hex')
const open = () => session(8123, token(), new AbortController().signal)

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

it('commits to a fresh verifier for each attempt', async () => {
  const a = await pairingProof()
  const b = await pairingProof()
  expect(a.verifier.length).toBe(64)
  expect(a.challenge === b.challenge).toBe(false)
  expect(createHash('sha256').update(a.verifier).digest('hex') === a.challenge).toBe(true)
})

it.each([{scope:'unknown'}, {authenticated:false}, {idle_remaining_seconds:0},
  {absolute_remaining_seconds:-1}, {authentication_type:'bearer'}])('rejects invalid status %#', async bad => {
  vi.stubGlobal('fetch', async () => Response.json({...info,...bad}))
  await expect(open().check()).rejects.toMatchObject({status:200})
})

it('uses the earlier deadline and rejects scope changes', async () => {
  const auth = open()
  vi.stubGlobal('fetch', async () => Response.json(info))
  expect(await auth.check()).toEqual({scope:'scan',seconds:80})
  vi.stubGlobal('fetch', async () => Response.json({...info,scope:'dashboard'}))
  await expect(auth.check()).rejects.toMatchObject({status:403})
})

it('serializes rotation, blocks new work on logout and revokes the successor', async () => {
  const now = vi.spyOn(Date,'now').mockReturnValue(100)
  const auth = open()
  const successor = token()
  let rotations = 0, revoked = false
  let release!: (reply: Response) => void
  const pending = new Promise<Response>(done => { release = done })
  vi.stubGlobal('fetch', async (url: string, init: RequestInit) => {
    if (url.endsWith('/rotate')) { rotations++; return pending }
    if (url.endsWith('/logout')) {
      revoked = new Headers(init.headers).get('Authorization') === 'Bearer ' + successor
      return Response.json({revoked})
    }
    return Response.json(info)
  })
  await auth.check()
  now.mockReturnValue(600100)
  const checks = Promise.allSettled([auth.check(), auth.check(), auth.run('analytics')])
  const logout = auth.logout(false)
  release(Response.json({...info,token:successor}))
  await logout
  expect((await checks).every(result => result.status === 'rejected')).toBe(true)
  expect(rotations).toBe(1)
  expect(revoked).toBe(true)
  await expect(auth.check()).rejects.toMatchObject({status:401})
})

it('never retries an expired credential', async () => {
  const api = vi.fn(async () => Response.json({}, {status:401}))
  vi.stubGlobal('fetch', api)
  await expect(open().check()).rejects.toMatchObject({status:401})
  expect(api).toHaveBeenCalledTimes(1)
})
