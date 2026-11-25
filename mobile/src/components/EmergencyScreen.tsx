import { Ambulance, Baby, Brain, Phone, ShieldAlert } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n, type MessageKey } from '../i18n'
import { useHoldToSay } from './ReadAloud'

export const EMERGENCY_NUMBERS: { number: string; key: MessageKey; Icon: typeof Phone; tone: string }[] = [
  { number: '108', key: 'em108', Icon: Ambulance, tone: 'red' },
  { number: '112', key: 'em112', Icon: ShieldAlert, tone: 'indigo' },
  { number: '102', key: 'em102', Icon: Baby, tone: 'terra' },
  { number: '14416', key: 'em14416', Icon: Brain, tone: 'green' },
]

function EmTile({ item, onCall }: { item: (typeof EMERGENCY_NUMBERS)[number]; onCall: (n: string) => void }) {
  const { t } = useI18n()
  const { number, key, Icon, tone } = item
  // Press-and-hold says the service and the number; a tap still asks before dialling.
  const hold = useHoldToSay(`${t(key)}. ${number}`)
  return (
    <button type="button" className={`em-tile tone-${tone}`} onClick={() => onCall(number)} {...hold}>
      <Icon size={34} aria-hidden="true" />
      <span className="em-number">{number}</span>
      <span className="em-label">{t(key)}</span>
    </button>
  )
}

export function EmergencyScreen() {
  const { t } = useI18n()
  const { actions } = useApp()
  return (
    <section className="emergency">
      <h1 className="screen-title">{t('emergencyTitle')}</h1>
      <p className="screen-intro">{t('emergencyIntro')}</p>
      <div className="em-grid">
        {EMERGENCY_NUMBERS.map((item) => (
          <EmTile key={item.number} item={item} onCall={actions.requestCall} />
        ))}
      </div>
      <p className="em-note" role="note">{t('emergencyNote')}</p>
    </section>
  )
}
