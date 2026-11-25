import { afterEach, describe, expect, it, vi } from 'vitest'
import { Api } from './api'
import { Assistant } from './assistant'
import { SETTINGS_KEY, USB_SERVER_URL, defaultSettings, loadSettings, normalizeServerUrl, saveSettings } from './settings'
import { fakePlayer, sseResponse } from './testUtils'

afterEach(() => vi.restoreAllMocks())

describe('settings persistence', () => {
  it('uses same-origin in the browser and USB localhost on the phone by default', () => {
    expect(defaultSettings(false)).toMatchObject({
      language: 'en',
      serverUrl: '',
      voice: 'local',
      autoListen: true,
      handsFree: true,
      micReady: false,
      onboarded: false,
    })
    expect(defaultSettings(true).serverUrl).toBe(USB_SERVER_URL)
    expect(loadSettings(true)).toEqual(defaultSettings(true))
  })

  it('round-trips language, server, voice, auto-listen and first-run flag', () => {
    const s = {
      language: 'ta' as const,
      serverUrl: 'http://192.168.1.5:8790',
      voice: 'online' as const,
      autoListen: false,
      handsFree: false,
      micReady: true,
      onboarded: true,
    }
    saveSettings(s)
    expect(loadSettings(true)).toEqual(s)
  })

  it('persists only whitelisted fields', () => {
    const polluted = { ...defaultSettings(false), language: 'hi' as const, messages: ['secret'], transcript: 'secret' }
    saveSettings(polluted as never)
    const stored = JSON.parse(localStorage.getItem(SETTINGS_KEY)!)
    expect(Object.keys(stored).sort()).toEqual(['autoListen', 'handsFree', 'language', 'micReady', 'onboarded', 'serverUrl', 'voice'])
    expect(JSON.stringify(stored)).not.toContain('secret')
  })

  it('repairs invalid or tampered values', () => {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify({ language: 'xx', serverUrl: 'javascript:alert(1)', voice: 'loud', autoListen: 'yes' }))
    expect(loadSettings(true)).toEqual(defaultSettings(true))
    localStorage.setItem(SETTINGS_KEY, '{not json')
    expect(loadSettings(false)).toEqual(defaultSettings(false))
  })

  it('survives blocked storage', () => {
    const broken = {
      getItem: () => {
        throw new Error('blocked')
      },
      setItem: () => {
        throw new Error('blocked')
      },
    }
    expect(loadSettings(false, broken)).toEqual(defaultSettings(false))
    expect(() => saveSettings(defaultSettings(false), broken)).not.toThrow()
  })
})

describe('normalizeServerUrl', () => {
  it.each([
    ['192.168.1.5', 'http://192.168.1.5:8790'],
    ['192.168.1.5:9000', 'http://192.168.1.5:9000'],
    [' http://192.168.1.5:8790/ ', 'http://192.168.1.5:8790'],
    ['http://localhost:8790/api/health', 'http://localhost:8790'],
    ['my-pc.local', 'http://my-pc.local:8790'],
    ['https://demo.example.org', 'https://demo.example.org'],
    ['', ''],
    ['ftp://x', ''],
  ])('%s -> %s', (input, expected) => {
    expect(normalizeServerUrl(input)).toBe(expected)
  })
})

describe('conversation privacy', () => {
  it('never writes conversation text to localStorage or sessionStorage', async () => {
    // Spy on the prototype: assigning a property on a real Storage object would store an item.
    const setLocal = vi.spyOn(Object.getPrototypeOf(localStorage), 'setItem')
    const setSession = vi.spyOn(Object.getPrototypeOf(sessionStorage), 'setItem')
    const secret = 'SYNTHETIC-PRIVATE-QUESTION about my fever'
    const reply = 'SYNTHETIC-PRIVATE-REPLY rest and drink water'
    const fetchImpl = vi.fn(async () =>
      sseResponse([
        { event: 'intent', data: { intent: 'chat', action: null, confidence: 1 } },
        { event: 'token', data: { text: reply } },
        { event: 'done', data: { reply, emergency: false } },
      ]),
    ) as unknown as typeof fetch
    const assistant = new Assistant(new Api(() => '', fetchImpl), fakePlayer())
    saveSettings(defaultSettings(false))
    await assistant.sendText(secret, { language: 'en', voice: 'local', screen: 'chat', speak: false })
    expect(assistant.messages.map((m) => m.text)).toEqual([secret, reply])
    for (const [, value] of [...setLocal.mock.calls, ...setSession.mock.calls]) {
      expect(String(value)).not.toContain('SYNTHETIC-PRIVATE')
    }
    const keys = Array.from({ length: localStorage.length }, (_, i) => localStorage.key(i))
    expect(keys).toEqual([SETTINGS_KEY])
    expect(localStorage.getItem(SETTINGS_KEY)).not.toContain('SYNTHETIC-PRIVATE')
    expect(sessionStorage.length).toBe(0)
  })
})
