// Synthetic UI tests for the picture-first features (no server, no audio).
import { describe, expect, it, vi } from 'vitest'
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { AppContext, type AppValue } from '../appContext'
import { I18nProvider, translate, type Lang } from '../i18n'
import { LONG_PRESS_MS } from '../lib/useLongPress'
import { clipCache } from '../lib/clipCache'
import { AnswerPictos, EmergencyBanner } from './AnswerVisuals'
import { PictureTiles, TilesButton, TilesSheet } from './PictureHome'
import { LanguageButtons } from './Sheets'
import { BottomNav } from './Chrome'
import { welcomeFor } from './FirstRun'

function fakeApp(lang: Lang) {
  const app = {
    api: { tts: vi.fn(async () => new Blob(['synthetic-audio'], { type: 'audio/wav' })) },
    player: {
      unlock: vi.fn(),
      stop: vi.fn(),
      epoch: 0,
      playClip: vi.fn(),
      subscribe: () => () => {},
      isPlaying: false,
      isActive: false,
    },
    live: { active: false, pause: vi.fn() },
    settings: { voice: 'local', language: lang },
    showToast: vi.fn(),
    actions: { requestCall: vi.fn() },
    sendText: vi.fn(),
    openTiles: vi.fn(),
    screen: 'chat',
    kbDetail: null,
  }
  return app
}

function renderWith(lang: Lang, ui: ReactNode) {
  const app = fakeApp(lang)
  render(
    <I18nProvider lang={lang}>
      <AppContext.Provider value={app as unknown as AppValue}>{ui}</AppContext.Provider>
    </I18nProvider>,
  )
  return app
}

describe('picture tiles', () => {
  it('a tap sends the question in the app language and asks for a spoken answer', () => {
    const app = renderWith('hi', <PictureTiles />)
    fireEvent.click(screen.getByRole('button', { name: translate('hi', 'tileFever') }))
    expect(app.sendText).toHaveBeenCalledWith('मुझे बुखार है, क्या करूँ?', { speak: true, picture: 'fever', topic: 'fever' })
  })

  it('a tile without one clear knowledge-base entry sends no topic', () => {
    const app = renderWith('en', <PictureTiles />)
    fireEvent.click(screen.getByRole('button', { name: translate('en', 'tileBite') }))
    expect(app.sendText).toHaveBeenCalledWith(translate('en', 'qBite'), { speak: true, picture: 'bite' })
  })

  it.each(['en', 'kn', 'ta', 'te'] as const)('%s: all ten tiles are shown with their labels', (lang) => {
    renderWith(lang, <PictureTiles />)
    expect(screen.getByText(translate(lang, 'tilesTitle'))).toBeInTheDocument()
    for (const key of ['tileFever', 'tileSchemes', 'tileBite', 'tileMind'] as const) {
      expect(screen.getByRole('button', { name: translate(lang, key) })).toBeInTheDocument()
    }
  })

  it('press-and-hold speaks the tile name instead of asking', async () => {
    vi.useFakeTimers()
    clipCache.clear()
    try {
      const app = renderWith('ta', <PictureTiles />)
      const tile = screen.getByRole('button', { name: translate('ta', 'tileCough') })
      fireEvent.pointerDown(tile, { pointerType: 'touch', clientX: 5, clientY: 5 })
      await act(async () => {
        vi.advanceTimersByTime(LONG_PRESS_MS)
      })
      fireEvent.pointerUp(tile)
      fireEvent.click(tile)
      expect(app.sendText).not.toHaveBeenCalled()
      expect(app.api.tts).toHaveBeenCalledWith(translate('ta', 'tileCough'), 'ta', 'local')
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('answer pictograms', () => {
  it('shows advice pictures for the sources and speaks a label on tap', async () => {
    clipCache.clear()
    const app = renderWith('en', <AnswerPictos sources={[{ id: 'diarrhoea-ors-zinc' }]} emergency={false} language="en" />)
    const buttons = screen.getAllByRole('button')
    expect(buttons.map((b) => b.textContent)).toEqual(['Drink water and ORS', 'Wash with clean water', 'See a doctor at the health centre'])
    fireEvent.click(buttons[0])
    await waitFor(() => expect(app.player.playClip).toHaveBeenCalled())
    expect(app.api.tts).toHaveBeenCalledWith('Drink water and ORS', 'en', 'local')
  })

  it('puts the tapped topic first so the pictures match the question', () => {
    // A fever question whose search also used the typhoid and malaria entries.
    renderWith('en', <AnswerPictos sources={[{ id: 'typhoid' }, { id: 'malaria' }]} emergency={false} language="en" topic="fever" />)
    expect(screen.getAllByRole('button').map((b) => b.textContent)).toEqual([
      'Drink water and ORS',
      'Take rest',
      'See a doctor at the health centre',
      'Wash with clean water',
    ])
  })

  it("follows the answer's language when it differs from the app's", async () => {
    clipCache.clear()
    // App in English, question asked (and answered) in Hindi.
    const app = renderWith('en', <AnswerPictos sources={[{ id: 'fever' }]} emergency={false} language="hi" />)
    const first = screen.getAllByRole('button')[0]
    expect(first).toHaveTextContent(translate('hi', 'pictoFluids'))
    fireEvent.click(first)
    await waitFor(() => expect(app.api.tts).toHaveBeenCalledWith(translate('hi', 'pictoFluids'), 'hi', 'local'))
  })

  it('shows nothing for an answer without known sources', () => {
    const { container } = render(
      <I18nProvider lang="en">
        <AppContext.Provider value={fakeApp('en') as unknown as AppValue}>
          <AnswerPictos sources={[{ id: 'unknown-entry' }]} emergency={false} language="en" />
        </AppContext.Provider>
      </I18nProvider>,
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('marks the hospital picture urgent for emergencies', () => {
    renderWith('hi', <AnswerPictos sources={[{ id: 'snakebite-first-aid' }]} emergency language="hi" />)
    const first = screen.getAllByRole('button')[0]
    expect(first).toHaveClass('urgent')
    expect(first).toHaveTextContent(translate('hi', 'pictoHospitalNow'))
  })
})

describe('emergency banner', () => {
  it('shows a big Call 108 button that still asks before dialling', () => {
    const app = renderWith('kn', <EmergencyBanner />)
    expect(screen.getByRole('alert')).toHaveTextContent(translate('kn', 'emergencyBanner'))
    fireEvent.click(screen.getByRole('button', { name: translate('kn', 'emCall108') }))
    expect(app.actions.requestCall).toHaveBeenCalledWith('108')
  })

  it("uses the answer's language when given", () => {
    renderWith('en', <EmergencyBanner language="ta" />)
    expect(screen.getByRole('alert')).toHaveTextContent(translate('ta', 'emergencyBanner'))
    expect(screen.getByRole('button', { name: translate('ta', 'emCall108') })).toBeInTheDocument()
  })

  it('tapping the banner reads it aloud', async () => {
    clipCache.clear()
    const app = renderWith('te', <EmergencyBanner />)
    fireEvent.click(screen.getByRole('button', { name: new RegExp(translate('te', 'emergencyBanner').slice(0, 10)) }))
    await waitFor(() => expect(app.api.tts).toHaveBeenCalledWith(translate('te', 'emergencyBanner'), 'te', 'local'))
  })
})

describe('bottom navigation', () => {
  it('uses large icons and speaks a label on press-and-hold without navigating', async () => {
    vi.useFakeTimers()
    clipCache.clear()
    try {
      const onSelect = vi.fn()
      const app = renderWith('en', <BottomNav screen="chat" onSelect={onSelect} />)
      const schemes = screen.getByRole('button', { name: 'Schemes' })
      expect(Number(schemes.querySelector('svg')?.getAttribute('width'))).toBeGreaterThanOrEqual(28)
      fireEvent.pointerDown(schemes, { pointerType: 'touch', clientX: 1, clientY: 1 })
      await act(async () => {
        vi.advanceTimersByTime(LONG_PRESS_MS)
      })
      fireEvent.pointerUp(schemes)
      fireEvent.click(schemes)
      expect(onSelect).not.toHaveBeenCalled()
      expect(app.api.tts).toHaveBeenCalledWith('Schemes', 'en', 'local')
      fireEvent.pointerDown(schemes, { pointerType: 'touch', clientX: 1, clientY: 1 })
      fireEvent.pointerUp(schemes)
      fireEvent.click(schemes)
      expect(onSelect).toHaveBeenCalledWith('schemes')
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('pictures during a conversation', () => {
  it('the Pictures button opens the tiles sheet and speaks its name on press-and-hold', async () => {
    vi.useFakeTimers()
    clipCache.clear()
    try {
      const app = renderWith('ta', <TilesButton />)
      const button = screen.getByRole('button', { name: translate('ta', 'tilesButton') })
      expect(button.querySelectorAll('svg.picto')).toHaveLength(4)
      fireEvent.click(button)
      expect(app.openTiles).toHaveBeenCalledTimes(1)
      fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 2, clientY: 2 })
      await act(async () => {
        vi.advanceTimersByTime(LONG_PRESS_MS)
      })
      fireEvent.pointerUp(button)
      fireEvent.click(button)
      expect(app.openTiles).toHaveBeenCalledTimes(1)
      expect(app.api.tts).toHaveBeenCalledWith(translate('ta', 'tilesButton'), 'ta', 'local')
    } finally {
      vi.useRealTimers()
    }
  })

  it('a tile in the sheet closes the sheet and asks the question aloud', () => {
    const onClose = vi.fn()
    const app = renderWith('kn', <TilesSheet onClose={onClose} />)
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: translate('kn', 'tileCough') }))
    expect(onClose).toHaveBeenCalled()
    expect(app.sendText).toHaveBeenCalledWith(translate('kn', 'qCough'), { speak: true, picture: 'cough', topic: 'common-cold-cough-flu' })
  })
})

describe('language buttons', () => {
  it('press-and-hold says the language name in that language; a tap still picks it', async () => {
    vi.useFakeTimers()
    clipCache.clear()
    try {
      const onPick = vi.fn()
      const app = renderWith('en', <LanguageButtons onPick={onPick} />)
      const telugu = screen.getByRole('radio', { name: 'తెలుగు' })
      fireEvent.pointerDown(telugu, { pointerType: 'touch', clientX: 3, clientY: 3 })
      await act(async () => {
        vi.advanceTimersByTime(LONG_PRESS_MS)
      })
      fireEvent.pointerUp(telugu)
      fireEvent.click(telugu)
      expect(onPick).not.toHaveBeenCalled()
      expect(app.api.tts).toHaveBeenCalledWith('తెలుగు', 'te', 'local')
      fireEvent.click(telugu)
      expect(onPick).toHaveBeenCalledWith('te')
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('spoken onboarding', () => {
  it('welcomes in the chosen language, starting with its name', () => {
    expect(welcomeFor('en')).toBe('English. Namaste, I am SeSha. Tap the big button or say SeSha and tell me your problem.')
    expect(welcomeFor('hi').startsWith('हिन्दी. ')).toBe(true)
    expect(welcomeFor('hi')).toContain('सेशा')
    expect(welcomeFor('ta')).toContain('சேஷா')
  })
})
