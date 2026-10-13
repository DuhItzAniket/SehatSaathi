import { useRef } from 'react'
import { type Copy } from '../i18n'
import { regionProfiles, type RegionId } from '../languageSuggestions'

export function RegionPicker({ regionId, onChange, t }: {
  regionId: RegionId | null; onChange: (region: RegionId | null) => void; t: Copy
}) {
  const details = useRef<HTMLDetailsElement>(null)
  const summary = useRef<HTMLElement>(null)
  const labels: Record<RegionId, string> = { 'IN-KA': t.regionKarnataka, 'IN-KA-BENGALURU': t.regionBengaluru }
  const skip = () => {
    onChange(null)
    if (details.current) details.current.open = false
    summary.current?.focus()
  }
  return <details ref={details} className="region-picker">
    <summary ref={summary}>{regionId ? `${t.regionChange}: ${labels[regionId]}` : t.regionChoose}</summary>
    <p id="region-help">{t.regionHelp}</p>
    <fieldset aria-describedby="region-help region-lifetime">
      <legend>{t.regionLabel}</legend>
      <label><input type="radio" name="browsing-region" checked={regionId === null} onChange={() => onChange(null)}/><span>{t.regionNone}</span></label>
      {regionProfiles.map(profile => <label key={profile.id}>
        <input type="radio" name="browsing-region" checked={regionId === profile.id} onChange={() => onChange(profile.id)}/>
        <span>{labels[profile.id]}</span>
      </label>)}
    </fieldset>
    <button type="button" className="text-button" onClick={skip}>{t.regionSkip}</button>
    <p id="region-lifetime">{t.regionSessionOnly}</p>
  </details>
}
