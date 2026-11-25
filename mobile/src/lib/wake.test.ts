// Hands-free ("SeSha") state machine with a fake listener and a fake PC.
// All clips here are synthetic blobs, not audio.
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { TurnResult } from './assistant'
import type { BurstResult } from './burst'
import { BACKOFF_MS, MAX_CHECK_ERRORS, WakeController, type WakeCheck, type WakeDeps } from './wake'

const flush = async () => {
  for (let i = 0; i < 6; i++) await Promise.resolve()
}

function fakeListener() {
  let pending: ((r: BurstResult) => void) | null = null
  const listener = {
    open: false,
    listen: vi.fn(
      () =>
        new Promise<BurstResult>((resolve) => {
          listener.open = true
          pending = resolve
        }),
    ),
    stop: vi.fn(() => {
      listener.open = false
      const p = pending
      pending = null
      p?.({ kind: 'cancelled' })
    }),
    /** Simulates the person speaking one burst. */
    hear(blob = new Blob(['synthetic-burst'], { type: 'audio/wav' })) {
      const p = pending
      pending = null
      p?.({ kind: 'burst', blob, durationMs: 1200 })
    },
    fail(key: 'errMicDenied' | 'errGeneric') {
      const p = pending
      pending = null
      p?.({ kind: 'error', key })
    },
    get waiting() {
      return pending !== null
    },
  }
  return listener
}

function setup(outcomes: (WakeCheck | Error)[], overrides: Partial<WakeDeps> = {}) {
  const listener = fakeListener()
  const queue = [...outcomes]
  const env = { canListen: true, enabled: true, serverUp: true }
  const check = vi.fn(async (_blob: Blob, _signal: AbortSignal): Promise<WakeCheck> => {
    const next = queue.shift() ?? { kind: 'not_woken' }
    if (next instanceof Error) throw next
    return next
  })
  const onWake = vi.fn()
  const onServer = vi.fn()
  const probe = vi.fn(async () => env.serverUp)
  const wake = new WakeController({
    listener,
    check,
    enabled: () => env.enabled,
    canListen: () => env.canListen,
    probe,
    onWake,
    onServer,
    ...overrides,
  })
  const phases: string[] = []
  wake.subscribe((s) => phases.push(s.phase))
  return { wake, listener, check, onWake, onServer, probe, env, phases }
}

const okTurn = (): Promise<TurnResult> => Promise.resolve({ status: 'ok', afterSpeech: [] })

afterEach(() => vi.useRealTimers())

describe('WakeController (hands-free "SeSha")', () => {
  it('stays off (microphone closed) until enabled', () => {
    const h = setup([])
    h.env.enabled = false
    h.wake.refresh()
    expect(h.wake.state.phase).toBe('off')
    expect(h.listener.listen).not.toHaveBeenCalled()
    h.env.enabled = true
    h.wake.refresh()
    expect(h.wake.state.phase).toBe('waiting')
    expect(h.listener.listen).toHaveBeenCalledTimes(1)
  })

  it('wake:false discards the clip and keeps waiting', async () => {
    const h = setup([{ kind: 'not_woken' }])
    h.wake.refresh()
    h.listener.hear()
    await flush()
    expect(h.check).toHaveBeenCalledTimes(1)
    expect(h.phases).toEqual(['waiting', 'checking', 'waiting'])
    expect(h.onWake).not.toHaveBeenCalled()
    expect(h.listener.listen).toHaveBeenCalledTimes(2) // listening again
    expect(h.wake.state.phase).toBe('waiting')
  })

  it('wake:true awaiting a question hands over to live mode and frees the mic', async () => {
    const turn = okTurn()
    const h = setup([{ kind: 'woken', awaiting: true, turn }])
    h.wake.refresh()
    h.listener.hear()
    await flush()
    expect(h.onWake).toHaveBeenCalledWith({ kind: 'woken', awaiting: true, turn })
    expect(h.listener.stop).toHaveBeenCalled()
    expect(h.listener.open).toBe(false)
    expect(h.wake.state.phase).toBe('paused')
  })

  it('wake:true with a question hands the streaming turn to live mode, then waits again after live mode ends', async () => {
    const turn = okTurn()
    const h = setup([{ kind: 'woken', awaiting: false, turn }])
    h.wake.refresh()
    h.listener.hear()
    await flush()
    expect(h.onWake).toHaveBeenCalledTimes(1)
    expect(h.onWake.mock.calls[0][0]).toMatchObject({ awaiting: false })
    // Live mode is running: the app reports it cannot listen.
    h.env.canListen = false
    h.wake.refresh()
    expect(h.wake.state.phase).toBe('paused')
    expect(h.listener.listen).toHaveBeenCalledTimes(1)
    // Live mode ended (End, "stop" or two silent turns).
    h.env.canListen = true
    h.wake.refresh()
    expect(h.wake.state.phase).toBe('waiting')
    expect(h.listener.listen).toHaveBeenCalledTimes(2)
  })

  it('never records while reply audio is playing', () => {
    const h = setup([])
    h.wake.refresh()
    expect(h.listener.open).toBe(true)
    // A Listen clip starts playing.
    h.env.canListen = false
    h.wake.refresh()
    expect(h.listener.stop).toHaveBeenCalled()
    expect(h.listener.open).toBe(false)
    expect(h.wake.state.phase).toBe('paused')
    h.wake.refresh()
    expect(h.listener.listen).toHaveBeenCalledTimes(1) // still not listening
    h.env.canListen = true
    h.wake.refresh()
    expect(h.listener.open).toBe(true)
  })

  it('yieldMic() frees the microphone at once and aborts a check in flight', async () => {
    let signal: AbortSignal | null = null
    const h = setup([], {
      check: (_b, s) => {
        signal = s
        return new Promise<WakeCheck>(() => {})
      },
    })
    h.wake.refresh()
    h.listener.hear()
    await flush()
    expect(h.wake.state.phase).toBe('checking')
    h.wake.yieldMic()
    expect(signal!.aborted).toBe(true)
    expect(h.wake.state.phase).toBe('paused')
  })

  it('pauses in the background and resumes in the foreground', async () => {
    const h = setup([])
    h.wake.refresh()
    expect(h.listener.open).toBe(true)
    h.wake.setVisible(false)
    expect(h.listener.open).toBe(false)
    expect(h.wake.state.phase).toBe('paused')
    h.wake.refresh()
    expect(h.listener.open).toBe(false)
    h.wake.setVisible(true)
    expect(h.wake.state.phase).toBe('waiting')
    expect(h.listener.open).toBe(true)
  })

  it('a check in flight is abandoned when the app goes to the background', async () => {
    let signal: AbortSignal | null = null
    const h = setup([], {
      check: (_b, s) => {
        signal = s
        return new Promise<WakeCheck>(() => {})
      },
    })
    h.wake.refresh()
    h.listener.hear()
    await flush()
    h.wake.setVisible(false)
    expect(signal!.aborted).toBe(true)
    expect(h.wake.state.phase).toBe('paused')
  })

  it('backs off when the PC is unreachable and retries about every 5 s', async () => {
    vi.useFakeTimers()
    const h = setup([{ kind: 'error', key: 'errServer' }])
    h.env.serverUp = false
    h.wake.refresh()
    h.listener.hear()
    await flush()
    expect(h.wake.state.phase).toBe('backoff')
    expect(h.onServer).toHaveBeenCalledWith(false)
    expect(h.listener.open).toBe(false) // mic released while the PC is away
    await vi.advanceTimersByTimeAsync(BACKOFF_MS - 100)
    expect(h.probe).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(200)
    expect(h.probe).toHaveBeenCalledTimes(1)
    expect(h.wake.state.phase).toBe('backoff')
    h.env.serverUp = true
    await vi.advanceTimersByTimeAsync(BACKOFF_MS)
    expect(h.probe).toHaveBeenCalledTimes(2)
    expect(h.onServer).toHaveBeenLastCalledWith(true)
    expect(h.wake.state.phase).toBe('waiting')
    expect(h.listener.open).toBe(true)
  })

  it('starts in backoff when the app already knows the PC is down', async () => {
    vi.useFakeTimers()
    const h = setup([])
    h.env.serverUp = false
    h.wake.setServerReachable(false)
    expect(h.wake.state.phase).toBe('backoff')
    expect(h.listener.listen).not.toHaveBeenCalled()
    h.env.serverUp = true
    await vi.advanceTimersByTimeAsync(BACKOFF_MS + 10)
    expect(h.wake.state.phase).toBe('waiting')
  })

  it('other check errors keep waiting, but repeated ones back off', async () => {
    vi.useFakeTimers()
    const errors = Array.from({ length: MAX_CHECK_ERRORS }, () => ({ kind: 'error' as const, key: 'errAsr' as const }))
    const h = setup(errors)
    h.wake.refresh()
    for (let i = 0; i < MAX_CHECK_ERRORS - 1; i++) {
      h.listener.hear()
      await flush()
      expect(h.wake.state.phase).toBe('waiting')
    }
    h.listener.hear()
    await flush()
    expect(h.wake.state.phase).toBe('backoff')
  })

  it('a denied microphone shows an error and waits for a tap (retry)', async () => {
    const h = setup([])
    h.wake.refresh()
    h.listener.fail('errMicDenied')
    await flush()
    expect(h.wake.state).toEqual({ phase: 'error', errorKey: 'errMicDenied' })
    h.wake.refresh()
    expect(h.listener.listen).toHaveBeenCalledTimes(1)
    h.wake.retry()
    expect(h.wake.state.phase).toBe('waiting')
  })

  it('turning hands-free off releases the microphone', () => {
    const h = setup([])
    h.wake.refresh()
    expect(h.listener.open).toBe(true)
    h.env.enabled = false
    h.wake.refresh()
    expect(h.listener.open).toBe(false)
    expect(h.wake.state.phase).toBe('off')
  })

  it('asks for a tap when audio analysis is suspended', () => {
    let ready = false
    const h = setup([], { audioReady: () => ready })
    h.wake.refresh()
    expect(h.wake.state.phase).toBe('needs_tap')
    expect(h.listener.listen).not.toHaveBeenCalled()
    ready = true
    h.wake.retry()
    expect(h.wake.state.phase).toBe('waiting')
  })
})
