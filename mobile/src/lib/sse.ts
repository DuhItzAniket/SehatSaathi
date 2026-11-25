// Incremental server-sent-events parser for fetch() streams (POST bodies, so
// EventSource cannot be used). Robust to arbitrary chunk boundaries, including
// a chunk that ends inside a multi-byte UTF-8 character or between \r and \n.

export interface SseMessage {
  event: string
  data: string
  id?: string
}

export class SseParser {
  private decoder = new TextDecoder('utf-8')
  private buffer = ''
  private eventName = ''
  private dataLines: string[] = []
  private lastId: string | undefined
  private started = false

  constructor(private readonly onMessage: (message: SseMessage) => void) {}

  pushBytes(chunk: Uint8Array) {
    this.pushText(this.decoder.decode(chunk, { stream: true }))
  }

  pushText(text: string) {
    if (!text) return
    if (!this.started) {
      this.started = true
      if (text.charCodeAt(0) === 0xfeff) text = text.slice(1)
    }
    this.buffer += text
    this.drain(false)
  }

  /** Flushes any trailing bytes/lines once the stream has ended. */
  end() {
    const rest = this.decoder.decode()
    if (rest) this.buffer += rest
    this.drain(true)
    if (this.buffer.length) {
      this.processLine(this.buffer)
      this.buffer = ''
    }
    this.dispatch()
  }

  private drain(final: boolean) {
    let start = 0
    const buf = this.buffer
    for (let i = 0; i < buf.length; i++) {
      const ch = buf.charCodeAt(i)
      if (ch !== 10 && ch !== 13) continue
      if (ch === 13 && i === buf.length - 1 && !final) break // wait: \n may follow in the next chunk
      this.processLine(buf.slice(start, i))
      if (ch === 13 && buf.charCodeAt(i + 1) === 10) i++
      start = i + 1
    }
    this.buffer = buf.slice(start)
  }

  private processLine(line: string) {
    if (line === '') {
      this.dispatch()
      return
    }
    if (line.charCodeAt(0) === 58) return // ':' comment / keep-alive
    const colon = line.indexOf(':')
    let field = line
    let value = ''
    if (colon >= 0) {
      field = line.slice(0, colon)
      value = line.slice(colon + 1)
      if (value.charCodeAt(0) === 32) value = value.slice(1)
    }
    switch (field) {
      case 'event':
        this.eventName = value
        break
      case 'data':
        this.dataLines.push(value)
        break
      case 'id':
        if (!value.includes('\0')) this.lastId = value
        break
      default:
        break // 'retry' and unknown fields are ignored
    }
  }

  private dispatch() {
    if (this.dataLines.length === 0) {
      this.eventName = ''
      return
    }
    const message: SseMessage = { event: this.eventName || 'message', data: this.dataLines.join('\n') }
    if (this.lastId !== undefined) message.id = this.lastId
    this.eventName = ''
    this.dataLines = []
    this.onMessage(message)
  }
}

/** Parses every message in a complete SSE text (used by tests and tools). */
export function parseSseText(text: string): SseMessage[] {
  const out: SseMessage[] = []
  const parser = new SseParser((m) => out.push(m))
  parser.pushText(text)
  parser.end()
  return out
}
