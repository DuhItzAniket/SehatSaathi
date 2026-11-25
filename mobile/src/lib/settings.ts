// Only these settings are persisted (localStorage). The conversation, audio and
// transcripts are never written to any browser storage.
import { isLang, type Lang } from '../i18n/catalog'
import type { Voice } from './types'

export interface Settings {
  language: Lang
  /** '' means same origin (the PC server serves this page). */
  serverUrl: string
  voice: Voice
  autoListen: boolean
  /** Hands-free: listen for "SeSha" while the app is open (on by default). */
  handsFree: boolean
  /** The microphone permission was granted once (hands-free starts only then). */
  micReady: boolean
  /** First-run language + connection step finished. */
  onboarded: boolean
}

export const SETTINGS_KEY = 'sehatsaathi.mobile.settings.v1'
export const USB_SERVER_URL = 'http://localhost:8790'
export const DEFAULT_PORT = 8790

export function defaultSettings(native: boolean): Settings {
  return {
    language: 'en',
    serverUrl: native ? USB_SERVER_URL : '',
    voice: 'local',
    autoListen: true,
    handsFree: true,
    micReady: false,
    onboarded: false,
  }
}

/**
 * Accepts what a person might type ("192.168.1.5", "192.168.1.5:8790",
 * "http://pc.local:8790/") and returns a clean origin, or '' for same-origin.
 */
export function normalizeServerUrl(input: string): string {
  let value = (input || '').trim()
  if (!value) return ''
  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(value) && !/^https?:\/\//i.test(value)) return ''
  if (!/^https?:\/\//i.test(value)) value = `http://${value}`
  try {
    const url = new URL(value)
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return ''
    const explicitPort = /^https?:\/\/(\[[^\]]+\]|[^/:?#]+):\d+/i.test(value)
    if (!explicitPort && url.protocol === 'http:') url.port = String(DEFAULT_PORT)
    return url.origin
  } catch {
    return ''
  }
}

type StorageLike = Pick<Storage, 'getItem' | 'setItem'>

function safeStorage(): StorageLike | null {
  try {
    return typeof localStorage === 'undefined' ? null : localStorage
  } catch {
    return null
  }
}

export function sanitizeSettings(raw: unknown, native: boolean): Settings {
  const base = defaultSettings(native)
  if (!raw || typeof raw !== 'object') return base
  const r = raw as Record<string, unknown>
  return {
    language: isLang(r.language) ? r.language : base.language,
    serverUrl: typeof r.serverUrl === 'string' ? normalizeServerUrl(r.serverUrl) || (native ? base.serverUrl : '') : base.serverUrl,
    voice: r.voice === 'online' || r.voice === 'local' ? r.voice : base.voice,
    autoListen: typeof r.autoListen === 'boolean' ? r.autoListen : base.autoListen,
    handsFree: typeof r.handsFree === 'boolean' ? r.handsFree : base.handsFree,
    micReady: typeof r.micReady === 'boolean' ? r.micReady : base.micReady,
    onboarded: typeof r.onboarded === 'boolean' ? r.onboarded : base.onboarded,
  }
}

export function loadSettings(native: boolean, storage: StorageLike | null = safeStorage()): Settings {
  try {
    const text = storage?.getItem(SETTINGS_KEY)
    return sanitizeSettings(text ? JSON.parse(text) : null, native)
  } catch {
    return defaultSettings(native)
  }
}

export function saveSettings(settings: Settings, storage: StorageLike | null = safeStorage()): void {
  const persisted: Settings = {
    language: settings.language,
    serverUrl: settings.serverUrl,
    voice: settings.voice,
    autoListen: settings.autoListen,
    handsFree: settings.handsFree,
    micReady: settings.micReady,
    onboarded: settings.onboarded,
  }
  try {
    storage?.setItem(SETTINGS_KEY, JSON.stringify(persisted))
  } catch {
    /* Private mode or blocked storage: settings simply are not remembered. */
  }
}
