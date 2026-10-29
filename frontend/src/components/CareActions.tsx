import { useId, useState } from 'react'
import type { Answer } from '../api'
import { careCopy, hospitalSearchUrl } from '../careCopy'

export function CareActions({ answer, busy, onAsk }: {
  answer: Pick<Answer, 'next_actions' | 'response_language'>; busy: boolean; onAsk: (text: string) => void
}) {
  const [place, setPlace] = useState('')
  const id = useId()
  const copy = careCopy[answer.response_language]
  const actions = new Set(answer.next_actions)
  if (!['open_hospital_search', 'ask_adult_fever', 'ask_adult_cough', 'open_health_directory'].some(action => actions.has(action))) return null
  return <div className="care-actions">
    {actions.has('open_hospital_search') && <div className="hospital-search">
      <label htmlFor={id}>{copy.place}</label>
      <input id={id} type="text" autoComplete="off" maxLength={120} value={place} onChange={event=>setPlace(event.target.value)} aria-describedby={`${id}-note`}/>
      <a className="primary-button" href={hospitalSearchUrl(place)} target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">{copy.hospitals}</a>
      <p id={`${id}-note`}>{copy.mapNote}</p>
    </div>}
    {actions.has('ask_adult_fever') && <button className="text-button" disabled={busy} onClick={()=>onAsk(copy.feverQuestion)}>{copy.fever}</button>}
    {actions.has('ask_adult_cough') && <button className="text-button" disabled={busy} onClick={()=>onAsk(copy.coughQuestion)}>{copy.cough}</button>}
    {actions.has('open_health_directory') && <a href="https://www.nhs.uk/conditions/" target="_blank" rel="noopener noreferrer" referrerPolicy="no-referrer">{copy.directory}</a>}
  </div>
}
