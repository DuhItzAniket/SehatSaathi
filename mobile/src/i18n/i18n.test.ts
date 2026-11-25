import { describe, expect, it } from 'vitest'
import { LANGS, NATIVE_NAMES, catalog, type MessageKey } from './catalog'
import { applyDocumentLanguage, translate } from './index'

const keys = Object.keys(catalog.en) as MessageKey[]
const placeholders = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

const SCRIPT: Record<string, RegExp> = {
  hi: /[ऀ-ॿ]/,
  kn: /[ಀ-೿]/,
  ta: /[஀-௿]/,
  te: /[ఀ-౿]/,
}

describe('i18n catalogue', () => {
  it('covers the five project languages', () => {
    expect([...LANGS]).toEqual(['en', 'hi', 'kn', 'ta', 'te'])
    expect(keys.length).toBeGreaterThan(100)
  })

  it.each(LANGS)('%s has every key, non-empty, and no extra keys', (lang) => {
    const pack = catalog[lang]
    for (const key of keys) {
      expect(typeof pack[key], `${lang}.${key}`).toBe('string')
      expect(pack[key].trim().length, `${lang}.${key} is empty`).toBeGreaterThan(0)
    }
    expect(Object.keys(pack).sort()).toEqual([...keys].sort())
  })

  it.each(LANGS)('%s uses the same {placeholders} as English', (lang) => {
    for (const key of keys) {
      expect(placeholders(catalog[lang][key]), `${lang}.${key}`).toEqual(placeholders(catalog.en[key]))
    }
  })

  it.each(['hi', 'kn', 'ta', 'te'] as const)('%s strings are written in their own script', (lang) => {
    const native = keys.filter((k) => SCRIPT[lang].test(catalog[lang][k]))
    // Nearly everything is translated; a few keys are brand or code-like (e.g. "AI", "USB").
    expect(native.length / keys.length).toBeGreaterThan(0.9)
    expect(SCRIPT[lang].test(NATIVE_NAMES[lang])).toBe(true)
  })

  it('translates with variables and falls back to English for a missing key', () => {
    expect(translate('kn', 'callConfirmTitle', { number: '108' })).toBe('108ಗೆ ಕರೆ ಮಾಡಬೇಕೆ?')
    expect(translate('en', 'nearPlace', { place: 'Mysuru' })).toBe('Near Mysuru')
    expect(translate('hi', 'nearPlace')).toBe('{place} के पास')
    expect(translate('ta', 'nope' as MessageKey)).toBe('nope')
  })

  it.each(LANGS)('%s has the hands-free, greeting and reply-language strings', (lang) => {
    const keys: MessageKey[] = [
      'namaste',
      'greetingAsk',
      'tapToSpeak',
      'wakeChip',
      'wakeHeard',
      'wakePaused',
      'wakeOffChip',
      'wakeRetry',
      'wakeMicNeeded',
      'wakeTapToStart',
      'wakeSetting',
      'wakeSettingHelp',
      'wakeOnToast',
      'wakeOffToast',
      'wakeResumed',
      'replyIn',
      'switchAppLang',
    ]
    for (const key of keys) expect(catalog[lang][key]?.trim(), `${lang}.${key}`).toBeTruthy()
    // The wake word is shown in the language's own script.
    const sesha = { en: 'SeSha', hi: 'सेशा', kn: 'ಸೇಶಾ', ta: 'சேஷா', te: 'శేషా' }[lang]
    for (const key of ['wakeChip', 'wakeSetting', 'wakeSettingHelp'] as const) expect(catalog[lang][key]).toContain(sesha)
    expect(translate(lang, 'switchAppLang', { name: NATIVE_NAMES.hi })).toContain('हिन्दी')
  })

  it('sets the html lang attribute', () => {
    applyDocumentLanguage('te')
    expect(document.documentElement.lang).toBe('te')
    applyDocumentLanguage('en')
    expect(document.documentElement.lang).toBe('en')
  })
})
