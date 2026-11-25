import { describe, expect, it, vi } from 'vitest'
import type { TurnHooks, TurnOptions, TurnResult } from './assistant'
import { LiveController, type LiveDeps } from './live'
import type { UtteranceResult } from './recorder'

const tick = () => new Promise((r) => setTimeout(r, 0))

function harness(script: UtteranceResult[], turn: (n: number) => TurnResult | Promise<TurnResult> = () => ({ status: 'ok', afterSpeech: [] })) {
  const results = [...script]
  let recordResolve: ((r: UtteranceResult) => void) | null = null
  const recorder = {
    record: vi.fn(() => {
      const next = results.shift()
      if (next) return Promise.resolve(next)
      return new Promise<UtteranceResult>((r) => (recordResolve = r)) // waits like a live mic
    }),
    finish: vi.fn(() => recordResolve?.({ kind: 'cancelled' })),
    cancel: vi.fn(() => recordResolve?.({ kind: 'cancelled' })),
  }
  let turns = 0
  const assistant = {
    sendVoice: vi.fn(async (_blob: Blob, _opts: TurnOptions, _hooks?: TurnHooks) => turn(turns++)),
    cancel: vi.fn(),
  }
  const player = { stop: vi.fn(), whenIdle: vi.fn(() => Promise.resolve()), subscribe: vi.fn(() => () => {}), isPlaying: false }
  const deps: LiveDeps = {
    recorder,
    assistant,
    player,
    options: () => ({ language: 'kn', voice: 'local', screen: 'chat', speak: true, autoListen: true }),
    onAction: vi.fn(),
    onAfterSpeech: vi.fn(),
  }
  const live = new LiveController(deps)
  const phases: string[] = []
  live.subscribe((s) => phases.push(s.phase))
  return { live, recorder, assistant, player, deps, phases }
}

const speech = (): UtteranceResult => ({ kind: 'speech', blob: new Blob(['a']), durationMs: 900 })

describe('LiveController', () => {
  it('listens, thinks, speaks, then listens again automatically', async () => {
    const h = harness([speech(), speech()])
    h.live.start()
    await tick()
    await tick()
    expect(h.assistant.sendVoice).toHaveBeenCalledTimes(2)
    expect(h.assistant.sendVoice.mock.calls[0][1]).toMatchObject({ language: 'kn', speak: true })
    expect(h.phases.slice(0, 4)).toEqual(['listening', 'thinking', 'listening', 'thinking'])
    expect(h.live.state.phase).toBe('listening') // third turn: waiting on the mic
  })

  it('stops after two silent turns in a row', async () => {
    const h = harness([{ kind: 'no_speech' }, { kind: 'no_speech' }])
    h.live.start()
    await tick()
    expect(h.live.state).toEqual({ phase: 'idle', notice: 'liveStopped' })
    expect(h.recorder.record).toHaveBeenCalledTimes(2)
    expect(h.assistant.sendVoice).not.toHaveBeenCalled()
  })

  it('counts a server no_speech result as a silent turn', async () => {
    const h = harness([speech(), speech()], () => ({ status: 'no_speech', afterSpeech: [] }))
    h.live.start()
    await tick()
    await tick()
    expect(h.live.state.notice).toBe('liveStopped')
  })

  it('tap while speaking interrupts playback and listens (barge-in)', async () => {
    let finishTurn: (r: TurnResult) => void = () => {}
    const h = harness([speech()], () => new Promise<TurnResult>((r) => (finishTurn = r)))
    h.live.start()
    await tick()
    expect(h.live.state.phase).toBe('thinking')
    h.live.tap()
    expect(h.assistant.cancel).toHaveBeenCalled()
    expect(h.player.stop).toHaveBeenCalled()
    expect(h.live.state.phase).toBe('listening')
    finishTurn({ status: 'aborted', afterSpeech: [] })
    await tick()
    expect(h.live.state.phase).toBe('listening') // the old turn cannot take over
  })

  it('a stop intent ends live mode', async () => {
    const h = harness([speech()], () => {
      ;h.assistant.sendVoice.mock.calls[0][2]?.onAction?.({ type: 'stop' })
      return { status: 'aborted', afterSpeech: [] }
    })
    h.live.start()
    await tick()
    expect(h.live.state.phase).toBe('off')
    expect(h.deps.onAction).toHaveBeenCalledWith({ type: 'stop' })
  })

  it('runs deferred actions after speech, and hold() waits instead of listening', async () => {
    const h = harness([speech()], () => {
      h.live.hold()
      return { status: 'ok', afterSpeech: [{ type: 'open_maps', query: 'PHC near me' }] }
    })
    h.live.start()
    await tick()
    expect(h.deps.onAfterSpeech).toHaveBeenCalledWith([{ type: 'open_maps', query: 'PHC near me' }])
    expect(h.live.state.phase).toBe('idle')
    h.live.resume()
    expect(h.live.state.phase).toBe('listening')
  })

  it('shows microphone errors and recovers on tap', async () => {
    const h = harness([{ kind: 'error', key: 'errMicDenied' }])
    h.live.start()
    await tick()
    expect(h.live.state).toEqual({ phase: 'error', errorKey: 'errMicDenied' })
    h.live.tap()
    expect(h.live.state.phase).toBe('listening')
  })

  it('end() releases the mic and stops audio', async () => {
    const h = harness([])
    h.live.start()
    h.live.end()
    expect(h.recorder.cancel).toHaveBeenCalled()
    expect(h.player.stop).toHaveBeenCalled()
    expect(h.live.state.phase).toBe('off')
    expect(h.live.active).toBe(false)
  })
})
