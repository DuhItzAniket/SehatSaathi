import { useEffect, useRef } from 'react'
import { Phone, X, Check } from 'lucide-react'
import { useApp } from '../appContext'
import { LANGS, NATIVE_NAMES, useI18n, translate, type Lang } from '../i18n'
import { useHoldToSay, useSay } from './ReadAloud'

export function Sheet({ children, onDismiss, label }: { children: React.ReactNode; onDismiss: () => void; label: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const dismissRef = useRef(onDismiss)
  dismissRef.current = onDismiss
  useEffect(() => {
    // Focus once when the sheet opens (not on every parent re-render).
    const el = ref.current
    ;(el?.querySelector<HTMLElement>('[data-autofocus]') ?? el?.querySelector<HTMLElement>('button'))?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && dismissRef.current()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])
  return (
    <div className="sheet-backdrop" onClick={onDismiss}>
      <div className="sheet" role="dialog" aria-modal="true" aria-label={label} ref={ref} onClick={(e) => e.stopPropagation()}>
        {children}
      </div>
    </div>
  )
}

export function CallSheet({ number, onClose }: { number: string; onClose: (confirmed: boolean) => void }) {
  const { t } = useI18n()
  // Press-and-hold reads each choice aloud for people who cannot read it.
  const yesHold = useHoldToSay(`${t('yesCall')}. ${number}`)
  const noHold = useHoldToSay(t('no'))
  return (
    <Sheet onDismiss={() => onClose(false)} label={t('callConfirmTitle', { number })}>
      <div className="call-sheet">
        <div className="call-icon" aria-hidden="true">
          <Phone size={40} />
        </div>
        <h2 className="sheet-title">{t('callConfirmTitle', { number })}</h2>
        <p className="sheet-body">{t('callConfirmBody', { number })}</p>
        <div className="sheet-buttons">
          <button type="button" className="btn big call-yes" onClick={() => onClose(true)} data-autofocus {...yesHold}>
            <Phone size={28} aria-hidden="true" />
            {t('yesCall')}
          </button>
          <button type="button" className="btn big ghost" onClick={() => onClose(false)} {...noHold}>
            <X size={28} aria-hidden="true" />
            {t('no')}
          </button>
        </div>
      </div>
    </Sheet>
  )
}

function LanguageButton({ lang, selected, onPick }: { lang: Lang; selected: boolean; onPick: (lang: Lang) => void }) {
  // Press-and-hold says the language's name in that language.
  const hold = useHoldToSay(NATIVE_NAMES[lang], lang)
  return (
    <button
      type="button"
      role="radio"
      aria-checked={selected}
      className={`lang-btn${selected ? ' selected' : ''}`}
      onClick={() => onPick(lang)}
      lang={lang}
      {...hold}
    >
      <span className="lang-native">{NATIVE_NAMES[lang]}</span>
      {selected && <Check size={24} aria-hidden="true" />}
    </button>
  )
}

export function LanguageButtons({ value, onPick }: { value?: Lang; onPick: (lang: Lang) => void }) {
  return (
    <div className="lang-grid" role="radiogroup">
      {LANGS.map((lang) => (
        <LanguageButton key={lang} lang={lang} selected={value === lang} onPick={onPick} />
      ))}
    </div>
  )
}

export function LanguageSheet({ onClose }: { onClose: () => void }) {
  const { t, lang } = useI18n()
  const { updateSettings } = useApp()
  const say = useSay()
  return (
    <Sheet onDismiss={onClose} label={t('language')}>
      <h2 className="sheet-title">{t('chooseLanguage')}</h2>
      <LanguageButtons
        value={lang}
        onPick={(next) => {
          updateSettings({ language: next })
          onClose()
          // Says the new language aloud, so a person who cannot read knows what changed.
          if (next !== lang) void say(translate(next, 'languageChanged', { name: NATIVE_NAMES[next] }), { language: next, cache: true, quiet: true })
        }}
      />
      <p className="sheet-hint" aria-hidden="true">
        {LANGS.filter((l) => l !== lang).map((l) => translate(l, 'chooseLanguage')).join(' · ')}
      </p>
    </Sheet>
  )
}
