import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import type { Classification, Result } from '../contracts'
import { LanguageProvider } from '../i18n'
import { FrozenReport } from './Laboratory'

// Small arithmetic fixtures only. The browser test checks the actual pinned aggregates.
const sample: Classification = {
  rows: 4, confusion_matrix: [[1, 1], [0, 2]],
  accuracy: 3/4, precision: 2/3, recall: 1, f1: 4/5, fpr: 1/2,
}
const report: Result<'models/metrics'> = {
  model_version: 'aegis-m03-v1', cutoff: 0.6,
  validation: sample, publisher_held_out: sample, synthetic: sample,
  hybrid: {
    rows: 4, counts: { ALLOW: 1, REVIEW: 2, BLOCK: 1 }, review_burden: 1/2,
    suspicious_allowed: 0, suspicious_rows: 2, denied: 1, denied_blocked: 1,
  },
}
const render = (changes: Partial<typeof report> = {}) => renderToStaticMarkup(
  <LanguageProvider><FrozenReport report={{ ...report, ...changes }} timings={null}/></LanguageProvider>,
)

describe('Laboratory evidence', () => {
  it('keeps measured zero counts and distinguishes missing timings from zero latency', () => {
    const html = render()
    expect(html).toContain('Accuracy · 3 / 4')
    expect(html).toContain('66.7%')
    expect(html).toContain('0.800')
    expect(html).toContain('0 / 2')
    expect(html).toContain('Pinned historical inference timings unavailable.')
    expect(html).not.toMatch(/Single-input inference|P95|different model/)
  })
  it.each([
    { rows: 0, confusion_matrix: [[0, 0], [0, 0]] },
    { confusion_matrix: [[2, 0], [2, 0]], accuracy: 0.5, precision: 0, recall: 0, f1: 0, fpr: 0 },
    { rows: 5 }, { accuracy: 1 }, { precision: 1 }, { recall: 0 }, { fpr: 0 }, { f1: 1 },
  ] satisfies Partial<Classification>[])('withholds unsupported classifier evidence %#', change => {
    const html = render({ synthetic: { ...sample, ...change } })
    expect(html).toContain('Data unavailable')
    expect(html).not.toMatch(/%|M07\.2|M05/)
  })
  it.each([{ rows: 0 }, { review_burden: 0 }, { suspicious_rows: 0 }, { denied: 0 },
    { denied_blocked: 2 }, { suspicious_allowed: 2 }])('rejects inconsistent hybrid counts or burden %#', change => {
    expect(render({ hybrid: { ...report.hybrid, ...change } })).toContain('Data unavailable')
  })
})
