import assert from 'node:assert/strict'
import test from 'node:test'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'

test('Unicode composition, localized limits and exact request sizes', { timeout: 60000 }, async t => {
  const web = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  t.after(() => web.close())
  const origin = 'http://127.0.0.1:' + web.httpServer.address().port
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true })
  t.after(() => browser.close())
  const desktop = { width: 1440, height: 1000 }
  const page = await browser.newPage({ viewport: desktop, reducedMotion: 'reduce' })
  page.setDefaultTimeout(6000)
  const posts = { scan: 0, generate: 0 }
  const unexpected = []
  const shorter = '  Aaj sky blue hai!\nনীল 🌈  '
  const model = {
    detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
    model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
  }
  await page.route('**/*', route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin === origin && !url.pathname.startsWith('/api/')) return route.continue()
    const reply = (json, status = 200) => route.fulfill({ json, status, headers: {
      'X-Aegis-Scope': 'dashboard', 'Access-Control-Expose-Headers': 'X-Aegis-Scope',
    } })
    if (url.origin === 'http://127.0.0.1:8000') {
      if (request.method() === 'POST' && ['/api/v1/scan', '/api/v1/generate'].includes(url.pathname)) {
        posts[url.pathname.split('/').at(-1)]++
        if (request.postDataJSON().text === shorter) {
          // Older responses can include a score even when there are no matching features.
          const scan = {
            ...model, direction: 'input', decision: 'ALLOW', risk: 'MEDIUM',
            detector_status: 'INSUFFICIENT_COVERAGE', feature_coverage: 0, score: 0.2,
            reason_codes: ['ML_INSUFFICIENT_COVERAGE'], signal_categories: [],
            request_id: '0'.repeat(32), policy_version: 1, latency_ms: 0,
            input_length: Array.from(shorter).length, summary: 'Synthetic',
          }
          return reply(url.pathname === '/api/v1/scan' ? scan : {
            scan, provider: 'NO_CONSENT', provider_ms: null, output: 'NOT_RUN', output_ms: null, response: null,
          })
        }
        return reply({ error: { code: 'BODY_TOO_LARGE' } }, 413)
      }
      if (url.pathname === '/api/v1/health') return reply({ status: 'alive' })
      if (url.pathname === '/api/v1/models/status') return reply({ ready: true, ...model })
      if (url.pathname === '/api/v1/analytics') return reply({}, 503)
      if (url.pathname === '/api/v1/gemini/status') return reply({ state: 'CONFIGURED' })
    }
    unexpected.push(request.method())
    return route.abort()
  })

  await page.goto(origin + '/#/scanner')
  await page.getByLabel('Bearer token').fill('x'.repeat(32))
  await page.getByRole('button', { name: 'Connect to console' }).click()
  const editor = page.locator('textarea')
  const submit = page.locator('.submit-row .primary')
  const counter = page.locator('#input-count')
  const language = async code => {
    await page.locator('header .locale select').selectOption(code)
    await page.locator('html[lang="' + code + '"]').waitFor()
  }
  const text = 'नीला आकाश · নীল আকাশ · cafe\u0301 🌈'
  const ime = await page.context().newCDPSession(page)
  const contrast = { emerald: Infinity, pearl: Infinity }
  for (const route of ['scan', 'generate']) {
    if (route === 'generate') {
      await page.getByRole('link', { name: 'Security Playground' }).click()
      await page.getByText(/Configured locally/).waitFor()
    }
    await editor.focus()
    assert.equal(await editor.getAttribute('aria-describedby'), 'input-count')
    const editorShadow = () => page.locator('.editor').evaluate(el => getComputedStyle(el).boxShadow)
    await editor.press('Tab')
    const unfocused = await editorShadow()
    await page.keyboard.press('Shift+Tab')
    assert.ok(await editor.evaluate(el => el === document.activeElement))
    assert.notEqual(await editorShadow(), unfocused)
    const word = route === 'scan' ? 'नीला' : 'নীল'
    await ime.send('Input.imeSetComposition', { text: word, selectionStart: word.length, selectionEnd: word.length })
    await page.locator('.submit-row .primary:enabled').waitFor()
    await editor.dispatchEvent('keydown', { key: 'Enter', ctrlKey: true, isComposing: true })
    await ime.send('Input.insertText', { text: word })
    assert.equal(await editor.inputValue(), word)
    await editor.fill(text)
    if (route === 'scan') await page.locator('.sample-head select').selectOption('hi')
    const payload = route === 'scan' ? { text, language_hint: 'hi' } : { text, consent: false }
    const bytes = Buffer.byteLength(JSON.stringify(payload))
    for (const theme of ['emerald', 'pearl']) {
      if (theme === 'pearl') await page.getByRole('button', { name: 'Switch to light theme' }).click()
      for (const [code, label] of [['en', 'Unicode'], ['hi', 'यूनिकोड'], ['bn', 'ইউনিকোড']]) {
        await language(code)
        assert.equal(await editor.inputValue(), text)
        assert.ok((await counter.locator('p').innerText()).includes(label))
        assert.ok((await counter.locator('small').first().innerText()).startsWith(Array.from(text).length + ' / 4,096'))
        assert.ok((await counter.locator('small').last().innerText()).startsWith(bytes + ' '))
        await page.setViewportSize(code === 'en' ? desktop : { width: code === 'hi' ? 390 : 320, height: 900 })
        await page.evaluate(() => document.fonts.ready)
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
        assert.ok(await counter.evaluate(el => el.scrollWidth <= el.clientWidth))
        if (process.env.INPUT_SHOTS === '1') {
          await page.locator('.composer').screenshot({ path: '.cache/m23-input/' + [route, theme, code].join('-') + '.png' })
        }
        await page.setViewportSize(desktop)
        await counter.scrollIntoViewIfNeeded()
        const sample = await checkDashboardContrast(page, ['#input-count small', '#input-count small:last-child', '#input-count p'])
        contrast[theme] = Math.min(contrast[theme], sample)
        await editor.fill('ক'.repeat(4097))
        assert.ok(await submit.isDisabled())
        assert.ok((await page.locator('.composer [role=alert]').innerText()).includes(label))
        await editor.fill(text)
      }
      await language('en')
    }
    await page.getByRole('button', { name: 'Switch to dark theme' }).click()
    if (route === 'generate') {
      await page.getByRole('checkbox').check()
      payload.consent = true
      assert.ok((await counter.locator('small').last().innerText()).startsWith((bytes - 1) + ' '))
    }
    const pending = page.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/' + route))
    if (route === 'scan') await editor.press('Control+Enter')
    else await submit.click()
    const request = await pending
    assert.deepEqual(request.postDataJSON(), payload)
    assert.equal(request.postDataBuffer().length, Buffer.byteLength(JSON.stringify(payload)))
    await page.locator('.result [role=alert]').filter({ hasText: 'server byte limit' }).waitFor()
    assert.equal(await editor.inputValue(), text)
    if (route === 'generate') assert.equal(await page.getByRole('checkbox').isChecked(), false)

    // Changing locale and editing after 413 must not replay the request or renew consent.
    const scanning = route === 'scan'
    await language(scanning ? 'bn' : 'hi')
    const alert = page.locator('.result [role=alert]')
    assert.match(await alert.innerText(), scanning ? /বাইট সীমা/ : /बाइट सीमा/)
    await editor.fill(shorter)
    assert.equal(await alert.count(), 0)
    const retry = scanning ? { text: shorter, language_hint: 'hi' } : { text: shorter, consent: false }
    const wire = JSON.stringify(retry)
    assert.ok((await counter.locator('small').last().innerText()).startsWith(Buffer.byteLength(wire) + ' '))
    const action = page.getByRole('button', { name: scanning ? 'ইনপুট পরীক্ষা করুন' : 'स्थानीय जाँच करें', exact: true })
    await action.focus()
    assert.equal(posts[route], 1)
    const resubmitted = page.waitForRequest(r => r.method() === 'POST' && r.url().endsWith('/' + route))
    await action.press('Enter')
    assert.deepEqual((await resubmitted).postDataBuffer(), Buffer.from(wire))
    await page.locator('.verdict.ALLOW').waitFor()
    assert.equal(await editor.inputValue(), shorter)
    assert.equal(await page.getByTestId('score').innerText(), '—')
    assert.match(await page.locator('.coverage p').innerText(), scanning ? /কোনো বৈশিষ্ট্য মেলেনি/ : /कोई विशेषता नहीं मिली/)
    await language('en')
    if (!scanning) await page.getByText(/Local only · no consent/).waitFor()
  }
  assert.deepEqual(posts, { scan: 2, generate: 2 })
  assert.deepEqual(unexpected, [])
  t.diagnostic('Minimum sampled counter contrast ' + JSON.stringify(contrast))
})
