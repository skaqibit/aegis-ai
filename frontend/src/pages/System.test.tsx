import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it, vi } from 'vitest'
import { LanguageProvider } from '../i18n'
import { Developer } from './System'

const api = vi.hoisted(() => ({ managed: false, port: 8123 }))
vi.mock('../data', () => ({ useSession: () => ({ api }) }))

it.each([true, false])('keeps Developer Hub guidance local for managed=%s', managed => {
  api.managed = managed
  const html = renderToStaticMarkup(<LanguageProvider><Developer/></LanguageProvider>)
  expect(html).not.toContain('/docs')
  expect(html).not.toContain('/openapi.json')
  if (managed) {
    expect(html).toContain('launcher disables Swagger')
    expect(html).toContain('Only API clients')
    expect(html).not.toContain('AEGIS_API_KEY')
  } else {
    expect(html).toContain('development mode')
    expect(html).toContain('$env:AEGIS_API_KEY')
    expect(html).not.toContain('revealed by R')
  }
})
