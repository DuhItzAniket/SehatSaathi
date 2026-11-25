import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Building, Cross, LoaderCircle, MapPin, Mic, Pill, Search, Square, X } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n } from '../i18n'
import { ApiError } from '../lib/api'
import type { ErrorKey } from '../lib/types'
import { useHoldToSay } from './ReadAloud'

export function mapsQuery(kind: 'hospital' | 'phc' | 'pharmacy', place: string): string {
  const where = place.trim() ? `near ${place.trim()}` : 'near me'
  switch (kind) {
    case 'hospital':
      return `government hospital ${where}`
    case 'phc':
      return `primary health centre ${where}`
    case 'pharmacy':
      return `Jan Aushadhi Kendra ${where}`
  }
}

function BigOption({ label, tone, onClick, children }: { label: string; tone: string; onClick: () => void; children: ReactNode }) {
  const hold = useHoldToSay(label)
  return (
    <button type="button" className={`big-option tone-${tone}`} onClick={onClick} {...hold}>
      {children}
    </button>
  )
}

export function HospitalsScreen() {
  const { t, lang } = useI18n()
  const { actions, recorder, api, live, player } = useApp()
  const [place, setPlace] = useState('')
  const [draft, setDraft] = useState('')
  const [voice, setVoice] = useState<'idle' | 'listening' | 'working'>('idle')
  const [error, setError] = useState<ErrorKey | null>(null)
  const levelRef = useRef<HTMLSpanElement>(null)
  // The recorder is shared with live voice mode: on leaving this screen, only
  // cancel a place recording this screen started, never a live-mode recording.
  const ownsRecording = useRef(false)

  useEffect(
    () => () => {
      if (ownsRecording.current) recorder.cancel()
    },
    [recorder],
  )

  const listenForPlace = async () => {
    if (voice === 'listening') {
      recorder.finish()
      return
    }
    if (voice !== 'idle') return
    player.unlock()
    if (live.active) live.end()
    player.stop()
    setError(null)
    setVoice('listening')
    ownsRecording.current = true
    const result = await recorder.record({
      vad: { noSpeechMs: 7000, maxMs: 12000, silenceMs: 1100 },
      onLevel: (l) => levelRef.current?.style.setProperty('--lvl', l.toFixed(3)),
    })
    ownsRecording.current = false
    if (result.kind !== 'speech') {
      setVoice('idle')
      if (result.kind === 'error') setError(result.key)
      if (result.kind === 'no_speech') setError(null)
      return
    }
    setVoice('working')
    try {
      const r = await api.asr(result.blob, lang)
      const text = r.text.trim().replace(/[.,!?।]+$/u, '')
      if (text && !r.no_speech) {
        setPlace(text)
        setDraft(text)
      }
    } catch (e) {
      setError(e instanceof ApiError ? e.key : 'errGeneric')
    } finally {
      setVoice('idle')
    }
  }

  const options = [
    { kind: 'hospital' as const, label: t('govtHospital'), hint: null, Icon: Building, tone: 'indigo' },
    { kind: 'phc' as const, label: t('nearestPhc'), hint: t('nearestPhcHint'), Icon: Cross, tone: 'green' },
    { kind: 'pharmacy' as const, label: t('pharmacy'), hint: null, Icon: Pill, tone: 'terra' },
  ]

  return (
    <section className="hospitals">
      <h1 className="screen-title">{t('hospitalsTitle')}</h1>
      <p className="screen-intro">{t('hospitalsIntro')}</p>

      <div className="place-box">
        <button type="button" className={`place-mic${voice === 'listening' ? ' on' : ''}`} onClick={listenForPlace} aria-label={voice === 'listening' ? t('stopAudio') : t('sayPlace')}>
          <span className="place-mic-level" ref={levelRef} aria-hidden="true" />
          {voice === 'working' ? <LoaderCircle size={30} className="spin" aria-hidden="true" /> : voice === 'listening' ? <Square size={26} aria-hidden="true" /> : <Mic size={30} aria-hidden="true" />}
        </button>
        <div className="place-text">
          <span className="place-label" aria-live="polite">
            {voice === 'listening' ? t('listeningPlace') : place ? t('nearPlace', { place }) : t('sayPlace')}
          </span>
          <form
            className="place-form"
            onSubmit={(e) => {
              e.preventDefault()
              setPlace(draft.trim())
            }}
          >
            <input
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={t('placePlaceholder')}
              aria-label={t('placePlaceholder')}
              maxLength={80}
              enterKeyHint="search"
            />
            {draft && (
              <button
                type="button"
                className="icon-btn"
                aria-label={t('close')}
                onClick={() => {
                  setDraft('')
                  setPlace('')
                }}
              >
                <X size={20} aria-hidden="true" />
              </button>
            )}
            <button type="submit" className="icon-btn" aria-label={t('search')}>
              <Search size={22} aria-hidden="true" />
            </button>
          </form>
        </div>
      </div>
      {error && <p className="inline-error" role="alert">{t(error)}</p>}

      <div className="big-options">
        {options.map(({ kind, label, hint, Icon, tone }) => (
          <BigOption key={kind} label={label} tone={tone} onClick={() => actions.openMaps(mapsQuery(kind, place))}>
            <span className="big-option-icon" aria-hidden="true">
              <Icon size={32} />
            </span>
            <span className="big-option-text">
              <span className="big-option-label">{label}</span>
              <span className="big-option-hint">
                <MapPin size={16} aria-hidden="true" />
                {hint ? `${hint} · ` : ''}
                {place ? t('nearPlace', { place }) : t('nearMe')}
              </span>
            </span>
          </BigOption>
        ))}
      </div>
    </section>
  )
}
