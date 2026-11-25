// Hands-free turns and reply-language handling in the conversation engine,
// against synthetic SSE fixtures (docs/ai/API_CONTRACT.md: wake, auto_language).
import { describe, expect, it, vi } from 'vitest'
import { Api } from './api'
import { Assistant } from './assistant'
import { LiveController, type LiveDeps } from './live'
import type { UtteranceResult } from './recorder'
import { fakePlayer, sseResponse } from './testUtils'
import { stripWakeWord } from './wakeword'

const opts = { language: 'en' as const, voice: 'local' as const, screen: 'chat' as const, speak: true }
const clip = () => new Blob(['synthetic-wav'], { type: 'audio/wav' })

function setup(responses: Response[]) {
  const queue = [...responses]
  const fetchImpl = vi.fn(async () => queue.shift() ?? new Response('', { status: 500 }))
  const player = fakePlayer()
  const assistant = new Assistant(new Api(() => 'http://pc:8790', fetchImpl as unknown as typeof fetch), player)
  return { assistant, player, fetchImpl }
}

describe('hands-free turns (wake=true)', () => {
  it('wake:false leaves no message, plays nothing and reports not_woken', async () => {
    const { assistant, player, fetchImpl } = setup([
      sseResponse([
        { event: 'transcript', data: { text: '', wake: false, language: 'en', no_speech: false } },
        { event: 'done', data: { reply: '', wake: false } },
      ]),
    ])
    const onWake = vi.fn()
    const result = await assistant.sendVoice(clip(), opts, { wake: true, onWake })
    expect(result.status).toBe('not_woken')
    expect(onWake).not.toHaveBeenCalled()
    expect(assistant.messages).toEqual([])
    expect(assistant.busy).toBe(false)
    expect(player.calls).not.toContain('begin')
    const form = (fetchImpl.mock.calls[0] as unknown as [string, RequestInit])[1].body as FormData
    expect(form.get('wake')).toBe('true')
    expect(form.get('auto_language')).toBe('true')
  })

  it('wake:true with nothing after it plays the prompt and asks the app to listen', async () => {
    const { assistant, player } = setup([
      sseResponse([
        { event: 'transcript', data: { text: '', wake: true, language: 'hi', selected_language: 'en' } },
        { event: 'intent', data: { intent: 'wake', action: null, confidence: 1 } },
        { event: 'sentence', data: { index: 0, text: 'हाँ जी, बोलिए।', audio: 'UklGRg==', mime: 'audio/wav' } },
        { event: 'done', data: { wake: true, awaiting_question: true } },
      ]),
    ])
    const onWake = vi.fn()
    const result = await assistant.sendVoice(clip(), opts, { wake: true, onWake })
    expect(onWake).toHaveBeenCalledWith(true)
    expect(result).toMatchObject({ status: 'ok', awaitingQuestion: true })
    expect(assistant.messages).toEqual([]) // the prompt is spoken, not added to the chat
    expect(player.calls).toEqual(['stop', 'begin', 'sentence:0', 'finish'])
  })

  it('wake:true with a question shows the question and streams the answer in the question language', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'transcript', data: { text: 'मुझे दो दिन से बुखार है', wake: true, language: 'hi', selected_language: 'en' } },
        { event: 'intent', data: { intent: 'chat', action: null, confidence: 0.9 } },
        { event: 'token', data: { text: 'आराम करें और पानी पिएँ।' } },
        { event: 'sentence', data: { index: 0, text: 'आराम करें और पानी पिएँ।', audio: 'UklGRg==', mime: 'audio/wav' } },
        { event: 'done', data: { reply: 'आराम करें और पानी पिएँ।', language: 'hi' } },
      ]),
    ])
    const onWake = vi.fn()
    const result = await assistant.sendVoice(clip(), opts, { wake: true, onWake })
    expect(onWake).toHaveBeenCalledWith(false)
    expect(result).toMatchObject({ status: 'ok', language: 'hi', transcript: 'मुझे दो दिन से बुखार है' })
    const [user, reply] = assistant.messages
    expect(user).toMatchObject({ role: 'user', text: 'मुझे दो दिन से बुखार है', language: 'hi', viaVoice: true })
    expect(reply).toMatchObject({ role: 'assistant', text: 'आराम करें और पानी पिएँ।', language: 'hi', status: 'done' })
  })

  it('falls back to a local wake-word check when the server does not report `wake`', async () => {
    const { assistant } = setup([
      sseResponse([{ event: 'transcript', data: { text: 'the neighbours are talking', language: 'en' } }]),
      sseResponse([
        { event: 'transcript', data: { text: 'SeSha, mujhe bukhar hai', language: 'hi' } },
        { event: 'token', data: { text: 'Aaram karein.' } },
        { event: 'done', data: { reply: 'Aaram karein.' } },
      ]),
    ])
    expect((await assistant.sendVoice(clip(), opts, { wake: true })).status).toBe('not_woken')
    expect(assistant.messages).toEqual([])
    const r = await assistant.sendVoice(clip(), opts, { wake: true })
    expect(r.status).toBe('ok')
    expect(assistant.messages[0].text).toBe('mujhe bukhar hai')
  })

  it('an abort signal cancels a hands-free check', async () => {
    let release: () => void = () => {}
    const body = new ReadableStream<Uint8Array>({ start: (c) => (release = () => c.close()) })
    const fetchImpl = vi.fn(async (_u: string, init: RequestInit) => {
      init.signal?.addEventListener('abort', () => release())
      return new Response(body, { status: 200 })
    })
    const assistant = new Assistant(new Api(() => '', fetchImpl as unknown as typeof fetch), fakePlayer())
    const abort = new AbortController()
    const pending = assistant.sendVoice(clip(), opts, { wake: true, signal: abort.signal })
    await new Promise((r) => setTimeout(r, 10))
    abort.abort()
    expect((await pending).status).toBe('aborted')
    expect(assistant.messages).toEqual([])
  })
})

describe('reply language follows the question', () => {
  it('sends auto_language on typed questions and tags the answer with done.language', async () => {
    const { assistant, fetchImpl } = setup([
      sseResponse([
        { event: 'token', data: { text: 'बुखार में आराम करें।' } },
        { event: 'done', data: { reply: 'बुखार में आराम करें।', language: 'hi' } },
      ]),
    ])
    const result = await assistant.sendText('mujhe bukhar hai', { ...opts, speak: false })
    const body = JSON.parse((fetchImpl.mock.calls[0] as unknown as [string, RequestInit])[1].body as string)
    expect(body).toMatchObject({ auto_language: true, language: 'en' })
    expect(Object.keys(body)).not.toContain('autoLanguage')
    expect(result.language).toBe('hi')
    expect(assistant.messages[1].language).toBe('hi')
  })

  it('uses transcript.language for a spoken question', async () => {
    const { assistant } = setup([
      sseResponse([
        { event: 'transcript', data: { text: 'ನನಗೆ ಜ್ವರ ಇದೆ', language: 'kn', selected_language: 'en' } },
        { event: 'token', data: { text: 'ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ.' } },
        { event: 'done', data: { reply: 'ವಿಶ್ರಾಂತಿ ಪಡೆಯಿರಿ.' } },
      ]),
    ])
    await assistant.sendVoice(clip(), opts)
    expect(assistant.messages.map((m) => m.language)).toEqual(['kn', 'kn'])
  })

  it('Listen/Repeat replays an answer with its own language, not the app language', async () => {
    const { assistant, fetchImpl } = setup([
      sseResponse([{ event: 'done', data: { reply: 'आराम करें।', language: 'hi' } }]),
      sseResponse([
        { event: 'intent', data: { intent: 'repeat', action: { type: 'repeat' }, confidence: 1 } },
        { event: 'done', data: { reply: 'Repeating.', language: 'en' } },
      ]),
      new Response(new Blob(['RIFF'], { type: 'audio/wav' }), { status: 200 }),
      new Response(new Blob(['RIFF'], { type: 'audio/wav' }), { status: 200 }),
    ])
    await assistant.sendText('mujhe bukhar hai', { ...opts, speak: false })
    await assistant.sendText('repeat', { ...opts, speak: false })
    const repeatCall = fetchImpl.mock.calls[2] as unknown as [string, RequestInit]
    expect(repeatCall[0]).toBe('http://pc:8790/api/tts')
    expect(JSON.parse(repeatCall[1].body as string)).toMatchObject({ text: 'आराम करें।', language: 'hi' })
    // The Listen button passes message.language to speakText.
    const answer = assistant.lastAnswer()!
    expect(answer.language).toBe('hi')
    await assistant.speakText(answer.text, answer.language, 'local')
    const listenCall = fetchImpl.mock.calls[3] as unknown as [string, RequestInit]
    expect(JSON.parse(listenCall[1].body as string)).toEqual({ text: 'आराम करें।', language: 'hi', voice: 'local' })
  })
})

describe('wake word fallback check', () => {
  it.each([
    ['SeSha, mujhe do dino se bukhar hai', 'mujhe do dino se bukhar hai'],
    ['Hey Shesha what is PMJAY?', 'what is PMJAY?'],
    ['sesha', ''],
    ['सेशा, मुझे बुखार है', 'मुझे बुखार है'],
    ['ಸೇಶಾ ನನಗೆ ಜ್ವರ', 'ನನಗೆ ಜ್ವರ'],
    ['சேஷா, காய்ச்சல்', 'காய்ச்சல்'],
    ['శేషా జ్వరం', 'జ్వరం'],
  ])('%s', (input, rest) => {
    expect(stripWakeWord(input)).toBe(rest)
  })

  it.each(['the weather is nice', 'Seshadri called', 'I said sesha yesterday'])('ignores "%s"', (input) => {
    expect(stripWakeWord(input)).toBeNull()
  })
})

describe('live mode after the wake word', () => {
  function harness(endOnSilence: boolean) {
    const results: UtteranceResult[] = [{ kind: 'no_speech' }, { kind: 'no_speech' }]
    const recorder = {
      record: vi.fn(async () => results.shift() ?? { kind: 'cancelled' as const }),
      finish: vi.fn(),
      cancel: vi.fn(),
    }
    const player = { stop: vi.fn(), whenIdle: vi.fn(() => Promise.resolve()), subscribe: vi.fn(() => () => {}), isPlaying: false }
    const onEnd = vi.fn()
    const deps: LiveDeps = {
      recorder,
      assistant: { sendVoice: vi.fn(), cancel: vi.fn() },
      player,
      options: () => ({ language: 'en', voice: 'local', screen: 'chat', speak: true, autoListen: false }),
      onAction: vi.fn(),
      onAfterSpeech: vi.fn(),
      endOnSilence: () => endOnSilence,
      onEnd,
    }
    return { live: new LiveController(deps), recorder, onEnd, player }
  }

  it('adopts the streaming wake turn, waits for the reply, then listens even with auto-listen off', async () => {
    const h = harness(true)
    let finish: () => void = () => {}
    const turn = new Promise<{ status: 'ok'; afterSpeech: [] }>((r) => (finish = () => r({ status: 'ok', afterSpeech: [] })))
    h.live.adoptTurn(turn)
    expect(h.live.active).toBe(true)
    expect(h.live.state.phase).toBe('thinking')
    expect(h.recorder.record).not.toHaveBeenCalled() // never records while the answer plays
    finish()
    await new Promise((r) => setTimeout(r, 0))
    expect(h.recorder.record).toHaveBeenCalled()
  })

  it('two silent turns close live mode so the app returns to waiting for "SeSha"', async () => {
    const h = harness(true)
    h.live.adoptTurn(Promise.resolve({ status: 'ok', afterSpeech: [] }))
    await new Promise((r) => setTimeout(r, 0))
    await new Promise((r) => setTimeout(r, 0))
    expect(h.live.state.phase).toBe('off')
    expect(h.onEnd).toHaveBeenCalledWith('silence')
  })

  it('without hands-free, two silent turns rest on the idle screen as before', async () => {
    const h = harness(false)
    h.live.start()
    await new Promise((r) => setTimeout(r, 0))
    expect(h.live.state).toEqual({ phase: 'idle', notice: 'liveStopped' })
    expect(h.onEnd).not.toHaveBeenCalled()
  })
})
