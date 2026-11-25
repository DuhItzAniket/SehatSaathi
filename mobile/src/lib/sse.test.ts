import { describe, expect, it } from 'vitest'
import { SseParser, parseSseText, type SseMessage } from './sse'

// Synthetic SSE stream in the contract's event order (test fixture, not real data).
const STREAM =
  'event: transcript\ndata: {"text":"ನನಗೆ ಜ್ವರ ಇದೆ","language":"kn","no_speech":false}\n\n' +
  'event: intent\ndata: {"intent":"chat","action":null,"confidence":0.9}\n\n' +
  ': keep-alive comment\n\n' +
  'event: token\ndata: {"text":"ಜ್ವರ "}\n\n' +
  'event: token\ndata: {"text":"ಇದ್ದರೆ ನೀರು ಕುಡಿಯಿರಿ। 🙏"}\n\n' +
  'event: sentence\ndata: {"index":0,"text":"ಜ್ವರ","audio":"UklGRg==","mime":"audio/wav"}\n\n' +
  'event: done\ndata: {"reply":"ಜ್ವರ ಇದ್ದರೆ ನೀರು ಕುಡಿಯಿರಿ। 🙏","emergency":false}\n\n'

function collect(chunks: Uint8Array[]): SseMessage[] {
  const out: SseMessage[] = []
  const parser = new SseParser((m) => out.push(m))
  for (const c of chunks) parser.pushBytes(c)
  parser.end()
  return out
}

describe('SseParser', () => {
  const expected = parseSseText(STREAM)

  it('parses all events in order and skips comments', () => {
    expect(expected.map((m) => m.event)).toEqual(['transcript', 'intent', 'token', 'token', 'sentence', 'done'])
    expect(JSON.parse(expected[0].data).text).toBe('ನನಗೆ ಜ್ವರ ಇದೆ')
    expect(JSON.parse(expected[5].data).reply).toContain('🙏')
  })

  it('gives identical results when split at every byte boundary (two chunks)', () => {
    const bytes = new TextEncoder().encode(STREAM)
    for (let cut = 1; cut < bytes.length; cut++) {
      const got = collect([bytes.slice(0, cut), bytes.slice(cut)])
      expect(got, `cut at ${cut}`).toEqual(expected)
    }
  })

  it('handles one byte per chunk (multi-byte UTF-8 split everywhere)', () => {
    const bytes = new TextEncoder().encode(STREAM)
    const chunks = Array.from(bytes, (b) => new Uint8Array([b]))
    expect(collect(chunks)).toEqual(expected)
  })

  it('accepts CRLF and lone CR line endings, even when \\r and \\n are in different chunks', () => {
    const crlf = STREAM.replace(/\n/g, '\r\n')
    const bytes = new TextEncoder().encode(crlf)
    for (let cut = 1; cut < bytes.length; cut += 7) {
      expect(collect([bytes.slice(0, cut), bytes.slice(cut)])).toEqual(expected)
    }
    expect(parseSseText(STREAM.replace(/\n/g, '\r'))).toEqual(expected)
  })

  it('joins multi-line data with newlines and defaults the event name', () => {
    const msgs = parseSseText('data: first\ndata: second\n\nevent: x\ndata:no-space\n\n')
    expect(msgs).toEqual([
      { event: 'message', data: 'first\nsecond' },
      { event: 'x', data: 'no-space' },
    ])
  })

  it('dispatches a final event without a trailing blank line on end()', () => {
    const msgs = parseSseText('event: done\ndata: {"reply":"ok"}')
    expect(msgs).toEqual([{ event: 'done', data: '{"reply":"ok"}' }])
  })

  it('ignores events with no data and strips a leading BOM', () => {
    const msgs = parseSseText('﻿event: empty\n\nevent: token\ndata: {"text":"a"}\n\n')
    expect(msgs).toEqual([{ event: 'token', data: '{"text":"a"}' }])
  })
})
