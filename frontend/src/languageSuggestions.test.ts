import { describe, expect, it } from 'vitest'
import { packs } from './i18n'
import { initialLanguage, languageCandidates, languageSuggestions, regionProfiles } from './languageSuggestions'
import type { CandidateLanguage } from './languageSuggestions'

describe('regional suggestions (future enabled sets are synthetic configurations)', () => {
  it('suggests only admitted languages without enabling planned Tamil or Telugu', () => {
    expect(languageSuggestions({ selected: 'en', regionId: 'IN-KA-BENGALURU' })).toEqual(['en', 'kn', 'hi'])
    expect(Object.keys(packs)).toEqual(['en', 'hi-en', 'kn', 'hi'])
  })

  it('uses the requested five positions when all five languages are available', () => {
    expect(languageSuggestions({ selected: 'kn', regionId: 'IN-KA-BENGALURU', enabled: ['en', 'kn', 'ta', 'te', 'hi'] }))
      .toEqual(['ta', 'en', 'kn', 'te', 'hi'])
  })

  it('retains a migrant language selection among five without changing the input', () => {
    const options = { selected: 'bn', regionId: 'IN-KA', enabled: ['en', 'kn', 'te', 'ta', 'hi', 'bn'] } as const
    expect(languageSuggestions(options)).toEqual(['ta', 'en', 'kn', 'te', 'bn'])
    expect(options.selected).toBe('bn')
    expect(options.enabled).toHaveLength(6)
  })

  it.each([undefined, null, 'IN-UP', 'unknown', '__proto__'])('uses enabled choices for unauthored region %s', regionId => {
    expect(languageSuggestions({ selected: 'hi-en', regionId })).toEqual(['kn', 'en', 'hi'])
  })

  it('filters unavailable candidates before arranging the remaining buttons', () => {
    expect(languageSuggestions({ selected: 'kn', regionId: 'IN-KA', enabled: ['en', 'kn', 'ta'] }))
      .toEqual(['en', 'kn', 'ta'])
    expect(languageSuggestions({ selected: 'kn', enabled: ['kn'] })).toEqual(['kn'])
  })

  it('deduplicates configured choices and rejects empty or stale capability state', () => {
    expect(languageSuggestions({ selected: 'en', enabled: ['en', 'en', 'hi-en'] })).toEqual(['en'])
    expect(() => languageSuggestions({ selected: 'en', enabled: [] })).toThrow('no_enabled_languages')
    expect(() => languageSuggestions({ selected: 'ta' })).toThrow('selected_language_not_enabled')
  })

  it('has no duplicates, unavailable choices or missing selection for every candidate and prefix size', () => {
    const all = languageCandidates.map(candidate => candidate.id)
    for (let count = 1; count <= all.length; count++) {
      const enabled = all.slice(0, count)
      for (const selected of enabled) {
        for (const regionId of [undefined, ...regionProfiles.map(profile => profile.id)]) {
          const result = languageSuggestions({ selected, regionId, enabled })
          expect(result).toHaveLength(Math.min(5, enabled.filter(id=>id!=='hi-en').length))
          expect(new Set(result).size).toBe(result.length)
          if(selected!=='hi-en') expect(result).toContain(selected)
          expect(result).not.toContain('hi-en')
          expect(result.every(id => enabled.includes(id))).toBe(true)
        }
      }
    }
  })
})

describe('initial language preference', () => {
  it('honours an explicit choice ahead of browser hints', () => {
    expect(initialLanguage({ explicitChoice: 'hi-en', browserLanguages: ['en-IN'] })).toBe('hi-en')
  })

  it('falls back safely when a saved choice is unsupported or malformed', () => {
    for (const explicitChoice of ['ta', '__proto__', {}, null, 1]) {
      expect(initialLanguage({ explicitChoice, browserLanguages: ['hi-IN'] })).toBe('hi')
    }
  })

  it('does not treat Hindi as Roman Hinglish', () => {
    expect(initialLanguage({ browserLanguages: ['hi-IN'] })).toBe('hi')
    expect(initialLanguage({ browserLanguages: ['hi-IN'], enabled: ['en', 'hi-en', 'hi'] })).toBe('hi')
    expect(initialLanguage({ browserLanguages: ['hi-Latn-IN'] })).toBe('hi-en')
  })

  it('respects browser priority and declines unsupported scripts', () => {
    const enabled: CandidateLanguage[] = ['en', 'kn', 'pa']
    expect(initialLanguage({ browserLanguages: ['kn-IN', 'en-IN'], enabled })).toBe('kn')
    expect(initialLanguage({ browserLanguages: ['pa-Arab-PK', 'kn-IN'], enabled })).toBe('kn')
    expect(initialLanguage({ browserLanguages: ['pa-Guru-IN'], enabled })).toBe('pa')
    expect(initialLanguage({ browserLanguages: ['en-Cyrl'], enabled })).toBe('en') // default, not a script match
  })

  it('handles invalid hints and a configured default set without English', () => {
    expect(initialLanguage({ browserLanguages: ['', 'bad_tag', 'not a locale', 'EN-in'] })).toBe('en')
    expect(initialLanguage({ enabled: ['kn'] })).toBe('kn')
  })
})
