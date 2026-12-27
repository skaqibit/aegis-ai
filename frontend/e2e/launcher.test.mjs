import assert from 'node:assert/strict'
import { execFile, spawn } from 'node:child_process'
import { randomBytes } from 'node:crypto'
import { once } from 'node:events'
import { mkdtemp, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { createInterface } from 'node:readline'
import test from 'node:test'
import { promisify } from 'node:util'
import { chromium } from 'playwright'

test('Windows launcher serves the pinned UI, login and local scan', {
  skip: process.platform !== 'win32', timeout: 90000,
}, async t => {
  const folder = await mkdtemp(join(tmpdir(), 'aegis-test-browser '))
  const python = resolve('../.venv/Scripts/python.exe')
  const args = ['-IB', resolve('../tests/launcher_cli.py'), folder]
  const env = Object.fromEntries(Object.entries(process.env).filter(([name]) =>
    /^(SYSTEMROOT|TEMP|TMP|WINDIR|USERPROFILE|APPDATA|LOCALAPPDATA)$/i.test(name)))
  const options = { cwd:folder, env, windowsHide:true }
  const server = spawn(python, [...args,'start','--offline'], {...options,stdio:['pipe','pipe','ignore']})
  const lines = createInterface({input:server.stdout})
  let browser
  t.after(async () => {
    server.stdin.end()
    lines.close()
    try {
      await browser?.close()
      if (server.exitCode === null) {
        await promisify(execFile)(python, [...args,'stop'], {...options,timeout:22000})
      }
    } finally {
      if (server.exitCode === null && server.kill()) await once(server,'exit')
      await rm(folder,{recursive:true,force:true,maxRetries:4})
    }
  })
  let origin
  for await (const line of lines) {
    if (/^OPEN http:\/\/127\.0\.0\.1:\d+\/$/.test(line)) {
      origin = new URL(line.slice(5)).origin
      break
    }
  }
  assert.ok(origin, 'Launcher must request a browser after verification')
  browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || 'chrome',headless:true})
  const page = await browser.newPage()
  page.setDefaultTimeout(7000)
  await page.clock.install()
  let external = false, exposed = false, rotations = 0, seen = '', logoutCalls = 0
  const storageEmpty = () => page.evaluate(async () =>
    !localStorage.length && !sessionStorage.length && !document.cookie && !(await indexedDB.databases()).length)
  const button = name => page.getByRole('button',{name,exact:true})
  await page.route('**/*', route => {
    const request = route.request()
    if (new URL(request.url()).origin !== origin) {
      external = true
      return route.abort()
    }
    const header = request.headers().authorization
    if (header) {
      if (!/^Bearer ags1\.[a-f0-9]{64}$/.test(header)) exposed = true
      seen = header
    }
    if (/ags1\.|agm1\.|[a-f0-9]{32}|token=|verifier=/i.test(request.url())) exposed = true
    if (request.url().endsWith('/auth/rotate')) rotations++
    if (request.url().endsWith('/auth/logout')) logoutCalls++
    return route.continue()
  })
  await page.goto(origin)
  await page.getByText('Local API online').waitFor()
  assert.equal(await page.getByText('Local connection').count(),0)
  assert.equal(await page.getByLabel('Bearer token').count(), 0)
  const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)
  assert.ok(await fits())
  const begin = async () => {
    await button('Sign in with AEGIS Launcher').click()
    const code = (await page.locator('output.pair-code').innerText()).replaceAll(' ','')
    assert.ok(/^\d{8}$/.test(code))
    return code
  }
  const approve = async () => {
    const code = await begin()
    server.stdin.write('approve ' + code + '\n')
  }
  const id = await page.locator('meta[name="aegis-instance"]').getAttribute('content')
  const retired = async header => {
    const response = await fetch(origin + '/api/v1/auth/me', {
      headers:{ Authorization:header,'X-Aegis-Instance':id },redirect:'error',
    })
    assert.equal(response.status,401)
  }
  await page.setViewportSize({width:390,height:844})
  await begin()
  assert.ok(await fits())
  server.stdin.write('deny\n')
  await page.getByText(/Sign-in denied/).waitFor()
  await page.setViewportSize({width:1280,height:800})
  await begin()
  await Promise.all([
    page.waitForResponse(r => r.url().endsWith('/auth/pair/cancel') && r.ok()),
    button('Cancel sign-in').click(),
  ])
  await button('Manual sign-in').click()
  await page.getByLabel('One-time code').fill('agm1.' + randomBytes(16).toString('hex'))
  await button('Connect to console').click()
  await page.getByText(/Sign-in denied/).waitFor()
  await button('Use launcher approval').click()
  await approve()
  await page.getByText('Run a scan').waitFor()
  const original = seen
  assert.ok(original)
  await page.getByRole('link',{name:'Security Playground'}).click()
  await page.getByText('Gemini offline · disabled on the server').waitFor()
  await page.locator('textarea').fill('Explain stable sorting with fruit names.')
  await page.getByRole('button',{name:'Inspect locally'}).click()
  await page.getByText(/Local only · no consent/).waitFor()
  await page.getByRole('link',{name:'Threat Monitor'}).click()
  await page.getByText('Total retained 1').waitFor()
  await page.getByRole('searchbox').fill('aegis-m03')
  await button('Apply filters').click()
  await page.getByText('Matching events 1').waitFor()
  assert.ok(await storageEmpty())
  const rotated = page.waitForResponse(r => r.url().endsWith('/auth/rotate') && r.ok())
  await page.clock.fastForward(610000)
  await rotated
  await page.getByRole('link',{name:'Settings'}).click()
  await page.getByText(/Server session/).waitFor()
  assert.equal(rotations,1)
  await retired(original)
  const signedOut = page.waitForResponse(r => r.url().endsWith('/auth/logout') && r.ok())
  await button('Sign out').click()
  await signedOut
  assert.ok(seen && seen !== original)
  await retired(seen)
  assert.equal(logoutCalls,1)
  await page.getByRole('combobox',{name:'Access'}).selectOption('scan')
  await approve()
  await page.getByText(/Scan-only access/).waitFor()
  assert.equal(await page.getByRole('link',{name:'Threat Monitor'}).count(),0)
  assert.equal(await page.getByRole('link',{name:'Security Playground'}).count(),0)
  server.stdin.write('revoke\n')
  await page.getByText(/Session ended/).waitFor({timeout:22000})
  await approve()
  await page.getByRole('link',{name:'Command Center'}).waitFor()
  await page.reload()
  await button('Sign in with AEGIS Launcher').waitFor()
  assert.ok(await storageEmpty())
  await page.getByText('Local API online').waitFor()
  // A malformed or mismatched /me must never turn a scan request into dashboard access.
  await page.route('**/api/v1/auth/me', async route => {
    const response = await route.fetch()
    await route.fulfill({response,json:{...await response.json(),scope:'dashboard'}})
  }, {times:1})
  await page.getByRole('combobox',{name:'Access'}).selectOption('scan')
  await approve()
  await page.getByText(/Sign-in denied/).waitFor()
  assert.equal(await page.getByRole('link',{name:'Command Center'}).count(),0)
  let attempted = false
  await page.route('**/api/v1/auth/pair/start', route => { attempted = true; return route.abort() })
  await page.route('**/api/v1/health', route => route.fulfill({
    json:{status:'alive'},headers:{'X-Aegis-Instance':'0'.repeat(32)},
  }))
  await button('Sign in with AEGIS Launcher').click()
  await page.getByText(/Check the running launcher/).waitFor()
  assert.ok(!attempted && !external && !exposed)
})
