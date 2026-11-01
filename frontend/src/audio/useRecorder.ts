import { useEffect,useReducer,useRef,useState } from 'react'
import { BoundedRecorder } from './recorder'
import type { Transcript } from '../api'
import { audioReducer,initialAudio } from './state'
export function useRecorder() {
  const [state,dispatch]=useReducer(audioReducer,initialAudio)
  const epoch=useRef(0)
  const upload=useRef<AbortController|null>(null)
  const recorder=useRef<BoundedRecorder|null>(null)
  const [level,setLevel]=useState(0)
  const [seconds,setSeconds]=useState(0)
  const [url,setUrl]=useState('')
  const reset=()=>{epoch.current++;upload.current?.abort();recorder.current?.cancel();dispatch({type:'RESET',epoch:epoch.current});setLevel(0);setSeconds(0)}
  const start=(transcribe?:(blob:Blob,signal:AbortSignal)=>Promise<Transcript>,autoSubmit?:(text:string)=>Promise<boolean|undefined>)=>{
    upload.current?.abort()
    const current=++epoch.current
    // Cleanup can invalidate callbacks without rendering (including StrictMode).
    // Use the same generation for the reducer and recorder callbacks.
    dispatch({type:'START',epoch:current});setLevel(0);setSeconds(0)
    recorder.current?.cancel()
    let completed=false
    recorder.current=new BoundedRecorder({
      onStarted:()=>dispatch({type:'RECORDING',epoch:current}),
      onComplete:blob=>{
        if(epoch.current!==current || completed)return
        completed=true
        if(!transcribe){dispatch({type:'PRACTICE',epoch:current,blob});return}
        dispatch({type:'UPLOADING',epoch:current})
        const controller=new AbortController();upload.current=controller
        const timeout=setTimeout(()=>controller.abort(),35000)
        void transcribe(blob,controller.signal).then(async result=>{
          if(epoch.current!==current || controller.signal.aborted)return
          dispatch({type:'TRANSCRIPT',epoch:current,text:result.text})
          if(autoSubmit && result.text.trim()){
            const sent=await autoSubmit(result.text).catch(()=>false)
            if(sent && epoch.current===current)reset()
          }
        }).catch(()=>{if(epoch.current===current)dispatch({type:'FAIL',epoch:current,error:'voiceError'})})
          .finally(()=>{clearTimeout(timeout);if(upload.current===controller)upload.current=null})
      },
      onError:error=>dispatch({type:'FAIL',epoch:current,error}),
      onMeter:(v,s)=>{if(epoch.current===current){setLevel(v);setSeconds(s)}},
    },30,4194304,Boolean(transcribe))
    void recorder.current.start()
  }
  useEffect(()=>{
    if(!state.blob){setUrl('');return}
    const objectUrl=URL.createObjectURL(state.blob);setUrl(objectUrl)
    return()=>URL.revokeObjectURL(objectUrl)
  },[state.blob])
  useEffect(()=>{
    const leave=()=>reset()
    const hidden=()=>{if(document.hidden)reset()}
    window.addEventListener('pagehide',leave);document.addEventListener('visibilitychange',hidden)
    return()=>{epoch.current++;upload.current?.abort();recorder.current?.cancel();window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',hidden)}
  },[])
  return {state,level,seconds,url,start,edit:(text:string)=>dispatch({type:'EDIT',text}),stop:()=>recorder.current?.stop(),reset}
}
