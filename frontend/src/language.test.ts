import { describe, expect, it } from 'vitest'
import { prepare } from './api'
import { languages, messages, translate } from './messages'
import { explanations, usableScore } from './reasons'

describe('language and evidence', () => {
  it('keeps UI languages and translated placeholders consistent', () => {
    expect(Object.keys(languages)).toEqual(['en', 'hi', 'bn'])
    const fields = (text: string) => text.match(/\{\w+\}/g)?.sort()
    for (const [key, pair] of Object.entries(messages)) {
      expect(pair[0]).toMatch(/\p{Script=Devanagari}/u)
      expect(pair[1]).toMatch(/\p{Script=Bengali}/u)
      for (const value of pair) expect(fields(value)).toEqual(fields(key))
    }
    expect(translate('en', 'Command Center')).toBe('Command Center')
  })
  it('includes native explanations for the complete v1 reason set', () => {
    expect(Object.keys(explanations)).toHaveLength(24)
    for (const message of Object.values(explanations)) {
      expect(message.hi).toMatch(/\p{Script=Devanagari}/u)
      expect(message.bn).toMatch(/\p{Script=Bengali}/u)
      expect(message.en).toBeTruthy()
    }
  })
  it.each(['', 'en', 'hi', 'bn'] as const)('preserves mixed characters with hint "%s"', hint => {
    const text = 'ক ক नम नम 🌈 ABC'
    const { body, issue } = prepare(text, hint)
    expect(issue).toBe('')
    expect(JSON.parse(body)).toEqual(hint ? { text, language_hint: hint } : { text })
  })
  it('suppresses intercept-only and unavailable scores even from older responses', () => {
    const item = { detector_status: 'AVAILABLE', feature_coverage: 1, score: 0 } as const
    expect(usableScore(item)).toBe(0)
    expect(usableScore({ ...item, score: null })).toBeNull()
    expect(usableScore({ ...item, feature_coverage: 0 })).toBeNull()
    expect(usableScore({ ...item, feature_coverage: null })).toBeNull()
    expect(usableScore({ ...item, detector_status: 'INSUFFICIENT_COVERAGE' })).toBeNull()
  })
})
