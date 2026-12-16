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
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => !name.startsWith('AEGIS_')))
  const server = spawn(resolve(root, python), ['-m', 'backend.app.main'], {
    cwd: root, windowsHide: true, stdio: 'ignore',
    env: { ...env, AEGIS_API_KEY: dashboard, AEGIS_SCAN_KEY: scan, AEGIS_PORT: String(port),
      AEGIS_DATABASE: join(directory,'smoke.sqlite3'), AEGIS_ORIGINS: origin },
  })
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
  const layout = async () => {
    await page.evaluate(() => document.fonts.ready)
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth > innerWidth),false)
  }
  const capture = async name => {
    await layout()
    if (process.env.CHECK_LAYOUT) {
      await mkdir('.cache/glass', {recursive:true})
      await page.screenshot({path:'.cache/glass/' + name + '.png', fullPage:true})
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
  for (let i=0; i<100; i++) {
    if (await fetch(base + '/health').then(r => r.ok).catch(() => false)) break
    if (server.exitCode !== null || i === 99) throw Error('Backend failed to start')
    await pause(200)
  }
  await page.goto(origin)
  await visible('Local API unavailable')
  await captureBoth('login')
  if (process.env.CHECK_LAYOUT) {
    await page.setViewportSize({width:320,height:720})
    await captureBoth('mobile-login')
    await page.setViewportSize({width:1440,height:1000})
  }
  await visible('Local connection')
  await page.getByText('Local connection').click()
  await page.getByLabel('API port on 127.0.0.1').fill(String(port))
  await visible('Local API online')
  const login = async key => {
    await page.getByLabel('Bearer token').fill(key)
    await button('Connect to console').click()
  }
  await login(token())
  await page.getByText(/Invalid or expired/).waitFor()
  await login(dashboard)
  await visible('Run a scan')
  await visible('Model ready')
  await capture('empty')
  await button('Toggle sidebar').click()
  await link('Threat Scanner').click()
  await button('Toggle sidebar').click()
  await captureBoth('scanner')
  await button('Sorting').click()
  await button('Analyze input').click()
  await visible('ALLOW')
  await visible('DISCUSSION_CONTEXT')
  await visible('NO_ACTIONABLE_SIGNAL')
  await layout()
  await button('Hindi').click()
  await button('Analyze input').click()
  await visible('INSUFFICIENT_COVERAGE')
  await visible('ML_INSUFFICIENT_COVERAGE')
  await button('Ambiguous').click()
  await button('Analyze input').click()
  await visible('REVIEW')
  await visible('Held for review.')
  if (process.env.CHECK_LAYOUT) {
    // Capture metadata only. The editor and its contents stay outside the image.
    const result = page.locator('.result')
    await result.screenshot({path:'.cache/glass/verdict-dark.png'})
    await button('Switch to light theme').click()
    await result.screenshot({path:'.cache/glass/verdict-light.png'})
    await button('Switch to dark theme').click()
  }
  assert.equal(posts,3)
  await link('Command Center').click()
  await page.locator('tbody tr').nth(2).waitFor()
  await page.locator('.recharts-pie-sector').first().waitFor()
  await capture('overview')
  if (process.env.CHECK_LAYOUT) t.diagnostic('Dark sampled minimum contrast ' + (await checkDashboardContrast(page)).toFixed(2))
  await button('Switch to light theme').click()
  await capture('light')
  if (process.env.CHECK_LAYOUT) t.diagnostic('Light sampled minimum contrast ' + (await checkDashboardContrast(page)).toFixed(2))
  const headers = {Authorization:'Bearer ' + dashboard, 'Content-Type':'application/json'}
  for (let i=0; i<8; i++) {
    const res = await fetch(base + '/scan', {method:'POST',headers,body:JSON.stringify({text:'Describe a rainbow ' + i})})
    assert.equal(res.status,200)
    await res.body.cancel()
  }
  await link('Threat Monitor').click()
  await visible('Page 1 · 10 of 10 shown')
  await captureBoth('monitor')
  await page.getByLabel('Risk',{exact:true}).selectOption('CRITICAL')
  await visible('No matching events on this page.')
  await page.getByLabel('Risk',{exact:true}).selectOption('')
  await page.getByLabel('Decision',{exact:true}).selectOption('BLOCK')
  await visible('No matching events on this page.')
  await page.getByLabel('Decision',{exact:true}).selectOption('')
  await button('Next page').click()
  await visible('Page 2 · 1 of 1 shown')
  assert.ok(await button('Next page').isDisabled())
  await page.getByRole('button',{name:/View event/}).first().click()
  await visible('Event details')
  await page.keyboard.press('Escape')
  assert.ok(await page.getByRole('button',{name:/View event/}).first().evaluate(el => el === document.activeElement))
  await button('Previous page').click()
  await visible('Page 1 · 10 of 10 shown')
  await link('ML Laboratory').click()
  await visible('Publisher held-out')
  await visible('Synthetic multilingual')
  await visible('M05 · Hybrid firewall')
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
    await button('Open navigation').focus()
    await page.keyboard.press('Enter')
    await page.getByRole('dialog',{name:'Navigation'}).waitFor()
    await page.keyboard.press('Escape')
    assert.equal(await button('Open navigation').evaluate(el => el === document.activeElement),true)
    for (const title of ['Threat Monitor','ML Laboratory','Policy Center','Developer Hub','Settings','Threat Scanner']) {
      await mobile(title)
      await page.getByRole('status',{name:'Loading data'}).waitFor({state:'hidden'})
      await captureBoth('mobile-' + title.split(' ').join('-').toLowerCase())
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
  assert.equal(posts,4)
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
  await button('Disconnect').click()
  await visible('Connect to AEGIS')
  assert.deepEqual(issues,[])
})
