import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AudioPlayer, CLIP_WATCHDOG_MS, OrderedQueue, base64ToBlob } from './audioQueue'

function drain<T>(q: OrderedQueue<T>): T[] {
  const out: T[] = []
  for (let item = q.take(); item !== undefined; item = q.take()) out.push(item)
  return out
}

describe('OrderedQueue', () => {
  it('plays sentences in index order even if they arrive out of order', () => {
    const q = new OrderedQueue<string>()
    q.push(1, 'b')
    expect(q.take()).toBeUndefined() // waiting for index 0
    q.push(0, 'a')
    q.push(2, 'c')
    expect(drain(q)).toEqual(['a', 'b', 'c'])
    expect(q.drained).toBe(false) // stream not finished yet
    q.finish()
    expect(q.drained).toBe(true)
  })

  it('skips a failed sentence (null) and a missing index once the stream ends', () => {
    const q = new OrderedQueue<string>()
    q.push(0, 'a')
    q.push(1, null)
    q.push(3, 'd')
    expect(drain(q)).toEqual(['a'])
    q.finish()
    expect(drain(q)).toEqual(['d'])
    expect(q.drained).toBe(true)
  })

  it('appends repeat audio after the queued sentences and ignores duplicates', () => {
    const q = new OrderedQueue<string>()
    q.push(0, 'confirm')
    q.push(0, 'duplicate')
    q.append('repeat')
    q.finish()
    expect(drain(q)).toEqual(['confirm', 'repeat'])
  })

  it('resets for a new reply', () => {
    const q = new OrderedQueue<string>()
    q.push(0, 'a')
    q.finish()
    q.reset()
    expect(q.drained).toBe(false)
    q.push(0, 'x')
    expect(q.take()).toBe('x')
  })
})

describe('base64ToBlob', () => {
  it('decodes audio bytes with the given type', async () => {
    const blob = base64ToBlob('UklGRg==', 'audio/wav')
    expect(blob.type).toBe('audio/wav')
    expect(blob.size).toBe(4)
    expect(new TextDecoder().decode(new Uint8Array(await blob.arrayBuffer()))).toBe('RIFF')
  })
})

describe('AudioPlayer (fake audio element)', () => {
  class FakeAudio {
    static instances: FakeAudio[] = []
    src = ''
    preload = ''
    duration = NaN
    played: string[] = []
    onended: (() => void) | null = null
    onerror: (() => void) | null = null
    onloadedmetadata: (() => void) | null = null
    constructor() {
      FakeAudio.instances.push(this)
    }
    play() {
      this.played.push(this.src)
      return Promise.resolve()
    }
    pause() {}
    load() {}
    removeAttribute() {
      this.src = ''
    }
  }

  let urls = 0
  beforeEach(() => {
    FakeAudio.instances = []
    vi.stubGlobal('Audio', FakeAudio)
    vi.spyOn(URL, 'createObjectURL').mockImplementation(() => `blob:clip-${urls++}`)
    vi.spyOn(URL, 'revokeObjectURL').mockImplementation(() => {})
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
  })

  const wav = 'UklGRg=='

  it('plays sentences in index order and resolves whenIdle after the last one', async () => {
    const player = new AudioPlayer()
    const states: string[] = []
    player.subscribe((s) => states.push(s))
    player.begin()
    player.pushSentence(1, wav, 'audio/wav')
    expect(player.isPlaying).toBe(false) // waiting for sentence 0
    player.pushSentence(0, wav, 'audio/wav')
    expect(player.isPlaying).toBe(true)
    player.finish()
    let idle = false
    void player.whenIdle().then(() => (idle = true))
    const el = FakeAudio.instances[0]
    el.onended?.()
    expect(player.isPlaying).toBe(true) // second sentence
    el.onended?.()
    await Promise.resolve()
    expect(el.played).toHaveLength(2)
    expect(player.isPlaying).toBe(false)
    expect(idle).toBe(true)
    // The last 'idle' marks the end of the whole reply (hands-free may listen again).
    expect(states).toEqual(['playing', 'idle', 'playing', 'idle', 'idle'])
    expect(player.isActive).toBe(false)
  })

  it('moves on when the WebView never fires "ended" (watchdog)', () => {
    vi.useFakeTimers()
    const player = new AudioPlayer()
    player.begin()
    player.pushSentence(0, wav, 'audio/wav')
    player.pushSentence(1, wav, 'audio/wav')
    player.finish()
    const el = FakeAudio.instances[0]
    el.duration = 2
    el.onloadedmetadata?.()
    vi.advanceTimersByTime(2000 + 4000 + 10)
    expect(el.played).toHaveLength(2) // the stuck first clip was skipped
    vi.advanceTimersByTime(CLIP_WATCHDOG_MS + 10)
    expect(player.isPlaying).toBe(false)
    expect(player.isActive).toBe(false)
  })

  it('stop() drops the queue and releases waiters', async () => {
    const player = new AudioPlayer()
    player.begin()
    player.pushSentence(0, wav, 'audio/wav')
    const waiting = player.whenIdle()
    player.stop()
    await expect(waiting).resolves.toBeUndefined()
    expect(player.isPlaying).toBe(false)
    player.pushSentence(1, wav, 'audio/wav') // ignored: no active reply
    expect(player.isPlaying).toBe(false)
  })
})
