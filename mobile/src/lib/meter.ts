// Live audio levels for the voice visual (the glowing orb and its waveform).
// Two sources, never at the same time because the app never records while a
// reply plays:
//  - the microphone, through an AnalyserNode owned by the recorder or the
//    hands-free listener;
//  - the spoken reply: the playing clip is decoded once and read at the audio
//    element's currentTime, so playback itself stays on the plain <audio>
//    element (no Web Audio routing that a suspended context could mute).
// Nothing is stored; the decoded clip is dropped when it stops.
import { getAudioContext } from './audioContext'

export const BANDS = 32
const MIN_HZ = 110
const MAX_HZ = 5200
const SPEECH_WINDOW = 1024
const DFT_WINDOW = 512

export type MeterSource = 'mic' | 'speech' | 'none'

/** Log-spaced band edges (BANDS + 1 values) between MIN_HZ and MAX_HZ. */
export function bandEdges(count = BANDS, lo = MIN_HZ, hi = MAX_HZ): number[] {
  const edges: number[] = []
  for (let i = 0; i <= count; i++) edges.push(lo * Math.pow(hi / lo, i / count))
  return edges
}

const EDGES = bandEdges()
const CENTERS = EDGES.slice(0, BANDS).map((lo, i) => Math.sqrt(lo * EDGES[i + 1]))

/** 0..1 loudness from an RMS value (quiet room = 0, normal speech ~0.5-0.8). */
export function levelFromRms(rms: number): number {
  if (!Number.isFinite(rms) || rms <= 0.006) return 0
  return Math.min(1, Math.pow((rms - 0.006) / 0.12, 0.6))
}

/** 0..1 from a magnitude in dBFS (-62 dB = 0, -14 dB = 1). */
export function levelFromDb(db: number): number {
  if (!Number.isFinite(db)) return 0
  return Math.min(1, Math.max(0, (db + 62) / 48))
}

let hann: Float32Array | null = null
function hannWindow(): Float32Array {
  if (!hann) {
    hann = new Float32Array(DFT_WINDOW)
    for (let i = 0; i < DFT_WINDOW; i++) hann[i] = 0.5 - 0.5 * Math.cos((2 * Math.PI * i) / (DFT_WINDOW - 1))
  }
  return hann
}

/**
 * Band magnitudes of a short window with the Goertzel algorithm (cheap: one
 * pass per band). Writes 0..1 values into `out`.
 */
export function goertzelBands(samples: Float32Array, rate: number, out: Float32Array): void {
  const w = hannWindow()
  const n = Math.min(samples.length, DFT_WINDOW)
  for (let b = 0; b < out.length; b++) {
    const coeff = 2 * Math.cos((2 * Math.PI * CENTERS[b % CENTERS.length]) / rate)
    let s1 = 0
    let s2 = 0
    for (let i = 0; i < n; i++) {
      const s = samples[i] * w[i] + coeff * s1 - s2
      s2 = s1
      s1 = s
    }
    const power = Math.max(0, s1 * s1 + s2 * s2 - coeff * s1 * s2)
    const magnitude = Math.sqrt(power) / (n / 4)
    out[b] = levelFromDb(20 * Math.log10(magnitude + 1e-7))
  }
}

export class AudioMeter {
  readonly bands = new Float32Array(BANDS)
  level = 0
  /** True while a reply plays but its samples are not decoded yet. */
  pending = false
  private mic: AnalyserNode | null = null
  private micOwner: unknown = null
  private freq: Uint8Array<ArrayBuffer> | null = null
  private time: Float32Array<ArrayBuffer> | null = null
  private speechEl: HTMLAudioElement | null = null
  private clip: { pcm: Float32Array; rate: number } | null = null
  private clipToken = 0
  private window = new Float32Array(SPEECH_WINDOW)
  private dft = new Float32Array(DFT_WINDOW)

  attachMic(analyser: AnalyserNode, owner: unknown) {
    this.mic = analyser
    this.micOwner = owner
    this.freq = new Uint8Array(analyser.frequencyBinCount)
    this.time = new Float32Array(analyser.fftSize)
  }

  detachMic(owner: unknown) {
    if (this.micOwner !== owner) return
    this.mic = null
    this.micOwner = null
  }

  get micActive() {
    return this.mic !== null
  }

  /** A reply clip started playing on `el`. */
  startSpeech(blob: Blob, el: HTMLAudioElement) {
    const token = ++this.clipToken
    this.speechEl = el
    this.clip = null
    const ctx = getAudioContext()
    if (!ctx || typeof blob.arrayBuffer !== 'function') return
    blob
      .arrayBuffer()
      .then((buf) => ctx.decodeAudioData(buf))
      .then((audio) => {
        if (token !== this.clipToken || !audio.length) return
        this.clip = { pcm: audio.getChannelData(0), rate: audio.sampleRate }
      })
      .catch(() => {
        /* the visual falls back to a gentle pulse */
      })
  }

  stopSpeech() {
    this.clipToken++
    this.speechEl = null
    this.clip = null
  }

  /** Fills `bands` and `level` (both 0..1) from the active source. */
  read(): MeterSource {
    this.pending = false
    if (this.speechEl) {
      if (this.readSpeech(this.speechEl)) return 'speech'
      this.pending = true
      this.clear()
      return 'speech'
    }
    if (this.mic && this.freq && this.time) {
      this.readMic(this.mic, this.freq, this.time)
      return 'mic'
    }
    this.clear()
    return 'none'
  }

  private clear() {
    this.level = 0
    this.bands.fill(0)
  }

  private readMic(analyser: AnalyserNode, freq: Uint8Array<ArrayBuffer>, time: Float32Array<ArrayBuffer>) {
    try {
      analyser.getFloatTimeDomainData(time)
      analyser.getByteFrequencyData(freq)
    } catch {
      this.clear()
      return
    }
    let sum = 0
    for (let i = 0; i < time.length; i++) sum += time[i] * time[i]
    this.level = levelFromRms(Math.sqrt(sum / time.length))
    const rate = analyser.context.sampleRate
    const binHz = rate / analyser.fftSize
    for (let b = 0; b < BANDS; b++) {
      const lo = Math.max(1, Math.floor(EDGES[b] / binHz))
      const hi = Math.max(lo + 1, Math.ceil(EDGES[b + 1] / binHz))
      let acc = 0
      let count = 0
      for (let i = lo; i < hi && i < freq.length; i++) {
        acc += freq[i]
        count++
      }
      const v = count ? acc / count / 255 : 0
      this.bands[b] = Math.min(1, Math.max(0, (v - 0.18) / 0.62))
    }
  }

  private readSpeech(el: HTMLAudioElement): boolean {
    const clip = this.clip
    if (!clip) return false
    const center = Math.floor((el.currentTime || 0) * clip.rate)
    const start = center - SPEECH_WINDOW / 2
    let sum = 0
    for (let i = 0; i < SPEECH_WINDOW; i++) {
      const j = start + i
      const v = j >= 0 && j < clip.pcm.length ? clip.pcm[j] : 0
      this.window[i] = v
      sum += v * v
    }
    this.level = el.paused ? 0 : levelFromRms(Math.sqrt(sum / SPEECH_WINDOW))
    this.dft.set(this.window.subarray((SPEECH_WINDOW - DFT_WINDOW) / 2, (SPEECH_WINDOW + DFT_WINDOW) / 2))
    goertzelBands(this.dft, clip.rate, this.bands)
    if (el.paused) this.bands.fill(0)
    return true
  }
}

/** The app-wide meter read by the voice visual. */
export const meter = new AudioMeter()
