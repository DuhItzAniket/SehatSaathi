import { PhoneCall } from 'lucide-react'
import links from '../../../data/official-links.json'
import type { Copy } from '../i18n'
export function EmergencyHelp({t}:{t:Copy}){
 const source=links.emergency_india
 return <div className="emergency-help">
  <a className="primary-button emergency-call" href={`tel:${source.phone}`}><PhoneCall size={19}/>{t.call}</a>
  <p className="help-source"><a href={source.url} target="_blank" rel="noopener noreferrer">{t.officialSource}<span className="sr-only"> — {t.newTab}</span></a><span>{source.publisher}</span><span>{t.verified}: {source.checked_on}</span></p>
 </div>
}
