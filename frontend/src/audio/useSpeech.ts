import { useEffect,useRef,useState } from 'react'
import type { Answer } from '../api'
import type { Language } from '../i18n'

export function matchingLocalVoice(voices:SpeechSynthesisVoice[],language:string) {
  const wanted=language.toLowerCase()
  return voices.find(v=>v.localService&&v.lang.toLowerCase()===wanted) ?? voices.find(v=>v.localService&&v.lang.toLowerCase().split('-')[0]===wanted.split('-')[0])
}
const voiceLocale:Record<Language,string>={en:'en-IN',hi:'hi-IN',kn:'kn-IN','hi-en':'en-IN'}
export function useSpeech() {
  const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([])
  const [speakingId,setSpeakingId]=useState<string|null>(null)
  const [error,setError]=useState(false)
  const epoch=useRef(0), pending=useRef<AbortController|null>(null)
  const context=useRef<AudioContext|null>(null), source=useRef<AudioBufferSourceNode|null>(null)
  const settle=useRef<((ok:boolean)=>void)|null>(null)
  const stop=()=>{epoch.current++;pending.current?.abort();pending.current=null;source.current?.stop();source.current=null;window.speechSynthesis?.cancel();settle.current?.(false);settle.current=null;setSpeakingId(null)}
  const prepare=()=>{try {context.current??=new AudioContext();void context.current.resume().catch(()=>{})}catch{/* Native browser voice may still be available. */}}
  useEffect(()=>{
    const synth=window.speechSynthesis
    const update=()=>setVoices(synth?.getVoices()??[])
    const leave=()=>stop()
    const hidden=()=>{if(document.hidden)stop()}
    update();synth?.addEventListener('voiceschanged',update);window.addEventListener('pagehide',leave);document.addEventListener('visibilitychange',hidden)
    return()=>{stop();void context.current?.close().catch(()=>{});context.current=null;synth?.removeEventListener('voiceschanged',update);window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',hidden)}
  },[])
  const canRead=(language:Language)=>Boolean(matchingLocalVoice(voices,voiceLocale[language])||(typeof Worker!=='undefined'&&typeof AudioContext!=='undefined'))
  const read=(text:string,language:Language,id='voice-prompt'):Promise<boolean>=>{
    stop();setError(false)
    if(!text.trim()||text.length>4000||!canRead(language)){setError(true);return Promise.resolve(false)}
    const current=epoch.current,controller=new AbortController();pending.current=controller
    setSpeakingId(id)
    return new Promise(resolve=>{
      const finish=(ok:boolean)=>{clearTimeout(timeout);if(settle.current===finish)settle.current=null;if(current===epoch.current){pending.current=null;setSpeakingId(null);if(!ok)setError(true)}resolve(ok)}
      settle.current=finish
      const timeout=setTimeout(()=>{if(current===epoch.current){stop();setError(true)}},180000)
      const voice=matchingLocalVoice(voices,voiceLocale[language])
      if(voice&&window.speechSynthesis){
        // Short chunks avoid browser engines stalling on a long single utterance.
        const chunks=text.match(/[^.!?।]+[.!?।]*\s*/gu)??[text]
        const queue=chunks.flatMap(chunk=>chunk.match(/[\s\S]{1,180}(?:\s|$)|[\s\S]{1,180}/g)??[])
        const next=()=>{
          if(current!==epoch.current)return
          const chunk=queue.shift();if(!chunk){finish(true);return}
          try {
            const utterance=new SpeechSynthesisUtterance(chunk)
            utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=.92
            utterance.onend=next;utterance.onerror=()=>{if(current===epoch.current)finish(false)}
            window.speechSynthesis.speak(utterance)
          } catch {finish(false)}
        }
        next();return
      }
      void (async()=>{
        try {
          prepare();if(!context.current)throw new Error('no_audio')
          await context.current.resume()
          const {synthesizeLocal}=await import('./localVoice')
          const wav=await synthesizeLocal(text,language,controller.signal)
          if(current!==epoch.current)return
          const buffer=await context.current.decodeAudioData(wav)
          if(current!==epoch.current)return
          if(context.current.state!=='running')throw new Error('playback_blocked')
          const node=context.current.createBufferSource();source.current=node;node.buffer=buffer;node.connect(context.current.destination)
          node.onended=()=>{if(source.current===node)source.current=null;if(current===epoch.current)finish(true)}
          node.start()
        }catch {if(current===epoch.current)finish(false)}
      })()
    })
  }
  const available=(answer:Answer)=>canRead(answer.response_language)
  const play=(answer:Answer)=>{prepare();return read(answer.speech_text??[answer.display_text,...answer.limitations].join(' '),answer.response_language,answer.answer_id)}
  return {speakingId,error,available,canRead,read,play,prepare,stop}
}
