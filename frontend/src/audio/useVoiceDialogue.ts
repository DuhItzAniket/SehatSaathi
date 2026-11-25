import {useCallback,useEffect,useRef,useState} from 'react'
import type {Answer} from '../api'
import type {Language} from '../i18n'
import type {useRecorder} from './useRecorder'
import type {useSpeech} from './useSpeech'
import type {useConversation} from '../useConversation'
import {careCopy,hospitalSearchUrl} from '../careCopy'
import {dialogueCopy} from './dialogueCopy'
import {matchVoiceOption,possiblePlace,voiceIntent,type VoiceStep} from './dialogueIntent'

type Options={language:Language;ready:boolean;version:string;audio:ReturnType<typeof useRecorder>;speech:ReturnType<typeof useSpeech>;chat:ReturnType<typeof useConversation>;openScheme:()=>void;openMap?:(url:string)=>void}
export function useVoiceDialogue(options:Options){
 const latest=useRef(options);latest.current=options
 const running=useRef(false),generation=useRef(0),utterance=useRef(0),count=useRef(0)
 const session=useRef({language:options.language,version:options.version})
 const wait=useRef<ReturnType<typeof setTimeout>|null>(null),deadline=useRef<ReturnType<typeof setTimeout>|null>(null)
 const step=useRef<VoiceStep|null>(null),context=useRef<'question'|'menu'|'place'|'confirm'>('question')
 const lastPrompt=useRef(''),proposed=useRef('')
 const [active,setActive]=useState(false),[prompt,setPrompt]=useState(''),[heard,setHeard]=useState('')
 const [place,setPlace]=useState<{answerId:string;value:string}|null>(null)
 const [stage,setStage]=useState<'idle'|'listening'|'processing'|'speaking'>('idle')
 const end=useCallback(()=>{
  const wasRunning=running.current
  running.current=false;generation.current++;utterance.current++
  if(wait.current)clearTimeout(wait.current);if(deadline.current)clearTimeout(deadline.current)
  wait.current=null;deadline.current=null
  latest.current.audio.reset();latest.current.speech.stop();latest.current.chat.cancel()
  setActive(false);setStage('idle');if(wasRunning)setPrompt(dialogueCopy[latest.current.language].paused)
 },[])
 function listen(){
  const current=latest.current
  if(!running.current)return
  if(document.hidden||!current.ready||current.language!==session.current.language||current.version!==session.current.version||count.current>=10){end();return}
  count.current++;setStage('listening')
  current.audio.start((blob,signal)=>current.chat.transcribe(blob,session.current.version,signal),accept,{idleSeconds:10,onFailure:end})
 }
 async function say(value:string){
  if(!running.current)return
  const turn=++utterance.current,current=generation.current
  latest.current.audio.reset();lastPrompt.current=value;setPrompt(value);setStage('speaking')
  const ok=await latest.current.speech.read(value,session.current.language)
  if(!running.current||generation.current!==current||turn!==utterance.current)return
  if(!ok){end();return}
  // Half-duplex: never open the microphone while TTS is still playing.
  wait.current=setTimeout(()=>{wait.current=null;if(generation.current===current)listen()},500)
 }
 async function ask(question:string){
  if(!running.current)return false
  utterance.current++;if(wait.current)clearTimeout(wait.current);wait.current=null
  const current=generation.current
  latest.current.audio.reset();latest.current.speech.stop();setStage('processing')
  let answer:Answer|undefined
  const sent=await latest.current.chat.send('voice',question,true,value=>{answer=value})
  if(!running.current||current!==generation.current)return false
  if(!sent||!answer){end();latest.current.audio.review(question);return false}
  const copy=dialogueCopy[session.current.language]
  if(answer.next_actions.includes('open_hospital_search')&&answer.kind==='answer'&&!answer.evidence_items.length){
   context.current='place';proposed.current='';setPlace({answerId:answer.answer_id,value:''})
   void say([answer.display_text,...answer.limitations,copy.place].join(' '))
  }else if(answer.next_actions.includes('open_hospital_search')&&answer.kind==='insufficient_evidence'){
   context.current='menu';void say(answer.next_actions.includes('ask_adult_fever')?copy.menu:copy.menuLimited)
  }else{context.current='question';void say([answer.speech_text??[answer.display_text,...answer.limitations].join(' '),copy.next].join(' '))}
  return true
 }
 async function accept(words:string):Promise<boolean>{
  if(!running.current)return false
  setHeard(words);setStage('processing')
  const intent=voiceIntent(words),copy=dialogueCopy[session.current.language]
  if(intent==='stop'){end();return true}
  if(intent==='repeat'){void say(lastPrompt.current);return true}
  if(step.current){
   const option=matchVoiceOption(words,step.current.options)
   if(option){latest.current.audio.reset();option.select()}
   else void say(copy.uncertain+' '+step.current.prompt+' '+copy.choose+' '+step.current.options.map((item,index)=>`${index+1}. ${item.label}`).join('. '))
   return true
  }
  if(context.current==='confirm'){
   if(intent==='yes'){
    const url=hospitalSearchUrl(proposed.current);end()
    if(latest.current.openMap)latest.current.openMap(url);else window.location.assign(url)
    return true
   }
   if(intent==='no'){context.current='place';void say(copy.place);return true}
   void say(copy.uncertain+' '+copy.confirm(proposed.current));return true
  }
  if(intent==='hospital')return ask(careCopy[session.current.language].hospitalQuestion)
  if(intent==='scheme'){latest.current.audio.reset();latest.current.openScheme();return true}
  if(context.current==='menu'&&(intent==='fever'||intent==='cough')&&['en','hi-en'].includes(session.current.language))return ask(careCopy[session.current.language][intent==='fever'?'feverQuestion':'coughQuestion'])
  if(context.current==='place'){
   const value=intent==='near'?'':possiblePlace(words)
   if(value===null){void say(copy.uncertain+' '+copy.place);return true}
   proposed.current=value;setPlace(previous=>previous?{...previous,value}:null);context.current='confirm';void say(copy.confirm(value));return true
  }
  return ask(words)
 }
 const onStep=useCallback((value:VoiceStep|null)=>{
  step.current=value
  if(!running.current)return
  utterance.current++;if(wait.current)clearTimeout(wait.current)
  latest.current.audio.reset();latest.current.speech.stop()
  if(!value){setStage('processing');return}
  const copy=dialogueCopy[session.current.language]
  void say(value.prompt+(value.options.length?' '+copy.choose+' '+value.options.map((option,index)=>`${index+1}. ${option.label}`).join('. '):' '+copy.next))
 },[])
 const begin=()=>{
  end();session.current={language:options.language,version:options.version};count.current=0;context.current='question';setHeard('');setPrompt('')
  running.current=true;setActive(true);options.speech.prepare()
  deadline.current=setTimeout(end,10*60*1000)
  if(step.current)onStep(step.current);else listen()
 }
 useEffect(()=>{const leave=()=>end();const hidden=()=>{if(document.hidden)end()};window.addEventListener('pagehide',leave);document.addEventListener('visibilitychange',hidden);return()=>{end();window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',hidden)}},[end])
 useEffect(()=>{if(active&&!options.ready)end()},[active,options.ready,end])
 return {active,stage,prompt,heard,place,begin,end,ask,onStep,reset:()=>{end();setPrompt('');setHeard('');setPlace(null);step.current=null},setPlace:(value:string)=>setPlace(previous=>previous?{...previous,value}:null)}
}
