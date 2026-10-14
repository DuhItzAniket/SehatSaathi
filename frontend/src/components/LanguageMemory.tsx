import { useRef } from 'react'
import { packs, type Copy } from '../i18n'
import type { LanguagePreference } from '../languagePreference'

export function LanguageMemory({ preference, onRemember, onForget, t }: {
  preference: LanguagePreference; onRemember: () => void; onForget: () => void; t: Copy
}) {
  const rememberButton = useRef<HTMLButtonElement>(null)
  const messages = {
    empty: '', saved: t.languageSaved, invalid: t.languageSavedInvalid,
    unavailable: t.languageReadFailed, forgotten: t.languageForgotten,
    save_failed: t.languageSaveFailed, forget_failed: t.languageForgetFailed,
  }
  return <div className="language-memory">
    <div className="language-memory-actions">
      <button ref={rememberButton} type="button" className="text-button" onClick={onRemember}>{t.languageRemember}</button>
      {preference.kind !== 'empty' && preference.kind !== 'forgotten' &&
        <button type="button" className="text-button" onClick={()=>{onForget();rememberButton.current?.focus()}}>{t.languageForget}</button>}
    </div>
    <p className="language-memory-help">{t.languageMemoryHelp}</p>
    <p role="status">{messages[preference.kind]}{preference.kind === 'saved' &&
      <> <span lang={packs[preference.language].html_lang}>{packs[preference.language].label}</span></>}</p>
  </div>
}
