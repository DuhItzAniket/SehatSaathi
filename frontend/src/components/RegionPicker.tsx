import { useRef } from 'react'
import { type Copy } from '../i18n'
import { regionProfiles, type RegionId } from '../languageSuggestions'
import type { useDeviceRegion } from '../location/useDeviceRegion'

export function RegionPicker({ regionId, onChange, t, location }: {
  regionId: RegionId | null; onChange: (region: RegionId | null) => void; t: Copy; location: ReturnType<typeof useDeviceRegion>
}) {
  const details = useRef<HTMLDetailsElement>(null)
  const summary = useRef<HTMLElement>(null)
  const manualChoice = useRef<HTMLInputElement>(null)
  const labels: Record<RegionId, string> = { 'IN-KA': t.regionKarnataka, 'IN-KA-BENGALURU': t.regionBengaluru }
  const skip = () => {
    location.cancel()
    onChange(null)
    if (details.current) details.current.open = false
    summary.current?.focus()
  }
  const choose = (next: RegionId | null) => { location.cancel(); onChange(next) }
  const status = {
    idle: '', locating: t.locationFinding, suggestion: t.locationConfirm,
    denied: t.locationDenied, offline: t.locationOffline, timeout: t.locationTimeout,
    unavailable: t.locationUnavailable, uncertain: t.locationUncertain, unsupported: t.locationUnsupported,
  }[location.state.kind]
  return <details ref={details} className="region-picker" onToggle={event=>{if (!event.currentTarget.open) location.cancel()}}>
    <summary ref={summary}>{regionId ? `${t.regionChange}: ${labels[regionId]}` : t.regionChoose}</summary>
    <p id="region-help">{t.regionHelp}</p>
    <fieldset aria-describedby="region-help region-lifetime">
      <legend>{t.regionLabel}</legend>
      <label><input ref={manualChoice} type="radio" name="browsing-region" checked={regionId === null} onClick={location.cancel} onChange={() => choose(null)}/><span>{t.regionNone}</span></label>
      {regionProfiles.map(profile => <label key={profile.id}>
        <input type="radio" name="browsing-region" checked={regionId === profile.id} onClick={location.cancel} onChange={() => choose(profile.id)}/>
        <span>{labels[profile.id]}</span>
      </label>)}
    </fieldset>
    <section className="device-location" aria-label={t.locationTitle}>
      <p>{t.locationHelp}</p>
      <p id="location-disclosure">{t.locationDisclosure}</p>
      <button type="button" className="text-button" disabled={location.state.kind==='locating'} aria-describedby="location-disclosure" onClick={location.start}>{t.locationUse}</button>
      <p role="status">{status}{location.state.kind==='suggestion' && <> <strong>{labels[location.state.regionId]}</strong></>}</p>
      {location.state.kind==='locating' && <button type="button" className="text-button" onClick={()=>{location.cancel();manualChoice.current?.focus()}}>{t.locationCancel}</button>}
      {location.state.kind==='suggestion' && <div className="location-confirm-actions">
        <button type="button" className="primary-button" onClick={()=>{
          if (location.state.kind!=='suggestion') return
          choose(location.state.regionId)
          if (details.current) details.current.open=false
          summary.current?.focus()
        }}>{t.locationAccept}</button>
        <button type="button" className="text-button" onClick={()=>{location.cancel();manualChoice.current?.focus()}}>{t.locationManual}</button>
      </div>}
      <details className="location-source"><summary>{t.locationSource}</summary>
        <p>{t.locationMapNote} <a href="https://www.geoboundaries.org/" target="_blank" rel="noreferrer">geoBoundaries</a> · <a href="https://github.com/datameet/maps" target="_blank" rel="noreferrer">DataMeet India community</a> · Election Commission of India. <a href="https://creativecommons.org/licenses/by/2.5/in/" target="_blank" rel="noreferrer">CC BY 2.5 IN</a> / <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC BY 4.0</a>.</p>
      </details>
    </section>
    <button type="button" className="text-button" onClick={skip}>{t.regionSkip}</button>
    <p id="region-lifetime">{t.regionSessionOnly}</p>
  </details>
}
