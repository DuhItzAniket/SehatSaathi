import en from '../../data/locales/en.json'
import hi from '../../data/locales/hi-en.json'
import kn from '../../data/locales/kn.json'
import hindi from '../../data/locales/hi.json'
import registry from '../../data/locales/registry.json'

import type { components } from './generated/api'
export type Language = NonNullable<components['schemas']['SessionRequest']['response_language']>
export type Copy = typeof en.ui
export type LocalePack = Pick<typeof en, 'id' | 'label' | 'html_lang' | 'direction' | 'ui_review' | 'ui' | 'answers'>
export const packs = { en, 'hi-en': hi, kn, hi: hindi } satisfies Record<Language, LocalePack>
if (registry.enabled.length !== Object.keys(packs).length || registry.enabled.some(id => !Object.hasOwn(packs, id))) {
  throw new Error('language_registry_contract_mismatch')
}
export const isLanguage = (value: unknown): value is Language => typeof value === 'string' && Object.hasOwn(packs, value)
export const text = (locale: Language): Copy => packs[locale].ui
