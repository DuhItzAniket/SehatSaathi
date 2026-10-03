import en from '../../data/locales/en.json'
import hi from '../../data/locales/hi-en.json'

export type Language = 'en' | 'hi-en'
export type Copy = typeof en.ui
export const packs = { en, 'hi-en': hi } satisfies Record<Language, typeof en>
export const text = (locale: Language): Copy => packs[locale].ui
