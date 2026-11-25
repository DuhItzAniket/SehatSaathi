import { useEffect, useRef, useState } from 'react'
import { ApiError, ConversationApi, type Answer } from './api'
import type { Language } from './i18n'
export type Exchange = {id:string;question:string;answer:Answer}

export function useConversation(language:Language) {
  const api = useRef(new ConversationApi())
  const active = useRef<AbortController|null>(null)
  const epoch = useRef(0)
  const retry = useRef<{key:string;id:string}|null>(null)
  const [draft,setDraft] = useState('')
  const [messages,setMessages] = useState<Exchange[]>([])
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  const cancel = () => {epoch.current++;active.current?.abort();active.current=null;setBusy(false)}
  const clear = () => {cancel();setDraft('');setMessages([]);setError('');retry.current=null;void api.current.clear()}
  useEffect(() => () => {epoch.current++;active.current?.abort();void api.current.clear()}, [])

  async function send(inputMode:'text'|'voice'='text',confirmedText?:string,autoSendConsented=false,onAnswer?:(answer:Answer)=>void) {
    const question = (confirmedText??draft).trim()
    if (!question || active.current) return
    if(navigator.onLine===false){setError('offline');return}
    if (question.length>2000) {setError('tooLong');return}
    const controller = new AbortController()
    active.current=controller
    const current = ++epoch.current
    const key = JSON.stringify([question,language,inputMode])
    const turnId = retry.current?.key===key ? retry.current.id : crypto.randomUUID()
    retry.current={key,id:turnId}
    setBusy(true);setError('')
    const timeout=setTimeout(()=>controller.abort(),20000)
    try {
      const answer=await api.current.send(question,language,turnId,controller.signal,inputMode,autoSendConsented)
      if(current!==epoch.current) return
      setMessages(previous=>[...previous,{id:turnId,question,answer}].slice(-6))
      onAnswer?.(answer)
      // A fixed topic button or reviewed voice turn must not erase an unrelated typed draft.
      if(confirmedText===undefined)setDraft('')
      retry.current=null
      return true
    } catch(e) {
      if(current!==epoch.current) return
      setError(e instanceof ApiError && e.code==='rate_limited'?'limitError':e instanceof ApiError && ['session_unavailable','conversation_limit'].includes(e.code)?'expired':'connectionError')
    } finally {
      clearTimeout(timeout)
      if(current===epoch.current) {active.current=null;setBusy(false)}
    }
  }
  return {draft,setDraft,messages,busy,error,send,cancel,clear,transcribe:(blob:Blob,version:string,signal:AbortSignal)=>api.current.transcribe(blob,language,version,signal)}
}
