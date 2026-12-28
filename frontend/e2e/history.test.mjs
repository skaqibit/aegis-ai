import assert from 'node:assert/strict'
import test from 'node:test'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'

const engine = {
  model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
  detector_status: 'AVAILABLE', heuristic_status: 'AVAILABLE',
}
const rows = Array.from({ length: 23 }, (_, i) => ({
  ...engine, event_id: (23 - i).toString(16).padStart(32, '0'),
  timestamp: new Date(Date.UTC(2026, 11, 26, 12, 30 - i)).toISOString(),
  direction: 'input', decision: i < 11 ? 'ALLOW' : 'REVIEW', risk: i < 11 ? 'LOW' : 'HIGH',
  reason_codes: [i < 11 ? 'NO_ACTIONABLE_SIGNAL' : 'REVIEW_REQUIRED'], signal_categories: [],
  policy_version: 1, input_length: 32, latency_ms: 2 + i / 10,
}))

test('retained history, delayed reads, recovery and responsive controls', { timeout: 60000 }, async t => {
  const web = await preview({ preview: { host: '127.0.0.1', port: 0 } })
  t.after(() => web.close())
  const origin = 'http://127.0.0.1:' + web.httpServer.address().port
  const browser = await chromium.launch({ channel: process.env.BROWSER_CHANNEL || 'chrome', headless: true })
  t.after(() => browser.close())
  const desktop = { width: 1440, height: 1000 }
  const page = await browser.newPage({ viewport: desktop, reducedMotion: 'reduce', timezoneId: 'Asia/Kolkata' })
  page.setDefaultTimeout(6000)
  const delayed = Promise.withResolvers()
  const requests = [], unexpected = []
  let fault = 0, empty = false
  await page.route('**/*', async route => {
    const request = route.request()
    const url = new URL(request.url())
    if (url.origin === origin && !url.pathname.startsWith('/api/')) return route.continue()
    const reply = (json, status = 200) => route.fulfill({ json, status, headers: {
      'X-Aegis-Scope': 'dashboard', 'Access-Control-Expose-Headers': 'X-Aegis-Scope',
    } })
    if (url.origin !== 'http://127.0.0.1:8000' || request.method() !== 'GET') {
      unexpected.push(request.method())
      return route.abort()
    }
    if (url.pathname === '/api/v1/health') return reply({ status: 'alive' })
    if (url.pathname === '/api/v1/models/status') return reply({ ...engine, ready: true })
    if (url.pathname === '/api/v1/analytics') return reply({}, 503)
    if (url.pathname !== '/api/v1/events') {
      unexpected.push(url.pathname)
      return route.abort()
    }
    const params = Object.fromEntries(url.searchParams)
    requests.push(params)
    if (fault) return reply({ error: { code: fault === 422 ? 'INVALID_CURSOR' : 'STORAGE_UNAVAILABLE' } }, fault)
    if (params.q === 'slow') await delayed.promise
    const matches = empty ? [] : rows.filter(row =>
      (!params.decision || params.decision === row.decision) && (!params.risk || params.risk === row.risk) &&
      (!params.q || row.model_version.includes(params.q)))
    const preceding = params.cursor ? matches.findIndex(row => row.event_id === params.cursor) + 1 : 0
    const items = matches.slice(preceding, preceding + 10)
    return reply({ items, preceding, total_retained: empty ? 0 : rows.length, total_matching: matches.length,
      next_cursor: preceding + items.length < matches.length ? items.at(-1).event_id : null })
  })
  const button = name => page.getByRole('button', { name, exact: true })
  const visible = text => page.getByText(text, { exact: true }).first().waitFor()
  const login = async () => {
    await page.getByLabel('Bearer token').fill('x'.repeat(32))
    await button('Connect to console').click()
    await visible('Retained analytics unavailable')
    await page.getByRole('link', { name: 'Threat Monitor' }).click()
    await visible('Showing 1–10')
  }
  const capture = async name => {
    await page.evaluate(() => document.fonts.ready)
    assert.equal(await page.locator('input[type=password], textarea').count(), 0)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), name)
    const dialog = page.locator('.detail[open]')
    const fullPage = !await dialog.count()
    if (!fullPage) assert.ok(await dialog.evaluate(el =>
      el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().bottom <= innerHeight))
    if (process.env.HISTORY_SHOTS) await page.screenshot({ path: '.cache/history/' + name + '.png', fullPage })
  }
  const search = page.getByRole('searchbox')
  const apply = button('Apply filters')
  await page.goto(origin)
  await login()
  await visible('Total retained 23')
  await visible('Matching events 23')
  await button('Clear filters').focus()
  await page.keyboard.press('Tab')
  assert.ok(await page.getByLabel('Decision', { exact: true }).evaluate(el =>
    el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'))
  await capture('emerald-en')
  const contrast = () => checkDashboardContrast(page, ['.filters strong', '.filters label', '.filters .primary',
    '.history-summary span', '.history-summary span:last-child'], ['.filters input', '.filters select'])
  t.diagnostic('Emerald filter sample minimum ' + (await contrast()).toFixed(2))
  await button('Next page').click()
  await visible('Showing 11–20')
  await search.fill('slow')
  await apply.click()
  await page.getByRole('status', { name: 'Loading data' }).waitFor()
  const done = page.waitForResponse(r => r.url().includes('q=slow'))
  await search.fill('aegis')
  await page.getByLabel('Decision', { exact: true }).selectOption('REVIEW')
  await page.getByLabel('Risk', { exact: true }).selectOption('HIGH')
  await page.getByLabel('From (UTC)').fill('2026-12-26T12:00')
  await page.getByLabel('Before (UTC)').fill('2026-12-26T11:00')
  await apply.click()
  await visible('The end time must be later than the start time.')
  assert.equal(requests.length, 3)
  await page.getByLabel('Before (UTC)').fill('2026-12-26T13:00')
  await apply.press('Enter')
  await visible('Matching events 12')
  assert.deepEqual(requests.at(-1), { limit: '10', include_counts: 'true', decision: 'REVIEW', risk: 'HIGH',
    start: '2026-12-26T12:00:00Z', end: '2026-12-26T13:00:00Z', q: 'aegis' })
  delayed.resolve()
  await (await done).finished()
  await button('Switch to light theme').click()
  await visible('Showing 1–10')
  await visible('Matching events 12')
  assert.equal(await page.locator('tbody tr').count(), 10)
  await capture('pearl-filtered-en')
  t.diagnostic('Pearl filter sample minimum ' + (await contrast()).toFixed(2))
  await button('Next page').click()
  await visible('Showing 11–12')
  assert.ok(await button('Next page').isDisabled())
  await button('Previous page').click()
  await visible('Showing 1–10')
  fault = 422
  await button('Next page').click()
  await page.getByText(/This page expired/).waitFor()
  assert.ok(requests.at(-1).cursor)
  fault = 0
  await button('Retry').click()
  await visible('Matching events 12')
  assert.equal(requests.at(-1).cursor, undefined)
  await button('Clear filters').click()
  await visible('Matching events 23')
  assert.deepEqual(requests.at(-1), { limit: '10', include_counts: 'true' })
  await search.fill('%_&+')
  await apply.click()
  await visible('No retained events match these filters.')
  assert.equal(requests.at(-1).q, '%_&+')
  await capture('pearl-no-match')
  empty = true
  await button('Clear filters').click()
  await visible('Total retained 0')
  await visible('Run a scan')
  empty = false
  fault = 503
  const before = requests.length
  await page.locator('.heading button').click()
  await page.getByText(/Event storage unavailable/).waitFor()
  await capture('pearl-error')
  assert.equal(requests.length, before + 1)
  fault = 0
  await button('Retry').click()
  await visible('Showing 1–10')
  const language = async code => {
    await page.locator('header .locale select').selectOption(code)
    await page.locator('html[lang="' + code + '"]').waitFor()
  }
  for (const [locale, theme] of [['hi', 'pearl'], ['bn', 'emerald']]) {
    await language(locale)
    await visible(locale === 'hi' ? '1–10 दिखाए जा रहे हैं' : '১–১০ দেখানো হচ্ছে')
    await visible(locale === 'hi' ? 'पृष्ठ 1' : 'পৃষ্ঠা ১')
    for (const width of [768, 640, 390, 320]) {
      await page.setViewportSize({ width, height: width === 640 ? 450 : 844 })
      await capture(theme + '-' + locale + '-' + width)
    }
    await page.locator('.inspect').first().click()
    await page.locator('.detail[open]').waitFor()
    await capture(theme + '-' + locale + '-detail')
    await page.keyboard.press('Escape')
    assert.ok(await page.locator('.inspect').first().evaluate(el => el === document.activeElement))
    await language('en')
    if (locale === 'hi') await button('Switch to dark theme').click()
  }
  await page.setViewportSize(desktop)
  fault = 401
  await apply.click()
  await page.getByText(/Invalid or expired/).waitFor()
  assert.equal(await page.locator('.filters, .history-summary, table').count(), 0)
  fault = 0
  await login()
  assert.equal(await search.inputValue(), '')
  assert.deepEqual(unexpected, [])
})
