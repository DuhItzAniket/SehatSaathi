import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, expect, it, vi } from 'vitest'
import { useConversation } from './useConversation'
afterEach(()=>{cleanup();vi.unstubAllGlobals()})
it('keeps the draft and reuses a turn ID after a failed request',async()=>{
  const turns:any[]=[]
  vi.stubGlobal('fetch',vi.fn(async(path:string,options:RequestInit)=>{
    if(path==='/api/sessions') return new Response(JSON.stringify({session_id:'s',ownership_token:'secret',expires_in_seconds:1800}))
    if(options.method==='DELETE') return new Response(null,{status:204})
    const body=JSON.parse(options.body as string);turns.push(body)
    if(turns.length===1) return new Response(JSON.stringify({error_code:'temporary_failure'}),{status:503})
    return new Response(JSON.stringify({...body,answer_id:'a',display_text:'App help',evidence_items:[]}))
  }))
  const {result}=renderHook(()=>useConversation('en'))
  act(()=>result.current.setDraft('How does this work?'))
  await act(()=>result.current.send())
  expect(result.current.draft).toBe('How does this work?')
  expect(result.current.error).toBe('connectionError')
  await act(()=>result.current.send())
  expect(turns[0].turn_id).toBe(turns[1].turn_id)
  expect(result.current.draft).toBe('')
  expect(result.current.messages).toHaveLength(1)
})
