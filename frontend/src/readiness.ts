import type { Query } from './data'
import type { Result } from './contracts'
import type { Message } from './messages'

type ModelQuery = Query<Result<'models/status'>>

// A status snapshot describes the service, never a verdict or scientific validation.
export function readiness({ data, error }: ModelQuery) {
  if (error) return 'unknown'
  if (!data) return 'checking'
  const { ready, detector_status: ml, heuristic_status: rules } = data
  if (ready) return ml === 'AVAILABLE' && rules === 'AVAILABLE' ? 'ready' : 'unknown'
  if (ml === 'UNAVAILABLE' || rules === 'UNAVAILABLE') return 'unavailable'
  if ((ml === 'ERROR' || rules === 'ERROR') &&
      [ml, rules].every(status => status === 'ERROR' || status === 'AVAILABLE')) return 'error'
  return 'unknown'
}

export function canInspect(state: ReturnType<typeof readiness>) {
  return state === 'ready' || state === 'error'
}

export const labels = {
  checking: 'Checking model…',
  ready: 'Model ready',
  unavailable: 'Detector unavailable',
  error: 'Last inspection failed',
  unknown: 'Model status unknown',
} as const satisfies Record<ReturnType<typeof readiness>, Message>
