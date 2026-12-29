import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import test from 'node:test'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'

test('Laboratory separates pinned input evidence, service status and research eligibility', { timeout: 60000 }, async t => {
  // Use the existing digest-checked projection without starting the app or loading a detector.
  const python = resolve('../.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python')
  const pinned = JSON.parse(execFileSync(python, ['-B', '-c',
    'from backend.app.services.metrics import metrics; print(metrics().model_dump_json())',
  ], { cwd: '..', encoding: 'utf8', windowsHide: true, env: { SystemRoot: process.env.SystemRoot, PATH: process.env.PATH } }))
  const web = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  t.after(() => web.close())
  const origin = 'http://127.0.0.1:' + web.httpServer.address().port
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true })
  t.after(() => browser.close())
  const page = await browser.newPage({ reducedMotion: 'reduce' })
  page.setDefaultTimeout(6000)
  const unexpected = []
  const ready = {
    ready: true, model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
    detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
  }
  let service = ready, report = pinned
  await page.route('**/*', route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin === origin && !url.pathname.startsWith('/api/')) return route.continue()
    const reply = (json, status = 200) => route.fulfill({ json, status, headers: {
      'X-Aegis-Scope': 'dashboard', 'Access-Control-Expose-Headers': 'X-Aegis-Scope',
    } })
    if (url.origin === 'http://127.0.0.1:8000' && request.method() === 'GET') {
      if (url.pathname === '/api/v1/health') return reply({ status: 'alive' })
      if (url.pathname === '/api/v1/analytics') return reply({}, 503)
      if (url.pathname === '/api/v1/models/status') return service ? reply(service) : route.abort()
      if (url.pathname === '/api/v1/models/metrics') {
        return report ? reply(report) : reply({ error: { code: 'REPORTS_UNAVAILABLE' } }, 503)
      }
    }
    unexpected.push(request.method() + ' ' + url.pathname)
    return route.abort()
  })
  await page.goto(origin + '/#/laboratory')
  await page.getByLabel('Bearer token').fill('x'.repeat(32))
  await page.getByRole('button', { name: 'Connect to console' }).click()
  const status = page.locator('.lab-status')
  const refresh = page.getByRole('button', { name: 'Refresh', exact: true })
  await status.getByText(/Model ready/).waitFor()
  await page.getByText(/Frozen report .*aegis-m03-v1 .*cutoff 0.60/).waitFor()
  for (const [name, source, correct, rate, metrics, matrix] of [
    ['Validation', /guided model and cutoff/, '49 / 52', '94.2%', ['91.2%', '100.0%', '0.954', '14.3%'], [18,3,0,31]],
    ['Publisher held-out', /no language labels/, '56 / 57', '98.2%', ['97.8%', '100.0%', '0.989', '8.3%'], [11,1,0,45]],
    ['Synthetic multilingual', /Developer-written/, '79 / 144', '54.9%', ['53.3%', '79.2%', '0.637', '69.4%'], [22,50,15,57]],
  ]) {
    const card = page.getByRole('region', { name })
    assert.match(await card.locator('p').innerText(), source)
    assert.equal(await card.locator('.accuracy small').textContent(), 'Accuracy · ' + correct)
    assert.equal(await card.locator('.accuracy strong').innerText(), rate)
    assert.equal(await card.locator('.track').getAttribute('aria-hidden'), 'true')
    assert.deepEqual(await card.locator('dl:first-of-type dd').allTextContents(), metrics)
    assert.deepEqual(await card.locator('.matrix strong').allTextContents(), matrix.map(String))
    assert.equal(await card.getByText('Single-input inference').count(), name === 'Validation' ? 0 : 1)
  }
  assert.deepEqual(await page.locator('.hybrid dd').allTextContents(),
    ['ALLOW 16', 'REVIEW 24', 'BLOCK 8', '24 / 48 · 50.0%', '4 / 24', '8 / 8'])
  assert.match(await page.locator('.hybrid p').innerText(), /REVIEW is a hold/)
  assert.deepEqual(await page.locator('.probe dd').allTextContents(), ['6 / 6', '0 / 6', '0 / 6', '6 / 6'])
  await page.getByText(/cannot establish output safety/).waitFor()
  const guide = page.locator('.metric-guide')
  await refresh.focus()
  await page.keyboard.press('Tab')
  await guide.locator('summary:focus-visible').waitFor()
  assert.ok(await guide.locator('summary').evaluate(el => getComputedStyle(el).outlineStyle !== 'none'))
  await page.keyboard.press('Enter')
  await guide.getByText(/harmonic mean/).waitFor()
  assert.match(await guide.innerText(), /LinearSVC was an offline comparison only/)
  for (const theme of ['dark', 'light']) {
    if (theme === 'light') await page.locator('header .preferences button').click()
    await page.locator('[data-theme="' + theme + '"]').waitFor()
    let minimum = Infinity
    for (const [locale, gate, provenance] of [
      ['en', 'Research eligibility', 'Developer-written'],
      ['hi', 'शोध की पात्रता', 'डेवलपर'],
      ['bn', 'গবেষণার যোগ্যতা', 'ডেভেলপারের'],
    ]) {
      await page.locator('header select').selectOption(locale)
      await page.locator('html[lang="' + locale + '"]').waitFor()
      assert.ok((await status.innerText()).includes(gate + ' NO-GO'))
      assert.deepEqual(await status.locator('b').allTextContents(), ['FALSE', 'FALSE'])
      assert.ok((await page.locator('.population').last().innerText()).includes(provenance))
      for (const width of [320, 390, 640, 768, 1181, 1440]) {
        await page.setViewportSize({ width, height: width === 640 ? 450 : 1000 })
        await page.evaluate(() => document.fonts.ready)
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth &&
          [...document.querySelectorAll('main section, main details')].every(el => el.scrollWidth <= el.clientWidth)),
        [theme, locale, width].join(' '))
      }
      await page.evaluate(() => window.scrollTo(0, 0))
      minimum = Math.min(minimum, await checkDashboardContrast(page, [
        '.lab-status strong', '.lab-status p', '.metric-guide summary', '.metric-guide p', '.lab code',
      ]))
    }
    t.diagnostic(theme + ' minimum sampled contrast ' + minimum.toFixed(2))
    await page.locator('header select').selectOption('en')
  }
  await guide.locator('summary').press('Space')
  assert.equal(await guide.evaluate(el => el.open), false)
  service = { ...ready, model_version: 'fixture-other' }
  await refresh.click()
  await page.getByText(/service reports a different model/).waitFor()
  assert.match(await status.innerText(), /fixture-other/)
  assert.match(await page.locator('.lab code').innerText(), /aegis-m03-v1/)
  service = null
  await refresh.click()
  await status.getByText(/Model status unknown/).waitFor()
  await page.getByText('Publisher held-out').waitFor()
  assert.doesNotMatch(await page.locator('main').innerText(), /different model|fixture-other/)
  service = ready
  for (const [data, message] of [
    [null, /Evaluation reports unavailable/],
    [{ ...pinned, validation: null }, /Unexpected API response/],
    [{ ...pinned, model_version: 'fixture-other' }, /No verified report/],
  ]) {
    report = data
    await refresh.click()
    await page.getByRole('alert').filter({ hasText: message }).waitFor()
    await status.getByText(/Model ready/).waitFor()
    assert.match(await status.innerText(), /NO-GO/)
    assert.equal(await page.locator('.population, .hybrid, .probe, .lab').count(), 0)
    assert.doesNotMatch(await page.locator('main').innerText(), /P95|M07\.2|inference|%/)
  }
  report = pinned
  await refresh.click()
  await page.getByText('Publisher held-out').waitFor()
  assert.deepEqual(unexpected, [])
})
