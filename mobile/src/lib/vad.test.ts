import { describe, expect, it } from 'vitest'
import { EnergyVad, type VadEvent } from './vad'

// Synthetic RMS traces (engineering fixtures, not recordings of people).
const FRAME = 30
const QUIET = 0.004
const LOUD = 0.08

/** Feeds `ms` of constant RMS starting at time `t`; returns events and the new time. */
function feed(vad: EnergyVad, t: number, ms: number, rms: number, events: { e: VadEvent; t: number }[]) {
  const end = t + ms
  for (; t < end; t += FRAME) {
    const e = vad.update(rms, t)
    if (e) events.push({ e, t })
  }
  return t
}

describe('EnergyVad', () => {
  it('calibrates the noise floor during the first 300 ms', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    feed(vad, 0, 330, 0.01, events)
    expect(events[0]?.e).toBe('calibrated')
    expect(vad.phase).toBe('waiting')
    expect(vad.floor).toBeCloseTo(0.01, 5)
    expect(vad.threshold).toBeCloseTo(0.03, 5) // floor x 3
  })

  it('never lets the threshold go below the minimum in a silent room', () => {
    const vad = new EnergyVad()
    feed(vad, 0, 400, 0, [])
    expect(vad.threshold).toBe(vad.options.minThreshold)
  })

  it('detects speech onset, then ends after ~1.3 s of silence', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    let t = feed(vad, 0, 600, QUIET, events)
    const speechStart = t
    t = feed(vad, t, 2000, LOUD, events)
    const silenceStart = t
    feed(vad, t, 3000, QUIET, events)
    const names = events.map((x) => x.e)
    expect(names).toEqual(['calibrated', 'speech_start', 'speech_end'])
    const onset = events.find((x) => x.e === 'speech_start')!.t
    expect(onset - speechStart).toBeGreaterThanOrEqual(120)
    expect(onset - speechStart).toBeLessThan(300)
    const end = events.find((x) => x.e === 'speech_end')!.t
    expect(end - silenceStart).toBeGreaterThanOrEqual(1300 - FRAME)
    expect(end - silenceStart).toBeLessThan(1400)
    expect(vad.outcome).toBe('speech_end')
  })

  it('keeps listening through short pauses between words', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    let t = feed(vad, 0, 400, QUIET, events)
    for (let i = 0; i < 4; i++) {
      t = feed(vad, t, 700, LOUD, events)
      t = feed(vad, t, 800, QUIET, events) // pause shorter than 1.3 s
    }
    expect(events.map((x) => x.e)).toEqual(['calibrated', 'speech_start'])
    expect(vad.phase).toBe('speech')
  })

  it('ignores a short click or cough below the onset time', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    let t = feed(vad, 0, 400, QUIET, events)
    t = feed(vad, t, 60, LOUD, events)
    feed(vad, t, 2000, QUIET, events)
    expect(events.map((x) => x.e)).toEqual(['calibrated'])
    expect(vad.heardSpeech).toBe(false)
  })

  it('reports no_speech after 8 s without speech', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    feed(vad, 0, 9000, QUIET, events)
    const last = events[events.length - 1]
    expect(last.e).toBe('no_speech')
    expect(last.t).toBeGreaterThanOrEqual(8000)
    expect(last.t).toBeLessThan(8100)
    expect(vad.phase).toBe('done')
  })

  it('stops at the 30 s hard cap during continuous speech', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    let t = feed(vad, 0, 400, QUIET, events)
    feed(vad, t, 31000, LOUD, events)
    const last = events[events.length - 1]
    expect(last.e).toBe('max_length')
    expect(last.t).toBeGreaterThanOrEqual(30000)
    expect(vad.outcome).toBe('max_length')
  })

  it('raises the threshold in a noisy room so the fan is not mistaken for speech', () => {
    const vad = new EnergyVad()
    const events: { e: VadEvent; t: number }[] = []
    let t = feed(vad, 0, 400, 0.02, events) // steady fan noise
    t = feed(vad, t, 3000, 0.024, events) // noise wobbles slightly
    expect(events.map((x) => x.e)).toEqual(['calibrated'])
    feed(vad, t, 500, 0.2, events) // a real voice is much louder
    expect(events.map((x) => x.e)).toContain('speech_start')
  })

  it('does nothing after it is done', () => {
    const vad = new EnergyVad({ noSpeechMs: 1000 })
    feed(vad, 0, 1200, QUIET, [])
    expect(vad.phase).toBe('done')
    expect(vad.update(LOUD, 5000)).toBeNull()
  })

  it('maps levels to 0..1 for the orb', () => {
    const vad = new EnergyVad()
    expect(vad.level(0)).toBe(0)
    expect(vad.level(10)).toBe(1)
    expect(vad.level(Number.NaN)).toBe(0)
  })
})
