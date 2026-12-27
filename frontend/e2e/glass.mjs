import assert from 'node:assert/strict'
import { checkDashboardContrast } from './contrast.mjs'

const checks = {
  'Command Center': undefined, // Full dashboard sample in contrast.mjs
  'Threat Scanner': ['.composer .plain', '.examples button', '.model-strip button', '.stage strong', '.stage .hint'],
  'Threat Monitor': ['.filters strong', 'th', 'time', 'td:nth-child(4)', '.pagination small'],
  'Security Playground': ['.playground-mode button', '.consent', '.composer p[role=status]'],
  'ML Laboratory': ['.lab code', '.population .accent', '.accuracy strong', '.matrix div'],
  'Policy Center': ['.guide .ALLOW', '.guide .BLOCK', '.guide .REVIEW', '.policy section p'],
  'Developer Hub': ['.code-title', 'pre', '.reference code', '.reference p'],
  'Settings': ['.settings dt', '.settings dd', '.themes button[aria-pressed=true]', '.model-id .status'],
}

// Reuse the isolated console's eleven synthetic events and pinned offline reports.
// Enter and leave on the English, light dashboard. No additional submissions.
export async function inspectGlass(page, t, phase) {
  const emerald = phase === 'midnight-emerald'
  assert.ok(emerald || ['before', 'after'].includes(phase))
  const dark = emerald ? 'emerald' : 'graphite'
  const pearlComparisons = new Set([
    'threat-scanner-pearl-1440', 'threat-scanner-pearl-390', 'policy-center-pearl-1440', 'settings-pearl-1440',
  ])
  const button = name => page.getByRole('button', { name, exact: true })
  const resize = (width, height) => page.setViewportSize({ width, height })
  const language = code => page.locator('header select').selectOption(code)
  const layout = async label => {
    await page.evaluate(() => document.fonts.ready)
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), label)
  }
  const shot = async name => {
    await layout(name)
    assert.equal(await page.locator('input[type=password], textarea').evaluateAll(
      fields => fields.some(field => field.value)), false)
    await page.mouse.move(0, 0)
    const modal = page.locator('dialog[open]')
    const fullPage = !(await modal.count())
    if (!fullPage) assert.ok(await modal.evaluate(el =>
      el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().bottom <= innerHeight))
    // Keep the full layout checks, but save only the requested palette comparisons.
    if (emerald && !pearlComparisons.has(name) && !name.endsWith('-emerald-1440') &&
        !['command-center-emerald-390', 'threat-scanner-emerald-390', 'detector-unavailable-emerald-390'].includes(name)) return
    await page.screenshot({ path: '.cache/glass-ui/' + phase + '/' + name + '.png', fullPage })
  }
  const navigate = async name => {
    if (page.viewportSize().width <= 960) await button('Open navigation').click()
    await page.getByRole('link', { name, exact: true }).click()
    await page.getByRole('heading', { name, exact: true, level: 1 }).waitFor()
    await page.locator('.skeleton').waitFor({ state: 'hidden' })
  }

  // Local rendering proxy only. Exclude a warm-up pair and keep reduced motion on.
  const samples = await page.locator('header .preferences button').evaluate(async toggle => {
    const frame = () => new Promise(resolve => requestAnimationFrame(resolve))
    const timings = []
    for (let i = 0; i < 12; i++) {
      await frame()
      const start = performance.now()
      toggle.click()
      await frame()
      await frame()
      timings.push(Math.round((performance.now() - start) * 10) / 10)
    }
    return timings.slice(2)
  })
  t.diagnostic('Theme toggle to second frame callback (ms) ' + samples.join(', '))
  for (const theme of [dark, 'pearl']) {
    await button(theme === dark ? 'Switch to dark theme' : 'Switch to light theme').click()
    if (emerald) {
      const palette = await page.locator('[data-theme]').evaluate(el =>
        ['--bg', '--surface', '--accent', '--teal'].map(key => getComputedStyle(el).getPropertyValue(key).trim()))
      assert.deepEqual(palette, theme === dark
        ? ['#060e0c', '#132720', '#34d399', '#14b8a6']
        : ['#edf2f8', '#fff', '#005e92', '#006e78'])
      assert.equal(await page.locator('header').evaluate(el => getComputedStyle(el).transitionDuration), '0s')
    }
    const ratios = []
    for (const [title, selectors] of Object.entries(checks)) {
      const name = title.toLowerCase().replaceAll(' ', '-') + '-' + theme
      await navigate(title)
      if (title === 'Command Center') await page.locator('.recharts-pie-sector').first().waitFor()
      if (title === 'Security Playground') await page.getByText(/Gemini offline/).waitFor()
      await shot(name + '-1440')
      const borders = title === 'Threat Scanner' ? ['.editor', '.sample-head select'] : []
      ratios.push(await checkDashboardContrast(page, selectors, borders))
      if (title === 'Threat Scanner') {
        assert.ok(await page.locator('.scanner section').evaluateAll(panes =>
          panes.every(el => getComputedStyle(el).backdropFilter === 'none')))
        await button('Check readiness').focus()
        await page.keyboard.press('Tab')
        await page.locator('textarea:focus-visible').waitFor()
        await checkDashboardContrast(page, ['.model-id .status'], ['.editor'])
        await shot('focus-' + theme + '-1440')
      }
      for (const [width, height] of [[1280,800], [768,1024], [640,450], [390,844], [320,800]]) {
        await resize(width, height)
        await layout(name + ' ' + width)
        if (width === 390 || (width === 768 && title === 'Command Center')) await shot(name + '-' + width)
        if (width === 320 && title === 'Threat Monitor') {
          await page.locator('.inspect').first().click()
          await page.locator('.detail summary').click()
          await shot('details-' + theme + '-320')
          await page.keyboard.press('Escape')
        }
        if (width === 320) {
          for (const code of ['hi','bn']) {
            await language(code)
            await page.locator('html[lang="' + code + '"]').waitFor()
            await layout(name + ' ' + code)
            if (title === 'Threat Scanner') await shot(code + '-' + theme + '-320')
          }
          await language('en')
        }
        if (width === 320 && title === 'Threat Scanner') {
          await button('Open navigation').click()
          await shot('drawer-' + theme + '-320')
          await page.keyboard.press('Escape')
          assert.ok(await button('Open navigation').evaluate(el => el === document.activeElement))
        }
      }
      await resize(1440, 1000)
    }
    t.diagnostic(theme + ' text minima in page order ' + ratios.map(r => r.toFixed(2)).join(', '))
  }
  const failureTheme = emerald ? dark : 'pearl'
  if (emerald) await button('Switch to dark theme').click()
  await navigate('Command Center')
  await page.route('**/api/v1/analytics', route => route.fulfill({
    status: 503, json: { error: { code: 'STORAGE_UNAVAILABLE' } },
  }), { times: 1 })
  await button('Refresh').click()
  await page.getByText('Retained analytics unavailable').waitFor()
  await page.locator('.model-id .up').waitFor()
  await shot('analytics-unavailable-' + failureTheme + '-1440')
  await navigate('Threat Scanner')
  await page.route('**/api/v1/models/status', route => route.fulfill({ json: {
    ready: false, model_version: 'aegis-m03-v1', engine_version: 'aegis-m05-v1',
    detector_status: 'UNAVAILABLE', heuristic_status: 'AVAILABLE',
  } }), { times: 1 })
  await button('Check readiness').click()
  await page.locator('.model-id p').waitFor()
  await resize(390, 844)
  await shot('detector-unavailable-' + failureTheme + '-390')
  if (emerald) {
    const minimum = await checkDashboardContrast(page, ['.model-id .status', '.model-id p', '.model-strip button'])
    t.diagnostic('Mobile detector recovery text minimum ' + minimum.toFixed(2))
    await button('Switch to light theme').click()
  }
  await resize(1440, 1000)
  await navigate('Command Center')
  await button('Refresh').click()
  await page.locator('.model-id .up').waitFor()
  await page.locator('.recharts-pie-sector').first().waitFor()
  if (phase === 'after') {
    const panel = page.locator('.decision-panel')
    assert.equal(await panel.evaluate(el => getComputedStyle(el).transitionDuration), '0s')
    const media = await page.context().newCDPSession(page)
    try {
      await media.send('Emulation.setEmulatedMedia', { features: [
        {name: 'prefers-reduced-motion', value: 'reduce'},
        {name: 'prefers-reduced-transparency', value: 'reduce'},
      ] })
      assert.ok(await panel.evaluate(el => {
        const style = getComputedStyle(el)
        return style.backdropFilter === 'none' && style.backgroundColor === 'rgb(255, 255, 255)'
      }))
      await shot('opaque-pearl-1440')
    } finally {
      await media.detach()
      // Detaching Chrome's emulation session also clears Playwright's media override.
      await page.emulateMedia({ reducedMotion: 'no-preference' })
      await resize(390, 844)
      await layout('desktop to mobile with motion enabled')
      await page.emulateMedia({ reducedMotion: 'reduce' })
      await resize(1440, 1000)
    }
  }
}
