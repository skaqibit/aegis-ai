import { expect, it, vi } from 'vitest'
import { ApiError } from './api'
import { contracts, type Result } from './contracts'
import { translate } from './messages'
import { canInspect, labels, readiness } from './readiness'

type Snapshot = Result<'models/status'>
const data: Snapshot = {
  ready: true, detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
  model_version: 'fixture', engine_version: 'fixture',
}
const retry = vi.fn()

it('allows deliberate inspection only when ready or recovering', () => {
  expect((Object.keys(labels) as Array<keyof typeof labels>).filter(canInspect)).toEqual(['ready', 'error'])
})

it('requires a current affirmative response and both available detectors', () => {
  expect(readiness({ retry })).toBe('checking')
  expect(readiness({ data, retry })).toBe('ready')
  expect(readiness({ data, error: new ApiError(0), retry })).toBe('unknown')
  expect(readiness({ data: { ...data, ready: false }, retry })).toBe('unknown')
  for (const field of ['detector_status', 'heuristic_status'] as const) {
    const state = (value: Snapshot[typeof field], ready = false) =>
      readiness({ data: { ...data, ready, [field]: value }, retry })
    expect(state('ERROR', true)).toBe('unknown')
    expect(state('UNAVAILABLE', true)).toBe('unknown')
    expect(state('INSUFFICIENT_COVERAGE')).toBe('unknown')
    expect(state('SKIPPED')).toBe('unknown')
    expect(state('ERROR')).toBe('error')
    expect(state('UNAVAILABLE')).toBe('unavailable')
  }
  expect(readiness({ data: { ...data, ready: false, detector_status: 'ERROR', heuristic_status: 'UNAVAILABLE' }, retry })).toBe('unavailable')
  expect(retry).not.toHaveBeenCalled()
})

it('rejects malformed snapshots at the transport contract', () => {
  for (const value of [{ ready: true }, { ...data, ready: 1 }, { ...data, detector_status: 'NEW' }])
    expect(contracts['models/status'].safeParse(value).success).toBe(false)
})

it('distinguishes every state in each supported locale', () => {
  for (const language of ['en', 'hi', 'bn'] as const)
    expect(new Set(Object.values(labels).map(key => translate(language, key))).size).toBe(5)
})
