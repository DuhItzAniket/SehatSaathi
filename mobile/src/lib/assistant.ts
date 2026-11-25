// Conversation engine: keeps the chat in memory only, runs typed and spoken
// turns against the PC server, feeds sentence audio into the player and
// reports intent actions back to the app.
import { ApiError, isAbortError, mapServerCode, type Api } from './api'
import { actionTiming, parseAction, parseChips } from './actions'
import type { AudioPlayer } from './audioQueue'
import { makeId } from './text'
import type { Action, ActionChip, ErrorKey, HistoryItem, Screen, Source, StreamEvent, Voice } from './types'
import { stripWakeWord } from './wakeword'
import { isLang, type Lang } from '../i18n/catalog'

export interface Message {
  id: string
  role: 'user' | 'assistant'
  text: string
  status: 'streaming' | 'done' | 'error'
  /** 'command' = a short confirmation for a navigation/voice command. */
  kind: 'answer' | 'command'
  viaVoice: boolean
  /** Language of this text. For answers: the language the reply was given in (it follows the question). */
  language: Lang
  sources: Source[]
  actions: ActionChip[]
  emergency: boolean
  errorKey?: ErrorKey
  /** The question was asked by tapping a picture tile (its pictogram id). */
  picture?: string
  /** Knowledge-base entry the question is about (tile or "Ask about this"). */
  topic?: string
}

export interface TurnOptions {
  language: Lang
  voice: Voice
  screen: Screen
  speak: boolean
  /** Picture tile that asked this question (shown in the user's bubble). */
  picture?: string
  /** Knowledge-base entry the question is about. */
  topic?: string
}

export interface TurnResult {
  /** 'not_woken': a hands-free clip that did not start with the wake word (discarded). */
  status: 'ok' | 'no_speech' | 'error' | 'aborted' | 'not_woken'
  errorKey?: ErrorKey
  intent?: string
  action?: Action | null
  /** Actions to run once the spoken reply has finished (e.g. open Maps). */
  afterSpeech: Action[]
  transcript?: string
  emergency?: boolean
  /** The reply was meant to be spoken but the PC sent no playable audio (TTS failed). */
  voiceFailed?: boolean
  /** Hands-free: the wake word was said with no question; the app should listen for it. */
  awaitingQuestion?: boolean
  /** Language the reply was given in (follows the question when auto_language is on). */
  language?: Lang
}

export interface TurnHooks {
  /** Runs an intent action that should happen right away. */
  onAction?: (action: Action) => void
  /**
   * Hands-free clip (contract field `wake`). Nothing is shown or played until
   * the server confirms the wake word; an overheard clip leaves no trace.
   */
  wake?: boolean
  /** Called once when the wake word was heard: awaiting = no question followed it. */
  onWake?: (awaiting: boolean) => void
  /** Aborting it cancels this turn (only if it is still the current one). */
  signal?: AbortSignal
}

export const HISTORY_ITEMS = 6
export const HISTORY_CHARS = 2000

export class Assistant {
  messages: Message[] = []
  busy = false
  private controller: AbortController | null = null
  private listeners = new Set<() => void>()
  private turn = 0

  constructor(private readonly api: Api, private readonly player: AudioPlayer) {}

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private emit() {
    this.messages = [...this.messages]
    for (const l of this.listeners) l()
  }

  private update(id: string, patch: Partial<Message>) {
    const i = this.messages.findIndex((m) => m.id === id)
    if (i < 0) return
    this.messages[i] = { ...this.messages[i], ...patch }
    this.emit()
  }

  private remove(...ids: string[]) {
    this.messages = this.messages.filter((m) => !ids.includes(m.id))
    this.emit()
  }

  /** The last few finished turns, trimmed to the contract's limits. */
  history(): HistoryItem[] {
    return this.messages
      .filter((m) => m.status === 'done' && m.text.trim())
      .slice(-HISTORY_ITEMS)
      .map((m) => ({ role: m.role, content: m.text.trim().slice(0, HISTORY_CHARS) }))
  }

  /** Latest real answer (not a command confirmation), for "repeat". */
  lastAnswer(excludeId?: string): Message | undefined {
    for (let i = this.messages.length - 1; i >= 0; i--) {
      const m = this.messages[i]
      if (m.id !== excludeId && m.role === 'assistant' && m.kind === 'answer' && m.status === 'done' && m.text.trim()) return m
    }
    return undefined
  }

  /** Stops the current request and any audio. Partial text stays visible. */
  cancel() {
    this.turn++
    this.controller?.abort()
    this.controller = null
    this.player.stop()
    let changed = false
    this.messages = this.messages.flatMap((m) => {
      if (m.status !== 'streaming') return [m]
      changed = true
      if (!m.text.trim()) return [] // nothing was said yet: drop the placeholder
      return [{ ...m, status: 'done' as const }]
    })
    if (this.busy) {
      this.busy = false
      changed = true
    }
    if (changed) this.emit()
  }

  clear() {
    this.cancel()
    this.messages = []
    this.emit()
  }

  sendText(text: string, options: TurnOptions, hooks: TurnHooks = {}): Promise<TurnResult> {
    const message = text.trim().slice(0, 2000)
    if (!message) return Promise.resolve({ status: 'error', errorKey: 'errBadRequest', afterSpeech: [] })
    return this.run(message, null, options, hooks)
  }

  sendVoice(audio: Blob, options: TurnOptions, hooks: TurnHooks = {}): Promise<TurnResult> {
    return this.run(null, audio, options, hooks)
  }

  private async run(text: string | null, audio: Blob | null, options: TurnOptions, hooks: TurnHooks): Promise<TurnResult> {
    this.cancel()
    const turn = this.turn
    const controller = new AbortController()
    this.controller = controller
    this.busy = true
    const history = this.history()
    const base = { language: options.language, sources: [], actions: [], emergency: false }
    const user: Message = {
      ...base,
      id: makeId('u'),
      role: 'user',
      text: text ?? '',
      status: text ? 'done' : 'streaming',
      kind: 'answer',
      viaVoice: !text,
      ...(options.picture ? { picture: options.picture } : {}),
      ...(options.topic ? { topic: options.topic } : {}),
    }
    const reply: Message = { ...base, id: makeId('a'), role: 'assistant', text: '', status: 'streaming', kind: 'answer', viaVoice: !text }
    const wakeTurn = Boolean(hooks.wake) && text === null
    const result: TurnResult = { status: 'ok', afterSpeech: [] }
    let replyLanguage: Lang = options.language
    let languageFixed = false
    let inserted = false
    let audioStarted = false
    const insert = (said?: string) => {
      if (inserted) return
      inserted = true
      if (said === undefined) this.messages.push(user, reply)
      else this.messages.push({ ...user, text: said, status: 'done', language: replyLanguage }, { ...reply, language: replyLanguage })
      this.emit()
    }
    const startAudio = () => {
      if (audioStarted || !options.speak) return
      audioStarted = true
      this.player.begin()
    }

    let tokens = ''
    let finished = false
    let repeatRequested = false
    let spokenSentences = 0
    let failedSentences = 0
    // A hands-free clip stays invisible (and silent) until the wake word is confirmed.
    if (!wakeTurn) {
      insert()
      startAudio()
    }
    const stale = () => turn !== this.turn
    const onOuterAbort = () => {
      if (!stale()) this.cancel()
    }
    hooks.signal?.addEventListener('abort', onOuterAbort, { once: true })

    const onEvent = (ev: StreamEvent) => {
      if (stale() || finished) return
      switch (ev.event) {
        case 'transcript': {
          let said = (ev.data.text || '').trim()
          if (isLang(ev.data.language)) replyLanguage = ev.data.language
          if (wakeTurn) {
            let woke = ev.data.wake
            if (typeof woke !== 'boolean') {
              // Older server without wake support: check the words here.
              const question = ev.data.no_speech ? null : stripWakeWord(said)
              woke = question !== null
              if (question !== null) said = question
            }
            if (!woke) {
              // Overheard speech: drop it without showing or keeping the words.
              result.status = 'not_woken'
              finished = true
              controller.abort()
              return
            }
            startAudio()
            if (!said) {
              result.awaitingQuestion = true
              hooks.onWake?.(true)
              return
            }
            result.transcript = said
            insert(said)
            hooks.onWake?.(false)
            return
          }
          result.transcript = said
          if (ev.data.no_speech || !said) {
            result.status = 'no_speech'
            finished = true
            this.remove(user.id, reply.id)
            return
          }
          this.update(user.id, { text: said, status: 'done', language: replyLanguage })
          this.update(reply.id, { language: replyLanguage })
          return
        }
        case 'intent': {
          result.intent = ev.data.intent
          const action = parseAction(ev.data.action)
          result.action = action
          if (ev.data.intent && ev.data.intent !== 'chat') {
            // A language switch is confirmed in the new language.
            const patch: Partial<Message> = { kind: 'command' }
            if (action?.type === 'set_language') {
              // A language switch is confirmed (and replayed) in the new language.
              patch.language = action.language
              replyLanguage = action.language
              languageFixed = true
            }
            this.update(reply.id, patch)
          }
          if (!action) return
          if (action.type === 'repeat') repeatRequested = true
          else if (actionTiming(action) === 'after_speech') result.afterSpeech.push(action)
          else hooks.onAction?.(action)
          return
        }
        case 'token':
          if (typeof ev.data.text !== 'string') return
          tokens += ev.data.text
          this.update(reply.id, { text: tokens })
          return
        case 'sentence':
          if (options.speak && Number.isInteger(ev.data.index)) {
            if (ev.data.audio) spokenSentences++
            else failedSentences++
            this.player.pushSentence(ev.data.index, ev.data.audio, ev.data.mime)
          }
          return
        case 'sources':
          this.update(reply.id, { sources: Array.isArray(ev.data.items) ? ev.data.items.filter((s) => s && typeof s.title === 'string').slice(0, 8) : [] })
          return
        case 'actions':
          this.update(reply.id, { actions: parseChips(ev.data.items) })
          return
        case 'done': {
          finished = true
          if (wakeTurn && ev.data.wake === false && !inserted) {
            result.status = 'not_woken'
            return
          }
          if (ev.data.awaiting_question) result.awaitingQuestion = true
          if (isLang(ev.data.language) && !languageFixed) replyLanguage = ev.data.language
          const full = typeof ev.data.reply === 'string' && ev.data.reply.trim() ? ev.data.reply : tokens
          result.emergency = Boolean(ev.data.emergency)
          this.update(reply.id, { text: full, status: 'done', emergency: result.emergency, language: replyLanguage })
          return
        }
        case 'error': {
          finished = true
          const key = mapServerCode(ev.data.code)
          result.status = 'error'
          result.errorKey = key
          if (key === 'errAsr') {
            this.remove(user.id)
          }
          this.update(reply.id, { status: 'error', errorKey: key, text: tokens })
          return
        }
      }
    }

    try {
      if (hooks.signal?.aborted) throw new DOMException('Aborted', 'AbortError')
      const turnRequest = {
        language: options.language,
        history,
        speak: options.speak,
        voice: options.voice,
        screen: options.screen,
        autoLanguage: true,
        wake: wakeTurn,
      }
      if (text !== null) await this.api.chat(text, turnRequest, onEvent, controller.signal)
      else await this.api.voice(audio!, turnRequest, onEvent, controller.signal)
      if (result.status === 'not_woken') return this.endWakeCheck(turn, controller)
      if (stale()) return { ...result, status: 'aborted' }
      if (wakeTurn && !inserted && !result.awaitingQuestion && result.status === 'ok') {
        // The stream ended without a wake decision: treat it as not woken.
        return this.endWakeCheck(turn, controller)
      }
      if (!finished) {
        // The stream ended without `done`: keep what arrived, or report an error.
        if (tokens.trim()) this.update(reply.id, { text: tokens, status: 'done' })
        else {
          result.status = 'error'
          result.errorKey = 'errGeneric'
          if (!user.text) this.remove(user.id)
          this.update(reply.id, { status: 'error', errorKey: 'errGeneric' })
        }
      }
    } catch (error) {
      if (result.status === 'not_woken') return this.endWakeCheck(turn, controller)
      if (stale() || isAbortError(error)) return { ...result, status: 'aborted' }
      const key: ErrorKey = error instanceof ApiError ? error.key : 'errGeneric'
      result.status = 'error'
      result.errorKey = key
      const current = this.messages.find((m) => m.id === user.id)
      if (current && !current.text) this.remove(user.id)
      this.update(reply.id, { status: 'error', errorKey: key, text: tokens })
    } finally {
      hooks.signal?.removeEventListener('abort', onOuterAbort)
      if (!stale()) {
        this.busy = false
        if (this.controller === controller) this.controller = null
      }
    }

    result.language = replyLanguage
    if (failedSentences > 0 && spokenSentences === 0) result.voiceFailed = true
    if (result.status === 'ok' && repeatRequested) await this.queueRepeat(reply.id, options, turn)
    if (!stale()) {
      if (audioStarted || repeatRequested) this.player.finish()
      this.emit()
    }
    return result
  }

  /** Ends a hands-free check that did not contain the wake word: nothing is kept. */
  private endWakeCheck(turn: number, controller: AbortController): TurnResult {
    if (turn === this.turn) {
      this.busy = false
      if (this.controller === controller) this.controller = null
      this.emit()
    }
    return { status: 'not_woken', afterSpeech: [] }
  }

  private async queueRepeat(excludeId: string, options: TurnOptions, turn: number) {
    const last = this.lastAnswer(excludeId)
    if (!last) return
    try {
      const blob = await this.api.tts(last.text, last.language, options.voice)
      if (turn !== this.turn) return
      if (!this.player.isActive) this.player.begin()
      this.player.pushBlob(blob)
    } catch {
      /* the confirmation was still spoken; nothing else to do */
    }
  }

  /** Reads a message aloud on request (Listen button / repeat). */
  async speakText(text: string, language: Lang, voice: Voice): Promise<void> {
    this.player.stop()
    const epoch = this.player.epoch
    const blob = await this.api.tts(text, language, voice)
    // Something else (live listening, another reply) took over while the clip loaded.
    if (this.player.epoch !== epoch) return
    this.player.playClip(blob)
  }
}
