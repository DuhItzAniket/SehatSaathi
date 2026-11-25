import { useEffect, useRef, useState } from 'react'
import { AudioLines, MessageCircle, Mic, Plus, Send, ShieldCheck, Sparkles, Stethoscope, PhoneCall, X } from 'lucide-react'
import { packs, text, type Language } from './i18n'
import './styles.css'
import { EmergencyHelp } from './components/EmergencyHelp'
import { VoiceSphere } from './components/VoiceSphere'
import { useConversation } from './useConversation'
import { useRecorder } from './audio/useRecorder'
import { useConnectivity } from './useConnectivity'
import { useCapabilities } from './useCapabilities'
import { TranscriptReview } from './components/TranscriptReview'
import { useSpeech } from './audio/useSpeech'
import { AnswerEvidence } from './components/AnswerEvidence'
import { usePrivacyExpiry } from './usePrivacyExpiry'
import { SchemeDiscovery } from './components/SchemeDiscovery'
import { LanguagePicker } from './components/LanguagePicker'
import { RegionPicker } from './components/RegionPicker'
import type { RegionId } from './languageSuggestions'
import { useLanguagePreference } from './useLanguagePreference'
import { LanguageMemory } from './components/LanguageMemory'
import { useDeviceRegion } from './location/useDeviceRegion'
import { CareActions } from './components/CareActions'
import { careCopy } from './careCopy'
import { pauseHints } from './audio/voiceCopy'
import { useVoiceDialogue } from './audio/useVoiceDialogue'
import { dialogueCopy } from './audio/dialogueCopy'

export default function App() {
  const languageMemory = useLanguagePreference()
  const [language, setLanguage] = useState<Language>(languageMemory.initialLanguage)
  const [regionId, setRegionId] = useState<RegionId | null>(null)
  const deviceRegion = useDeviceRegion()
  const online = useConnectivity()
  const chat = useConversation(language)
  const audio = useRecorder()
  const voice = useCapabilities()
  const [recordingMode,setRecordingMode]=useState<'local'|'cloud'|null>(null)
  const speech = useSpeech()
  const {draft,setDraft} = chat
  const [panel, setPanel] = useState<'voice' | 'coverage' | 'privacy' | 'emergency' | null>(null)
  const [notice, setNotice] = useState('')
  const [schemeOpen,setSchemeOpen]=useState(false)
  const dialog = useRef<HTMLDialogElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const focusTypingAfterClose = useRef(false)
  const playback = useRef<HTMLAudioElement>(null)
  const conversation = useRef<HTMLElement>(null)
  const t = text(language)
  const careReady = voice.capabilities?.coverage?.includes('demo_care_navigation') === true
  const care = careCopy[language]
  const voiceReady=online&&voice.capabilities?.transcription_enabled===true&&voice.capabilities.transcription_languages.includes(language)&&Boolean(voice.capabilities.disclosure_version&&voice.capabilities.transcription_disclosures?.[language])
  const dialogue=useVoiceDialogue({language,ready:voiceReady,version:voice.capabilities?.disclosure_version??'',audio,speech,chat,openScheme:()=>setSchemeOpen(true)})
  const voiceCopy=dialogueCopy[language]
  const openVoice=()=>{dialogue.end();setPanel('voice');void voice.refresh()}
  const capturing = ['permission','recording','uploading'].includes(audio.state.status)
  const stopMedia = () => { dialogue.end();playback.current?.pause(); speech.stop(); audio.reset() }
  const chooseLanguage = (next: Language) => {
    if (chat.busy || next === language) return
    stopMedia(); setNotice(''); setLanguage(next)
  }
  const clear = () => { stopMedia(); dialogue.reset(); chat.clear(); deviceRegion.cancel(); setRegionId(null); setSchemeOpen(false); setPanel(null); setNotice(t.clearDone) }
  const openScheme=()=>{if(!dialogue.active)stopMedia();setSchemeOpen(true)}
  const lastAnswerId = chat.messages.at(-1)?.id
  useEffect(()=>{if(!dialogue.active)conversation.current?.lastElementChild?.scrollIntoView?.({block:'start',behavior:'auto'})},[lastAnswerId])
  usePrivacyExpiry(clear)
  useEffect(()=>{const hide=()=>{if(document.hidden)stopMedia()};document.addEventListener('visibilitychange',hide);return()=>document.removeEventListener('visibilitychange',hide)},[])
  useEffect(()=>{if(!online){audio.reset();chat.cancel()}},[online])
  useEffect(() => { document.documentElement.lang = packs[language].html_lang; document.documentElement.dir = packs[language].direction }, [language])
  useEffect(() => {
    if (panel) dialog.current?.showModal()
    else {
      dialog.current?.close()
      if (focusTypingAfterClose.current) {
        focusTypingAfterClose.current = false
        input.current?.focus()
      }
    }
  }, [panel])

  return <div className="app-shell">
    <a className="skip-link" href="#question">{t.skipToQuestion}</a>
    <div className="craft-border" aria-hidden="true" />
    <header className="app-header">
      <a className="brand" href="/" aria-label="SehatSaathi">
        <span className="brand-mark"><AudioLines size={27}/></span>
        <span><strong>Sehat<span>Saathi</span></strong><small>{t.brandSubtitle}</small></span>
      </a>
      <div className="header-actions">
        <button className="icon-button new-chat" aria-label={t.clear} onClick={clear}><Plus size={22}/></button>
      </div>
    </header>
    <div className="quick-help"><button onClick={()=>{stopMedia();setPanel('emergency')}}><PhoneCall size={16}/>{t.emergency}</button></div>
    <main id="main" className="assistant-surface">
      {!online&&<p className="offline-notice" role="status">{t.offline}</p>}
      <div className="welcome"><span className="welcome-line"/><span>{t.welcome}</span><span className="welcome-line"/></div>
      <h1>{t.heading}</h1><p className="intro">{t.intro}</p>
      <VoiceSphere state={chat.busy?'processing':audio.state.status==='recording'?'recording':audio.state.status==='permission'?'permission':audio.state.status==='uploading'?'uploading':speech.speakingId?'speaking':'ready'} level={audio.level} seconds={audio.seconds} onClick={() => {if(audio.state.status==='recording')audio.stop();else if(speech.speakingId){dialogue.end();speech.stop()}else openVoice()}} t={t}/>
      {(dialogue.active||dialogue.prompt)&&<section className="voice-conversation" aria-live="polite">{dialogue.active&&<><p><Mic size={18}/>{voiceCopy.active}</p><button className="primary-button" onClick={dialogue.end}><X size={20} aria-hidden="true"/>{voiceCopy.end}</button></>}<p>{dialogue.prompt}</p>{dialogue.heard&&<small>{voiceCopy.heard}: {dialogue.heard}</small>}</section>}
      <LanguagePicker language={language} onChange={chooseLanguage} disabled={chat.busy} t={t} regionId={regionId}/>
      <LanguageMemory preference={languageMemory.preference} onRemember={()=>languageMemory.remember(language)} onForget={languageMemory.forget} t={t}/>
      <RegionPicker regionId={regionId} onChange={setRegionId} t={t} location={deviceRegion}/>
      {audio.state.status==='recording'&&<p className="recording-notice">{recordingMode==='local'?t.recordingLocal:recordingMode==='cloud'?t.recordingCloud:t.recordingPractice}</p>}
      {['permission','uploading'].includes(audio.state.status)&&<button className="text-button" onClick={()=>{dialogue.end();audio.reset()}}>{t.cancel}</button>}
      {audio.state.status==='error'&&<p className="error-notice" role="alert">{t[audio.state.error as keyof typeof t]}</p>}
      {audio.state.status==='practice'&&<section className="practice-card"><p>{t.practiceDone}</p><audio ref={playback} aria-label={t.listenRecording} controls src={audio.url} onPlay={speech.stop}/><button className="text-button" onClick={audio.reset}>{t.discardRecording}</button></section>}
      {audio.state.status==='review'&&!chat.busy&&<TranscriptReview sendLabel={care.send} text={audio.state.transcript} onEdit={audio.edit} busy={chat.busy} onRecordAgain={openVoice} onConfirm={()=>{speech.stop();void chat.send('voice',audio.state.transcript).then(sent=>{if(sent)audio.reset()})}} t={t}/>}
      <section ref={conversation} className="conversation" aria-label={t.conversation} aria-live="polite" aria-relevant="additions text">{notice && <p className="notice">{notice}</p>}{chat.messages.map(message=><article className="exchange" key={message.id}><p className="question-bubble"><span>{t.you}</span>{message.question}</p><div className="answer-bubble"><span className="answer-author"><AudioLines size={17}/>{t.assistant}</span><p>{message.answer.display_text}</p><AnswerEvidence answer={message.answer} t={t}/><CareActions voicePlace={dialogue.place?.answerId===message.answer.answer_id?dialogue.place.value:undefined} onPlaceChange={value=>{dialogue.end();dialogue.setPlace(value)}} answer={message.answer} busy={chat.busy||capturing||!online} onAsk={question=>{if(dialogue.active)void dialogue.ask(question);else{speech.stop();void chat.send('text',question)}}}/>{message.answer.next_actions.includes('open_emergency_help')&&<button className="primary-button" onClick={()=>{stopMedia();setPanel('emergency')}}>{t.emergency}</button>}{message.answer.next_actions.includes('open_jsy_check')&&!schemeOpen&&<button className="primary-button" disabled={chat.busy||capturing||!online} onClick={openScheme}>{t.schemeFind}</button>}<div className="answer-actions">{speech.speakingId===message.answer.answer_id?<button className="text-button" onClick={()=>{dialogue.end();speech.stop()}}>{t.stop}</button>:<button className="text-button" disabled={!speech.available(message.answer)||capturing} title={!speech.available(message.answer)?t.audioUnavailable:undefined} onClick={()=>{dialogue.end();playback.current?.pause();void speech.play(message.answer)}}>{t.listen}</button>}{!speech.available(message.answer)&&<small>{t.audioUnavailable}</small>}</div></div></article>)}{chat.error&&<p className="error-notice" role="alert">{t[chat.error as keyof typeof t]}</p>}{speech.error&&<p role="status">{t.audioUnavailable}</p>}</section>
      {schemeOpen&&<SchemeDiscovery key={language} language={language} online={online} onVoiceStep={dialogue.onStep} onClose={()=>{dialogue.end();dialogue.onStep(null);setSchemeOpen(false);input.current?.focus()}}/>}
      <form className="composer" onSubmit={e => {e.preventDefault();if(capturing)return;dialogue.end();playback.current?.pause();speech.stop();setNotice('');void chat.send()}}>
        <label htmlFor="question"><MessageCircle size={17}/>{t.typeLabel}</label>
        <div className="input-wrap"><textarea id="question" ref={input} value={draft} disabled={chat.busy||capturing} rows={2} maxLength={2000} placeholder={t.placeholder} onChange={e => setDraft(e.target.value)}/><button className="send-button" aria-label={t.send} disabled={!draft.trim()||chat.busy||capturing||!online} type="submit"><Send size={19}/><span>{chat.busy?t.sending:t.send}</span></button></div>
        {chat.busy&&<button className="text-button" type="button" onClick={()=>{dialogue.end();chat.cancel()}}>{t.cancel}</button>}
      </form>
      <div className="suggestions" aria-label={t.suggestionLabel}>
        <button disabled={chat.busy||capturing} onClick={() => {setDraft(t.exampleHealth); input.current?.focus()}}><Stethoscope size={18}/>{t.health}</button>
        <button disabled={chat.busy||capturing} onClick={() => {setDraft(t.exampleSchemes); input.current?.focus()}}><ShieldCheck size={18}/>{t.schemes}</button>
        <button disabled={chat.busy||capturing} onClick={() => {setDraft(t.exampleHelp); input.current?.focus()}}><Sparkles size={18}/>{t.help}</button>
      </div>
      {!schemeOpen&&voice.capabilities?.coverage?.includes('jsy_up_public_screen_api')&&<button className="primary-button scheme-launch" disabled={chat.busy||capturing||!online} onClick={openScheme}>{t.schemeFind}</button>}
      <aside className="preview-note"><span className="preview-tag">{t.preview}</span><p>{careReady?care.preview:voiceReady?t.previewVoiceReady:t.previewNote}</p></aside>
    </main>
    <footer><span className="footer-note"><ShieldCheck size={15}/>{dialogue.active?voiceCopy.active:t.soundHint}</span><nav><button onClick={clear}>{t.clear}</button><button onClick={() => {stopMedia();setPanel('coverage')}}>{t.coverage}</button><button onClick={() => {stopMedia();setPanel('privacy')}}>{t.privacy}</button></nav></footer>
    <dialog ref={dialog} onCancel={() => setPanel(null)} onClose={() => setPanel(null)} aria-labelledby="dialog-title">
      <div className="dialog-header"><h2 id="dialog-title">{panel==='voice'?t.voiceTitle:panel==='coverage'?t.coverage:panel==='emergency'?t.emergencyTitle:t.privacy}</h2><button className="icon-button" onClick={() => setPanel(null)} aria-label={t.close}><X size={22}/></button></div>
      <p>{panel==='voice'?(voiceReady?pauseHints[language]:voice.capabilities?.transcription_enabled&&!voice.capabilities.transcription_languages.includes(language)?t.voiceLanguageUnavailable:t.voiceUnavailable):panel==='coverage'?(careReady?care.preview:t.coverageBody):panel==='emergency'?t.emergencyBody:t.privacyBody}</p>
      {panel==='voice'&&voiceReady&&<p>{voiceCopy.consent}</p>}
      {panel==='emergency'&&<EmergencyHelp t={t}/>}
      {panel==='privacy'&&<><p>{t.privacyLanguage}</p><p>{t.privacyExpiry}</p><p>{t.privacySpeech}</p></>}
      {panel==='voice'&&<><p className="disclosure">{voiceReady?voice.capabilities?.transcription_disclosures[language]:t.micDisclosure}</p><button className="primary-button practice-button" onClick={()=>{playback.current?.pause();speech.stop();setPanel(null);setRecordingMode(voiceReady?voice.capabilities!.transcription_mode:null);if(voiceReady)dialogue.begin();else audio.start()}}>{voiceReady?t.agreeRecord:t.practice}</button></>}
      <button className="primary-button" onClick={() => {focusTypingAfterClose.current=panel==='voice';setPanel(null)}}>{panel==='voice'?t.typeInstead:t.close}</button>
    </dialog>
  </div>
}
