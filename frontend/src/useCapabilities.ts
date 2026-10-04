import { useEffect,useRef,useState } from 'react'
import { isVoiceCapabilities, type VoiceCapabilities } from './voiceCapabilities'
export function useCapabilities(){
  const [capabilities,setCapabilities]=useState<VoiceCapabilities|null>(null)
  const pending=useRef<AbortController|null>(null)
  const refresh=async()=>{
    pending.current?.abort()
    const controller=new AbortController();pending.current=controller
    const timeout=setTimeout(()=>controller.abort(),5000)
    try {
      const response=await fetch('/api/capabilities',{signal:controller.signal,credentials:'omit',cache:'no-store'})
      const value=await response.json()
      if(pending.current!==controller)return
      if(!response.ok||!isVoiceCapabilities(value))throw new Error('invalid_capabilities')
      setCapabilities(value)
    }catch {if(pending.current===controller)setCapabilities(null)}
    finally{clearTimeout(timeout)}
  }
  useEffect(()=>{void refresh();return()=>{pending.current?.abort();pending.current=null}},[])
  return {capabilities,refresh}
}
