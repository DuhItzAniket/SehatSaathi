// Helpers for unit tests only. All data here is synthetic.
import type { AudioPlayer } from './audioQueue'

export function sseBody(events: { event: string; data: unknown }[], chunkSize = 7): ReadableStream<Uint8Array> {
  const text = events.map((e) => `event: ${e.event}\ndata: ${JSON.stringify(e.data)}\n\n`).join('')
  const bytes = new TextEncoder().encode(text)
  let offset = 0
  return new ReadableStream<Uint8Array>({
    pull(controller) {
      if (offset >= bytes.length) {
        controller.close()
        return
      }
      controller.enqueue(bytes.slice(offset, offset + chunkSize))
      offset += chunkSize
    },
  })
}

export function sseResponse(events: { event: string; data: unknown }[], chunkSize = 7): Response {
  return new Response(sseBody(events, chunkSize), { status: 200, headers: { 'Content-Type': 'text/event-stream' } })
}

/** A player that records calls instead of playing audio. */
export function fakePlayer() {
  const calls: string[] = []
  let active = false
  const player = {
    calls,
    isPlaying: false,
    get isActive() {
      return active
    },
    begin: () => {
      calls.push('begin')
      active = true
    },
    pushSentence: (index: number) => calls.push(`sentence:${index}`),
    pushBlob: () => calls.push('blob'),
    finish: () => {
      calls.push('finish')
      active = false
    },
    stop: () => {
      calls.push('stop')
      active = false
    },
    playClip: () => calls.push('clip'),
    whenIdle: () => Promise.resolve(),
    subscribe: () => () => {},
    unlock: () => {},
  }
  return player as typeof player & AudioPlayer
}
