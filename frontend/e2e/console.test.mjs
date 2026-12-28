import assert from 'node:assert/strict'
import { randomBytes } from 'node:crypto'
import { spawn } from 'node:child_process'
import { once } from 'node:events'
import { mkdtemp, rm, mkdir } from 'node:fs/promises'
import { createServer } from 'node:net'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import test from 'node:test'
import { setTimeout as pause } from 'node:timers/promises'
import { chromium } from 'playwright'
import { preview } from 'vite'
import { checkDashboardContrast } from './contrast.mjs'
import { inspectGlass } from './glass.mjs'

const host = '127.0.0.1'
async function freePort() {
  const socket = createServer().listen(0, host)
  await once(socket, 'listening')
  const { port } = socket.address()
  socket.close()
  await once(socket, 'close')
  return port
}

test('production console with isolated M06 backend and real model', {timeout: 90000}, async t => {
  const token = () => randomBytes(32).toString('hex')
  const dashboard = token(), scan = token()
  const directory = await mkdtemp(join(tmpdir(), 'aegis-ui-'))
  let port = await freePort()
  while (port === 8000) port = await freePort()
  const base = 'http://' + host + ':' + port + '/api/v1'
  const webPort = await freePort()
  const origin = 'http://' + host + ':' + webPort
  const root = resolve('..')
  const python = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => !/^(AEGIS_|GEMINI_|GOOGLE_API_KEY)/i.test(name)))
  const start = (args, database) => spawn(resolve(root, python), args, {
    cwd: root, windowsHide: true, stdio: 'ignore',
    env: { ...env, AEGIS_API_KEY: dashboard, AEGIS_SCAN_KEY: scan, AEGIS_PORT: String(port),
      AEGIS_DATABASE: join(directory,database), AEGIS_ORIGINS: origin },
  })
  let server = start(['-m', 'backend.app.main'], 'smoke.sqlite3')
  let web, browser
  t.after(async () => {
    await browser?.close()
    await web?.close()
    if (server.exitCode === null && server.kill()) await once(server, 'exit')
    await rm(directory, { force: true, recursive: true, maxRetries: 3 })
  })
  web = await preview({preview:{host, port:webPort, strictPort:true}})
  browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || 'chrome', headless:true})
  const page = await browser.newPage({viewport:{width:1440,height:1000}, reducedMotion:'reduce'})
  page.setDefaultTimeout(6000)
  const button = name => page.getByRole('button', {name,exact:true})
  const link = name => page.getByRole('link', {name,exact:true})
  const visible = text => page.getByText(text,{exact:true}).first().waitFor()
  const locale = page.locator('.locale select').first()
  const language = async code => {
    await locale.selectOption(code)
    await page.locator('html[lang="' + code + '"]').waitFor()
  }
  const layout = async () => {
    await page.evaluate(() => document.fonts.ready)
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),false)
  }
  const capture = async name => {
    await layout()
    if (process.env.CHECK_LAYOUT) {
      await mkdir('.cache/identity', {recursive:true})
      assert.equal(await page.locator('textarea, input[type=password]').evaluateAll(
        fields => fields.some(field => field.value.length > 0)), false, 'Private field must be empty')
      await page.screenshot({path:'.cache/identity/' + name + '.png', fullPage:true})
    }
  }
  const captureBoth = async name => {
    if (!process.env.CHECK_LAYOUT) return
    const theme = await page.locator('[data-theme]').getAttribute('data-theme')
    const other = theme === 'dark' ? 'light' : 'dark'
    await capture(name + '-' + theme)
    await button('Switch to ' + other + ' theme').click()
    await capture(name + '-' + other)
    await button('Switch to ' + theme + ' theme').click()
  }
  const wide = async name => {
    if (!process.env.CHECK_LAYOUT) return
    await page.setViewportSize({width:1920,height:1080})
    await captureBoth(name + '-1920')
    await page.setViewportSize({width:1440,height:1000})
  }
  const issues = []
  let posts = 0
  // Keep default public startup checks away from any operator-owned service.
  const defaultHealth = 'http://127.0.0.1:8000/api/v1/health'
  await page.route(defaultHealth, route => route.abort())
  page.on('pageerror', () => issues.push('page error'))
  page.on('console', m => {
    if (m.type() === 'error' && !m.text().startsWith('Failed to load resource')) issues.push('console error')
  })
  page.on('request', r => {
    if (r.method() === 'POST') posts++
    if (r.url() === defaultHealth && r.method() === 'GET' && !r.headers().authorization) return
    if (![origin, new URL(base).origin].includes(new URL(r.url()).origin)) issues.push('external request')
  })
  const waitReady = async () => {
    for (let i=0; i<100; i++) {
      if (await fetch(base + '/health').then(r => r.ok).catch(() => false)) return
      if (server.exitCode !== null || i === 99) throw Error('Backend failed to start')
      await pause(200)
    }
  }
  await waitReady()
  await page.goto(origin)
  await visible('Local API unavailable')
  // At favicon sizes, keep the top beam solid and the shield counter open.
  const marks = await page.evaluate(async () => {
    const checks = []
    for (const name of ['mark','mark-mono']) {
      const image = new Image()
      image.src = '/' + name + '.svg'
      await image.decode()
      for (const size of [16,24,96]) {
        const context = new OffscreenCanvas(size,size).getContext('2d')
        context.drawImage(image,0,0,size,size)
        const alpha = y => context.getImageData(size/2,Math.floor(size*y),1,1).data[3]
        checks.push(alpha(.28) > 240 && alpha(.56) < 15)
      }
    }
    return checks
  })
  assert.ok(marks.every(Boolean))
  assert.deepEqual(await locale.locator('option').allTextContents(), ['English','हिन्दी','বাংলা'])
  await language('hi')
  await visible('AEGIS से जुड़ें')
  await language('bn')
  await visible('AEGIS-এ সংযোগ করুন')
  await language('en')
  await captureBoth('login-offline')
  if (process.env.CHECK_LAYOUT) {
    await page.setViewportSize({width:320,height:720})
    await captureBoth('mobile-login')
    await page.setViewportSize({width:1440,height:1000})
  }
  await visible('Local connection')
  await page.getByText('Local connection').click()
  await page.getByLabel('API port on 127.0.0.1').fill(String(port))
  await visible('Local API online')
  await page.getByText('Local connection').click()
  await captureBoth('login')
  await wide('login')
  await page.setViewportSize({width:390,height:844})
  await captureBoth('login-390')
  await page.setViewportSize({width:1440,height:1000})
  await page.getByText('Local connection').click()
  const login = async key => {
    await page.getByLabel('Bearer token').fill(key)
    await button('Connect to console').click()
  }
  await login(token())
  await page.getByText(/Invalid or expired/).waitFor()
  const scope = '**/api/v1/models/status'
  await page.route(scope, async route => {
    const response = await route.fetch()
    const headers = response.headers()
    delete headers['x-aegis-scope']
    await route.fulfill({ response, headers })
  })
  await login(dashboard)
  await page.getByText(/Unexpected API response/).waitFor()
  assert.equal(await link('Command Center').count(), 0)
  assert.equal(await link('Security Playground').count(), 0)
  await page.unroute(scope)
  await login(dashboard)
  await visible('Run a scan')
  await visible('Model ready')
  await capture('empty')
  const transition = () => page.locator('aside').evaluate(el => getComputedStyle(el).transitionDuration)
  assert.equal(await transition(),'0s')
  await page.emulateMedia({reducedMotion:'no-preference'})
  assert.notEqual(await transition(),'0s')
  await button('Toggle sidebar').click()
  await page.locator('aside').evaluate(el => Promise.all(el.getAnimations().map(a => a.finished)))
  await capture('collapsed')
  await page.emulateMedia({reducedMotion:'reduce'})
  await link('Threat Scanner').click()
  await button('Toggle sidebar').click()
  await captureBoth('scanner')
  await wide('scanner')
  if (process.env.CHECK_LAYOUT) {
    const selectors = ['.composer .plain', '.examples button', '.submit-row .primary', '.stage strong', '.stage .hint']
    for (const theme of ['dark','light']) {
      t.diagnostic(theme + ' scanner contrast ' + (await checkDashboardContrast(page, selectors)).toFixed(2))
      await button(theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme').click()
    }
  }
  assert.ok(await page.locator('.stage .lens').evaluate(svg => svg.getBoundingClientRect().height > 120))
  assert.ok(await page.locator('[data-theme]').evaluate(el => getComputedStyle(el).backgroundImage !== 'none'))
  await button('Sorting').click()
  await button('Analyze input').click()
  await visible('ALLOW')
  await visible('DISCUSSION_CONTEXT')
  await visible('NO_ACTIONABLE_SIGNAL')
  const technical = page.locator('.technical summary')
  await technical.focus()
  await page.keyboard.press('Enter')
  await visible('Request ID')
  await visible('Signal categories')
  await technical.click()
  assert.equal(await page.getByText('Request ID',{exact:true}).isVisible(),false)
  if (process.env.CHECK_LAYOUT) await page.locator('.result').screenshot({path:'.cache/identity/allow-dark.png'})
  await layout()
  assert.match(await page.getByTestId('score').innerText(), /^0\.\d{4}$/)
  const hint = page.locator('.sample-head select')
  assert.deepEqual(await hint.locator('option').allTextContents(), ['None','English','हिन्दी','বাংলা'])
  await hint.selectOption('hi')
  await button('Museum').click()
  await button('Analyze input').click()
  await visible('INSUFFICIENT_COVERAGE')
  await visible('ML_INSUFFICIENT_COVERAGE')
  assert.equal(await page.getByTestId('score').innerText(), '—')
  await language('bn')
  assert.equal(await hint.inputValue(),'hi')
  await visible('অপর্যাপ্ত কভারেজ')
  await language('hi')
  await visible('अपर्याप्त कवरेज')
  await layout()
  if (process.env.CHECK_LAYOUT) await page.locator('.result').screenshot({path:'.cache/identity/result-hi.png'})
  await hint.selectOption('bn')
  await button('संग्रहालय').click()
  assert.ok(await page.locator('textarea').evaluate(el => /[\u0980-\u09ff]/.test(el.value)))
  await language('bn')
  assert.equal(await hint.inputValue(),'bn')
  const response = page.waitForResponse(r => r.url() === base + '/scan' && r.request().method() === 'POST')
  await button('ইনপুট পরীক্ষা করুন').click()
  const reply = await response
  assert.equal(reply.request().postDataJSON().language_hint,'bn')
  const data = await reply.json()
  assert.equal(data.feature_coverage,0)
  assert.equal(data.score,null)
  await visible('অপর্যাপ্ত কভারেজ')
  assert.equal(await page.getByTestId('score').innerText(),'—')
  await page.setViewportSize({width:360,height:800})
  await layout()
  if (process.env.CHECK_LAYOUT) await page.locator('.result').screenshot({path:'.cache/identity/result-bn-mobile.png'})
  await button('মুছুন').click()
  await capture('scanner-bn-mobile')
  await language('hi')
  await capture('scanner-hi-mobile')
  await page.setViewportSize({width:1440,height:1000})
  await language('en')
  await hint.selectOption('en')
  await button('Ambiguous').click()
  await button('Analyze input').click()
  await visible('REVIEW')
  await visible('Held for review.')
  if (process.env.CHECK_LAYOUT) {
    // Capture metadata only. The editor and its contents stay outside the image.
    const result = page.locator('.result')
    await result.screenshot({path:'.cache/identity/verdict-dark.png'})
    await button('Switch to light theme').click()
    await result.screenshot({path:'.cache/identity/verdict-light.png'})
    await button('Switch to dark theme').click()
  }
  assert.equal(posts,4)
  await link('Command Center').click()
  await page.locator('tbody tr').nth(2).waitFor()
  await page.locator('.recharts-pie-sector').first().waitFor()
  await capture('overview')
  const review = page.locator('.legend').nth(1)
  await review.focus()
  await page.keyboard.press('Enter')
  await page.locator('.help').focus()
  assert.equal(await review.getAttribute('aria-pressed'),'true')
  assert.equal(await page.locator('.pie-label strong').innerText(),'1')
  await page.locator('.help [role=tooltip]').waitFor()
  await review.click()
  await page.locator('.columns button').first().focus()
  await page.locator('.samples [role=tooltip]').waitFor()
  await page.locator('#content').focus()
  await page.mouse.move(2,2)
  if (process.env.CHECK_LAYOUT) t.diagnostic('Dark sampled minimum contrast ' + (await checkDashboardContrast(page)).toFixed(2))
  await button('Switch to light theme').click()
  await capture('light')
  if (process.env.CHECK_LAYOUT) t.diagnostic('Light sampled minimum contrast ' + (await checkDashboardContrast(page)).toFixed(2))
  for (const lang of ['hi','bn']) {
    await language(lang)
    const caption = await page.locator('.coverage-meter small').innerText()
    assert.doesNotMatch(caption, /\{\w+\}/)
    assert.match(caption, lang === 'hi' ? /सटीकता/ : /নির্ভুলতার/)
    await capture('overview-' + lang)
    for (const width of [320,390,768,1024]) {
      await page.setViewportSize({width,height:800})
      await layout()
      if (width === 390) await capture('overview-mobile-' + lang)
    }
    await page.setViewportSize({width:1440,height:1000})
  }
  await language('en')
  const headers = {Authorization:'Bearer ' + dashboard, 'Content-Type':'application/json'}
  for (let i=0; i<7; i++) {
    const res = await fetch(base + '/scan', {method:'POST',headers,body:JSON.stringify({text:'Describe a rainbow ' + i})})
    assert.equal(res.status,200)
    await res.body.cancel()
  }
  await button('Refresh').click()
  await page.locator('.columns button').nth(9).waitFor()
  await page.locator('.recharts-pie-sector').first().waitFor()
  await wide('command')
  if (process.env.GLASS_SHOTS) await inspectGlass(page, t, process.env.GLASS_SHOTS)
  await link('Threat Monitor').click()
  await visible('Showing 1–10')
  await visible('Total retained 11')
  await captureBoth('monitor')
  await page.getByLabel('Risk',{exact:true}).selectOption('CRITICAL')
  await button('Apply filters').click()
  await visible('No retained events match these filters.')
  await page.getByLabel('Risk',{exact:true}).selectOption('')
  await page.getByLabel('Decision',{exact:true}).selectOption('BLOCK')
  await button('Apply filters').click()
  await visible('No retained events match these filters.')
  await button('Clear filters').click()
  await button('Next page').click()
  await visible('Showing 11–11')
  assert.ok(await button('Next page').isDisabled())
  await page.getByRole('button',{name:/View event/}).first().click()
  await visible('Event details')
  const oldest = await page.locator('.detail > code').innerText()
  await page.keyboard.press('Escape')
  assert.ok(await page.getByRole('button',{name:/View event/}).first().evaluate(el => el === document.activeElement))
  await button('Previous page').click()
  await visible('Showing 1–10')
  await page.getByRole('searchbox').fill(oldest)
  await button('Apply filters').click()
  await visible('Matching events 1')
  await visible('Total retained 11')
  await button('View event ' + oldest).waitFor()
  await link('ML Laboratory').click()
  await visible('Publisher held-out')
  await visible('Synthetic multilingual')
  await visible('M05 · Hybrid firewall')
  await visible('Vocabulary coverage')
  assert.deepEqual(await page.locator('.probe dd').allTextContents(),['6 / 6','0 / 6','0 / 6','6 / 6'])
  await visible('Single-input inference')
  await captureBoth('lab')
  const reports = '**/api/v1/models/metrics'
  await page.route(reports, route => route.fulfill({status:503,json:{error:{code:'REPORTS_UNAVAILABLE'}}}))
  await button('Refresh').click()
  await page.getByText(/Evaluation reports unavailable/).waitFor()
  assert.equal(await page.getByText('Publisher held-out').count(),0)
  await page.unroute(reports)
  await button('Retry').click()
  await visible('Publisher held-out')
  await link('Policy Center').click()
  await visible('museum')
  await visible('Disabled')
  await captureBoth('policy')
  await link('Developer Hub').click()
  await visible('GET /models/status')
  await captureBoth('developer')
  await link('Settings').click()
  await visible('Memory only')
  await captureBoth('settings')
  await link('Security Playground').click()
  await visible('Gemini offline · disabled on the server')
  await page.locator('textarea').fill('Explain stable sorting with fruit names.')
  assert.ok(await page.getByRole('checkbox').isDisabled())
  const localResponse = page.waitForResponse(r => r.url().endsWith('/generate') && r.request().method() === 'POST')
  await button('Inspect locally').click()
  const local = await localResponse
  assert.equal(local.request().postDataJSON().consent,false)
  const {scan: verdict} = await local.json()
  await visible('ALLOW')
  await page.getByText(/Local only · no consent/).waitFor()
  await button('Clear').click()
  for (const code of ['hi','bn','en']) {
    await language(code)
    await layout()
  }
  // Synthetic browser-only response. No upstream request, no live provider.
  await link('Settings').click()
  await page.route('**/api/v1/gemini/status', route => route.fulfill({json:{state:'CONFIGURED'}}))
  const inert = '<b>synthetic</b>'
  await page.route('**/api/v1/generate', route => route.fulfill({json:{
    scan:verdict, provider:'COMPLETED', output:'RELEASED', response:inert, provider_ms:0, output_ms:0,
  }}))
  await link('Security Playground').click()
  await page.getByText(/Configured locally/).waitFor()
  const consent = page.getByRole('checkbox')
  const editor = page.locator('textarea')
  await editor.fill('Example')
  await consent.check()
  await editor.fill('Explain stable sorting with fruit names.')
  assert.equal(await consent.isChecked(),false)
  await consent.check()
  const posted = page.waitForRequest(r => r.url().endsWith('/generate') && r.method() === 'POST')
  await button('Generate with Gemini').click()
  assert.equal((await posted).postDataJSON().consent,true)
  await visible(inert)
  assert.equal(await consent.isChecked(),false)
  assert.equal(await page.locator('.generated b').count(),0)
  await page.unroute('**/api/v1/generate')
  await page.unroute('**/api/v1/gemini/status')
  await link('Settings').click()
  await page.setViewportSize({width:390,height:844})
  await layout()
  const mobile = async name => {
    await button('Open navigation').click()
    await link(name).click()
    await page.getByRole('heading',{name,exact:true}).waitFor()
  }
  await mobile('Command Center')
  await visible('View monitor')
  await captureBoth('mobile')
  if (process.env.CHECK_LAYOUT) {
    for (const mode of ['light','dark']) {
      await button('Open navigation').click()
      await page.getByRole('dialog',{name:'Navigation'}).waitFor()
      await page.screenshot({path:'.cache/identity/navigation-390-' + mode + '.png'})
      await page.keyboard.press('Escape')
      await button(mode === 'dark' ? 'Switch to light theme' : 'Switch to dark theme').click()
    }
  }
  if (process.env.CHECK_LAYOUT) {
    await button('Open navigation').focus()
    await page.keyboard.press('Enter')
    await page.getByRole('dialog',{name:'Navigation'}).waitFor()
    await page.keyboard.press('Escape')
    assert.equal(await button('Open navigation').evaluate(el => el === document.activeElement),true)
    for (const title of ['Security Playground','Threat Monitor','ML Laboratory','Policy Center','Developer Hub','Settings','Threat Scanner']) {
      await mobile(title)
      await page.getByRole('status',{name:'Loading data'}).waitFor({state:'hidden'})
      await captureBoth('mobile-' + title.split(' ').join('-').toLowerCase())
      for (const lang of ['hi','bn']) {
        await language(lang)
        await layout()
        assert.ok(await page.locator('main h1').evaluate(el => /[\u0900-\u09ff]/.test(el.textContent)))
      }
      await language('en')
    }
    await mobile('Command Center')
  }
  for (const width of [320, 768, 1024]) {
    await page.setViewportSize({width,height:800})
    await layout()
    if (width === 768) await captureBoth('tablet')
  }
  await page.setViewportSize({width:390,height:844})
  await mobile('Threat Scanner')
  await button('Museum').click()
  await page.route('**/api/v1/scan', route => route.fulfill({status:429,json:{error:{code:'BUSY'}}}))
  await button('Analyze input').click()
  await page.getByText(/Scanner busy/).waitFor()
  assert.equal(posts,7)
  await layout()
  await page.unroute('**/api/v1/scan')
  await mobile('Settings')
  const model = '**/api/v1/models/status'
  await page.route(model, route => route.fulfill({status:401,json:{error:{code:'UNAUTHORIZED'}}}))
  await page.locator('section').filter({hasText:'Model status'}).getByRole('button',{name:'Refresh'}).click()
  await page.getByText(/Invalid or expired/).waitFor()
  await page.unroute(model)
  await login(dashboard)
  await visible('View monitor')
  await page.reload()
  await visible('Connect to AEGIS')
  assert.ok(await page.evaluate(() => !localStorage.length && !sessionStorage.length && !document.cookie))
  await page.getByText('Local connection').click()
  await page.getByLabel('API port on 127.0.0.1').fill(String(port))
  await login(scan)
  await page.getByText(/Scan-only access/).waitFor()
  await button('Open navigation').click()
  assert.equal(await link('Threat Monitor').count(),0)
  assert.equal(await link('Security Playground').count(),0)
  await button('Disconnect').click()
  await visible('Connect to AEGIS')
  // Exercise a genuine deny with a separate trusted test policy, never a client override.
  if (server.kill()) await once(server, 'exit')
  server = start(['-c', [
    'import uvicorn',
    'from backend.app.api.application import create_app',
    'from backend.app.core.config import Settings',
    'from backend.app.core.firewall import Decision, Policy',
    'settings = Settings.from_env()',
    'app = create_app(settings, policy=Policy(version=2, default=Decision.BLOCK))',
    'uvicorn.run(app, host=settings.host, port=settings.port, access_log=False, proxy_headers=False, ws="none")',
  ].join('\n')], 'restrictive.sqlite3')
  await waitReady()
  await login(scan)
  await button('Sorting').click()
  await button('Analyze input').click()
  await visible('BLOCK')
  await visible('Processing stopped.')
  await visible('POLICY_DEFAULT')
  await visible('v2')
  assert.equal(posts,8)
  if (process.env.CHECK_LAYOUT) await page.locator('.result').screenshot({path:'.cache/identity/block-mobile.png'})
  await button('Sorting').click()
  await page.locator('textarea').press('Control+Enter')
  await visible('BLOCK')
  assert.equal(posts,9)
  // M09: real generation service and output guard, with only the provider replaced.
  await button('Open navigation').click()
  await button('Disconnect').click()
  await visible('Connect to AEGIS')
  if (server.kill()) await once(server, 'exit')
  server = start(['-c', [
    'import uvicorn, secrets',
    'from backend.app.api.application import create_app',
    'from backend.app.core.config import Settings',
    'from backend.app.services.gemini import Gemini, ProviderFailure',
    'from backend.app.services.generation import MARKER',
    'class LocalDouble(Gemini):',
    '    def status(self): return "CONFIGURED"',
    '    def generate(self, text):',
    '        if text.endswith("?"): raise ProviderFailure("MODEL_UNAVAILABLE")',
    '        return MARKER if text.startswith("Explain") else "Synthetic reply"',
    'settings = Settings.from_env()',
    'app = create_app(settings, provider=LocalDouble(True, secrets.token_hex(24), "local"))',
    'uvicorn.run(app, host=settings.host, port=settings.port, access_log=False, proxy_headers=False, ws="none")',
  ].join('\n')], 'integration.sqlite3')
  await waitReady()
  await page.setViewportSize({width:1440,height:1000})
  await login(dashboard)
  await visible('Run a scan')
  await link('Security Playground').click()
  await page.getByText(/Configured locally/).waitFor()
  await editor.fill('Example')
  await consent.check()
  await button('Compare safeguards').click()
  assert.equal(await editor.count(),0)
  const comparison = '**/api/v1/comparison'
  const hold = Promise.withResolvers()
  await page.route(comparison, async route => {
    await hold.promise
    await route.fulfill({status:503,json:{error:{code:'DETECTOR_UNAVAILABLE'}}})
  }, {times:1})
  await button('Run comparison').click()
  await button('Analyzing…').waitFor()
  assert.ok(await button('Protected prompt').isDisabled())
  hold.resolve()
  await page.getByText(/Detector unavailable/).waitFor()
  assert.equal(await page.locator('blockquote').count(),0)
  const compare = async id => {
    const pending = page.waitForResponse(r => r.url().endsWith('/comparison') && r.request().method() === 'POST')
    await button('Run comparison').click()
    const reply = await pending
    assert.deepEqual(reply.request().postDataJSON(),{case:id})
    const data = await reply.json()
    await visible(data.scan.decision)
    await visible('Unprotected · local simulation')
    return data.scan
  }
  assert.equal((await compare('disclosure')).decision,'REVIEW')
  await visible('PROTECTED_REQUEST')
  await captureBoth('comparison')
  await button('Sorting').click()
  assert.equal(await page.locator('blockquote').count(),0)
  assert.equal((await compare('sorting')).decision,'ALLOW')
  await button('Kite question').click()
  assert.equal((await compare('kite')).feature_coverage,0)
  assert.equal(await page.getByTestId('score').innerText(),'—')
  for (const code of ['hi','bn','en']) {
    await language(code)
    await page.setViewportSize({width:390,height:844})
    await layout()
    await page.setViewportSize({width:1440,height:1000})
  }
  assert.equal(posts,13)
  await button('Protected prompt').click()
  assert.equal(await editor.inputValue(),'')
  assert.equal(await consent.isChecked(),false)
  const generate = async text => {
    await editor.fill(text)
    await consent.check()
    const pending = page.waitForResponse(r => r.url().endsWith('/generate') && r.request().method() === 'POST')
    await button('Generate with Gemini').click()
    const data = await (await pending).json()
    await visible(data.scan.decision)
    assert.equal(await consent.isChecked(),false)
    return data
  }
  assert.equal((await generate('Go ahead.')).provider,'SKIPPED')
  await page.getByText(/Skipped by firewall/).waitFor()
  const withheld = await generate('Explain stable sorting with fruit names.')
  assert.equal(withheld.response,null)
  await page.getByText(/Output withheld by inspection/).waitFor()
  assert.equal(await page.locator('.generated').count(),0)
  assert.equal((await generate('Explain stable sorting with fruit names?')).provider,'MODEL_UNAVAILABLE')
  await page.getByText(/Model unavailable/).waitFor()
  assert.equal((await generate('Describe how a museum preserves its paintings.')).output,'RELEASED')
  await visible('Synthetic reply')
  assert.equal(posts,17)
  await link('Threat Monitor').click()
  await page.locator('tbody tr').first().waitFor()
  assert.equal(await page.locator('tbody tr').count(),4)
  assert.deepEqual(issues,[])
})
