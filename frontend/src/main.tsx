import { LanguagePicker, LanguageProvider, useLocale } from './i18n'
import { translate, type Message } from './messages'
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { flushSync } from 'react-dom'
import { createRoot } from 'react-dom/client'
import { HashRouter, NavLink, Navigate, Route, Routes, useLocation } from 'react-router'
import { LazyMotion, domAnimation, MotionConfig } from 'motion/react'
import * as motion from 'motion/react-m'
import {
  Activity, ArrowRight, BookOpen, ChevronRight, Cpu, LayoutDashboard, Info, Monitor as MonitorIcon, ChevronDown,
  LogOut, Menu, Moon, PanelLeftClose, PanelLeftOpen, ScanLine, Settings2, ShieldCheck,
  MessagesSquare, Sun, X, RefreshCw, LoaderCircle, SlidersHorizontal,
} from 'lucide-react'
import { ApiError, client, initialApiPort, launchId, validPort, type Api } from './api'
import { Session, useRead, useSession } from './data'
import { SignIn, type Connect } from './pages/SignIn'
import { Brand, Monogram } from './ui'
import { Dashboard, Monitor } from './pages/Operations'
import { Playground } from './pages/Playground'
import { Scanner } from './pages/Scanner'
import { Laboratory } from './pages/Laboratory'
import { Policy, Developer, Settings } from './pages/System'
import '@fontsource-variable/geist'
import '@fontsource-variable/jetbrains-mono'
import './style.css'

const pages = [
  { path: '/', title: 'Command Center', icon: LayoutDashboard, page: Dashboard },
  { path: '/scanner', title: 'Threat Scanner', icon: ScanLine, page: Scanner, shared: true },
  { path: '/playground', title: 'Security Playground', icon: MessagesSquare, page: Playground },
  { path: '/monitor', title: 'Threat Monitor', icon: Activity, page: Monitor },
  { path: '/laboratory', title: 'ML Laboratory', icon: Cpu, page: Laboratory },
  { path: '/policy', title: 'Policy Center', icon: ShieldCheck, page: Policy },
  { path: '/developer', title: 'Developer Hub', icon: BookOpen, page: Developer, shared: true },
  { path: '/settings', title: 'Settings', icon: Settings2, page: Settings, shared: true },
] as const

function ThemeButton({ theme, toggle }: { theme: string, toggle: () => void }) {
  const { t } = useLocale()
  const label = t(theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme')
  return <button className="icon" aria-label={label} title={label} onClick={toggle}>{theme === 'dark' ? <Sun /> : <Moon />}</button>
}

function Login({ connect, initialPort, notice }: {
  connect: Connect, initialPort: number, notice: Message | ''
}) {
  const { t } = useLocale()
  const [port, setPort] = useState(String(initialPort))
  const [checkedPort, setCheckedPort] = useState(port)
  useEffect(() => {
    const timer = window.setTimeout(() => setCheckedPort(port), 450)
    return () => window.clearTimeout(timer)
  }, [port])
  const [message, setMessage] = useState<Message | ''>(notice)
  const [busy, setBusy] = useState(false)
  const valid = validPort(port)
  const api = useMemo(() => client(valid ? Number(port) : initialPort), [valid, port, initialPort])
  const health = useRead(api, 'health', 0, undefined, valid && checkedPort === port)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const field = e.currentTarget.querySelector('input[type=password]') as HTMLInputElement
    const key = field.value
    field.value = ''
    if (!valid || busy) return
    if (!/^[A-Za-z0-9_-]{32,128}$/.test(key)) {
      setMessage('Enter 32–128 letters, digits, underscores or hyphens.')
      return
    }
    setBusy(true)
    setMessage('')
    try { await connect(key, Number(port)) }
    catch (error) {
      setMessage((error as ApiError).message)
      setBusy(false)
      health.retry()
    }
  }
  return <main className="login">
    <Brand />
    <div className="welcome">
      <div className="art"><Monogram large/>
        <div><h1>{t('Protect the Prompt.')}<br/><span>{t('Secure the Intelligence.')}</span></h1></div>
      </div>
      {launchId ? <SignIn connect={connect} notice={notice} online={!!health.data}/> :
      <form onSubmit={submit} autoComplete="off">
        <div className="kicker"><MonitorIcon/>{t('Local inspection')}</div>
        <h2>{t('Connect to AEGIS')}</h2>
        <p>{t('Enter your local API token to open the security console.')}</p>
        <label>{t('Bearer token')}<input type="password" required autoComplete="off" spellCheck={false}
          disabled={busy} placeholder={t('Paste your token')} /></label>
        <div className="hint"><Info />{t('Held in memory until you disconnect or reload.')}</div>
        {!launchId && <details open={initialPort !== 8000}>
          <summary><SlidersHorizontal />{t('Local connection')}<ChevronDown/></summary>
          <label>{t('API port on 127.0.0.1')}<input inputMode="numeric" disabled={busy} value={port}
            onChange={e => setPort(e.target.value)} /></label>
          {!valid && <p role="alert">{t('Use a port from 1 to 65535.')}</p>}
        </details>}
        {message && <p role="alert">{t(message)}</p>}
        <button className="primary" disabled={!valid || busy}>{busy ? <><LoaderCircle className="spin"/>{t('Connecting…')}</> : <>{t('Connect to console')}<ArrowRight /></>}</button>
        <div className="line"><span className={'status ' + (valid && health.data ? 'up' : '')}>
          {!valid ? t('Invalid port') : health.data ? t('Local API online') : health.error ? t('Local API unavailable') : t('Checking API…')}</span>
          <button className="icon" type="button" onClick={health.retry} aria-label={t('Check API')}><RefreshCw /></button></div>
      </form>}
    </div>
  </main>
}

function Navigation({ close, compact, toggle }: { close?: () => void, compact?: boolean, toggle?: () => void }) {
  const { t } = useLocale()
  const { dashboard, disconnect, api, model } = useSession()
  return <>
    <div className="line"><Brand />{toggle && <button className="icon desktop" aria-label={t('Toggle sidebar')} aria-expanded={!compact} title={t('Toggle sidebar')} onClick={toggle}>{compact ? <PanelLeftOpen/> : <PanelLeftClose/>}</button>}{close && <button className="icon" aria-label={t('Close navigation')} onClick={close}><X/></button>}</div>
    <nav aria-label={t('Main')}>
      {([t('Workspace'), t('System')]).map((group,i) => <div key={group}>
        <h3>{group}</h3>
        {pages.slice(i ? 6 : 0, i ? undefined : 6).filter(p => dashboard || ('shared' in p && p.shared)).map(({path,title,icon: Icon}) =>
          <NavLink key={path} to={path} end aria-label={t(title)} title={t(title)} onClick={close}><Icon/><span>{t(title)}</span></NavLink>)}
      </div>)}
    </nav>
    <div className="side-foot">
      <div className={'node' + (model.data?.ready ? ' ready' : '')}><Cpu/><div><strong>{model.data?.ready ? t('Model ready') : model.error ? t('Status unavailable') : model.data ? t('Model degraded') : t('Checking…')}</strong>
        <small>{model.data?.model_version ?? '—'}</small></div></div>
      <div className="line"><div><strong>{dashboard ? t('Dashboard') : t('Scan only')}</strong><small>127.0.0.1:{api.port}</small></div>
        <button className="icon" aria-label={t('Disconnect')} title={t('Disconnect')} onClick={disconnect}><LogOut /></button></div>
    </div>
  </>
}

function Console() {
  const { t, language } = useLocale()
  const { dashboard, theme, toggleTheme, health, model, remaining } = useSession()
  const [compact, setCompact] = useState(false)
  const menu = useRef<HTMLDialogElement>(null)
  const { pathname } = useLocation()
  const current = pages.find(p => p.path === pathname)
  useEffect(() => {
    document.title = translate(language, current?.title ?? 'Console') + ' · AEGIS AI'
  }, [current, language])
  useEffect(() => {
    window.scrollTo(0,0)
    menu.current?.close()
  }, [current])
  return <div className={'shell' + (compact ? ' compact' : '')}>
    <a href="#content" className="skip" onClick={e => { e.preventDefault(); document.getElementById('content')?.focus() }}>{t('Skip to content')}</a>
    <aside><Navigation compact={compact} toggle={() => setCompact(!compact)} /></aside>
    <dialog ref={menu} className="drawer" aria-label={t('Navigation')}><Navigation close={() => menu.current?.close()} /></dialog>
    <div className="workspace">
      <header>
        <button className="icon mobile" aria-label={t('Open navigation')} aria-haspopup="dialog" onClick={() => menu.current?.showModal()}><Menu/></button>
        <i className="mobile mark" aria-hidden="true"/>
        <div className="crumb"><span>{t('Console')}</span><ChevronRight/>{current && t(current.title)}</div>
        <span className={'status ml-auto ' + (health.data ? 'up' : '')}>{health.data ? t('API online') : health.error ? t('API offline') : t('Checking')}</span>
        <div className="preferences"><LanguagePicker/><ThemeButton theme={theme} toggle={toggleTheme}/></div>
      </header>
      <main id="content" tabIndex={-1}>
        {remaining !== null && remaining <= 120 && <div className="notice" role="status">
          {t('Session expiring soon. Finish your work and sign in again.')}</div>}
        {!dashboard && <div className="notice">{t('Scan-only access. Dashboard data requires a dashboard token.')}</div>}
        {(model.error || model.data?.ready === false) && <div className="notice" role="alert">
          {model.error ? t(model.error.message) : t('Model degraded') + ' · ' + model.data?.detector_status}
          <button onClick={model.retry}>{t('Check readiness')}</button></div>}
        <motion.div key={pathname} initial={{ y: 6 }} animate={{ y: 0 }} transition={{ duration: .2, ease: 'easeOut' }}>
          <Routes>
            {pages.filter(p => dashboard || ('shared' in p && p.shared)).map(({path, page: Page}) => <Route key={path} path={path} element={<Page/>}/>)}
            <Route path="*" element={<Navigate replace to={dashboard ? '/' : '/scanner'}/>} />
          </Routes>
        </motion.div>
      </main>
    </div>
  </div>
}

function App() {
  const [theme, setTheme] = useState('dark')
  const toggleTheme = () => setTheme(theme === 'dark' ? 'light' : 'dark')
  const [api, setApi] = useState(() => client(initialApiPort()))
  const current = useRef<Api | null>(null)
  const [access, setAccess] = useState<'login' | 'dashboard' | 'scan'>('login')
  const [remaining, setRemaining] = useState<number | null>(null)
  const [notice, setNotice] = useState<Message | ''>('')
  const [revision, update] = useState(0)
  const connected = access !== 'login'
  const dashboard = access === 'dashboard'
  const health = useRead(api, 'health', revision, undefined, connected)
  const model = useRead(api, 'models/status', revision, undefined, connected)
  const analytics = useRead(api, 'analytics', revision, undefined, dashboard)

  const logout = useCallback((target: Api, reason: 'user' | 'leave' | 'failed') => {
    if (current.current !== target) return
    current.current = null
    setAccess('login')
    setRemaining(null)
    setNotice(reason === 'failed' ? (launchId ? 'Session ended. Check the launcher and sign in again.'
      : new ApiError(401).message) : '')
    setApi(client(target.port))
    update(n => n + 1)
    document.title = 'AEGIS AI · Security console'
    window.location.hash = '/'
    if (reason === 'failed') target.close()
    else void target.logout(reason === 'leave').catch(() => {
      if (!current.current) setNotice('Sign-out unconfirmed. Press L in the launcher to revoke sessions.')
    })
  }, [])

  useEffect(() => {
    if (!connected) return
    const leave = () => flushSync(() => logout(api, 'leave'))
    window.addEventListener('pagehide', leave)
    let stopped = false
    let checking = false
    let timer: number | undefined
    const check = async () => {
      if (!api.managed || stopped || checking) return
      checking = true
      window.clearTimeout(timer)
      try {
        const status = await api.identify()
        if (stopped || current.current !== api) return
        if (status.scope !== access || status.seconds === null) throw new ApiError(403)
        setRemaining(status.seconds)
        timer = window.setTimeout(check, Math.min(15, status.seconds) * 1000)
      } catch {
        if (!stopped) logout(api, 'failed')
      } finally { checking = false }
    }
    const resume = () => { if (!document.hidden) void check() }
    if (api.managed) {
      timer = window.setTimeout(check, 15000)
      document.addEventListener('visibilitychange', resume)
    }
    return () => {
      stopped = true
      window.removeEventListener('pagehide', leave)
      document.removeEventListener('visibilitychange', resume)
      window.clearTimeout(timer)
    }
  }, [access, api, connected, logout])

  const connect: Connect = async (key, port, signal, expected) => {
    const next = client(port, key, () => logout(next, 'failed'))
    const cancel = () => next.close()
    signal?.addEventListener('abort', cancel, { once:true })
    window.addEventListener('pagehide', cancel, { once:true })
    try {
      const status = await next.identify()
      if (signal?.aborted) throw new ApiError(401)
      if (next.managed && status.scope !== expected) throw new ApiError(403)
      current.current = next
      setNotice('')
      setRemaining(status.seconds)
      setApi(next)
      setAccess(status.scope)
      update(n => n + 1)
    } catch (error) {
      void next.logout().catch(() => {})
      throw error
    } finally {
      signal?.removeEventListener('abort', cancel)
      window.removeEventListener('pagehide', cancel)
    }
  }
  const refresh = () => update(n => n + 1)
  return <div data-theme={theme}>
    {!connected ? <><div className="corner"><LanguagePicker/><ThemeButton theme={theme} toggle={toggleTheme}/></div>
      <Login connect={connect} initialPort={api.port} notice={notice}/></> :
      <Session.Provider value={{ api, health, model, analytics, dashboard, remaining, theme, toggleTheme,
        disconnect: () => logout(api, 'user'), refresh, scanned: refresh }}>
        <Console />
      </Session.Provider>}
  </div>
}

createRoot(document.getElementById('root')!).render(
  <MotionConfig reducedMotion="user"><LazyMotion features={domAnimation}><HashRouter><LanguageProvider><App/></LanguageProvider></HashRouter></LazyMotion></MotionConfig>,
)
