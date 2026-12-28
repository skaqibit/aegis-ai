import { ChevronDown, Globe2 } from 'lucide-react'
import { useLocale } from './i18n'

// M04 synthetic LR results and M07.2 probes are specific to the frozen V1 vocabulary.
export const historicalModel = 'aegis-m03-v1'

export function LanguageEvidence() {
  const { t } = useLocale()
  return <>
    <p>{t('In M04 synthetic tests, the classifier flagged some benign English examples and every Hindi example. No Hindi features matched. It missed some threats in Romanized Hinglish.')}</p>
    <p>{t('M04 and M05 did not evaluate Bengali. The small M07.2 probe found no Bengali matches. In mixed text, a match can cover just one fragment.')}</p>
  </>
}

export function LanguageCoverage({ modelVersion }: { modelVersion?: string }) {
  const { t } = useLocale()
  return <details className="language-coverage">
    <summary><Globe2/>{t('Detection has not been independently validated for any language')}<ChevronDown/></summary>
    <p>{t('You can enter Unicode text in any mix of languages. A ready detector can still miss threats. Check the full text before acting.')}</p>
    <p>{t('ML detector')} · <code>{modelVersion ?? '—'}</code></p>
    {modelVersion === historicalModel && <LanguageEvidence/>}
  </details>
}
