import { describe, expect, it, vi } from 'vitest'
import { actionTiming, mapsSearchUrl, parseAction, parseChips, performAction, telUrl, type ActionContext } from './actions'

function context(): ActionContext & Record<string, ReturnType<typeof vi.fn>> {
  return {
    navigate: vi.fn(),
    setLanguage: vi.fn(),
    requestCall: vi.fn(),
    openMaps: vi.fn(),
    openKb: vi.fn(),
    stop: vi.fn(),
    repeat: vi.fn(),
    clear: vi.fn(),
    back: vi.fn(),
  }
}

describe('parseAction', () => {
  it('accepts every action in the contract', () => {
    expect(parseAction({ type: 'navigate', screen: 'schemes' })).toEqual({ type: 'navigate', screen: 'schemes' })
    expect(parseAction({ type: 'call', number: '108' })).toEqual({ type: 'call', number: '108' })
    expect(parseAction({ type: 'open_maps', query: 'government hospital near Mysuru' })).toEqual({ type: 'open_maps', query: 'government hospital near Mysuru' })
    expect(parseAction({ type: 'set_language', language: 'ta' })).toEqual({ type: 'set_language', language: 'ta' })
    expect(parseAction({ type: 'open_kb', id: 'pmjay' })).toEqual({ type: 'open_kb', id: 'pmjay' })
    for (const type of ['stop', 'repeat', 'clear', 'back']) expect(parseAction({ type })).toEqual({ type })
  })

  it('rejects malformed or unsafe actions', () => {
    expect(parseAction(null)).toBeNull()
    expect(parseAction('call 108')).toBeNull()
    expect(parseAction({ type: 'navigate', screen: 'admin' })).toBeNull()
    expect(parseAction({ type: 'call', number: '108;javascript:alert(1)' })).toBeNull()
    expect(parseAction({ type: 'call', number: '' })).toBeNull()
    expect(parseAction({ type: 'set_language', language: 'fr' })).toBeNull()
    expect(parseAction({ type: 'open_kb', id: '../etc/passwd' })).toBeNull()
    expect(parseAction({ type: 'open_maps', query: '   ' })).toBeNull()
    expect(parseAction({ type: 'format_disk' })).toBeNull()
  })

  it('normalises phone numbers with spaces or dashes', () => {
    expect(parseAction({ type: 'call', number: '1800-891 4416' })).toEqual({ type: 'call', number: '18008914416' })
  })
})

describe('parseChips', () => {
  it('keeps labels, drops invalid items and duplicates', () => {
    const chips = parseChips([
      { type: 'call', number: '108', label: 'Call 108' },
      { type: 'call', number: '108', label: 'Call 108 again' },
      { type: 'nope' },
      { type: 'open_maps', query: 'PHC near me', label: 'Find hospital' },
    ])
    expect(chips).toEqual([
      { type: 'call', number: '108', label: 'Call 108' },
      { type: 'open_maps', query: 'PHC near me', label: 'Find hospital' },
    ])
    expect(parseChips('not an array')).toEqual([])
  })
})

describe('performAction', () => {
  it('routes each action to the matching handler', () => {
    const ctx = context()
    performAction({ type: 'navigate', screen: 'hospitals' }, ctx)
    performAction({ type: 'set_language', language: 'kn' }, ctx)
    performAction({ type: 'open_maps', query: 'PHC near Hassan' }, ctx)
    performAction({ type: 'open_kb', id: 'snakebite-first-aid' }, ctx)
    performAction({ type: 'stop' }, ctx)
    performAction({ type: 'repeat' }, ctx)
    performAction({ type: 'clear' }, ctx)
    performAction({ type: 'back' }, ctx)
    expect(ctx.navigate).toHaveBeenCalledWith('hospitals')
    expect(ctx.setLanguage).toHaveBeenCalledWith('kn')
    expect(ctx.openMaps).toHaveBeenCalledWith('PHC near Hassan')
    expect(ctx.openKb).toHaveBeenCalledWith('snakebite-first-aid')
    for (const k of ['stop', 'repeat', 'clear', 'back']) expect(ctx[k]).toHaveBeenCalledTimes(1)
  })

  it('never dials directly: a call only asks for confirmation', () => {
    const ctx = context()
    performAction({ type: 'call', number: '108' }, ctx)
    expect(ctx.requestCall).toHaveBeenCalledWith('108')
    expect(ctx.openMaps).not.toHaveBeenCalled()
  })

  it('defers leaving the app or wiping the chat until speech ends', () => {
    expect(actionTiming({ type: 'open_maps', query: 'x' })).toBe('after_speech')
    expect(actionTiming({ type: 'clear' })).toBe('after_speech')
    expect(actionTiming({ type: 'navigate', screen: 'chat' })).toBe('immediate')
    expect(actionTiming({ type: 'call', number: '108' })).toBe('immediate')
  })
})

describe('external links', () => {
  it('builds Google Maps search and tel: URLs', () => {
    expect(mapsSearchUrl('government hospital near Mysuru')).toBe('https://www.google.com/maps/search/?api=1&query=government%20hospital%20near%20Mysuru')
    expect(telUrl('108')).toBe('tel:108')
    expect(telUrl('+91 14416')).toBe('tel:+9114416')
  })
})
