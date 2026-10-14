import { isLanguage, type Language } from './i18n'

// Reviewed in docs/privacy/LANGUAGE_PREFERENCE.md. Store one enabled locale only.
export const LANGUAGE_PREFERENCE_KEY = 'sehatsaathi.language.v1'
export type LanguagePreference =
  | { kind: 'saved'; language: Language }
  | { kind: 'empty' | 'invalid' | 'unavailable' | 'forgotten' | 'save_failed' | 'forget_failed' }

export function readLanguagePreference(): LanguagePreference {
  try {
    const value = window.localStorage.getItem(LANGUAGE_PREFERENCE_KEY)
    if (value === null) return { kind: 'empty' }
    return value.length <= 16 && isLanguage(value)
      ? { kind: 'saved', language: value } : { kind: 'invalid' }
  } catch { return { kind: 'unavailable' } }
}

export function rememberLanguage(language: Language): LanguagePreference {
  // Runtime validation also protects this boundary from an untyped caller.
  if (!isLanguage(language)) return { kind: 'save_failed' }
  try {
    const storage = window.localStorage
    storage.setItem(LANGUAGE_PREFERENCE_KEY, language)
    return storage.getItem(LANGUAGE_PREFERENCE_KEY) === language
      ? { kind: 'saved', language } : { kind: 'save_failed' }
  } catch { return { kind: 'save_failed' } }
}

export function forgetLanguage(): LanguagePreference {
  try {
    const storage = window.localStorage
    storage.removeItem(LANGUAGE_PREFERENCE_KEY)
    return storage.getItem(LANGUAGE_PREFERENCE_KEY) === null
      ? { kind: 'forgotten' } : { kind: 'forget_failed' }
  } catch { return { kind: 'forget_failed' } }
}
