import { describe, expect, it } from 'vitest'
import { LANGS, catalog } from '../i18n/catalog'
import { translate } from '../i18n'
import { PICTO_IDS } from '../components/Pictograms'
import { ADVICE_LABEL, KB_PICTOS, MAX_PICTOS, TILES, kbListenText, pictosFor, tileQuestion, topicPicto, type AdvicePicto } from './visual'

// The real knowledge-base files (public content), read only for their ids.
const kbFiles = import.meta.glob('../../../data/kb/{health,schemes}/*.json', { eager: true, import: 'default' }) as Record<string, { id: string; kind?: string }>
const kbIds = Object.values(kbFiles).map((entry) => entry.id)

const SCRIPT: Record<string, RegExp> = {
  hi: /[ऀ-ॿ]/,
  kn: /[ಀ-೿]/,
  ta: /[஀-௿]/,
  te: /[ఀ-౿]/,
}

describe('picture tiles', () => {
  it('has the ten home topics with a pictogram each', () => {
    expect(TILES.map((t) => t.id)).toEqual(['fever', 'cough', 'stomach', 'pain', 'pregnancy', 'child', 'skin', 'bite', 'mind', 'schemes'])
    for (const tile of TILES) expect(PICTO_IDS).toContain(tile.id)
  })

  it.each(LANGS)('%s: every tile has a short label and a natural question', (lang) => {
    const questions = new Set<string>()
    for (const tile of TILES) {
      const label = translate(lang, tile.label)
      const question = tileQuestion(tile.id, lang)!
      expect(label.trim().length, `${lang}.${tile.label}`).toBeGreaterThan(1)
      // 1-2 words (a comma or hyphen joins two words in some languages).
      expect(label.split(/\s+/).length, `${lang}.${tile.label}: ${label}`).toBeLessThanOrEqual(3)
      expect(question.length, `${lang}.${tile.question}`).toBeGreaterThan(8)
      expect(question).toMatch(/\?$/)
      if (lang !== 'en') {
        expect(SCRIPT[lang].test(question), `${lang}.${tile.question} is in its own script`).toBe(true)
        expect(question).not.toBe(translate('en', tile.question))
      }
      questions.add(question)
    }
    expect(questions.size).toBe(TILES.length)
  })

  it('maps a tile to the question in the current language', () => {
    expect(tileQuestion('fever', 'hi')).toBe('मुझे बुखार है, क्या करूँ?')
    expect(tileQuestion('fever', 'en')).toBe('I have a fever. What should I do?')
    expect(tileQuestion('bite', 'te')).toBe(catalog.te.qBite)
    expect(tileQuestion('schemes', 'kn')).toBe(catalog.kn.qSchemes)
    expect(tileQuestion('fluids', 'ta')).toBeNull()
  })
})

describe('knowledge-base id -> advice pictograms', () => {
  it('reads the real knowledge-base ids', () => {
    expect(kbIds.length).toBeGreaterThanOrEqual(58)
    expect(kbIds).toContain('fever')
    expect(kbIds).toContain('ayushman-bharat-pm-jay')
  })

  it('covers every knowledge-base entry with 1-3 known pictograms', () => {
    const advice = Object.keys(ADVICE_LABEL)
    for (const id of kbIds) {
      const list = KB_PICTOS[id]
      expect(list, `no pictograms for ${id}`).toBeDefined()
      expect(list.length).toBeGreaterThanOrEqual(1)
      expect(list.length).toBeLessThanOrEqual(3)
      for (const p of list) expect(advice).toContain(p)
      expect(new Set(list).size).toBe(list.length)
    }
    // No stale ids in the table.
    for (const id of Object.keys(KB_PICTOS)) expect(kbIds).toContain(id)
  })

  it('gives every advice pictogram a drawing and a label in all languages', () => {
    for (const [id, key] of Object.entries(ADVICE_LABEL)) {
      expect(PICTO_IDS).toContain(id as AdvicePicto)
      for (const lang of LANGS) expect(catalog[lang][key].trim()).not.toBe('')
    }
    for (const lang of LANGS) expect(catalog[lang].pictoHospitalNow.trim()).not.toBe('')
  })

  it('merges sources in order, removes duplicates and caps the row', () => {
    expect(pictosFor([{ id: 'fever' }], false).map((c) => c.id)).toEqual(['fluids', 'rest', 'doctor'])
    expect(pictosFor([{ id: 'diarrhoea-ors-zinc' }, { id: 'dehydration' }], false).map((c) => c.id)).toEqual(['fluids', 'wash', 'doctor', 'rest'])
    expect(pictosFor([{ id: 'dengue' }, { id: 'malaria' }, { id: 'typhoid' }], false)).toHaveLength(MAX_PICTOS)
    expect(pictosFor([{ id: 'ayushman-bharat-pm-jay' }], false).map((c) => c.id)).toEqual(['card', 'hospital'])
  })

  it('shows nothing for unknown ids or no sources', () => {
    expect(pictosFor([], false)).toEqual([])
    expect(pictosFor([{ id: 'not-a-real-entry' }, { id: '' }], false)).toEqual([])
  })

  it('puts a red "go to the hospital now" first for emergencies and leaves the ambulance to the banner', () => {
    const chips = pictosFor([{ id: 'snakebite-first-aid' }], true)
    expect(chips[0]).toEqual({ id: 'hospital', label: 'pictoHospitalNow', urgent: true })
    expect(chips.map((c) => c.id)).not.toContain('ambulance')
    expect(chips.filter((c) => c.id === 'hospital')).toHaveLength(1)
    // An emergency with no known source still shows the hospital picture.
    expect(pictosFor([], true).map((c) => c.id)).toEqual(['hospital'])
    // Outside an emergency the ambulance chip is shown in red.
    expect(pictosFor([{ id: 'heart-attack-stroke-signs' }], false)[0]).toMatchObject({ id: 'ambulance', urgent: true })
  })

  it('gives every knowledge-base card a topic picture', () => {
    for (const entry of Object.values(kbFiles)) {
      const kind = entry.kind === 'scheme' ? 'scheme' : 'health'
      expect(PICTO_IDS).toContain(topicPicto(entry.id, kind))
    }
    expect(topicPicto('snakebite-first-aid', 'health')).toBe('bite')
    expect(topicPicto('unknown', 'scheme')).toBe('card')
  })
})

describe('kbListenText', () => {
  it('reads the title, summary, danger signs and sections within the limit', () => {
    const text = kbListenText({
      title: 'Synthetic topic',
      summary: 'A short summary',
      red_flags: ['Sign one', 'Sign two'],
      sections: [
        { heading: 'What to do', text: 'Step one.' },
        { heading: 'What to do', text: 'Step two.' },
        { heading: 'More', text: 'x'.repeat(500) },
      ],
    }, 120)
    expect(text).toBe('Synthetic topic. A short summary. Sign one. Sign two. What to do. Step one. Step two. More.')
    expect(text.length).toBeLessThanOrEqual(120)
  })
})

describe('tile topics', () => {
  it('every tile topic is a real knowledge-base entry with pictures', () => {
    for (const tile of TILES) {
      if (!tile.topic) continue
      expect(kbIds, tile.id).toContain(tile.topic)
      expect(KB_PICTOS[tile.topic]?.length, tile.id).toBeGreaterThan(0)
    }
  })

  it('the topic comes first, then the sources, without repeats', () => {
    expect(pictosFor([{ id: 'typhoid' }], false, 'fever').map((c) => c.id)).toEqual(['fluids', 'rest', 'doctor', 'wash'])
    expect(pictosFor([{ id: 'fever' }], false, 'fever').map((c) => c.id)).toEqual(['fluids', 'rest', 'doctor'])
    expect(pictosFor([], false, 'unknown-entry')).toEqual([])
  })

  it('an emergency still starts with the urgent hospital picture', () => {
    const chips = pictosFor([{ id: 'heart-attack-stroke-signs' }], true, 'fever')
    expect(chips[0]).toMatchObject({ id: 'hospital', urgent: true })
    expect(chips.map((c) => c.id)).not.toContain('ambulance')
  })
})
