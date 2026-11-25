import { describe, expect, it, vi } from 'vitest'
import { Api } from './api'
import { Assistant, HISTORY_CHARS } from './assistant'
import { fakePlayer, sseResponse } from './testUtils'

const opts = { language: 'hi' as const, voice: 'local' as const, screen: 'chat' as const, speak: true }

function setup(responses: Response[]) {
  const queue = [...responses]
  const fetchImpl = vi.fn(async () => queue.shift() ?? new Response('', { status: 500 }))
  const player = fakePlayer()
  const assistant = new Assistant(new Api(() => 'http://pc:8790', fetchImpl as unknown as typeof fetch), player)
  return { assistant, player, fetchImpl }
}

describe('Assistant (synthetic SSE fixtures)', () => {
  it('streams a spoken voice turn: transcript, tokens, sentences, sources, chips, done', async () => {
    const { assistant, player, fetchImpl } = setup([
      sseResponse([
        { event: 'transcript', data: { text: 'मुझे बुखार है', language: 'hi', no_speech: false } },
        { event: 'intent', data: { intent: 'chat', action: null, confidence: 0.9 } },
        { event: 'token', data: { text: 'आराम करें ' } },
        { event: 'sentence', data: { index: 0, text: 'आराम करें', audio: 'UklGRg==', mime: 'audio/wav' } },
        { event: 'token', data: { text: 'और पानी पिएँ।' } },
        { event: 'sentence', data: { index: 1, text: 'और पानी पिएँ।', audio: 'UklGRg==', mime: 'audio/wav' } },
        { event: 'sources', data: { items: [{ id: 'fever', title: 'Fever care', publisher: 'MoHFW', url: 'https://example.org' }] } },
        { event: 'actions', data: { items: [{ type: 'open_maps', query: 'PHC near me', label: 'PHC खोजें' }] } },
        { event: 'done', data: { reply: 'आराम करें और पानी पिएँ।', emergency: false } },
      ]),
    ])
    const result = await assistant.sendVoice(new Blob(['x'], { type: 'audio/webm;codecs=opus' }), opts)
    expect(result.status).toBe('ok')
    expect(result.transcript).toBe('मुझे बुखार है')
    const [user, reply] = assistant.messages
    expect(user).toMatchObject({ role: 'user', text: 'मुझे बुखार है', viaVoice: true, status: 'done' })
    expect(reply).toMatchObject({ role: 'assistant', text: 'आराम करें और पानी पिएँ।', status: 'done', kind: 'answer' })
    expect(reply.sources[0].title).toBe('Fever care')
    expect(reply.actions).toEqual([{ type: 'open_maps', query: 'PHC near me', label: 'PHC खोजें' }])
    expect(player.calls).toEqual(['stop', 'begin', 'sentence:0', 'sentence:1', 'finish'])

    const [url, init] = fetchImpl.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('http://pc:8790/api/voice')
    const form = init.body as FormData
    expect(form.get('language')).toBe('hi')
    expect(form.get('speak')).toBe('true')
    expect(form.get('screen')).toBe('chat')
    expect(JSON.parse(form.get('history') as string)).toEqual([])
    expect((form.get('audio') as File).type).toBe('audio/webm')
  })

  it('removes the placeholders when the server hears no speech', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'transcript', data: { text: '', no_speech: true } },
        { event: 'done', data: { reply: '' } },
      ]),
    ])
    const result = await assistant.sendVoice(new Blob(['x']), opts)
    expect(result.status).toBe('no_speech')
    expect(assistant.messages).toEqual([])
  })

  it('runs navigation intents immediately and defers Maps until after speech', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'intent', data: { intent: 'navigate', action: { type: 'navigate', screen: 'schemes' }, confidence: 0.95 } },
        { event: 'token', data: { text: 'Opening schemes.' } },
        { event: 'done', data: { reply: 'Opening schemes.' } },
      ]),
      sseResponse([
        { event: 'intent', data: { intent: 'open_maps', action: { type: 'open_maps', query: 'government hospital near Mysuru' }, confidence: 0.9 } },
        { event: 'done', data: { reply: 'Opening Maps.' } },
      ]),
    ])
    const onAction = vi.fn()
    const r1 = await assistant.sendText('open schemes', { ...opts, speak: false }, { onAction })
    expect(onAction).toHaveBeenCalledWith({ type: 'navigate', screen: 'schemes' })
    expect(r1.afterSpeech).toEqual([])
    expect(assistant.messages[1].kind).toBe('command')

    const r2 = await assistant.sendText('hospital near Mysuru', { ...opts, speak: false }, { onAction })
    expect(onAction).toHaveBeenCalledTimes(1)
    expect(r2.afterSpeech).toEqual([{ type: 'open_maps', query: 'government hospital near Mysuru' }])
  })

  it('marks emergencies and maps server errors to friendly keys', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'token', data: { text: 'Call 108 now.' } },
        { event: 'actions', data: { items: [{ type: 'call', number: '108', label: 'Call 108' }] } },
        { event: 'done', data: { reply: 'Call 108 now.', emergency: true } },
      ]),
      sseResponse([{ event: 'error', data: { code: 'llm_unavailable', message: 'model loading' } }]),
    ])
    const r1 = await assistant.sendText('chest pain', { ...opts, speak: false })
    expect(r1.emergency).toBe(true)
    expect(assistant.messages[1]).toMatchObject({ emergency: true })
    const r2 = await assistant.sendText('hello', { ...opts, speak: false })
    expect(r2).toMatchObject({ status: 'error', errorKey: 'errLlm' })
    expect(assistant.messages[3]).toMatchObject({ status: 'error', errorKey: 'errLlm' })
  })

  it('reports an unreachable PC as errServer', async () => {
    const fetchImpl = vi.fn(async () => {
      throw new TypeError('Failed to fetch')
    })
    const assistant = new Assistant(new Api(() => 'http://pc:8790', fetchImpl as unknown as typeof fetch), fakePlayer())
    const result = await assistant.sendText('hello', opts)
    expect(result).toMatchObject({ status: 'error', errorKey: 'errServer' })
    expect(assistant.messages[1]).toMatchObject({ status: 'error', errorKey: 'errServer' })
  })

  it('sends at most 6 history items, each trimmed to 2000 characters', async () => {
    const responses = Array.from({ length: 5 }, (_, i) =>
      sseResponse([{ event: 'done', data: { reply: i === 1 ? 'x'.repeat(2500) : `answer ${i}` } }]),
    )
    const { assistant, fetchImpl } = setup(responses)
    for (let i = 0; i < 5; i++) await assistant.sendText(`question ${i}`, { ...opts, speak: false })
    const body = JSON.parse((fetchImpl.mock.calls[4] as unknown as [string, RequestInit])[1].body as string)
    expect(body.history).toHaveLength(6)
    expect(body.history[0]).toEqual({ role: 'user', content: 'question 1' })
    expect(body.history[1]).toEqual({ role: 'assistant', content: 'x'.repeat(HISTORY_CHARS) })
    expect(body.history.at(-1)).toEqual({ role: 'assistant', content: 'answer 3' })
    expect(body).toMatchObject({ message: 'question 4', language: 'hi', speak: false, voice: 'local', screen: 'chat' })
  })

  it('repeat replays the last real answer through /api/tts', async () => {
    const { assistant, player, fetchImpl } = setup([
      sseResponse([{ event: 'done', data: { reply: 'Drink clean water.' } }]),
      sseResponse([
        { event: 'intent', data: { intent: 'repeat', action: { type: 'repeat' }, confidence: 1 } },
        { event: 'done', data: { reply: 'Repeating.' } },
      ]),
      new Response(new Blob(['RIFF'], { type: 'audio/wav' }), { status: 200 }),
    ])
    await assistant.sendText('what should I drink', { ...opts, speak: false })
    await assistant.sendText('repeat that', { ...opts, speak: false })
    const ttsCall = fetchImpl.mock.calls[2] as unknown as [string, RequestInit]
    expect(ttsCall[0]).toBe('http://pc:8790/api/tts')
    expect(JSON.parse(ttsCall[1].body as string)).toEqual({ text: 'Drink clean water.', language: 'hi', voice: 'local' })
    expect(player.calls.slice(-3)).toEqual(['begin', 'blob', 'finish'])
  })

  it('flags a spoken reply whose audio all failed, but not a partly spoken one', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'token', data: { text: 'Rest. Drink water.' } },
        { event: 'sentence', data: { index: 0, text: 'Rest.', audio: '', mime: '', error: 'tts_failed' } },
        { event: 'sentence', data: { index: 1, text: 'Drink water.', audio: '', mime: '', error: 'tts_failed' } },
        { event: 'done', data: { reply: 'Rest. Drink water.' } },
      ]),
      sseResponse([
        { event: 'token', data: { text: 'Rest. Drink water.' } },
        { event: 'sentence', data: { index: 0, text: 'Rest.', audio: 'UklGRg==', mime: 'audio/wav' } },
        { event: 'sentence', data: { index: 1, text: 'Drink water.', audio: '', mime: '', error: 'tts_failed' } },
        { event: 'done', data: { reply: 'Rest. Drink water.' } },
      ]),
    ])
    expect((await assistant.sendText('synthetic question one', opts)).voiceFailed).toBe(true)
    expect((await assistant.sendText('synthetic question two', opts)).voiceFailed).toBeUndefined()
  })

  it('a language switch confirmation is tagged with the new language', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'intent', data: { intent: 'set_language', action: { type: 'set_language', language: 'ta' }, confidence: 0.93 } },
        { event: 'token', data: { text: 'சரி, இனி தமிழில் பேசுவோம்.' } },
        { event: 'done', data: { reply: 'சரி, இனி தமிழில் பேசுவோம்.' } },
      ]),
    ])
    const onAction = vi.fn()
    await assistant.sendText('switch to Tamil', { ...opts, speak: false }, { onAction })
    expect(onAction).toHaveBeenCalledWith({ type: 'set_language', language: 'ta' })
    expect(assistant.messages[1]).toMatchObject({ kind: 'command', language: 'ta' })
  })

  it('cancel() aborts the stream and keeps partial text', async () => {
    let release: () => void = () => {}
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(new TextEncoder().encode('event: token\ndata: {"text":"Partial"}\n\n'))
        release = () => controller.close()
      },
    })
    const fetchImpl = vi.fn(async (_u: string, init: RequestInit) => {
      init.signal?.addEventListener('abort', () => release())
      return new Response(body, { status: 200 })
    })
    const assistant = new Assistant(new Api(() => '', fetchImpl as unknown as typeof fetch), fakePlayer())
    const pending = assistant.sendText('long question', { ...opts, speak: false })
    await new Promise((r) => setTimeout(r, 20))
    assistant.cancel()
    const result = await pending
    expect(result.status).toBe('aborted')
    expect(assistant.messages[1]).toMatchObject({ text: 'Partial', status: 'done' })
    expect(assistant.busy).toBe(false)
  })
})
