import { useEffect, useState } from 'react'
import { type Language } from './i18n'
import { forgetLanguage, LANGUAGE_PREFERENCE_KEY, readLanguagePreference, rememberLanguage } from './languagePreference'

export function useLanguagePreference() {
  const [preference, setPreference] = useState(readLanguagePreference)
  const [initialLanguage] = useState<Language>(() => preference.kind === 'saved' ? preference.language : 'en')
  useEffect(() => {
    // Another tab may forget a preference. Refresh its label, never the active language.
    const refresh = (event: StorageEvent) => {
      if (event.key === LANGUAGE_PREFERENCE_KEY || event.key === null) setPreference(readLanguagePreference())
    }
    window.addEventListener('storage', refresh)
    return () => window.removeEventListener('storage', refresh)
  }, [])
  return {
    initialLanguage, preference,
    remember: (language: Language) => setPreference(rememberLanguage(language)),
    forget: () => setPreference(forgetLanguage()),
  }
}
