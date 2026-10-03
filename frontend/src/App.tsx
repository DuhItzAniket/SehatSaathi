import { useEffect, useRef, useState } from 'react'
import { AudioLines, Languages, MessageCircle, Mic, Plus, Send, ShieldCheck, Sparkles, Stethoscope, X } from 'lucide-react'
import { packs, text, type Language } from './i18n'
import './styles.css'

export default function App() {
  const [language, setLanguage] = useState<Language>('en')
  const [draft, setDraft] = useState('')
  const [panel, setPanel] = useState<'voice' | 'coverage' | 'privacy' | null>(null)
  const [notice, setNotice] = useState('')
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const t = text(language)
  useEffect(() => { document.documentElement.lang = packs[language].html_lang }, [language])
  useEffect(() => { if (panel) dialog.current?.showModal(); else dialog.current?.close() }, [panel])

  return <div className="app-shell">
    <div className="craft-border" aria-hidden="true" />
    <header className="app-header">
      <a className="brand" href="/" aria-label="SehatSaathi">
        <span className="brand-mark"><AudioLines size={27}/></span>
        <span><strong>Sehat<span>Saathi</span></strong><small>{t.brandSubtitle}</small></span>
      </a>
      <div className="header-actions">
        <label className="language-select"><Languages size={19} aria-hidden="true"/><span className="sr-only">{t.language}</span>
          <select value={language} onChange={e => setLanguage(e.target.value as Language)}>{Object.entries(packs).map(([id,p]) => <option key={id} value={id}>{p.label}</option>)}</select>
        </label>
        <button className="icon-button new-chat" aria-label={t.clear} onClick={() => {setDraft(''); setNotice(t.clearDone)}}><Plus size={22}/></button>
      </div>
    </header>
    <main id="main" className="assistant-surface">
      <div className="welcome"><span className="welcome-line"/><span>{t.welcome}</span><span className="welcome-line"/></div>
      <h1>{t.heading}</h1><p className="intro">{t.intro}</p>
      <div className="voice-stage">
        <div className="orb-halo"><button className="voice-orb" aria-label={t.readyLabel} onClick={() => setPanel('voice')}><span className="orb-inner"/><Mic size={38} strokeWidth={1.5}/></button></div>
        <button className="voice-label" onClick={() => setPanel('voice')}>{t.tap}</button>
        <p className="voice-caption">English <span>·</span> Hinglish</p>
      </div>
      <section className="conversation" aria-live="polite">{notice && <p className="notice">{notice}</p>}</section>
      <form className="composer" onSubmit={e => {e.preventDefault();setNotice(t.previewNote)}}>
        <label htmlFor="question"><MessageCircle size={17}/>{t.typeLabel}</label>
        <div className="input-wrap"><textarea id="question" ref={input} value={draft} rows={2} maxLength={2000} placeholder={t.placeholder} onChange={e => setDraft(e.target.value)}/><button className="send-button" disabled={!draft.trim()} type="submit"><Send size={19}/><span>{t.send}</span></button></div>
      </form>
      <div className="suggestions" aria-label={t.suggestionLabel}>
        <button onClick={() => {setDraft(t.exampleHealth); input.current?.focus()}}><Stethoscope size={18}/>{t.health}</button>
        <button onClick={() => {setDraft(t.exampleSchemes); input.current?.focus()}}><ShieldCheck size={18}/>{t.schemes}</button>
        <button onClick={() => {setDraft(t.exampleHelp); input.current?.focus()}}><Sparkles size={18}/>{t.help}</button>
      </div>
      <aside className="preview-note"><span className="preview-tag">{t.preview}</span><p>{t.previewNote}</p></aside>
    </main>
    <footer><span className="footer-note"><ShieldCheck size={15}/>{t.soundHint}</span><nav><button onClick={() => setPanel('coverage')}>{t.coverage}</button><button onClick={() => setPanel('privacy')}>{t.privacy}</button></nav></footer>
    <dialog ref={dialog} onCancel={() => setPanel(null)} onClose={() => setPanel(null)} aria-labelledby="dialog-title">
      <div className="dialog-header"><h2 id="dialog-title">{panel==='voice'?t.voiceTitle:panel==='coverage'?t.coverage:t.privacy}</h2><button className="icon-button" onClick={() => setPanel(null)} aria-label={t.close}><X size={22}/></button></div>
      <p>{panel==='voice'?t.voiceUnavailable:panel==='coverage'?t.coverageBody:t.privacyBody}</p>
      <button className="primary-button" onClick={() => {setPanel(null); input.current?.focus()}}>{panel==='voice'?t.typeInstead:t.close}</button>
    </dialog>
  </div>
}
