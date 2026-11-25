// Hands-free mode: "SeSha", then the question, like "Ok Google".
//
// While the app is in the foreground and hands-free is on, the listener waits
// for a burst of speech and sends it to the PC with wake=true. The PC answers
// with one of three outcomes (docs/ai/API_CONTRACT.md):
//   wake:false                  -> discard, keep waiting
//   wake:true, awaiting_question -> the prompt plays, live voice mode listens
//   wake:true with a question    -> the answer streams, live mode continues
// The microphone is released whenever anything else needs it: live mode, a
// reply or Listen clip playing, a sheet, the app going to the background.
import type { TurnResult } from './assistant'
import type { BurstListenerLike, BurstResult } from './burst'
import type { ErrorKey } from './types'

export type WakePhase =
  | 'off' // hands-free is turned off (or the microphone was never allowed)
  | 'waiting' // the microphone is open, waiting for "SeSha"
  | 'checking' // a burst is at the PC
  | 'paused' // something else is using the microphone or speaker, or the app is hidden
  | 'backoff' // the PC is unreachable; retrying every few seconds
  | 'needs_tap' // the browser needs one tap before audio can be analysed
  | 'error' // the microphone cannot be used

export interface WakeState {
  phase: WakePhase
  errorKey?: ErrorKey
}

export type WakeCheck =
  | { kind: 'not_woken' }
  | { kind: 'woken'; awaiting: boolean; turn: Promise<TurnResult> }
  | { kind: 'error'; key: ErrorKey }

export type WokenCheck = Extract<WakeCheck, { kind: 'woken' }>

export interface WakeDeps {
  listener: BurstListenerLike
  /** Sends the clip with wake=true; resolves as soon as the outcome is known. */
  check(blob: Blob, signal: AbortSignal): Promise<WakeCheck>
  /** The hands-free setting is on and the microphone permission was granted. */
  enabled(): boolean
  /** Nothing else needs the microphone or the speaker right now. */
  canListen(): boolean
  /** Audio analysis can run (false until the first tap in some browsers). */
  audioReady?(): boolean
  /** Health check used while backing off. */
  probe(): Promise<boolean>
  /** The wake word was heard: open live voice mode with this turn. */
  onWake(check: WokenCheck): void
  /** Reports whether the PC answered. */
  onServer?(reachable: boolean): void
}

export const BACKOFF_MS = 5000
/** Consecutive non-network failures before backing off. */
export const MAX_CHECK_ERRORS = 3

export class WakeController {
  state: WakeState = { phase: 'off' }
  private visible = true
  private serverDown = false
  private cycle = 0
  private listening = false
  private checkAbort: AbortController | null = null
  private timer: ReturnType<typeof setTimeout> | null = null
  private errors = 0
  private listeners = new Set<(s: WakeState) => void>()

  constructor(private readonly deps: WakeDeps) {}

  subscribe(listener: (s: WakeState) => void): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private set(state: WakeState) {
    if (state.phase === this.state.phase && state.errorKey === this.state.errorKey) return
    this.state = state
    for (const l of this.listeners) l(state)
  }

  /** App moved to the foreground (true) or background (false). */
  setVisible(visible: boolean) {
    this.visible = visible
    this.refresh()
  }

  /** The app learned whether the PC is reachable (e.g. from a typed question). */
  setServerReachable(reachable: boolean) {
    if (reachable === !this.serverDown) return
    this.serverDown = !reachable
    if (reachable && this.state.phase === 'backoff') {
      this.halt()
      this.set({ phase: 'paused' })
    }
    this.refresh()
  }

  /** Another recording is about to start: free the microphone right now. */
  yieldMic() {
    if (this.listening || this.checkAbort) {
      this.halt()
      this.set({ phase: 'paused' })
    }
  }

  /** Try again after a microphone error (the person tapped the chip). */
  retry() {
    if (this.state.phase === 'error' || this.state.phase === 'needs_tap') {
      this.halt()
      this.set({ phase: 'paused' })
    }
    this.refresh()
  }

  /** Re-evaluates everything; cheap and safe to call often. */
  refresh() {
    if (!this.deps.enabled()) {
      if (this.state.phase !== 'off') {
        this.halt()
        this.errors = 0
        this.set({ phase: 'off' })
      }
      return
    }
    if (this.state.phase === 'error') return // waits for retry()
    if (!this.visible) return this.pauseNow()
    if (this.state.phase === 'backoff') return // the timer resumes it
    if (this.serverDown) return this.backoff()
    // A check in flight is only interrupted explicitly (yieldMic) or by hiding the app.
    if (this.state.phase === 'checking') return
    if (!this.deps.canListen()) return this.pauseNow()
    if (this.deps.audioReady && !this.deps.audioReady()) {
      if (this.listening) this.halt()
      this.set({ phase: 'needs_tap' })
      return
    }
    if (this.listening) return
    void this.loop()
  }

  /** Turns everything off and releases the microphone (app closing, tests). */
  dispose() {
    this.halt()
    this.set({ phase: 'off' })
  }

  private pauseNow() {
    if (this.state.phase === 'paused' && !this.listening && !this.checkAbort && !this.timer) return
    this.halt()
    this.set({ phase: 'paused' })
  }

  /** Stops listening, aborts a check and any retry timer, and frees the mic. */
  private halt() {
    this.cycle++
    this.listening = false
    this.checkAbort?.abort()
    this.checkAbort = null
    if (this.timer) clearTimeout(this.timer)
    this.timer = null
    this.deps.listener.stop()
  }

  private async loop() {
    const cycle = ++this.cycle
    this.listening = true
    this.set({ phase: 'waiting' })
    let heard: BurstResult
    try {
      heard = await this.deps.listener.listen()
    } catch {
      heard = { kind: 'error', key: 'errGeneric' }
    }
    if (cycle !== this.cycle) return
    this.listening = false
    if (heard.kind === 'cancelled') {
      this.set({ phase: 'paused' })
      this.refresh()
      return
    }
    if (heard.kind === 'error') {
      if (heard.key === 'errMicDenied' || heard.key === 'errMicUnsupported') {
        this.deps.listener.stop()
        this.set({ phase: 'error', errorKey: heard.key })
        return
      }
      this.backoff()
      return
    }

    this.set({ phase: 'checking' })
    const abort = new AbortController()
    this.checkAbort = abort
    let outcome: WakeCheck
    try {
      outcome = await this.deps.check(heard.blob, abort.signal)
    } catch {
      outcome = { kind: 'error', key: 'errGeneric' }
    }
    if (this.checkAbort === abort) this.checkAbort = null
    if (cycle !== this.cycle || abort.signal.aborted) return

    switch (outcome.kind) {
      case 'not_woken':
        this.errors = 0
        this.deps.onServer?.(true)
        this.set({ phase: 'waiting' })
        this.refresh()
        return
      case 'woken':
        this.errors = 0
        this.deps.onServer?.(true)
        // Live mode records next; the reply plays first. Free the mic now.
        this.halt()
        this.set({ phase: 'paused' })
        this.deps.onWake(outcome)
        return
      case 'error':
        if (outcome.key === 'errServer' || outcome.key === 'errTimeout') {
          this.serverDown = true
          this.deps.onServer?.(false)
          this.backoff()
          return
        }
        this.errors++
        if (this.errors >= MAX_CHECK_ERRORS) {
          this.backoff()
          return
        }
        this.set({ phase: 'waiting' })
        this.refresh()
        return
    }
  }

  private backoff() {
    this.halt()
    this.set({ phase: 'backoff' })
    this.schedule()
  }

  private schedule() {
    if (this.timer) clearTimeout(this.timer)
    const cycle = this.cycle
    this.timer = setTimeout(() => {
      this.timer = null
      void this.probe(cycle)
    }, BACKOFF_MS)
  }

  private async probe(cycle: number) {
    let ok = false
    try {
      ok = await this.deps.probe()
    } catch {
      ok = false
    }
    if (cycle !== this.cycle || this.state.phase !== 'backoff') return
    if (!ok) {
      this.schedule()
      return
    }
    this.errors = 0
    this.serverDown = false
    this.deps.onServer?.(true)
    this.set({ phase: 'paused' })
    this.refresh()
  }
}
