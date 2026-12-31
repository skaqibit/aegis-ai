import assert from 'node:assert/strict'
import test from 'node:test'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'

const ready = {
  ready: true, model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
  detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
}
const empty = {
  total_scans: 0, recent_activity: [], latency: { min_ms: null, mean_ms: null, max_ms: null },
  decisions: { ALLOW: 0, BLOCK: 0, REVIEW: 0 },
  risk_distribution: { LOW: 0, MEDIUM: 0, HIGH: 0, CRITICAL: 0 },
  detector_status_distribution: { AVAILABLE: 0, INSUFFICIENT_COVERAGE: 0, ERROR: 0, SKIPPED: 0, UNAVAILABLE: 0 },
}

test('readiness remains independent of analytics, session scope and scan outcomes', { timeout: 60000 }, async t => {
  const web = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  t.after(() => web.close())
  const origin = 'http://127.0.0.1:' + web.httpServer.address().port
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true })
  t.after(() => browser.close())
  const page = await browser.newPage({ viewport: { width: 1366, height: 900 }, reducedMotion: 'reduce' })
  page.setDefaultTimeout(6000)
  const history = Promise.withResolvers()
  const inspection = Promise.withResolvers()
  const refresh = Promise.withResolvers()
  let analytics = history.promise, model = ready, scope = 'dashboard', expired = false, online = true
  let posts = 0, reads = 0
  const submissions = []
  const unexpected = []
  await page.route('**/*', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin === origin && !url.pathname.startsWith('/api/')) return route.continue()
    const path = url.pathname
    const reply = (json, status = 200) => route.fulfill({ json, status, headers: {
      'X-Aegis-Scope': scope, 'Access-Control-Expose-Headers': 'X-Aegis-Scope',
    } })
    if (path === '/api/v1/health') return online ? reply({ status: 'alive' }) : route.abort()
    if (path === '/api/v1/gemini/status') return reply({ state: 'CONFIGURED' })
    if (['/api/v1/generate', '/api/v1/comparison'].includes(path) && request.method() === 'POST') {
      const body = request.postDataJSON()
      submissions.push([path, Object.keys(body).sort(), body.consent, body.case])
      return reply({ error: { code: 'DETECTOR_UNAVAILABLE' } }, 503)
    }
    if (path === '/api/v1/models/status') {
      if (expired) return reply({}, 401)
      return model ? reply(await model) : route.abort()
    }
    if (path === '/api/v1/analytics') {
      reads++
      return analytics ? reply(await analytics) : reply({ error: { code: 'STORAGE_UNAVAILABLE' } }, 503)
    }
    if (path === '/api/v1/scan' && request.method() === 'POST') {
      posts++
      await inspection.promise
      return reply({ error: { code: 'DETECTOR_UNAVAILABLE' } }, 503)
    }
    unexpected.push(path)
    return route.abort()
  })
  const button = name => page.getByRole('button', { name, exact: true })
  const visible = text => page.locator('main .model-id').getByText(text, { exact: true }).waitFor()
  const login = async () => {
    await page.getByLabel('Bearer token').fill('x'.repeat(32))
    await button('Connect to console').click()
  }
  const capture = async name => {
    await page.evaluate(() => document.fonts.ready)
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth), false, name)
    if (process.env.READINESS_SHOTS) {
      assert.equal(await page.locator('input[type=password]').count(), 0)
      await page.screenshot({ path: '.cache/readiness/' + name + '.png', fullPage: true })
    }
  }
  await page.goto(origin)
  await login()
  await visible('Model ready')
  await page.getByRole('status', { name: 'Loading data' }).waitFor()
  history.resolve(empty)
  await page.getByText('No retained events yet.', { exact: false }).first().waitFor()
  await capture('ready-dark')
  await checkDashboardContrast(page, ['.model-id .status', '.coverage-meter small'])
  // Equivalent layout viewport to 1280 × 900 at 200% zoom.
  await page.setViewportSize({ width: 640, height: 450 })
  await capture('ready-reflow-dark')
  await page.setViewportSize({ width: 1366, height: 900 })
  analytics = null
  await button('Refresh').click()
  await page.getByText('Retained analytics unavailable').waitFor()
  await visible('Model ready')
  assert.equal(await page.locator('.coverage-meter').count(), 0)
  await button('Switch to light theme').click()
  await capture('partial-light')
  await page.setViewportSize({ width: 320, height: 800 })
  await capture('partial-mobile-light')
  await page.setViewportSize({ width: 1366, height: 900 })
  analytics = empty
  model = refresh.promise
  await button('Refresh').click()
  await visible('Checking model…')
  await page.getByText('Run a scan').waitFor()
  assert.equal(await page.locator('.node.ready').count(), 0)
  refresh.resolve({ ready: true })
  await visible('Model status unknown')
  await page.getByRole('link', { name: 'Threat Scanner' }).click()
  await page.locator('main:focus').waitFor()
  await button('Sorting').click()
  assert.ok(await button('Analyze input').isDisabled())
  const check = button('Check readiness')
  const recheck = async response => {
    model = response
    await check.focus()
    await page.keyboard.press('Enter')
  }
  online = false
  await recheck(null)
  await page.getByText(/Local API unreachable/).waitFor()
  await page.getByText('API status unknown').waitFor()
  assert.ok(await button('Analyze input').isDisabled())
  await capture('unknown-light')
  online = true
  await recheck({ ...ready, ready: false, detector_status: 'UNAVAILABLE' })
  await visible('Detector unavailable')
  assert.ok(await check.evaluate(el => el === document.activeElement))
  assert.ok(await button('Analyze input').isDisabled())
  await page.locator('textarea').press('Control+Enter')
  await capture('unavailable-light')
  await checkDashboardContrast(page, ['.model-id .status', '.model-id p'])
  assert.equal(posts, 0)
  await page.setViewportSize({ width: 360, height: 800 })
  await capture('unavailable-mobile-light')
  for (const lang of ['hi', 'bn', 'en']) {
    await page.locator('header select').selectOption(lang)
    await page.locator('html[lang="' + lang + '"]').waitFor()
    await capture('unavailable-mobile-' + lang)
  }
  await button('Switch to dark theme').click()
  await recheck({ ...ready, ready: false, heuristic_status: 'ERROR' })
  await visible('Last inspection failed')
  await capture('recovery-mobile-dark')
  await checkDashboardContrast(page, ['.model-id .status', '.model-id p'])
  await button('Try a new scan').click()
  await page.getByText('Inspecting input').waitFor()
  assert.ok(await page.locator('.submit-row button').isDisabled())
  model = ready
  inspection.resolve()
  await page.getByText(/No verdict received/).waitFor()
  await visible('Model ready')
  assert.ok(await page.locator('.result h2').evaluate(el => document.activeElement === el))
  await recheck(ready)
  await visible('Model ready')
  assert.equal(posts, 1)
  await page.setViewportSize({ width: 1366, height: 900 })
  const unavailable = { ...ready, ready: false, detector_status: 'UNAVAILABLE' }
  await recheck(unavailable)
  await visible('Detector unavailable')
  await page.getByRole('link', { name: 'Developer Hub' }).click()
  await page.getByText(/Standalone API clients/).waitFor()
  assert.equal(await page.locator('a[href$="/docs"]').count(), 0)
  await page.getByRole('link', { name: 'Security Playground' }).click()
  await page.locator('textarea').fill('Gallery map')
  await page.getByRole('checkbox').check()
  for (const comparison of [false, true]) {
    if (comparison) await button('Compare safeguards').click()
    const submit = page.locator('.submit-row button')
    await visible('Detector unavailable')
    assert.ok(await submit.isDisabled())
    const count = submissions.length
    const pending = Promise.withResolvers()
    await recheck(pending.promise)
    await page.locator('aside .node').getByText('Checking model…').waitFor()
    assert.ok(await submit.isDisabled())
    pending.resolve({ ready: true })
    await visible('Model status unknown')
    assert.ok(await submit.isDisabled())
    await recheck({ ...ready, ready: false, heuristic_status: 'ERROR' })
    await visible('Last inspection failed')
    assert.ok(await submit.isEnabled())
    assert.equal(submissions.length, count)
    if (!comparison) {
      assert.equal(await page.locator('textarea').inputValue(), 'Gallery map')
      assert.ok(await page.getByRole('checkbox').isChecked())
    }
    model = unavailable
    await submit.press('Enter')
    await visible('Detector unavailable')
    assert.equal(submissions.length, count + 1)
    if (!comparison) assert.ok(!await page.getByRole('checkbox').isChecked())
    await recheck(ready)
    await page.locator('aside .node.ready').waitFor()
    assert.ok(await submit.isEnabled())
    assert.equal(submissions.length, count + 1)
    if (!comparison) {
      await page.getByRole('link', { name: 'Threat Scanner' }).click()
      await recheck(unavailable)
      await visible('Detector unavailable')
      await page.getByRole('link', { name: 'Security Playground' }).click()
    }
  }
  assert.deepEqual(submissions, [
    ['/api/v1/generate', ['consent', 'text'], true, undefined],
    ['/api/v1/comparison', ['case'], undefined, 'disclosure'],
  ])
  await page.getByRole('link', { name: 'Threat Scanner' }).click()
  await page.setViewportSize({ width: 360, height: 800 })
  expired = true
  await check.click()
  await page.getByText(/Invalid or expired/).waitFor()
  assert.equal(await page.locator('.model-id, textarea').count(), 0)
  const before = reads
  expired = false
  scope = 'scan'
  await login()
  await page.getByText(/Scan-only access/).waitFor()
  await visible('Model ready')
  await button('Open navigation').click()
  assert.equal(await page.getByRole('link', { name: 'Command Center' }).count(), 0)
  await page.getByRole('link', { name: 'Settings' }).click()
  await page.locator('.settings .model-id[role=status]').waitFor()
  await visible('Model ready')
  await capture('settings-mobile-dark')
  await page.setViewportSize({ width: 1366, height: 900 })
  await capture('settings-dark')
  model = { ...ready, ready: false, detector_status: 'UNAVAILABLE' }
  await page.locator('.settings section').filter({ hasText: 'Model status' }).getByRole('button', { name: 'Refresh' }).click()
  await visible('Detector unavailable')
  await page.locator('aside .node').getByText('Detector unavailable').waitFor()
  await capture('settings-unavailable-dark')
  assert.equal(reads, before)
  assert.equal(posts, 1)
  assert.deepEqual(unexpected, [])
})
