import { createContext, useContext, type ReactNode } from 'react'
import { catalog, type Lang, type MessageKey } from './catalog'

export { LANGS, NATIVE_NAMES, isLang, type Lang, type MessageKey } from './catalog'

export type Vars = Record<string, string | number>
export type Translate = (key: MessageKey, vars?: Vars) => string

export function translate(lang: Lang, key: MessageKey, vars?: Vars): string {
  const text = catalog[lang]?.[key] || catalog.en[key] || key
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (match, name: string) => (name in vars ? String(vars[name]) : match))
}

/** Sets <html lang> so screen readers and fonts use the right script. */
export function applyDocumentLanguage(lang: Lang) {
  if (typeof document !== 'undefined') document.documentElement.lang = lang
}

interface I18nValue { lang: Lang; t: Translate }
const I18nContext = createContext<I18nValue>({ lang: 'en', t: (k, v) => translate('en', k, v) })

export function I18nProvider({ lang, children }: { lang: Lang; children: ReactNode }) {
  const t: Translate = (key, vars) => translate(lang, key, vars)
  return <I18nContext.Provider value={{ lang, t }}>{children}</I18nContext.Provider>
}

export function useI18n() {
  return useContext(I18nContext)
}
