import type { Language } from '../i18n'

// Only enabled speech languages need this hint; text-only packs stay unchanged.
export const pauseHints: Partial<Record<Language, string>> = {
  en: 'After you speak, recording can stop after about 3.5 seconds of quiet. You can also press Stop. Check the words, then Send.',
  'hi-en': 'Bolne ke baad lagbhag 3.5 second ki khamoshi par recording ruk sakti hai. Aap Stop bhi daba sakte hain. Shabd check karein, phir Send dabayein.',
}
