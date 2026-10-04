import { afterEach,expect,it,vi } from 'vitest'
import { ConversationApi } from './api'
afterEach(()=>{vi.restoreAllMocks();vi.unstubAllGlobals()})
it('keeps text out of URLs and storage and sends tokens only in headers',async()=>{
 const storage=vi.spyOn(Storage.prototype,'setItem')
 const seen:{path:string;options:RequestInit}[]=[]
 vi.stubGlobal('fetch',vi.fn(async(path:string,options:RequestInit)=>{
  seen.push({path,options})
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:'synthetic-session',ownership_token:'synthetic-secret',expires_in_seconds:1800}))
  if(options.method==='DELETE')return new Response(null,{status:204})
  const body=JSON.parse(options.body as string)
  return new Response(JSON.stringify({...body,answer_id:'a',kb_version:'test',kind:'answer',display_text:'Synthetic reply',speech_text:null,speech_language:null,evidence_items:[],limitations:[],next_actions:[]}))
 }))
 const api=new ConversationApi()
 await api.send('SYNTHETIC_PRIVATE_SENTINEL','en',crypto.randomUUID(),new AbortController().signal)
 await api.clear()
 expect(storage).not.toHaveBeenCalled()
 for(const request of seen){
  expect(request.path).not.toContain('SYNTHETIC_PRIVATE_SENTINEL')
  expect(request.path).not.toContain('synthetic-secret')
  expect(request.options.cache).toBe('no-store')
  expect(request.options.credentials).toBe('omit')
 }
 expect((seen[1].options.headers as Record<string,string>).Authorization).toBe('Bearer synthetic-secret')
})
