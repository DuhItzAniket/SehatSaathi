// Types for the phone <-> PC contract (docs/ai/API_CONTRACT.md, v2).
import type { Lang } from '../i18n/catalog'

export const SCREENS = ['chat', 'schemes', 'health', 'hospitals', 'emergency', 'settings'] as const
export type Screen = (typeof SCREENS)[number]
export type Voice = 'local' | 'online'
export type KbKind = 'scheme' | 'health'

export type Action =
  | { type: 'navigate'; screen: Screen }
  | { type: 'call'; number: string }
  | { type: 'open_maps'; query: string }
  | { type: 'set_language'; language: Lang }
  | { type: 'open_kb'; id: string }
  | { type: 'stop' }
  | { type: 'repeat' }
  | { type: 'clear' }
  | { type: 'back' }

export type ActionChip = Action & { label?: string }

export interface Source {
  id: string
  title: string
  publisher?: string
  url?: string
}

export interface HistoryItem {
  role: 'user' | 'assistant'
  content: string
}

export interface HealthInfo {
  status: string
  version?: string
  llm?: { model?: string; ready?: boolean }
  asr?: { engine?: string; model?: string; ready?: boolean }
  tts?: { default?: string; engines?: { id: string; label?: string; languages?: string[] }[] }
  languages?: string[]
}

export interface KbListItem {
  id: string
  kind: KbKind
  title: string
  summary?: string
  jurisdiction?: string
  /** Title and summary are an AI display translation into the requested language. */
  translated?: boolean
  /** The English title, sent when `translated` is true. */
  original_title?: string
}

export interface KbSection {
  heading: string
  text: string
  source_ids?: string[]
}

export interface KbEntry extends KbListItem {
  audience?: string
  sections?: KbSection[]
  red_flags?: string[]
  helplines?: { name: string; number: string; source_ids?: string[] }[]
  sources?: (Source & { accessed?: string })[]
  unverified?: string[]
  last_reviewed?: string
  review?: string
  language?: string
  /** Note about the display translation (e.g. not reviewed by native speakers). */
  translation_note?: string
}

export type ServerErrorCode = 'llm_unavailable' | 'asr_failed' | 'tts_failed' | 'bad_request'

export type StreamEvent =
  | {
      event: 'transcript'
      data: { text: string; language?: string; selected_language?: string; no_speech?: boolean; wake?: boolean }
    }
  | { event: 'intent'; data: { intent: string; action: unknown; confidence?: number } }
  | { event: 'token'; data: { text: string } }
  | { event: 'sentence'; data: { index: number; text?: string; audio?: string; mime?: string } }
  | { event: 'sources'; data: { items: Source[] } }
  | { event: 'actions'; data: { items: unknown[] } }
  | {
      event: 'done'
      data: {
        reply?: string
        emergency?: boolean
        language?: string
        wake?: boolean
        awaiting_question?: boolean
        timing_ms?: Record<string, number>
      }
    }
  | { event: 'error'; data: { code?: ServerErrorCode | string; message?: string } }

export type ErrorKey =
  | 'errServer'
  | 'errTimeout'
  | 'errAsr'
  | 'errLlm'
  | 'errTts'
  | 'errGeneric'
  | 'errBadRequest'
  | 'errMicDenied'
  | 'errMicUnsupported'
