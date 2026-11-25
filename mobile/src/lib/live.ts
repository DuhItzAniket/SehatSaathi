// Live voice mode: listen -> think -> speak -> listen again, Gemini-Live style.
// The state shown to the person is always the true state of the microphone
// and speaker: we never record while a reply is playing.
import type { Assistant, TurnOptions, TurnResult } from './assistant'
import type { AudioPlayer } from './audioQueue'
import type { RecordOptions, UtteranceResult } from './recorder'
import type { Action, ErrorKey } from './types'
import type { MessageKey } from '../i18n/catalog'

export type LivePhase = 'off' | 'listening' | 'thinking' | 'speaking' | 'idle' | 'error'

export interface LiveState {
  phase: LivePhase
  errorKey?: ErrorKey
  notice?: MessageKey
}

export interface RecorderLike {
  record(options?: RecordOptions): Promise<UtteranceResult>
  finish(): void
  cancel(): void
}

export interface LiveDeps {
  recorder: RecorderLike
  assistant: Pick<Assistant, 'sendVoice' | 'cancel'>
  player: Pick<AudioPlayer, 'stop' | 'whenIdle' | 'subscribe' | 'isPlaying'>
  options: () => TurnOptions & { autoListen: boolean }
  /** Immediate intent actions (navigate, set_language, call...). */
  onAction: (action: Action) => void
  /** Deferred actions after the reply has been spoken (open_maps, clear). */
  onAfterSpeech: (actions: Action[]) => void
  onLevel?: (level: number) => void
  onActiveChange?: (active: boolean) => void
  /**
   * Hands-free is on: two silent turns close live mode (instead of waiting on
   * an idle screen) so the app goes back to listening for "SeSha".
   */
  endOnSilence?: () => boolean
  /** Live mode closed; reason 'silence' when it closed by itself. */
  onEnd?: (reason: 'user' | 'silence') => void
}

export const MAX_SILENT_TURNS = 2

export class LiveController {
  state: LiveState = { phase: 'off' }
  private cycle = 0
  private silentTurns = 0
  private held = false
  private listeners = new Set<(s: LiveState) => void>()
  private unsubscribePlayer: (() => void) | null = null

  constructor(private readonly deps: LiveDeps) {}

  get active() {
    return this.state.phase !== 'off'
  }

  subscribe(listener: (s: LiveState) => void): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private set(state: LiveState) {
    this.state = state
    for (const l of this.listeners) l(state)
  }

  start() {
    this.activate()
    this.silentTurns = 0
    void this.listen()
  }

  end(reason: 'user' | 'silence' = 'user') {
    if (!this.active) return
    this.cycle++
    this.deps.recorder.cancel()
    this.deps.assistant.cancel()
    this.deps.player.stop()
    this.unsubscribePlayer?.()
    this.unsubscribePlayer = null
    this.set({ phase: 'off' })
    this.deps.onActiveChange?.(false)
    this.deps.onEnd?.(reason)
  }

  private activate() {
    if (this.active) return
    this.unsubscribePlayer = this.deps.player.subscribe((s) => {
      if (s === 'playing' && this.state.phase === 'thinking') this.set({ phase: 'speaking' })
    })
    this.deps.onActiveChange?.(true)
  }

  /**
   * Hands-free: the wake word was heard and `turn` is already streaming (the
   * question's answer, or just the spoken prompt when awaiting). Live mode
   * opens, lets it finish, then listens for the next question.
   */
  adoptTurn(turn: Promise<TurnResult>) {
    this.activate()
    this.silentTurns = 0
    this.held = false
    const cycle = ++this.cycle
    this.set({ phase: this.deps.player.isPlaying ? 'speaking' : 'thinking' })
    void this.finishTurn(turn, cycle, true)
  }

  /** Pauses the loop (e.g. a call confirmation is open) without closing live mode. */
  pause() {
    if (!this.active) return
    this.cycle++
    this.deps.recorder.cancel()
    this.deps.assistant.cancel()
    this.deps.player.stop()
    this.set({ phase: 'idle' })
  }

  /** Finish the current reply but do not listen again (a sheet needs the person). */
  hold() {
    if (!this.active) return
    this.held = true
    if (this.state.phase === 'listening') {
      this.cycle++
      this.deps.recorder.cancel()
      this.set({ phase: 'idle' })
    }
  }

  /** Undo hold(): listen again if the loop is waiting. */
  resume() {
    this.held = false
    if (this.state.phase === 'idle') {
      this.silentTurns = 0
      void this.listen()
    }
  }

  /** The orb was tapped. */
  tap() {
    switch (this.state.phase) {
      case 'off':
        this.start()
        return
      case 'listening':
        this.deps.recorder.finish() // "I'm done talking"
        return
      case 'thinking':
      case 'speaking':
        // Barge-in: stop the reply and listen right away.
        this.cycle++
        this.deps.assistant.cancel()
        this.deps.player.stop()
        this.silentTurns = 0
        void this.listen()
        return
      case 'idle':
      case 'error':
        this.silentTurns = 0
        void this.listen()
        return
    }
  }

  private async listen(notice?: MessageKey) {
    this.held = false
    const cycle = ++this.cycle
    // Never record while audio plays; this also cancels a Listen clip still loading.
    this.deps.player.stop()
    this.set({ phase: 'listening', notice })
    const result = await this.deps.recorder.record({ onLevel: this.deps.onLevel })
    if (cycle !== this.cycle || !this.active) return
    switch (result.kind) {
      case 'cancelled':
        this.set({ phase: 'idle' })
        return
      case 'error':
        this.set({ phase: 'error', errorKey: result.key })
        return
      case 'no_speech':
        this.noSpeech()
        return
      case 'speech':
        await this.think(result.blob, cycle)
        return
    }
  }

  private noSpeech() {
    this.silentTurns++
    if (this.silentTurns >= MAX_SILENT_TURNS) {
      if (this.deps.endOnSilence?.()) {
        this.end('silence')
        return
      }
      this.set({ phase: 'idle', notice: 'liveStopped' })
      return
    }
    void this.listen('liveNoSpeech')
  }

  private async think(blob: Blob, cycle: number) {
    this.set({ phase: 'thinking' })
    const opts = this.deps.options()
    let turn: Promise<TurnResult>
    try {
      turn = this.deps.assistant.sendVoice(blob, { ...opts, speak: true }, { onAction: (a) => this.handleAction(a) })
    } catch {
      turn = Promise.resolve({ status: 'error', errorKey: 'errGeneric', afterSpeech: [] })
    }
    await this.finishTurn(turn, cycle, false)
  }

  /** Waits for a turn and its spoken reply, then listens again (or rests). */
  private async finishTurn(turn: Promise<TurnResult>, cycle: number, listenAfter: boolean) {
    let result: TurnResult
    try {
      result = await turn
    } catch {
      result = { status: 'error', errorKey: 'errGeneric', afterSpeech: [] }
    }
    if (cycle !== this.cycle || !this.active) return
    if (result.status === 'not_woken') return this.end('silence')
    if (result.status === 'aborted') return
    if (result.status === 'no_speech') return this.noSpeech()
    if (result.status === 'error') {
      // Let any partial spoken reply finish, then show the error.
      await this.deps.player.whenIdle()
      if (cycle !== this.cycle || !this.active) return
      this.set({ phase: 'error', errorKey: result.errorKey })
      return
    }
    this.silentTurns = 0
    await this.deps.player.whenIdle()
    if (cycle !== this.cycle || !this.active) return
    if (result.afterSpeech.length) this.deps.onAfterSpeech(result.afterSpeech)
    if (cycle !== this.cycle || !this.active) return
    // Say so when the reply could not be voiced, instead of silently listening again.
    const notice: MessageKey | undefined = result.voiceFailed ? 'errTts' : undefined
    if ((listenAfter || this.deps.options().autoListen) && !this.held) void this.listen(notice)
    else this.set({ phase: 'idle', notice })
  }

  /** Intent actions from a turn (also used for a hands-free turn before it is adopted). */
  handleAction(action: Action) {
    if (action.type === 'stop') {
      this.end()
      this.deps.onAction(action)
      return
    }
    this.deps.onAction(action)
  }
}
