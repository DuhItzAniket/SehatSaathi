import { getAudioContext } from './audioContext'
import { meter } from './meter'

// Ordered playback of the `sentence` audio events. Sentences can arrive out
// of order or be missing (a failed TTS sentence); playback follows index order
// and skips gaps once the stream has finished.

export class OrderedQueue<T> {
  private items = new Map<number, T | null>()
  private nextIndex = 0
  private finished = false
  private highest = -1

  push(index: number, item: T | null) {
    if (!Number.isInteger(index) || index < this.nextIndex || this.items.has(index)) return
    this.items.set(index, item)
    this.highest = Math.max(this.highest, index)
  }

  /** Adds after everything already queued (used for "repeat" audio). */
  append(item: T) {
    this.push(Math.max(this.highest + 1, this.nextIndex), item)
  }

  finish() {
    this.finished = true
  }

  get isFinished() {
    return this.finished
  }

  /**
   * Next playable item: T when ready, undefined while waiting for the next
   * index. null entries (failed sentences) are skipped.
   */
  take(): T | undefined {
    for (;;) {
      if (this.items.has(this.nextIndex)) {
        const item = this.items.get(this.nextIndex)!
        this.items.delete(this.nextIndex)
        this.nextIndex++
        if (item === null) continue
        return item
      }
      if (this.finished && this.items.size > 0) {
        // The missing index will never come: jump to the next one we have.
        this.nextIndex = Math.min(...this.items.keys())
        continue
      }
      return undefined
    }
  }

  get drained(): boolean {
    return this.finished && this.items.size === 0
  }

  reset() {
    this.items.clear()
    this.nextIndex = 0
    this.finished = false
    this.highest = -1
  }
}

export function base64ToBlob(base64: string, mime: string): Blob {
  const binary = atob(base64)
  const bytes = new Uint8Array(binary.length)
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i)
  return new Blob([bytes], { type: mime || 'audio/wav' })
}

// 0.05 s of silence, used to unlock HTMLAudioElement playback on the first tap.
const SILENT_WAV =
  'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQAAAAA='

export { getAudioContext } from './audioContext'

export type PlayerState = 'idle' | 'playing'

/** Longest a clip may run before we assume 'ended' was lost. */
export const CLIP_WATCHDOG_MS = 60_000

export class AudioPlayer {
  private el: HTMLAudioElement | null = null
  private queue = new OrderedQueue<Blob>()
  private active = false // a turn is queued or playing
  private playing = false
  private currentUrl: string | null = null
  private generation = 0
  private waiters: (() => void)[] = []
  private listeners = new Set<(state: PlayerState) => void>()
  private unlocked = false
  private wasActive = false
  onError: (() => void) | null = null

  private element(): HTMLAudioElement {
    if (!this.el) {
      this.el = new Audio()
      this.el.preload = 'auto'
    }
    return this.el
  }

  /** Call from a tap handler so later, non-tap playback is allowed. */
  unlock() {
    getAudioContext()
    if (this.unlocked || this.playing) return
    this.unlocked = true
    try {
      const el = this.element()
      el.src = SILENT_WAV
      const p = el.play()
      if (p && typeof p.catch === 'function') p.catch(() => { this.unlocked = false })
    } catch {
      this.unlocked = false
    }
  }

  get isPlaying() {
    return this.playing
  }

  get isActive() {
    return this.active
  }

  /** Changes on every stop()/begin(): lets a late clip see that it was superseded. */
  get epoch() {
    return this.generation
  }

  subscribe(listener: (state: PlayerState) => void): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  private emit() {
    const state: PlayerState = this.playing ? 'playing' : 'idle'
    for (const l of this.listeners) l(state)
  }

  /** Starts a new spoken reply, discarding anything still queued. */
  begin() {
    this.stop()
    this.active = true
  }

  pushSentence(index: number, base64: string | undefined, mime: string | undefined) {
    if (!this.active) return
    let blob: Blob | null = null
    if (base64) {
      try {
        blob = base64ToBlob(base64, mime || 'audio/wav')
      } catch {
        blob = null
      }
    }
    this.queue.push(index, blob)
    this.pump()
  }

  pushBlob(blob: Blob) {
    if (!this.active) this.active = true
    this.queue.append(blob)
    this.pump()
  }

  /** No more sentences will come for this reply. */
  finish() {
    this.queue.finish()
    this.pump()
  }

  /** Plays one standalone clip (Listen / Repeat buttons). */
  playClip(blob: Blob) {
    this.begin()
    this.pushBlob(blob)
    this.finish()
  }

  /** Stops playback now and drops the queue. */
  stop() {
    this.generation++
    this.queue.reset()
    this.wasActive = this.active
    this.active = false
    if (this.el) {
      try {
        this.el.pause()
        this.el.removeAttribute('src')
        this.el.load()
      } catch {
        /* ignore */
      }
    }
    this.releaseUrl()
    meter.stopSpeech()
    const wasBusy = this.playing || this.wasActive
    this.playing = false
    this.wasActive = false
    if (wasBusy) this.emit()
    this.resolveWaiters()
  }

  /** Resolves when the current reply has finished playing (or was stopped). */
  whenIdle(): Promise<void> {
    if (!this.active) return Promise.resolve()
    return new Promise((resolve) => this.waiters.push(resolve))
  }

  private resolveWaiters() {
    const waiters = this.waiters
    this.waiters = []
    for (const w of waiters) w()
  }

  private releaseUrl() {
    if (this.currentUrl) {
      try {
        URL.revokeObjectURL(this.currentUrl)
      } catch {
        /* ignore */
      }
      this.currentUrl = null
    }
  }

  private pump() {
    if (!this.active || this.playing) return
    const blob = this.queue.take()
    if (blob === undefined) {
      if (this.queue.drained) {
        this.active = false
        // Listeners (hands-free) learn that the whole reply has finished.
        this.emit()
        this.resolveWaiters()
      }
      return
    }
    const generation = this.generation
    const el = this.element()
    this.releaseUrl()
    this.currentUrl = URL.createObjectURL(blob)
    this.playing = true
    this.emit()
    let settled = false
    // Some Android WebViews never fire 'ended' after an interrupted or
    // malformed clip. A watchdog keeps the conversation loop moving.
    let watchdog: ReturnType<typeof setTimeout> | null = null
    const arm = (ms: number) => {
      if (watchdog) clearTimeout(watchdog)
      watchdog = setTimeout(() => next(), ms)
    }
    const next = () => {
      if (watchdog) clearTimeout(watchdog)
      watchdog = null
      if (settled || generation !== this.generation) return
      settled = true
      el.onended = null
      el.onerror = null
      el.onloadedmetadata = null
      this.playing = false
      this.releaseUrl()
      meter.stopSpeech()
      this.emit()
      this.pump()
    }
    el.onended = next
    el.onerror = () => {
      this.onError?.()
      next()
    }
    el.onloadedmetadata = () => {
      const seconds = el.duration
      if (Number.isFinite(seconds) && seconds > 0) arm(Math.min(120_000, seconds * 1000 + 4000))
    }
    arm(CLIP_WATCHDOG_MS)
    meter.startSpeech(blob, el)
    el.src = this.currentUrl
    try {
      const p = el.play()
      if (p && typeof p.catch === 'function') {
        p.catch(() => {
          this.onError?.()
          next()
        })
      }
    } catch {
      this.onError?.()
      next()
    }
  }
}
