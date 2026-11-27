// Burst detector, WAV encoding and meter maths with synthetic numbers only.
import { describe, expect, it } from 'vitest'
import { BANDS, bandEdges, goertzelBands, levelFromRms } from './meter'
import { BurstDetector, DEFAULT_BURST } from './vad'
import { encodeWav, resample } from './wav'

const FRAME = 40 // ms, close to a 2048-sample block at 48 kHz

/** Feeds `ms` of a constant RMS and returns the events seen. */
function feed(d: BurstDetector, clock: { t: number }, rms: number, ms: number): string[] {
  const events: string[] = []
  for (let elapsed = 0; elapsed < ms; elapsed += FRAME) {
    clock.t += FRAME
    const e = d.update(rms, clock.t)
    if (e) events.push(e)
  }
  return events
}

function calibrated() {
  const d = new BurstDetector()
  const clock = { t: 0 }
  expect(feed(d, clock, 0.004, 480)).toContain('calibrated')
  return { d, clock }
}

describe('BurstDetector (hands-free speech bursts)', () => {
  it('uses the contract timings: 0.3 s minimum, 1 s silence, 15 s cap', () => {
    expect(DEFAULT_BURST).toMatchObject({ minSpeechMs: 300, silenceMs: 1000, maxMs: 15000 })
  })

  it('keeps a short "SeSha" said on its own (about 0.4 s of loud speech)', () => {
    const { d, clock } = calibrated()
    expect(feed(d, clock, 0.08, 400)).toEqual(['onset'])
    expect(feed(d, clock, 0.004, 1100)).toEqual(['burst'])
  })

  it('emits a burst after speech of at least 0.5 s followed by ~1 s of silence', () => {
    const { d, clock } = calibrated()
    expect(feed(d, clock, 0.08, 700)).toEqual(['onset'])
    expect(feed(d, clock, 0.004, 900)).toEqual([])
    expect(feed(d, clock, 0.004, 200)).toEqual(['burst'])
    expect(d.endReason).toBe('silence')
    expect(d.phase).toBe('waiting')
  })

  it('discards speech shorter than 0.3 s (a cough or a door)', () => {
    const { d, clock } = calibrated()
    expect(feed(d, clock, 0.08, 280)).toEqual(['onset'])
    expect(feed(d, clock, 0.004, 1100)).toEqual(['discard'])
  })

  it('drops a blip that never becomes speech', () => {
    const { d, clock } = calibrated()
    expect(feed(d, clock, 0.08, 40)).toEqual(['onset'])
    expect(feed(d, clock, 0.004, 400)).toEqual(['drop'])
    expect(d.phase).toBe('waiting')
  })

  it('caps a burst at 15 s', () => {
    const { d, clock } = calibrated()
    let event = null
    let loudMs = 0
    while (event !== 'burst' && loudMs < 20000) {
      clock.t += FRAME
      loudMs += FRAME
      event = d.update(0.08, clock.t)
    }
    expect(event).toBe('burst')
    expect(d.endReason).toBe('max')
    expect(loudMs).toBeGreaterThanOrEqual(15000)
    expect(loudMs).toBeLessThan(15000 + 2 * FRAME)
  })

  it('short pauses inside a sentence do not end the burst', () => {
    const { d, clock } = calibrated()
    feed(d, clock, 0.08, 600)
    expect(feed(d, clock, 0.004, 600)).toEqual([]) // pause between words
    expect(feed(d, clock, 0.08, 600)).toEqual([])
    expect(feed(d, clock, 0.004, 1100)).toEqual(['burst'])
    expect(d.speechMs).toBeGreaterThan(1700)
  })
})

describe('WAV clip', () => {
  it('resamples 48 kHz to 16 kHz and writes a valid 16-bit mono header', () => {
    const input = new Float32Array(48000).map((_, i) => Math.sin(i / 10) * 0.5)
    const out = resample(input, 48000, 16000)
    expect(out.length).toBe(16000)
    const wav = new DataView(encodeWav(out, 16000))
    const tag = (o: number) => String.fromCharCode(...[0, 1, 2, 3].map((i) => wav.getUint8(o + i)))
    expect(tag(0)).toBe('RIFF')
    expect(tag(8)).toBe('WAVE')
    expect(wav.getUint16(22, true)).toBe(1) // mono
    expect(wav.getUint32(24, true)).toBe(16000)
    expect(wav.getUint16(34, true)).toBe(16)
    expect(wav.getUint32(40, true)).toBe(32000)
    expect(wav.byteLength).toBe(44 + 32000)
  })
})

describe('voice visual meter', () => {
  it('maps quiet rooms to 0 and speech to a visible level', () => {
    expect(levelFromRms(0.003)).toBe(0)
    expect(levelFromRms(0.05)).toBeGreaterThan(0.3)
    expect(levelFromRms(0.5)).toBe(1)
  })

  it('finds a tone in the right band', () => {
    const rate = 16000
    const edges = bandEdges()
    const target = 12
    const freq = Math.sqrt(edges[target] * edges[target + 1])
    const samples = new Float32Array(512).map((_, i) => 0.3 * Math.sin((2 * Math.PI * freq * i) / rate))
    const bands = new Float32Array(BANDS)
    goertzelBands(samples, rate, bands)
    const peak = bands.indexOf(Math.max(...bands))
    expect(Math.abs(peak - target)).toBeLessThanOrEqual(1)
    expect(bands[target]).toBeGreaterThan(0.5)
    expect(bands[0]).toBeLessThan(bands[target])
  })
})
