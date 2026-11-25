import { useEffect, useRef, useState } from 'react'
import { ApiError, ConversationApi, type Screening, type ScreeningFacts } from '../api'
import { text, type Language } from '../i18n'
import { AnswerEvidence } from './AnswerEvidence'
import { SchemeDocuments } from './SchemeDocuments'
import { SchemeApplication } from './SchemeApplication'
import {dialogueCopy} from '../audio/dialogueCopy'
import type {VoiceStep} from '../audio/dialogueIntent'

type Field = keyof ScreeningFacts
export function SchemeCheck({language,online,onClose,initialLocation,onRestart,onVoiceStep}:{language:Language;online:boolean;onClose:()=>void;initialLocation?:'IN-UP';onRestart?:()=>void;onVoiceStep?:(step:VoiceStep|null)=>void}) {
  const [api] = useState(()=>new ConversationApi())
  const active=useRef<AbortController|null>(null)
  const epoch=useRef(0)
  const heading=useRef<HTMLHeadingElement>(null)
  const [facts,setFacts]=useState<ScreeningFacts>({})
  const [result,setResult]=useState<Screening|null>(null)
  const [busy,setBusy]=useState(false)
  const [error,setError]=useState('')
  const [paused,setPaused]=useState(false)
  const t=text(language)
  const field=result?.status==='needs_information'?result.missing_fields[0] as Field:undefined
  const questions:Record<Field,string>={delivery_state:t.schemeState,pregnancy_delivery:t.schemeDelivery,delivery_facility:t.schemeFacility}
  const options:Record<Field,Array<[NonNullable<ScreeningFacts[Field]>,string]>>={
    delivery_state:[['IN-UP',t.schemeUP],['other',t.schemeElsewhere]],
    pregnancy_delivery:[[true,t.schemeYes],[false,t.schemeNo]],
    delivery_facility:[['government_subcentre',t.schemeSubcentre],['government_phc',t.schemePHC],
      ['government_chc',t.schemeCHC],['government_fru',t.schemeFRU],
      ['government_district_general_ward',t.schemeDistrict],['government_state_general_ward',t.schemeStateHospital],
      ['private',t.schemePrivate],['home',t.schemeHome],['other',t.schemeOther]],
  }
  const cancel=()=>{epoch.current++;active.current?.abort();active.current=null}
  async function check(next:ScreeningFacts) {
    cancel()
    const current=epoch.current
    setFacts(next);setResult(null);setError('');setPaused(false)
    if(!online){setBusy(false);setError('offline');return}
    const controller=new AbortController();active.current=controller;setBusy(true)
    const timeout=setTimeout(()=>controller.abort(),20000)
    try {
      const answer=await api.screen(next,language,controller.signal)
      if(current===epoch.current)setResult(answer)
    }catch(e){
      if(current===epoch.current)setError(e instanceof ApiError&&e.code==='rate_limited'?'limitError':
        e instanceof ApiError&&e.code==='session_unavailable'?'expired':'connectionError')
    }finally{
      clearTimeout(timeout)
      if(current===epoch.current){active.current=null;setBusy(false)}
    }
  }
  function restart(){cancel();void api.clear();if(onRestart)onRestart();else void check({})}
  useEffect(()=>{void check(initialLocation?{delivery_state:initialLocation}:{});return()=>{cancel();void api.clear()}},[])
  useEffect(()=>{if(!online){cancel();setBusy(false);setError('offline');setResult(null)}},[online])
  useEffect(()=>{if(!busy)heading.current?.focus()},[busy,field,paused,result?.status,error])
  useEffect(()=>{
    if(busy||!result&&!error){onVoiceStep?.(null);return}
    const extra:Record<string,string[]>={true:['yes','haan','हाँ','ಹೌದು'],false:['no','nahi','नहीं','ಇಲ್ಲ'],government_phc:['government PHC','PHC'],government_chc:['government CHC','CHC'],government_fru:['FRU'],private:['private hospital'],home:['home'],'IN-UP':['Uttar Pradesh'],other:['other']}
    const choices=field&&!paused&&!error?[
      ...options[field].map(([value,label])=>({label,aliases:extra[String(value)],select:()=>void check({...facts,[field]:value})})),
      {label:t.schemeUnsure,aliases:['not sure','I do not know'],select:()=>setPaused(true)},
    ]:[{label:t.schemeClose,aliases:['close','close scheme'],select:onClose}]
    const prompt=error?t.schemeConnection:paused?t.schemeUnknownBody:field?questions[field]:[result?.display_text,...result?.limitations??[]].join(' ')
    onVoiceStep?.({key:'check-'+(field??result?.status??'error')+'-'+String(paused),prompt,options:choices})
  },[busy,result,error,paused,language,onVoiceStep])

  return <section className="scheme-check" aria-labelledby="scheme-title">
    <h2 id="scheme-title">{t.schemeTitle}</h2>
    <p>{t.schemeScope}</p>
    <p className="scheme-person">{onVoiceStep?dialogueCopy[language].schemePerson:t.schemePerson}</p>
    {busy?<p role="status">{t.schemeChecking}</p>:<>
      <h3 ref={heading} tabIndex={-1} id="scheme-question">{error?t.schemeProblem:paused?t.schemeUnknownTitle:field?questions[field]:t.schemeResult}</h3>
      {error?<><p role="alert">{error==='connectionError'?t.schemeConnection:t[error as 'offline'|'expired'|'limitError']}</p>
        {error!=='expired'&&<button className="primary-button" disabled={!online} onClick={()=>void check(facts)}>{t.schemeRetry}</button>}</>:
      paused?<p>{t.schemeUnknownBody}</p>:
      field?<div className="scheme-choices" role="group" aria-labelledby="scheme-question">
        {options[field].map(([value,label])=><button key={String(value)} onClick={()=>void check({...facts,[field]:value})}>{label}</button>)}
        <button onClick={()=>setPaused(true)}>{t.schemeUnsure}</button>
      </div>:result?<p role="status">{result.display_text}</p>:null}
      {result&&<AnswerEvidence answer={result} t={t}/>}
      {!error&&!paused&&result?.status==='potential_match'&&result.application_guidance&&<SchemeApplication guidance={result.application_guidance} t={t}/>}
      {!error&&!paused&&result?.status==='potential_match'&&result.document_checklist&&<SchemeDocuments checklist={result.document_checklist} t={t}/>}
    </>}
    <div className="scheme-controls">
      {onRestart&&<button className="text-button" onClick={restart}>{t.schemeChangePlace}</button>}
      <button className="text-button" onClick={restart}>{t.schemeRestart}</button>
      <button className="text-button" onClick={onClose}>{t.schemeClose}</button>
    </div>
  </section>
}
