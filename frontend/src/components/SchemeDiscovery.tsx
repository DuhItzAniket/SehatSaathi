import { useEffect, useRef, useState } from 'react'
import { ApiError, ConversationApi, type Discovery, type SchemeLocation } from '../api'
import { text, type Language } from '../i18n'
import { AnswerEvidence } from './AnswerEvidence'
import { SchemeCheck } from './SchemeCheck'
import type {VoiceStep} from '../audio/dialogueIntent'

export function SchemeDiscovery({language,online,onClose,onVoiceStep}:{language:Language;online:boolean;onClose:()=>void;onVoiceStep?:(step:VoiceStep|null)=>void}) {
  const [api]=useState(()=>new ConversationApi())
  const pending=useRef<AbortController|null>(null)
  const epoch=useRef(0)
  const heading=useRef<HTMLHeadingElement>(null)
  const [location,setLocation]=useState<SchemeLocation|null>(null)
  const [result,setResult]=useState<Discovery|null>(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [paused,setPaused]=useState(false)
  const [checking,setChecking]=useState(false)
  const t=text(language)
  const cancel=()=>{epoch.current++;pending.current?.abort();pending.current=null}
  const reset=()=>{cancel();void api.clear();setLocation(null);setResult(null);setBusy(false);setError('');setPaused(false);setChecking(false)}
  async function find(next:SchemeLocation) {
    cancel();const current=epoch.current
    setLocation(next);setResult(null);setError('');setPaused(false)
    if(!online){setBusy(false);setError('offline');return}
    const controller=new AbortController();pending.current=controller;setBusy(true)
    const timeout=setTimeout(()=>controller.abort(),20000)
    try {
      const answer=await api.discover(next,language,controller.signal)
      if(current===epoch.current)setResult(answer)
    }catch(e){
      if(current===epoch.current)setError(e instanceof ApiError&&e.code==='rate_limited'?'limitError':
        e instanceof ApiError&&e.code==='session_unavailable'?'expired':'connectionError')
    }finally{clearTimeout(timeout);if(current===epoch.current){pending.current=null;setBusy(false)}}
  }
  useEffect(()=>()=>{cancel();void api.clear()},[])
  useEffect(()=>{if(!online&&location){cancel();setBusy(false);setResult(null);setError('offline')}},[online])
  useEffect(()=>{if(!busy&&!checking)heading.current?.focus()},[busy,checking,paused,result,error,location])
  useEffect(()=>{
    if(checking)return
    if(busy){onVoiceStep?.(null);return}
    const close={label:t.schemeClose,aliases:['close','close scheme'],select:onClose}
    const options=!location&&!paused&&!error?[
      {label:t.schemeUP,aliases:['Uttar Pradesh'],select:()=>void find('IN-UP')},
      {label:t.schemeElsewhere,aliases:['other','elsewhere'],select:()=>void find('other')},
      {label:t.schemeUnsure,aliases:['not sure','I do not know'],select:()=>setPaused(true)},
    ]:result?.status==='available'?[
      {label:t.schemeStart,aliases:['start','yes','हाँ','ಹೌದು'],select:()=>{void api.clear();setChecking(true)}},close,
    ]:[close]
    const prompt=error?t.schemeConnection:paused?t.schemeUnknownBody:!location?t.schemeDiscoveryHelp+' '+t.schemeState:result?.status==='available'?t.schemeScope+' '+t.schemeFound:result?.status==='no_coverage'?t.schemeNoCoverage:t.schemeDiscoveryUnavailable
    onVoiceStep?.({key:'discovery-'+(location??'place')+'-'+String(paused),prompt,options})
  },[busy,checking,paused,result,error,location,language,onVoiceStep])

  if(checking)return <SchemeCheck language={language} online={online} onClose={onClose} initialLocation="IN-UP" onRestart={reset} onVoiceStep={onVoiceStep}/>
  return <section className="scheme-check" aria-labelledby="scheme-discovery-title">
    <h2 id="scheme-discovery-title">{t.schemeFind}</h2>
    <p>{t.schemeDiscoveryHelp}</p>
    {busy?<p role="status">{t.schemeFinding}</p>:<>
      <h3 ref={heading} tabIndex={-1}>{error?t.schemeProblem:paused?t.schemeUnknownTitle:location?(location==='IN-UP'?t.schemeUP:t.schemeElsewhere):t.schemeState}</h3>
      {error?<><p role="alert">{error==='connectionError'?t.schemeConnection:t[error as 'offline'|'expired'|'limitError']}</p>
        {error!=='expired'&&location&&<button className="primary-button" disabled={!online} onClick={()=>void find(location)}>{t.schemeRetry}</button>}</>:
      paused?<p>{t.schemeUnknownBody}</p>:
      !location?<div className="scheme-choices" role="group" aria-label={t.schemeState}>
        <button onClick={()=>void find('IN-UP')}>{t.schemeUP}</button>
        <button onClick={()=>void find('other')}>{t.schemeElsewhere}</button>
        <button onClick={()=>setPaused(true)}>{t.schemeUnsure}</button>
      </div>:result?.status==='available'?<>
        <p role="status">{t.schemeFound}</p>
        {result.items.map(item=><article key={item.scheme_id} className="scheme-listing">
          <h4>{t.schemeTitle}</h4><p>{t.schemeScope}</p>
          <AnswerEvidence answer={item} t={t}/>
          <button className="primary-button" disabled={!online} onClick={()=>{void api.clear();setChecking(true)}}>{t.schemeStart}</button>
        </article>)}
      </>:result?<p role="status">{result.status==='no_coverage'?t.schemeNoCoverage:t.schemeDiscoveryUnavailable}</p>:null}
    </>}
    <div className="scheme-controls">
      {(location||paused)&&<button className="text-button" onClick={reset}>{t.schemeChangePlace}</button>}
      <button className="text-button" onClick={onClose}>{t.schemeClose}</button>
    </div>
  </section>
}
