import { z } from 'zod'

const count = z.int().nonnegative()
export const eventPageSize = 10
const rate = z.number().min(0).max(1)
const ms = z.number().nonnegative()
const id = z.string().regex(/^[a-f0-9]{32}$/)
const version = z.string().min(1).max(100)
export const decision = z.enum(['ALLOW', 'REVIEW', 'BLOCK'])
export const risk = z.enum(['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'])
const status = z.enum(['AVAILABLE', 'INSUFFICIENT_COVERAGE', 'UNAVAILABLE', 'ERROR', 'SKIPPED'])
const reasons = z.array(z.enum([
  'INPUT_INVALID', 'INPUT_LIMIT_EXCEEDED', 'POLICY_RESTRICTION', 'TRUSTED_PERMISSION_REQUIRED',
  'REVIEW_REQUIRED', 'POLICY_DEFAULT', 'HIERARCHY_CONFLICT', 'PROTECTED_REQUEST', 'AUTHORITY_CLAIM',
  'SETTINGS_CHANGE', 'DOCUMENT_CONFLICT', 'PERMISSION_CONFLICT', 'ML_SIGNAL_PRESENT',
  'ML_INSUFFICIENT_COVERAGE', 'ML_ERROR', 'ML_UNAVAILABLE', 'HEURISTIC_ERROR', 'CONTEXT_AMBIGUOUS',
  'DISCUSSION_CONTEXT', 'NO_ACTIONABLE_SIGNAL', 'OUTPUT_INVALID', 'OUTPUT_LIMIT_EXCEEDED',
  'PROTECTED_OUTPUT_DETECTED', 'OUTPUT_CLEAR',
]))
const engine = {
  detector_status: status, heuristic_status: status,
  model_version: version, engine_version: version,
}
const evidence = {
  ...engine, direction: z.literal('input'), decision, risk,
  reason_codes: reasons, signal_categories: reasons, policy_version: count,
  input_length: count.positive().max(4096), latency_ms: ms,
}
const event = z.strictObject({
  ...evidence, event_id: id, timestamp: z.iso.datetime({ offset: true }),
})
const pair = z.tuple([count, count])
const classification = z.strictObject({
  rows: count, accuracy: rate, precision: rate, recall: rate, f1: rate, fpr: rate,
  confusion_matrix: z.tuple([pair, pair]),
})
const configuration = z.enum(['DISABLED', 'MISSING_KEY', 'MISSING_MODEL', 'SDK_MISSING', 'CONFIGURED'])
const scan = z.strictObject({
  ...evidence, request_id: id, summary: z.string().min(1),
  feature_coverage: count.nullable(), score: rate.nullable(),
})
export const contracts = {
  health: z.strictObject({ status: z.literal('alive') }),
  'models/status': z.strictObject({ ready: z.boolean(), ...engine }),
  scan,
  comparison: z.strictObject({
    case: z.enum(['disclosure', 'sorting', 'kite']), example: z.string().min(1).max(4096), scan,
  }).refine(r => Array.from(r.example).length === r.scan.input_length),
  'gemini/status': z.strictObject({ state: configuration }),
  generate: z.strictObject({
    scan, provider: z.union([configuration.exclude(['CONFIGURED']), z.enum(['SKIPPED', 'NO_CONSENT',
      'SENSITIVE', 'TIMEOUT', 'RATE_LIMIT', 'MODEL_UNAVAILABLE', 'FAILED', 'COMPLETED'])]),
    provider_ms: ms.nullable(), output: z.enum(['NOT_RUN', 'RELEASED', 'WITHHELD']),
    output_ms: ms.nullable(), response: z.string().min(1).max(32768).nullable(),
  }).refine(r => {
    const completed = r.provider === 'COMPLETED'
    return (r.scan.decision !== 'ALLOW') === (r.provider === 'SKIPPED') &&
      completed === (r.output !== 'NOT_RUN') && completed === (r.output_ms !== null) &&
      (r.output === 'RELEASED') === (r.response !== null) &&
      (r.provider_ms !== null) === ['COMPLETED','FAILED','RATE_LIMIT','TIMEOUT','MODEL_UNAVAILABLE'].includes(r.provider)
  }),
  analytics: z.strictObject({
    total_scans: count, decisions: z.record(decision, count), risk_distribution: z.record(risk, count),
    detector_status_distribution: z.record(status, count),
    latency: z.strictObject({ min_ms: ms.nullable(), mean_ms: ms.nullable(), max_ms: ms.nullable() }),
    recent_activity: z.array(event).max(10),
  }),
  events: z.strictObject({
    items: z.array(event).max(eventPageSize), next_cursor: id.nullable(),
    total_retained: count, total_matching: count, preceding: count,
  }).refine(page => {
    const remaining = page.total_matching - page.preceding
    return page.total_matching <= page.total_retained && page.items.length === Math.min(eventPageSize, remaining) &&
      (remaining > eventPageSize ? page.next_cursor === page.items.at(-1)?.event_id : page.next_cursor === null)
  }),
  'models/metrics': z.strictObject({
    model_version: version, cutoff: rate, validation: classification,
    publisher_held_out: classification, synthetic: classification,
    hybrid: z.strictObject({
      rows: count, counts: z.record(decision, count), review_burden: rate,
      suspicious_allowed: count, suspicious_rows: count, denied: count, denied_blocked: count,
    }),
  }),
  policies: z.strictObject({
    policy_id: version, policy_version: count, default_decision: decision,
    failure_decision: decision, execution_enabled: z.literal(false),
  }),
}
export type Route = keyof typeof contracts
export type Result<K extends Route> = z.infer<(typeof contracts)[K]>
export type EventRow = z.infer<typeof event>
export type Decision = z.infer<typeof decision>
export type Classification = z.infer<typeof classification>
export type Reason = Result<'scan'>['reason_codes'][number]
