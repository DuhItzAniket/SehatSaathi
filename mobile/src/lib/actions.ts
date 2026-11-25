// Validation and dispatch of actions coming from the server (intent/actions
// events). Server data is untrusted: anything malformed is dropped, and a call
// action never dials directly — it only asks the UI to show a confirmation.
import { isLang, type Lang } from '../i18n/catalog'
import { SCREENS, type Action, type ActionChip, type Screen } from './types'

const PHONE = /^\+?[0-9]{2,15}$/
const KB_ID = /^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$/

function isScreen(value: unknown): value is Screen {
  return typeof value === 'string' && (SCREENS as readonly string[]).includes(value)
}

export function parseAction(raw: unknown): Action | null {
  if (!raw || typeof raw !== 'object') return null
  const r = raw as Record<string, unknown>
  switch (r.type) {
    case 'navigate':
      return isScreen(r.screen) ? { type: 'navigate', screen: r.screen } : null
    case 'call': {
      const number = typeof r.number === 'string' ? r.number.replace(/[\s-]/g, '') : ''
      return PHONE.test(number) ? { type: 'call', number } : null
    }
    case 'open_maps': {
      const query = typeof r.query === 'string' ? r.query.trim().slice(0, 200) : ''
      return query ? { type: 'open_maps', query } : null
    }
    case 'set_language':
      return isLang(r.language) ? { type: 'set_language', language: r.language } : null
    case 'open_kb':
      return typeof r.id === 'string' && KB_ID.test(r.id) ? { type: 'open_kb', id: r.id } : null
    case 'stop':
    case 'repeat':
    case 'clear':
    case 'back':
      return { type: r.type }
    default:
      return null
  }
}

export function parseChip(raw: unknown): ActionChip | null {
  const action = parseAction(raw)
  if (!action) return null
  const label = (raw as { label?: unknown }).label
  return typeof label === 'string' && label.trim() ? { ...action, label: label.trim().slice(0, 80) } : action
}

export function parseChips(items: unknown): ActionChip[] {
  if (!Array.isArray(items)) return []
  const out: ActionChip[] = []
  const seen = new Set<string>()
  for (const item of items) {
    const chip = parseChip(item)
    if (!chip) continue
    const key = JSON.stringify({ ...chip, label: undefined })
    if (seen.has(key)) continue
    seen.add(key)
    out.push(chip)
    if (out.length >= 6) break
  }
  return out
}

/**
 * When an intent action should run relative to the spoken confirmation.
 * 'immediate' actions change the screen while the reply plays; 'after_speech'
 * ones leave the app (Maps) or wipe the conversation, so they wait.
 */
export function actionTiming(action: Action): 'immediate' | 'after_speech' {
  return action.type === 'open_maps' || action.type === 'clear' ? 'after_speech' : 'immediate'
}

export interface ActionContext {
  navigate(screen: Screen): void
  setLanguage(language: Lang): void
  requestCall(number: string): void
  openMaps(query: string): void
  openKb(id: string): void
  stop(): void
  repeat(): void
  clear(): void
  back(): void
}

export function performAction(action: Action, ctx: ActionContext): void {
  switch (action.type) {
    case 'navigate':
      return ctx.navigate(action.screen)
    case 'set_language':
      return ctx.setLanguage(action.language)
    case 'call':
      return ctx.requestCall(action.number) // always confirmed by the UI first
    case 'open_maps':
      return ctx.openMaps(action.query)
    case 'open_kb':
      return ctx.openKb(action.id)
    case 'stop':
      return ctx.stop()
    case 'repeat':
      return ctx.repeat()
    case 'clear':
      return ctx.clear()
    case 'back':
      return ctx.back()
  }
}

export function mapsSearchUrl(query: string): string {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`
}

export function telUrl(number: string): string {
  return `tel:${number.replace(/[^0-9+]/g, '')}`
}
