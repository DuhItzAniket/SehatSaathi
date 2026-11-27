// On-device end-of-speech detection from microphone energy (RMS). This is not
// speech recognition: it only decides when a person has started and stopped
// talking so the recording can be sent without a second tap.

export interface VadOptions {
  /** Time used to measure the room's noise floor. */
  calibrationMs: number
  /** Lowest RMS that may count as speech, whatever the noise floor. */
  minThreshold: number
  /** Highest threshold, so a noisy calibration cannot make speech undetectable. */
  maxThreshold: number
  /** Speech threshold = noise floor x factor (clamped). */
  thresholdFactor: number
  /** Accumulated loud time needed before we believe speech started. */
  onsetMs: number
  /** Quiet time after speech that ends the utterance. */
  silenceMs: number
  /** Hard cap on one utterance. */
  maxMs: number
  /** Give up if speech never starts within this time. */
  noSpeechMs: number
}

export const DEFAULT_VAD: VadOptions = {
  calibrationMs: 300,
  minThreshold: 0.012,
  maxThreshold: 0.09,
  thresholdFactor: 3,
  onsetMs: 150,
  silenceMs: 1300,
  maxMs: 30000,
  noSpeechMs: 8000,
}

export type VadPhase = 'calibrating' | 'waiting' | 'speech' | 'done'
export type VadOutcome = 'speech_end' | 'max_length' | 'no_speech'
export type VadEvent = 'calibrated' | 'speech_start' | VadOutcome | null

export class EnergyVad {
  readonly options: VadOptions
  phase: VadPhase = 'calibrating'
  outcome: VadOutcome | null = null
  floor = 0
  threshold: number
  heardSpeech = false
  private startedAt: number | null = null
  private lastT: number | null = null
  private calibration: number[] = []
  private loudMs = 0
  private quietMs = 0

  constructor(options: Partial<VadOptions> = {}) {
    this.options = { ...DEFAULT_VAD, ...options }
    this.threshold = this.options.minThreshold
  }

  /** Elapsed time since the first frame. */
  elapsed(now: number): number {
    return this.startedAt === null ? 0 : now - this.startedAt
  }

  private computeThreshold(floor: number): number {
    const { minThreshold, maxThreshold, thresholdFactor } = this.options
    return Math.min(maxThreshold, Math.max(minThreshold, floor * thresholdFactor))
  }

  private finish(outcome: VadOutcome): VadEvent {
    this.phase = 'done'
    this.outcome = outcome
    return outcome
  }

  /** Feed one RMS measurement (0..1) taken at time `now` (ms). */
  update(rms: number, now: number): VadEvent {
    if (this.phase === 'done') return null
    if (!Number.isFinite(rms) || !Number.isFinite(now)) return null
    rms = Math.max(0, rms)
    if (this.startedAt === null) {
      this.startedAt = now
      this.lastT = now
    }
    // Clamp the step so a stalled timer cannot jump the state machine.
    const dt = Math.min(200, Math.max(0, now - (this.lastT ?? now)))
    this.lastT = now
    const elapsed = now - this.startedAt
    const o = this.options

    if (elapsed >= o.maxMs) return this.finish(this.heardSpeech ? 'max_length' : 'no_speech')

    if (this.phase === 'calibrating') {
      this.calibration.push(rms)
      if (elapsed < o.calibrationMs) return null
      const sorted = [...this.calibration].sort((a, b) => a - b)
      // A low percentile ignores the first syllable if the person talks right away.
      this.floor = sorted[Math.floor((sorted.length - 1) * 0.3)] ?? 0
      this.threshold = this.computeThreshold(this.floor)
      this.phase = 'waiting'
      return 'calibrated'
    }

    if (this.phase === 'waiting') {
      if (rms >= this.threshold) {
        this.loudMs += dt
      } else {
        this.loudMs = Math.max(0, this.loudMs - dt / 2)
        // Follow a slowly changing room (fan, traffic) while nobody talks.
        this.floor = this.floor * 0.97 + rms * 0.03
        this.threshold = this.computeThreshold(this.floor)
      }
      if (this.loudMs >= o.onsetMs) {
        this.phase = 'speech'
        this.heardSpeech = true
        this.quietMs = 0
        return 'speech_start'
      }
      if (elapsed >= o.noSpeechMs) return this.finish('no_speech')
      return null
    }

    // phase === 'speech': hysteresis keeps soft word endings counted as speech.
    if (rms >= this.threshold * 0.7) this.quietMs = 0
    else this.quietMs += dt
    if (this.quietMs >= o.silenceMs) return this.finish('speech_end')
    return null
  }

  /** 0..1 level for the UI, relative to the speech threshold. */
  level(rms: number): number {
    if (!Number.isFinite(rms) || rms <= 0) return 0
    return Math.min(1, rms / (this.threshold * 4))
  }
}

// ---------------------------------------------------------------------------
// Hands-free "SeSha" listening: finds one burst of speech in a continuous
// microphone stream. It never runs while a reply is playing (the controller
// releases the microphone first). Like EnergyVad it only measures loudness.

export interface BurstOptions {
  calibrationMs: number
  minThreshold: number
  maxThreshold: number
  thresholdFactor: number
  /** Loud time that confirms a speech onset (shorter blips are ignored). */
  onsetMs: number
  /** Quiet time during a tentative onset that cancels it. */
  onsetDropMs: number
  /** A burst must span at least this long from onset to last voiced frame. */
  minSpeechMs: number
  /** Quiet time after speech that ends the burst. */
  silenceMs: number
  /** Hard cap on one burst. */
  maxMs: number
}

export const DEFAULT_BURST: BurstOptions = {
  calibrationMs: 400,
  minThreshold: 0.012,
  maxThreshold: 0.09,
  thresholdFactor: 3,
  onsetMs: 120,
  onsetDropMs: 300,
  // "SeSha" alone is short and its s/sh sounds are quiet, so its loud part can be under
  // 0.5 s; 0.3 s keeps it, and the PC's wake check rejects other short noises.
  minSpeechMs: 300,
  silenceMs: 1000,
  maxMs: 15000,
}

/**
 * 'onset'  a loud frame started a possible burst: begin keeping audio (with pre-roll).
 * 'drop'   that onset was only a blip: forget the kept audio.
 * 'burst'  a full burst ended (silence or the cap): send the kept audio.
 * 'discard' speech was shorter than minSpeechMs: forget the kept audio.
 */
export type BurstEvent = 'calibrated' | 'onset' | 'drop' | 'burst' | 'discard' | null

export class BurstDetector {
  readonly options: BurstOptions
  phase: 'calibrating' | 'waiting' | 'onset' | 'speech' = 'calibrating'
  floor = 0
  threshold: number
  /** Time of the first loud frame of the current burst. */
  onsetAt = 0
  /** Time of the last voiced frame of the current burst. */
  lastVoicedAt = 0
  /** Why the last burst ended. */
  endReason: 'silence' | 'max' | null = null
  private startedAt: number | null = null
  private lastT: number | null = null
  private calibration: number[] = []
  private loudMs = 0
  private quietMs = 0

  constructor(options: Partial<BurstOptions> = {}) {
    this.options = { ...DEFAULT_BURST, ...options }
    this.threshold = this.options.minThreshold
  }

  private computeThreshold(floor: number): number {
    const { minThreshold, maxThreshold, thresholdFactor } = this.options
    return Math.min(maxThreshold, Math.max(minThreshold, floor * thresholdFactor))
  }

  private toWaiting() {
    this.phase = 'waiting'
    this.loudMs = 0
    this.quietMs = 0
  }

  /** Burst length so far (onset to last voiced frame). */
  get speechMs(): number {
    return Math.max(0, this.lastVoicedAt - this.onsetAt)
  }

  /** Feed one RMS measurement (0..1) taken at time `now` (ms). */
  update(rms: number, now: number): BurstEvent {
    if (!Number.isFinite(rms) || !Number.isFinite(now)) return null
    rms = Math.max(0, rms)
    if (this.startedAt === null) {
      this.startedAt = now
      this.lastT = now
    }
    const dt = Math.min(200, Math.max(0, now - (this.lastT ?? now)))
    this.lastT = now
    const o = this.options

    if (this.phase === 'calibrating') {
      this.calibration.push(rms)
      if (now - this.startedAt < o.calibrationMs) return null
      const sorted = [...this.calibration].sort((a, b) => a - b)
      this.floor = sorted[Math.floor((sorted.length - 1) * 0.3)] ?? 0
      this.threshold = this.computeThreshold(this.floor)
      this.toWaiting()
      return 'calibrated'
    }

    const loud = rms >= this.threshold
    if (this.phase === 'waiting') {
      if (!loud) {
        // Follow a slowly changing room (fan, traffic) while nobody talks.
        this.floor = this.floor * 0.97 + rms * 0.03
        this.threshold = this.computeThreshold(this.floor)
        return null
      }
      this.phase = 'onset'
      this.onsetAt = now - dt
      this.lastVoicedAt = now
      this.loudMs = dt
      this.quietMs = 0
      this.endReason = null
      return 'onset'
    }

    if (this.phase === 'onset') {
      if (loud) {
        this.loudMs += dt
        this.quietMs = 0
        this.lastVoicedAt = now
      } else {
        this.quietMs += dt
      }
      if (this.loudMs >= o.onsetMs) {
        this.phase = 'speech'
        this.quietMs = 0
        return null
      }
      if (this.quietMs >= o.onsetDropMs) {
        this.toWaiting()
        return 'drop'
      }
      return null
    }

    // phase === 'speech': hysteresis keeps soft word endings counted as speech.
    if (rms >= this.threshold * 0.7) {
      this.quietMs = 0
      this.lastVoicedAt = now
    } else {
      this.quietMs += dt
    }
    if (now - this.onsetAt >= o.maxMs) {
      this.endReason = 'max'
      this.toWaiting()
      return 'burst'
    }
    if (this.quietMs >= o.silenceMs) {
      const long = this.speechMs >= o.minSpeechMs
      this.endReason = 'silence'
      this.toWaiting()
      return long ? 'burst' : 'discard'
    }
    return null
  }
}
