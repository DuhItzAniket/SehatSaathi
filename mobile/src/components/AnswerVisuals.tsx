// Pictures under an answer: advice pictograms derived from the knowledge-base
// sources, and a large red emergency banner with a Call 108 button. Their
// words follow the answer's language (the language the person asked in), so a
// tap speaks in the same language as the spoken answer.
import { Phone } from 'lucide-react'
import { useApp } from '../appContext'
import { translate, useI18n, type Lang } from '../i18n'
import type { Source } from '../lib/types'
import { useFitText } from '../lib/useFitText'
import { pictosFor, type AdviceChip } from '../lib/visual'
import { Picto } from './Pictograms'
import { useHoldToSay, useSay } from './ReadAloud'

function AdvicePictoButton({ chip, language }: { chip: AdviceChip; language: Lang }) {
  const say = useSay()
  const label = translate(language, chip.label)
  const labelRef = useFitText<HTMLSpanElement>(label)
  return (
    <button
      type="button"
      className={`advice${chip.urgent ? ' urgent' : ''}`}
      onClick={() => void say(label, { cache: true, language })}
      lang={language}
    >
      <Picto id={chip.id} size={48} />
      <span className="advice-label" ref={labelRef}>
        {label}
      </span>
    </button>
  )
}

export function AnswerPictos({
  sources,
  emergency,
  language,
  topic,
}: {
  sources: Pick<Source, 'id'>[]
  emergency: boolean
  language: Lang
  /** Knowledge-base entry of the tapped picture or page: its pictures come first. */
  topic?: string
}) {
  const chips = pictosFor(sources, emergency, topic)
  if (!chips.length) return null
  return (
    <div className="advice-row" role="group" aria-label={translate(language, 'pictoTitle')} data-count={chips.length}>
      {chips.map((chip) => (
        <AdvicePictoButton key={chip.id} chip={chip} language={language} />
      ))}
    </div>
  )
}

/** Large red banner for emergency answers. Calling still asks "Call 108?" first. */
export function EmergencyBanner({ language }: { language?: Lang } = {}) {
  const { lang } = useI18n()
  const { actions } = useApp()
  const say = useSay()
  const l = language ?? lang
  const text = translate(l, 'emergencyBanner')
  const call = translate(l, 'emCall108')
  const callHold = useHoldToSay(call, l)
  return (
    <div className="em-banner" role="alert" lang={l}>
      <button type="button" className="em-banner-top" onClick={() => void say(text, { cache: true, language: l })}>
        <span className="em-banner-picto" aria-hidden="true">
          <Picto id="ambulance" size={64} />
        </span>
        <span className="em-banner-text">{text}</span>
      </button>
      <button type="button" className="em-banner-call" onClick={() => actions.requestCall('108')} {...callHold}>
        <Phone size={30} aria-hidden="true" />
        <span>{call}</span>
      </button>
    </div>
  )
}
