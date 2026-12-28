import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { LanguageProvider } from './i18n'
import { LanguageCoverage } from './LanguageCoverage'

const render = (modelVersion?: string) => renderToStaticMarkup(
  <LanguageProvider><LanguageCoverage modelVersion={modelVersion}/></LanguageProvider>,
)

describe('language evidence', () => {
  it('distinguishes V1 synthetic classifier errors from vocabulary probes', () => {
    const copy = render('aegis-m03-v1')
    expect(copy).toContain('M04 synthetic tests')
    expect(copy).toContain('benign English')
    expect(copy).toContain('No Hindi features matched')
    expect(copy).toContain('missed some threats in Romanized Hinglish')
    expect(copy).toContain('M04 and M05 did not evaluate Bengali')
    expect(copy).toContain('M07.2 probe')
    expect(copy).toContain('In mixed text, a match can cover just one fragment')
    expect(copy).not.toMatch(/\d\s*%|confidence|probability/i)
  })

  it.each([undefined, 'other-model'])('withholds V1 findings for %s', model => {
    const copy = render(model)
    expect(copy).toContain('not been independently validated')
    expect(copy).not.toMatch(/aegis-m03-v1|M04|M07\.2/)
  })
})
