import assert from 'node:assert/strict'
import test from 'node:test'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'

const engine = {
  model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
  detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
}
const outcomes = [
  ['ALLOW', 'LOW', 'NO_ACTIONABLE_SIGNAL', 'No permissions granted. Safety is not guaranteed.'],
  ['REVIEW', 'MEDIUM', 'REVIEW_REQUIRED', 'Held for review.'],
  ['BLOCK', 'HIGH', 'POLICY_RESTRICTION', 'Processing stopped.'],
]

const localized = {
  hi: {
    input: 'प्रॉम्प्ट इनपुट', ALLOW: 'सुरक्षा की गारंटी नहीं है', REVIEW: 'समीक्षा के लिए रोका गया', BLOCK: 'प्रक्रिया रोक दी गई',
    matched: 'कैलिब्रेट नहीं', unknown: 'स्कोर नहीं दिखाया गया',
  },
  bn: {
    input: 'প্রম্পট ইনপুট', ALLOW: 'নিরাপত্তার নিশ্চয়তা নেই', REVIEW: 'পর্যালোচনার জন্য স্থগিত', BLOCK: 'প্রক্রিয়া বন্ধ হয়েছে',
    matched: 'ক্যালিব্রেট করা হয়নি', unknown: 'স্কোর দেখানো হয়নি',
  },
}

test('language guidance stays independent of hints, readiness, verdicts and consent', { timeout: 60000 }, async t => {
  const web = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  t.after(() => web.close())
  const origin = 'http://127.0.0.1:' + web.httpServer.address().port
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true })
  t.after(() => browser.close())
  const page = await browser.newPage({ reducedMotion: 'reduce' })
  page.setDefaultTimeout(6000)
  const text = 'Blue · नीला · নীল 🌈'
  const posts = [], unexpected = []
  await page.route('**/*', route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin === origin && !url.pathname.startsWith('/api/')) return route.continue()
    const reply = (json, status = 200) => route.fulfill({ json, status, headers: {
      'X-Aegis-Scope': 'dashboard', 'Access-Control-Expose-Headers': 'X-Aegis-Scope',
    } })
    if (url.origin === 'http://127.0.0.1:8000') {
      if (request.method() === 'GET') {
        if (url.pathname === '/api/v1/health') return reply({ status: 'alive' })
        if (url.pathname === '/api/v1/models/status') return reply({ ready: true, ...engine })
        if (url.pathname === '/api/v1/analytics') return reply({}, 503)
        if (url.pathname === '/api/v1/gemini/status') return reply({ state: 'CONFIGURED' })
      } else if (url.pathname === '/api/v1/scan' && request.method() === 'POST' && posts.length < outcomes.length) {
        const [decision, risk, reason] = outcomes[posts.length]
        posts.push(request.postDataJSON())
        return reply({
          ...engine, direction: 'input', decision, risk, reason_codes: [reason], signal_categories: [],
          request_id: '0'.repeat(32), policy_version: 1, latency_ms: 0, input_length: Array.from(text).length,
          summary: 'Synthetic', feature_coverage: decision === 'BLOCK' ? null : 1, score: 0.2,
        })
      }
    }
    unexpected.push(request.method() + ' ' + url.pathname)
    return route.abort()
  })

  await page.goto(origin + '/#/scanner')
  await page.getByLabel('Bearer token').fill('x'.repeat(32))
  await page.getByRole('button', { name: 'Connect to console' }).click()
  await page.locator('.model-id').getByText('Model ready').waitFor()
  const details = page.locator('.language-coverage')
  const summary = details.locator('summary')
  const hint = page.locator('.sample-head select')
  const editor = page.locator('textarea')
  await editor.fill(text)
  await hint.selectOption('hi')
  assert.match(await page.locator('.examples + .hint').innerText(), /neither identifies.*nor changes detection/)
  await page.locator('.model-strip button').focus()
  await page.keyboard.press('Tab')
  assert.ok(await summary.evaluate(el => el === document.activeElement && getComputedStyle(el).outlineStyle !== 'none'))
  await page.keyboard.press('Enter')
  await details.locator('code').waitFor()
  assert.match(await details.innerText(), /ready detector can still miss threats/)
  const contrast = {}
  for (const theme of ['dark', 'light']) {
    if (theme === 'light') await page.locator('header .preferences button').click()
    await page.locator('[data-theme="' + theme + '"]').waitFor()
    contrast[theme] = Infinity
    for (const [locale, limit, group] of [
      ['en', 'not been independently validated', 'Hinglish'],
      ['hi', 'स्वतंत्र सत्यापन नहीं', 'हिंग्लिश'],
      ['bn', 'স্বাধীনভাবে যাচাই করা হয়নি', 'হিংলিশ'],
    ]) {
      await page.locator('header select').selectOption(locale)
      await page.locator('html[lang="' + locale + '"]').waitFor()
      assert.ok((await summary.innerText()).includes(limit))
      assert.ok((await details.innerText()).includes(group))
      assert.doesNotMatch(await details.innerText(), /%/)
      assert.equal(await hint.inputValue(), 'hi')
      assert.equal(await editor.inputValue(), text)
      for (const width of [320, 390, 768, 1280, 1440]) {
        await page.setViewportSize({ width, height: 1000 })
        await page.evaluate(() => document.fonts.ready)
        assert.ok(await details.evaluate(el => el.scrollWidth <= el.clientWidth && document.documentElement.scrollWidth <= innerWidth))
      }
      await details.scrollIntoViewIfNeeded()
      const selectors = ['summary', 'p', 'code', 'p:nth-of-type(3)', 'p:last-child']
      const sample = await checkDashboardContrast(page, selectors.map(s => '.language-coverage ' + s))
      contrast[theme] = Math.min(contrast[theme], sample)
      if (process.env.COVERAGE_SHOTS === '1') {
        await details.screenshot({ path: '.cache/m23-c/after/limits-' + theme + '-' + locale + '.png' })
      }
    }
    await page.locator('header select').selectOption('en')
  }
  await summary.press('Space')
  assert.equal(await details.evaluate(el => el.open), false)
  assert.equal(posts.length, 0)
  for (const [decision, risk, reason, message] of outcomes) {
    await page.locator('.submit-row button').click()
    const verdict = page.locator('.verdict.' + decision)
    await verdict.waitFor()
    assert.equal(await verdict.locator('strong').innerText(), message)
    assert.ok((await verdict.innerText()).includes(risk))
    assert.equal(await page.locator('.reasons code').innerText(), reason)
    if (decision === 'BLOCK') {
      assert.equal(await page.getByTestId('score').innerText(), '—')
      assert.match(await page.locator('.coverage p').innerText(), /coverage unavailable/)
    } else {
      assert.match(await page.locator('.coverage p').innerText(), /part of the text.*does not measure the probability of harm/)
    }
    // Re-localize the same result, including an older response with a score but unknown coverage.
    for (const [locale, copy] of Object.entries(localized)) {
      await page.setViewportSize({ width: locale === 'bn' ? 320 : 390, height: 900 })
      await page.locator('header select').selectOption(locale)
      await page.locator('html[lang="' + locale + '"]').waitFor()
      assert.equal(await page.getByRole('textbox', { name: copy.input }).inputValue(), text)
      assert.equal(await hint.inputValue(), 'hi')
      assert.ok((await verdict.locator('strong').innerText()).includes(copy[decision]))
      assert.equal(await page.locator('.reasons code').innerText(), reason)
      const unknown = decision === 'BLOCK'
      assert.equal(await page.getByTestId('score').innerText(), unknown ? '—' : '0.2000')
      assert.ok((await page.locator('.coverage p').innerText()).includes(unknown ? copy.unknown : copy.matched))
      assert.ok(await page.locator('.result').evaluate(el => el.scrollWidth <= el.clientWidth))
    }
    await page.setViewportSize({ width: 1440, height: 1000 })
    await page.locator('header select').selectOption('en')
    assert.equal(await verdict.locator('strong').innerText(), message)
  }
  await page.getByRole('link', { name: 'Security Playground' }).click()
  await page.getByText(/Configured locally/).waitFor()
  await editor.fill(text)
  await page.getByRole('checkbox').check()
  await summary.press('Enter')
  assert.ok(await page.getByRole('checkbox').isChecked())
  await page.getByRole('button', { name: 'Compare safeguards' }).click()
  assert.ok((await details.innerText()).includes('Hinglish'))
  assert.deepEqual(posts, outcomes.map(() => ({ text, language_hint: 'hi' })))
  assert.deepEqual(unexpected, [])
  assert.ok(await page.evaluate(async () =>
    !localStorage.length && !sessionStorage.length && !document.cookie && !(await indexedDB.databases()).length))
  t.diagnostic('Minimum sampled disclosure contrast ' + JSON.stringify(contrast))
})
