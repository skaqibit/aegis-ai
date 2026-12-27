import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, client, prepare, prepareGeneration, validPort } from './api'
import { contracts } from './contracts'
import cases from '../../tests/input_cases.json'

afterEach(() => vi.unstubAllGlobals())

describe('local input', () => {
  it.each(cases)('matches the shared input contract for $id', async row => {
    const text = row.unit.repeat(row.repeat)
    const api = client(8000)
    const fetcher = vi.fn<typeof fetch>(async () => Response.json({}, { status: 413 }))
    vi.stubGlobal('fetch', fetcher)

    async function check(route: string, input: ReturnType<typeof prepare>, expected: object, overhead: number,
                         send: () => Promise<unknown>) {
      expect(input.length).toBe(row.length)
      expect(input.bytes).toBe(row.scanBytes + overhead)
      expect(!input.issue).toBe(row.valid)
      expect(JSON.parse(input.body)).toEqual(expected)
      if (!row.valid) {
        await expect(Promise.resolve().then(send)).rejects.toMatchObject({ status: 422 })
        expect(fetcher).not.toHaveBeenCalled()
        return
      }
      await expect(send()).rejects.toMatchObject({ status: 413 })
      expect(fetcher).toHaveBeenCalledOnce()
      const [url, init] = fetcher.mock.calls[0]
      expect(String(url)).toMatch('/api/v1/' + route)
      expect(init?.body).toBe(input.body)
      expect(Buffer.byteLength(input.body)).toBe(input.bytes)
      fetcher.mockClear()
    }
    for (const hint of ['', 'en', 'hi', 'bn'] as const) {
      await check('scan', prepare(text, hint), hint ? { text, language_hint: hint } : { text },
        hint ? 21 : 0, () => api.scan(text, hint))
    }
    for (const consent of [false, true]) {
      await check('generate', prepareGeneration(text, consent), { text, consent },
        consent ? 15 : 16, () => api.generate(text, consent))
    }
  })
  it('preserves original whitespace, code points and UTF-8', () => {
    const text = ' \t🌈क\n'
    const input = prepare(text, 'hi')
    expect(input.length).toBe(5)
    expect(input.issue).toBe('')
    expect(JSON.parse(input.body)).toEqual({ text, language_hint: 'hi' })
    expect(input.bytes).toBe(Buffer.byteLength(input.body))
    expect(prepare('🌈'.repeat(4096), '').issue).toBe('')
    expect(prepare('🌈'.repeat(4097), '').issue).toBeTruthy()
  })
  it.each(['', ' \r\n', '\ud800', 'x\u0000', '\u009f'])('rejects invalid input %#', async text => {
    const spy = vi.fn()
    vi.stubGlobal('fetch', spy)
    expect(() => client(8000).scan(text, '')).toThrow(ApiError)
    await expect(client(8000).generate(text, true)).rejects.toMatchObject({ status: 422 })
    expect(spy).not.toHaveBeenCalled()
  })
  it.each(['0','65536','123@host','//example.org','80/path','-1'])('rejects invalid ports %#', value => {
    expect(validPort(value)).toBe(false)
  })
})

describe('transport', () => {
  it('encodes only the bounded history parameters, with opt-in counts', async () => {
    const page = { items: [], next_cursor: null, total_retained: 12, total_matching: 0, preceding: 0 }
    vi.stubGlobal('fetch', vi.fn(async () => Response.json(page)))
    const params = { decision: 'ALLOW', risk: 'LOW', start: '2026-12-25T10:00:00+05:30',
      end: '2026-12-26T10:00:00Z', q: '%_&+?=', cursor: 'a'.repeat(32) } as const
    expect(await client(8000).read('events', params)).toEqual(page)
    const url = new URL(String(vi.mocked(fetch).mock.calls[0][0]))
    expect(Object.fromEntries(url.searchParams)).toEqual({ ...params, limit: '10', include_counts: 'true' })
    for (const invalid of [{ total_matching: 13 }, { preceding: 1 }, { total_retained: -1 },
      { total_matching: 1 }, { next_cursor: params.cursor }, { extra: true }]) {
      expect(contracts.events.safeParse({ ...page, ...invalid }).success).toBe(false)
    }
  })
  it('sends one bearer per protected call and no cookies or health credentials', async () => {
    const fetcher = vi.fn(async () => Response.json({status:'alive'}))
    vi.stubGlobal('fetch', fetcher)
    const api = client(8000, crypto.randomUUID())
    await api.read('health')
    await expect(api.read('events')).rejects.toMatchObject({status:200})
    const calls = vi.mocked(fetch).mock.calls
    expect((calls[0][1]?.headers as Headers).has('Authorization')).toBe(false)
    expect((calls[1][1]?.headers as Headers).has('Authorization')).toBe(true)
    expect(calls[1][1]).toMatchObject({ cache:'no-store', credentials:'omit', redirect:'error' })
  })
  it.each([401,403,413,422,429,503])('sanitizes HTTP %i without retrying', async status => {
    const fetcher = vi.fn(async () => Response.json({error:{code:'PRIVATE'}}, {status}))
    vi.stubGlobal('fetch', fetcher)
    const denied = vi.fn()
    const error = await client(8000, crypto.randomUUID(), denied).scan('🌈', '').catch(e => e)
    expect(error.status).toBe(status)
    expect(error.message).not.toContain('PRIVATE')
    expect(denied).toHaveBeenCalledTimes([401,403].includes(status) ? 1 : 0)
    expect(fetcher).toHaveBeenCalledTimes(1)
  })
  it('treats network loss as unavailable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new Error('private')))
    await expect(client(8000).read('health')).rejects.toMatchObject({status:0})
  })
  it('rejects unexpected fields, invalid policy and incomplete data', () => {
    expect(contracts.health.safeParse({status:'alive',extra:true}).success).toBe(false)
    expect(contracts.policies.safeParse({policy_id:'test',policy_version:1,execution_enabled:true,
      default_decision:'ALLOW',failure_decision:'REVIEW'}).success).toBe(false)
    expect(contracts.analytics.safeParse({total_scans:0}).success).toBe(false)
    expect(contracts.events.safeParse({items:[],next_cursor:'invalid'}).success).toBe(false)
  })
})

describe('protected generation', () => {
  const scan = {
    direction:'input', decision:'ALLOW', risk:'LOW', reason_codes:[], signal_categories:[],
    policy_version:1, detector_status:'AVAILABLE', heuristic_status:'AVAILABLE',
    model_version:'test', engine_version:'test', input_length:1, latency_ms:0,
    request_id:'0'.repeat(32), summary:'test', feature_coverage:1, score:null,
  }
  const released = {scan, provider:'COMPLETED', provider_ms:0, output:'RELEASED', output_ms:0, response:'example'}
  it('rejects provider text on a hold or withheld inspection', () => {
    expect(contracts.generate.safeParse(released).success).toBe(true)
    for (const decision of ['REVIEW','BLOCK']) {
      expect(contracts.generate.safeParse({...released, scan:{...scan, decision}}).success).toBe(false)
    }
    expect(contracts.generate.safeParse({...released, output:'WITHHELD'}).success).toBe(false)
  })
  it('rejects unsolicited generated text without retry', async () => {
    const fetcher = vi.fn(async () => Response.json(released))
    vi.stubGlobal('fetch', fetcher)
    await expect(client(8000).generate('a', false)).rejects.toMatchObject({status:200})
    expect(fetcher).toHaveBeenCalledTimes(1)
  })
})
