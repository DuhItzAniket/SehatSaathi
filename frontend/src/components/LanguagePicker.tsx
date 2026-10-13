import { Languages } from 'lucide-react'
import { isLanguage, packs, type Copy, type Language } from '../i18n'
import { languageSuggestions } from '../languageSuggestions'

export function LanguagePicker({ language, onChange, disabled, t, regionId }: {
  language: Language; onChange: (language: Language) => void; disabled: boolean; t: Copy; regionId?: string | null
}) {
  const suggested = languageSuggestions({ selected: language, regionId }).filter(isLanguage)
  return <section className="language-picker" aria-label={t.language}>
    <div className="language-buttons" role="group" aria-label={t.language}>
      {suggested.map(id => <button key={id} type="button" lang={packs[id].html_lang}
        aria-pressed={id === language} disabled={disabled} onClick={() => onChange(id)}>{packs[id].label}</button>)}
    </div>
    <label className="all-languages"><Languages size={18} aria-hidden="true"/>
      <span>{t.allLanguages}</span>
      <select value={language} disabled={disabled} onChange={event => {
        if (isLanguage(event.target.value)) onChange(event.target.value)
      }}>
        {Object.entries(packs).map(([id, pack]) => <option key={id} value={id} lang={pack.html_lang}>{pack.label}</option>)}
      </select>
    </label>
  </section>
}
