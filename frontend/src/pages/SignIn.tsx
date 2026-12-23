import { useEffect, useRef, useState, type FormEvent } from 'react'
import { ArrowRight, KeyRound, LoaderCircle, ShieldCheck } from 'lucide-react'
import { ApiError } from '../api'
import { manual, pair, type Scope } from '../auth'
import { useLocale } from '../i18n'
import type { Message } from '../messages'

export type Connect = (key: string, port: number, signal?: AbortSignal, expected?: Scope) => Promise<void>

export function SignIn({ connect, notice, online }: {
  connect: Connect, notice: Message | '', online: boolean
}) {
  const { t } = useLocale()
  const [scope, choose] = useState<Scope>('dashboard')
  const [fallback, setFallback] = useState(false)
  const [code, show] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<Message | ''>('')
  const attempt = useRef<AbortController | null>(null)
  function cancel() {
    attempt.current?.abort()
    attempt.current = null
    setBusy(false)
    show('')
  }
  useEffect(() => {
    window.addEventListener('pagehide', cancel)
    return () => { attempt.current?.abort(); window.removeEventListener('pagehide', cancel) }
  }, [])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (attempt.current || !online) return
    const input = event.currentTarget.querySelector('input')
    const value = input?.value.trim() ?? ''
    if (input) input.value = ''
    if (fallback && !/^agm1\.[0-9a-f]{32}$/.test(value)) {
      setError('Use the one-time code from M in the launcher.')
      return
    }
    const action = new AbortController()
    attempt.current = action
    setBusy(true)
    setError('')
    try {
      const token = fallback ? await manual(value, action.signal)
        : await pair(scope, action.signal, text => { if (!action.signal.aborted) show(text) })
      if (!action.signal.aborted)
        await connect(token, Number(location.port), action.signal, fallback ? 'dashboard' : scope)
    } catch (failure) {
      if (!action.signal.aborted) {
        const status = failure instanceof ApiError ? failure.status : 0
        setError(status === 429 ? 'Sign-in limit reached. Wait or press L in the launcher to revoke sessions.'
          : status === 0 ? 'Check the running launcher and open its current address.'
          : 'Sign-in denied or expired. Start a new request.')
      }
    } finally {
      if (attempt.current === action) cancel()
    }
  }

  return <form onSubmit={submit} autoComplete="off">
    <div className="kicker"><ShieldCheck/>{t('Local inspection')}</div>
    <h2>{t(fallback ? 'Manual sign-in' : 'Connect to AEGIS')}</h2>
    {fallback ? <>
      <p>{t('Use the one-time code from M in the launcher.')}</p>
      <label>{t('One-time code')}<input type="password" required disabled={busy}
        autoComplete="off" spellCheck={false} maxLength={37}/></label>
    </> : code ? <div role="status">
      <p>{t('Press A in the launcher. Approve only if the address, access and code match within 60 seconds.')}</p>
      <output className="pair-code">{code}</output>
      <strong>{t(scope === 'dashboard' ? 'Dashboard' : 'Scan only')}</strong>
    </div> : <>
      <p>{t('Confirm a matching code in your launcher. No API key needed.')}</p>
      <label>{t('Access')}<select value={scope} disabled={busy}
        onChange={event => choose(event.target.value === 'scan' ? 'scan' : 'dashboard')}>
        <option value="dashboard">{t('Dashboard')}</option>
        <option value="scan">{t('Scan only')}</option>
      </select></label>
    </>}
    <code className="pair-origin">{location.origin}</code>
    {!busy && (error || notice) && <p role="alert">{t((error || notice) as Message)}</p>}
    <button className="primary" disabled={!online || busy}>
      {busy ? <><LoaderCircle className="spin"/>{t('Connecting…')}</> :
        <>{t(fallback ? 'Connect to console' : 'Sign in with AEGIS Launcher')}<ArrowRight/></>}
    </button>
    {busy ? <button className="plain pair-alt" type="button" onClick={cancel}>{t('Cancel sign-in')}</button> :
      <button className="plain pair-alt" type="button" onClick={() => { setError(''); setFallback(!fallback) }}>
        <KeyRound/>{t(fallback ? 'Use launcher approval' : 'Manual sign-in')}</button>}
    <div className="line"><span className={'status ' + (online ? 'up' : '')}>
      {t(online ? 'Local API online' : 'Check the running launcher and open its current address.')}</span></div>
  </form>
}
