// The hands-free wake word is "SeSha" (short for SehatSaathi). The PC server
// decides whether a clip starts with it (contract: `wake`). This client-side
// check is only a fallback for a server that does not report `wake` yet, so an
// overheard sentence is never answered by mistake.

export const WAKE_WORD = 'SeSha'

/** Spellings the speech recogniser may produce, in the five app scripts. */
const NAMES = [
  'se\\s?-?sha+',
  'she\\s?-?sha+',
  'sesa+',
  'sasha',
  'सेशा',
  'शेषा',
  'सेषा',
  'शेशा',
  'ಸೇಶಾ',
  'ಶೇಷಾ',
  'ಸೇಷಾ',
  'சேஷா',
  'சேசா',
  'ஷேஷா',
  'శేషా',
  'సేషా',
  'సేశా',
]

const LEAD = '(?:(?:hey|hi|ok|okay|हे|ओके|ಹೇ|ஹே|హే)[\\s,!.]*)?'
const WAKE_RE = new RegExp(`^[\\s"'“”‘’¡¿.,!?।-]*${LEAD}(?:${NAMES.join('|')})(?=$|[\\s,.!?।:;"'“”‘’-])[\\s,.!?।:;"'“”‘’-]*`, 'iu')

/**
 * Returns the question after the wake word ('' if nothing followed), or null
 * when the text does not start with the wake word.
 */
export function stripWakeWord(text: string): string | null {
  const value = (text || '').normalize('NFC')
  const match = value.match(WAKE_RE)
  if (!match) return null
  return value.slice(match[0].length).trim()
}
