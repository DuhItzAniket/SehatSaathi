// HTTP client for the PC server. All AI runs on the PC; the phone only sends
// the current turn plus a short in-memory history.
import { SseParser } from './sse'
import type {
  ErrorKey,
  HealthInfo,
  HistoryItem,
  KbEntry,
  KbKind,
  KbListItem,
  Screen,
  StreamEvent,
  Voice,
} from './types'
import type { Lang } from '../i18n/catalog'

export class ApiError extends Error {
  constructor(public readonly key: ErrorKey, message?: string, public readonly status?: number) {
    super(message || key)
    this.name = 'ApiError'
  }
}

export function isAbortError(error: unknown): boolean {
  return (
    (error instanceof DOMException && error.name === 'AbortError') ||
    (error instanceof Error && error.name === 'AbortError')
  )
}

export const TIMEOUTS = {
  health: 6000,
  json: 15000,
  tts: 45000,
  asr: 60000,
  /** Time to get response headers for a streamed turn (upload + ASR may run first). */
  streamHeaders: 90000,
  /** Longest silence allowed between stream chunks (model warm-up included). */
  streamIdle: 90000,
} as const

export interface TurnRequest {
  language: Lang
  history: HistoryItem[]
  speak: boolean
  voice: Voice
  screen: Screen
  /** The reply follows the language the person actually used (contract: auto_language). */
  autoLanguage?: boolean
  /** Hands-free clip: the server answers only if it starts with the wake word "SeSha". */
  wake?: boolean
}

type Listener = (event: StreamEvent) => void

const KNOWN_EVENTS = new Set(['transcript', 'intent', 'token', 'sentence', 'sources', 'actions', 'done', 'error'])

/** Links an optional caller signal with an internal timeout controller. */
function linkedController(outer?: AbortSignal) {
  const controller = new AbortController()
  let timedOut = false
  let timer: ReturnType<typeof setTimeout> | null = null
  const onAbort = () => controller.abort()
  if (outer) {
    if (outer.aborted) controller.abort()
    else outer.addEventListener('abort', onAbort, { once: true })
  }
  return {
    signal: controller.signal,
    get timedOut() {
      return timedOut
    },
    arm(ms: number) {
      if (timer) clearTimeout(timer)
      timer = setTimeout(() => {
        timedOut = true
        controller.abort()
      }, ms)
    },
    dispose() {
      if (timer) clearTimeout(timer)
      outer?.removeEventListener('abort', onAbort)
    },
  }
}

async function errorFromResponse(response: Response): Promise<ApiError> {
  let code = ''
  let message = ''
  try {
    const body = await response.json()
    code = body?.code || body?.error?.code || ''
    message = body?.message || body?.detail || ''
  } catch {
    /* not JSON */
  }
  return new ApiError(mapServerCode(code, response.status), typeof message === 'string' ? message : '', response.status)
}

export function mapServerCode(code: string | undefined, status?: number): ErrorKey {
  switch (code) {
    case 'llm_unavailable':
      return 'errLlm'
    case 'asr_failed':
      return 'errAsr'
    case 'tts_failed':
      return 'errTts'
    case 'bad_request':
      return 'errBadRequest'
  }
  if (status === 400 || status === 413 || status === 415 || status === 422) return 'errBadRequest'
  if (status === 503) return 'errLlm'
  return 'errGeneric'
}

function audioExtension(mime: string): string {
  if (mime.includes('webm')) return 'webm'
  if (mime.includes('ogg')) return 'ogg'
  if (mime.includes('mp4') || mime.includes('m4a')) return 'm4a'
  if (mime.includes('aac')) return 'aac'
  if (mime.includes('mpeg')) return 'mp3'
  if (mime.includes('wav')) return 'wav'
  return 'webm'
}

/** The server accepts plain audio types; strip codec parameters. */
export function baseAudioType(mime: string): string {
  const base = (mime || '').split(';')[0].trim().toLowerCase()
  return base || 'audio/webm'
}

export class Api {
  constructor(private readonly baseUrl: () => string, private readonly fetchImpl: typeof fetch = (...a) => fetch(...a)) {}

  url(path: string): string {
    const base = (this.baseUrl() || '').replace(/\/+$/, '')
    return `${base}${path}`
  }

  private async request(path: string, init: RequestInit, timeoutMs: number, signal?: AbortSignal): Promise<Response> {
    const link = linkedController(signal)
    link.arm(timeoutMs)
    try {
      const response = await this.fetchImpl(this.url(path), { ...init, signal: link.signal })
      if (!response.ok) throw await errorFromResponse(response)
      return response
    } catch (error) {
      throw this.normalizeError(error, link.timedOut)
    } finally {
      link.dispose()
    }
  }

  private normalizeError(error: unknown, timedOut: boolean): unknown {
    if (error instanceof ApiError) return error
    if (timedOut) return new ApiError('errTimeout')
    if (isAbortError(error)) return error
    return new ApiError('errServer', error instanceof Error ? error.message : String(error))
  }

  async health(signal?: AbortSignal): Promise<HealthInfo> {
    const response = await this.request('/api/health', { method: 'GET', headers: { Accept: 'application/json' } }, TIMEOUTS.health, signal)
    const body = (await response.json()) as HealthInfo
    if (!body || typeof body !== 'object') throw new ApiError('errGeneric')
    return body
  }

  async kbList(kind: KbKind, language: Lang, signal?: AbortSignal): Promise<KbListItem[]> {
    const path = `/api/kb?kind=${encodeURIComponent(kind)}&language=${encodeURIComponent(language)}`
    const response = await this.request(path, { method: 'GET', headers: { Accept: 'application/json' } }, TIMEOUTS.json, signal)
    const body = await response.json()
    const items: unknown = body?.items
    return Array.isArray(items) ? (items.filter((i) => i && typeof i.id === 'string' && typeof i.title === 'string') as KbListItem[]) : []
  }

  async kbItem(id: string, language: Lang, signal?: AbortSignal): Promise<KbEntry> {
    const path = `/api/kb/${encodeURIComponent(id)}?language=${encodeURIComponent(language)}`
    const response = await this.request(path, { method: 'GET', headers: { Accept: 'application/json' } }, TIMEOUTS.json, signal)
    const body = await response.json()
    if (!body || typeof body.id !== 'string') throw new ApiError('errGeneric')
    return body as KbEntry
  }

  async tts(text: string, language: Lang, voice: Voice, signal?: AbortSignal): Promise<Blob> {
    const response = await this.request(
      '/api/tts',
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: text.slice(0, 2000), language, voice }) },
      TIMEOUTS.tts,
      signal,
    )
    const blob = await response.blob()
    if (!blob.size) throw new ApiError('errTts')
    return blob
  }

  async asr(audio: Blob, language: Lang, signal?: AbortSignal): Promise<{ text: string; no_speech: boolean }> {
    const response = await this.request(
      `/api/asr?language=${encodeURIComponent(language)}`,
      { method: 'POST', headers: { 'Content-Type': baseAudioType(audio.type) }, body: audio },
      TIMEOUTS.asr,
      signal,
    )
    const body = await response.json()
    return { text: typeof body?.text === 'string' ? body.text : '', no_speech: Boolean(body?.no_speech) }
  }

  chat(message: string, turn: TurnRequest, onEvent: Listener, signal?: AbortSignal): Promise<void> {
    const body = JSON.stringify({
      message: message.slice(0, 2000),
      language: turn.language,
      history: turn.history,
      speak: turn.speak,
      voice: turn.voice,
      screen: turn.screen,
      auto_language: turn.autoLanguage ?? true,
    })
    return this.stream('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body }, onEvent, signal)
  }

  voice(audio: Blob, turn: TurnRequest, onEvent: Listener, signal?: AbortSignal): Promise<void> {
    const type = baseAudioType(audio.type)
    const form = new FormData()
    form.append('audio', new File([audio], `speech.${audioExtension(type)}`, { type }))
    form.append('language', turn.language)
    form.append('history', JSON.stringify(turn.history))
    form.append('speak', String(turn.speak))
    form.append('voice', turn.voice)
    form.append('screen', turn.screen)
    form.append('auto_language', String(turn.autoLanguage ?? true))
    if (turn.wake) form.append('wake', 'true')
    return this.stream('/api/voice', { method: 'POST', headers: { Accept: 'text/event-stream' }, body: form }, onEvent, signal)
  }

  /** POSTs and parses the SSE response, resolving when the stream ends. */
  async stream(path: string, init: RequestInit, onEvent: Listener, signal?: AbortSignal): Promise<void> {
    const link = linkedController(signal)
    link.arm(TIMEOUTS.streamHeaders)
    try {
      const response = await this.fetchImpl(this.url(path), { ...init, signal: link.signal })
      if (!response.ok) throw await errorFromResponse(response)
      if (!response.body) throw new ApiError('errGeneric', 'empty body')
      const parser = new SseParser((message) => {
        if (!KNOWN_EVENTS.has(message.event)) return
        let data: unknown
        try {
          data = JSON.parse(message.data)
        } catch {
          return // ignore malformed event data instead of failing the whole turn
        }
        if (!data || typeof data !== 'object') return
        onEvent({ event: message.event, data } as StreamEvent)
      })
      const reader = response.body.getReader()
      link.arm(TIMEOUTS.streamIdle)
      for (;;) {
        const { value, done } = await reader.read()
        if (done) break
        link.arm(TIMEOUTS.streamIdle)
        if (value?.length) parser.pushBytes(value)
      }
      parser.end()
    } catch (error) {
      throw this.normalizeError(error, link.timedOut)
    } finally {
      link.dispose()
    }
  }
}
