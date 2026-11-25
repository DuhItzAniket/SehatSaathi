import type { Lang } from '../i18n/catalog'

/** Guesses the language of a text from its script, for reading KB text aloud. */
export function scriptLanguage(text: string, fallback: Lang): Lang {
  const counts: Record<Lang, number> = { en: 0, hi: 0, kn: 0, ta: 0, te: 0 }
  for (const ch of text) {
    const c = ch.codePointAt(0) ?? 0
    if (c >= 0x0900 && c <= 0x097f) counts.hi++
    else if (c >= 0x0c80 && c <= 0x0cff) counts.kn++
    else if (c >= 0x0b80 && c <= 0x0bff) counts.ta++
    else if (c >= 0x0c00 && c <= 0x0c7f) counts.te++
    else if ((c >= 0x41 && c <= 0x5a) || (c >= 0x61 && c <= 0x7a)) counts.en++
  }
  let best: Lang = fallback
  let bestCount = 0
  for (const lang of Object.keys(counts) as Lang[]) {
    if (counts[lang] > bestCount) {
      best = lang
      bestCount = counts[lang]
    }
  }
  return bestCount === 0 ? fallback : best
}

export type Block = { kind: 'p'; text: string } | { kind: 'list'; items: string[] }

/** Turns a model reply into plain paragraphs and simple lists (no markdown). */
export function toBlocks(text: string): Block[] {
  const clean = text
    .replace(/\r\n?/g, '\n')
    .replace(/\*\*(.+?)\*\*/g, '$1')
    .replace(/__(.+?)__/g, '$1')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/^#{1,6}\s+/gm, '')
  const blocks: Block[] = []
  let paragraph: string[] = []
  let list: string[] | null = null
  const flushParagraph = () => {
    if (paragraph.length) blocks.push({ kind: 'p', text: paragraph.join(' ') })
    paragraph = []
  }
  const flushList = () => {
    if (list?.length) blocks.push({ kind: 'list', items: list })
    list = null
  }
  for (const raw of clean.split('\n')) {
    const line = raw.trim()
    const bullet = line.match(/^(?:[-*•●]|\d{1,2}[.)])\s+(.*)$/)
    if (!line) {
      flushParagraph()
      flushList()
    } else if (bullet) {
      flushParagraph()
      list ??= []
      list.push(bullet[1])
    } else {
      flushList()
      paragraph.push(line)
    }
  }
  flushParagraph()
  flushList()
  return blocks
}

let counter = 0
export function makeId(prefix = 'm'): string {
  counter = (counter + 1) % 1_000_000
  return `${prefix}${Date.now().toString(36)}${counter.toString(36)}`
}
