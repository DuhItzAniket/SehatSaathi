import { HeartPulse, Hospital, Landmark, MessageCircle, Settings as Gear, Siren, Globe, WifiOff, RotateCw } from 'lucide-react'
import { useApp } from '../appContext'
import { NATIVE_NAMES, useI18n, type MessageKey } from '../i18n'
import type { Screen } from '../lib/types'
import { Logo } from './Motifs'
import { GuideButton, useHoldToSay } from './ReadAloud'
import { useFitText } from '../lib/useFitText'

export { Logo } from './Motifs'

export function Header({ onLanguage, onSettings }: { onLanguage: () => void; onSettings: () => void }) {
  const { t, lang } = useI18n()
  const { screen, kbDetail } = useApp()
  const langHold = useHoldToSay(t('chooseLanguage'))
  const settingsHold = useHoldToSay(t('settings'))
  return (
    <header className="header">
      <div className="brand">
        <Logo size={42} />
        <div className="brand-text">
          <span className="brand-name">SehatSaathi</span>
          <span className="brand-tag">{t('appTagline')}</span>
        </div>
      </div>
      <div className="header-actions">
        <GuideButton screen={kbDetail && (screen === 'schemes' || screen === 'health') ? 'detail' : screen} />
        <button type="button" className="lang-chip" onClick={onLanguage} aria-label={`${t('language')}: ${NATIVE_NAMES[lang]}`} {...langHold}>
          <Globe size={18} aria-hidden="true" />
          <span lang={lang}>{NATIVE_NAMES[lang]}</span>
        </button>
        <button type="button" className="icon-btn" onClick={onSettings} aria-label={t('settings')} {...settingsHold}>
          <Gear size={24} aria-hidden="true" />
        </button>
      </div>
    </header>
  )
}

const NAV: { screen: Screen; key: MessageKey; Icon: typeof MessageCircle }[] = [
  { screen: 'chat', key: 'navChat', Icon: MessageCircle },
  { screen: 'schemes', key: 'navSchemes', Icon: Landmark },
  { screen: 'health', key: 'navHealth', Icon: HeartPulse },
  { screen: 'hospitals', key: 'navHospitals', Icon: Hospital },
  { screen: 'emergency', key: 'navEmergency', Icon: Siren },
]

function NavItem({ item, active, onSelect }: { item: (typeof NAV)[number]; active: boolean; onSelect: (s: Screen) => void }) {
  const { t } = useI18n()
  const label = t(item.key)
  const hold = useHoldToSay(label)
  const labelRef = useFitText<HTMLSpanElement>(label)
  const { Icon } = item
  return (
    <button
      type="button"
      className={`nav-item${active ? ' active' : ''}${item.screen === 'emergency' ? ' danger' : ''}`}
      aria-current={active ? 'page' : undefined}
      onClick={() => onSelect(item.screen)}
      {...hold}
    >
      <Icon size={30} strokeWidth={2.1} aria-hidden="true" />
      <span ref={labelRef}>{label}</span>
    </button>
  )
}

export function BottomNav({ screen, onSelect }: { screen: Screen; onSelect: (s: Screen) => void }) {
  return (
    <nav className="bottom-nav" aria-label="Main">
      {NAV.map((item) => (
        <NavItem key={item.screen} item={item} active={screen === item.screen} onSelect={onSelect} />
      ))}
    </nav>
  )
}

export function Toast({ text }: { text: string }) {
  return (
    <div className="toast" role="status" aria-live="polite">
      {text}
    </div>
  )
}

export function ConnectionBanner() {
  const { t } = useI18n()
  const { checkServer, server } = useApp()
  return (
    <div className="conn-banner" role="alert">
      <WifiOff size={22} aria-hidden="true" />
      <span>{t('errServer')}</span>
      <button type="button" className="btn small" onClick={() => void checkServer()} disabled={server.state === 'checking'}>
        <RotateCw size={18} aria-hidden="true" className={server.state === 'checking' ? 'spin' : ''} />
        {t('retry')}
      </button>
    </div>
  )
}
