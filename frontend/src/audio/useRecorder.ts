import { useEffect,useReducer,useRef,useState } from 'react'
import { BoundedRecorder } from './recorder'
import { audioReducer,initialAudio } from './state'
export function useRecorder() {
  const [state,dispatch]=useReducer(audioReducer,initialAudio)
  const epoch=useRef(0)
  const recorder=useRef<BoundedRecorder|null>(null)
  const [level,setLevel]=useState(0)
  const [seconds,setSeconds]=useState(0)
  const [url,setUrl]=useState('')
  const reset=()=>{epoch.current++;recorder.current?.cancel();dispatch({type:'RESET'});setLevel(0);setSeconds(0)}
  const start=()=>{
    const current=++epoch.current
    dispatch({type:'START'});setLevel(0);setSeconds(0)
    recorder.current?.cancel()
    recorder.current=new BoundedRecorder({
      onStarted:()=>dispatch({type:'RECORDING',epoch:current}),
      onComplete:blob=>dispatch({type:'PRACTICE',epoch:current,blob}),
      onError:error=>dispatch({type:'FAIL',epoch:current,error}),
      onMeter:(v,s)=>{if(epoch.current===current){setLevel(v);setSeconds(s)}},
    })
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
    return()=>{epoch.current++;recorder.current?.cancel();window.removeEventListener('pagehide',leave);document.removeEventListener('visibilitychange',hidden)}
  },[])
  return {state,level,seconds,url,start,stop:()=>recorder.current?.stop(),reset}
}
