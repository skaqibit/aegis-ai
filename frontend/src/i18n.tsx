import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { Globe2 } from 'lucide-react'
import { languages, translate, type Language, type Message } from './messages'

const Locale = createContext<{ language: Language, change: (language: Language) => void } | null>(null)

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, change] = useState<Language>('en')
  useEffect(() => { document.documentElement.lang = language }, [language])
  return <Locale.Provider value={{ language, change }}>{children}</Locale.Provider>
}

export function useLocale() {
  const state = useContext(Locale)
  if (!state) throw Error('Missing language provider')
  return { ...state, t: (key: Message) => translate(state.language, key) }
}

export function LanguageOptions() {
  return Object.entries(languages).map(([code, name]) =>
    <option lang={code} key={code} value={code}>{name}</option>)
}

export function LanguagePicker() {
  const { language, change, t } = useLocale()
  return <label className="locale" title={t('Interface language')}>
    <Globe2/>
    <select aria-label={t('Interface language')} value={language}
      onChange={event => change(event.target.value as Language)}><LanguageOptions/></select>
  </label>
}
