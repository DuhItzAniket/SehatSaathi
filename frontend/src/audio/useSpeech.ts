import { useEffect,useRef,useState } from 'react'
import type { Answer } from '../api'
export function matchingLocalVoice(voices:SpeechSynthesisVoice[],language:string) {
  const wanted=language.toLowerCase()
  return voices.find(v=>v.localService&&v.lang.toLowerCase()===wanted) ?? voices.find(v=>v.localService&&v.lang.toLowerCase().split('-')[0]===wanted.split('-')[0])
}
export function useSpeech() {
  const [voices,setVoices]=useState<SpeechSynthesisVoice[]>([])
  const [speakingId,setSpeakingId]=useState<string|null>(null)
  const [error,setError]=useState(false)
  const epoch=useRef(0)
  const stop=()=>{epoch.current++;window.speechSynthesis?.cancel();setSpeakingId(null)}
  useEffect(()=>{
    const synth=window.speechSynthesis
    if(!synth) return
    const update=()=>setVoices(synth.getVoices())
    const leave=()=>stop()
    const hidden=()=>{if(document.hidden)stop()}
    update();synth.addEventListener('voiceschanged',update);window.addEventListener('pagehide',leave);document.addEventListener('visibilitychange',hidden)
    return()=>{epoch.current++;synth.cancel();synth.removeEventListener('voiceschanged',update);window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',hidden)}
  },[])
  const available=(answer:Answer)=>Boolean(answer.speech_text&&answer.speech_language&&matchingLocalVoice(voices,answer.speech_language))
  const play=(answer:Answer)=>{
    stop();setError(false)
    const voice=answer.speech_language?matchingLocalVoice(voices,answer.speech_language):undefined
    if(!voice||!answer.speech_text||!window.speechSynthesis){setError(true);return}
    const current=epoch.current
    const utterance=new SpeechSynthesisUtterance(answer.speech_text)
    utterance.voice=voice;utterance.lang=voice.lang;utterance.rate=.92
    utterance.onstart=()=>{if(current===epoch.current)setSpeakingId(answer.answer_id)}
    utterance.onend=()=>{if(current===epoch.current)setSpeakingId(null)}
    utterance.onerror=()=>{if(current===epoch.current){setSpeakingId(null);setError(true)}}
    window.speechSynthesis.speak(utterance)
  }
  return {speakingId,error,available,play,stop}
}
