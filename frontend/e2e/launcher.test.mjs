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
  const token = randomBytes(16).toString('hex')
  const lines = createInterface({input:server.stdout})
  let browser
  t.after(async () => {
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
  server.stdin.end(token + '\n')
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
  let external = false, exposed = false
  await page.route('**/*', route => {
    const request = route.request()
    if (new URL(request.url()).origin !== origin) {
      external = true
      return route.abort()
    }
    if (request.url().includes(token)) exposed = true
    return route.continue()
  })
  await page.goto(origin)
  await page.getByText('Local API online').waitFor()
  assert.equal(await page.getByText('Local connection').count(),0)
  await page.getByLabel('Bearer token').fill(token)
  await page.getByRole('button',{name:'Connect to console'}).click()
  await page.getByText('Run a scan').waitFor()
  await page.getByRole('link',{name:'Security Playground'}).click()
  await page.getByText('Gemini offline · disabled on the server').waitFor()
  await page.locator('textarea').fill('Explain stable sorting with fruit names.')
  await page.getByRole('button',{name:'Inspect locally'}).click()
  await page.getByText(/Local only · no consent/).waitFor()
  assert.ok(await page.evaluate(async () =>
    !localStorage.length && !sessionStorage.length && !document.cookie && !(await indexedDB.databases()).length))
  await page.reload()
  await page.getByLabel('Bearer token').waitFor()
  let protectedCalls = 0
  await page.route('**/api/v1/models/status', route => { protectedCalls++; return route.abort() })
  await page.route('**/api/v1/health', route => route.fulfill({json:{status:'alive'}}))
  await page.getByLabel('Bearer token').fill(token)
  await page.getByRole('button',{name:'Connect to console'}).click()
  await page.getByText(/Local API unreachable/).waitFor()
  assert.equal(protectedCalls,0)
  assert.ok(!external && !exposed)
})
