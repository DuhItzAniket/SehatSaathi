// Recorder tests with a fake microphone and MediaRecorder (synthetic, no real audio).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MIN_TAP_SEND_MS, UtteranceRecorder } from './recorder'

class FakeMediaRecorder {
  static isTypeSupported = (m: string) => m === 'audio/webm;codecs=opus'
  state: 'inactive' | 'recording' = 'inactive'
  mimeType: string
  ondataavailable: ((e: { data: Blob }) => void) | null = null
  onstop: (() => void) | null = null
  onerror: (() => void) | null = null
  constructor(_stream: unknown, options?: { mimeType?: string }) {
    this.mimeType = options?.mimeType ?? 'audio/webm'
  }
  start() {
    this.state = 'recording'
  }
  stop() {
    this.state = 'inactive'
    queueMicrotask(() => {
      this.ondataavailable?.({ data: new Blob(['synthetic-audio'], { type: this.mimeType }) })
      this.onstop?.()
    })
  }
}

const track = { stop: vi.fn() }
let resolveMic: (() => void) | null = null

beforeEach(() => {
  track.stop.mockClear()
  vi.stubGlobal('MediaRecorder', FakeMediaRecorder)
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: {
      getUserMedia: vi.fn(
        () =>
          new Promise((resolve) => {
            resolveMic = () => resolve({ getTracks: () => [track] })
          }),
      ),
    },
  })
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

const flush = async () => {
  for (let i = 0; i < 5; i++) await Promise.resolve()
}

describe('UtteranceRecorder (fake mic)', () => {
  it('ignores a "done" tap before the mic is open (double tap) and keeps recording', async () => {
    const recorder = new UtteranceRecorder()
    let settled = false
    const pending = recorder.record().then((r) => {
      settled = true
      return r
    })
    recorder.finish() // lands before getUserMedia resolves
    await flush()
    expect(settled).toBe(false)
    resolveMic?.()
    await flush()
    recorder.cancel()
    expect((await pending).kind).toBe('cancelled')
    expect(track.stop).toHaveBeenCalled()
  })

  it('sends the recording when the person taps done, even if the level meter heard nothing', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'setInterval', 'clearInterval', 'clearTimeout', 'performance'] })
    const recorder = new UtteranceRecorder()
    const pending = recorder.record()
    resolveMic?.()
    await flush()
    recorder.finish() // too soon: treated as an accidental double tap
    await flush()
    expect(recorder.recording).toBe(true)
    vi.advanceTimersByTime(MIN_TAP_SEND_MS + 100)
    recorder.finish()
    await flush()
    const result = await pending
    expect(result.kind).toBe('speech')
    if (result.kind === 'speech') expect(result.blob.type).toBe('audio/webm;codecs=opus')
    expect(track.stop).toHaveBeenCalled()
    expect(recorder.recording).toBe(false)
  })
})
