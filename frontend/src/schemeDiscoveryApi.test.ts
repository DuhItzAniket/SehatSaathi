import { afterEach,expect,it,vi } from 'vitest'
import { ConversationApi } from './api'
import { isDiscovery } from './validateApi'

afterEach(()=>{vi.restoreAllMocks();vi.unstubAllGlobals()})
const item={scheme_id:'jsy-up-public-v1',location:'IN-UP',rule_version:'a'.repeat(64),limitations:['Synthetic scope'],
 evidence_items:[{source_id:'synthetic',title:'Synthetic source',publisher:'Test',url:'https://nhm.gov.in/synthetic',verified_at:'2026-10-15',section:'Test section',relationship:'supports_answer'}]}
const result={request_id:'synthetic-request',response_language:'en',location:'IN-UP',status:'available',items:[item]}

it('requires a current, scoped, sourced listing and distinguishes empty coverage from failure',()=>{
 expect(isDiscovery(result)).toBe(true)
 expect(isDiscovery({...result,location:'other',status:'no_coverage',items:[]})).toBe(true)
 expect(isDiscovery({...result,status:'unavailable',items:[]})).toBe(true)
 for(const change of [{status:'eligible'},{status:'no_coverage'},{location:'IN-KA'},{location:'other'},
  {items:[]},{items:[item,item]},{response_language:'ta'},{request_id:''},
  {items:[{...item,scheme_id:'unreviewed'}]},{items:[{...item,location:'other'}]},
  {items:[{...item,rule_version:null}]},{items:[{...item,limitations:[]}]},
  {items:[{...item,evidence_items:[]}]},{items:[{...item,evidence_items:[{...item.evidence_items[0],url:'https://unreviewed.example/source'}]}]}]){
  expect(isDiscovery({...result,...change})).toBe(false)
 }
})

it('keeps the selected place out of URLs, storage and cookies and sends no personal facts',async()=>{
 const save=vi.spyOn(Storage.prototype,'setItem');const calls:{path:string;options:RequestInit}[]=[]
 vi.stubGlobal('fetch',vi.fn(async(path:string,options:RequestInit)=>{
  calls.push({path,options})
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:'synthetic-session',ownership_token:'synthetic-secret',expires_in_seconds:1800}))
  if(options.method==='DELETE')return new Response(null,{status:204})
  const body=JSON.parse(options.body as string)
  return new Response(JSON.stringify({...result,request_id:body.request_id,response_language:body.response_language}))
 }))
 const api=new ConversationApi();await api.discover('IN-UP','kn',new AbortController().signal);await api.clear()
 expect(save).not.toHaveBeenCalled()
 expect(JSON.parse(calls[1].options.body as string)).toEqual({request_id:expect.any(String),session_id:'synthetic-session',response_language:'kn',location:'IN-UP'})
 for(const call of calls){
  expect(call.path).not.toContain('IN-UP');expect(call.path).not.toContain('synthetic-secret')
  expect(call.options.cache).toBe('no-store');expect(call.options.credentials).toBe('omit')
 }
 expect((calls[1].options.headers as Record<string,string>).Authorization).toBe('Bearer synthetic-secret')
})

it.each(['request','language','place'])('rejects a mismatched %s in the discovery response',async mismatch=>{
 vi.stubGlobal('fetch',vi.fn(async(path:string,options:RequestInit)=>{
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:'synthetic-session',ownership_token:'synthetic-secret',expires_in_seconds:1800}))
  const body=JSON.parse(options.body as string)
  return new Response(JSON.stringify({...result,request_id:mismatch==='request'?'wrong':body.request_id,
   response_language:mismatch==='language'?'kn':'en',...(mismatch==='place'?{location:'other',status:'no_coverage',items:[]}:{})}))
 }))
 await expect(new ConversationApi().discover('IN-UP','en',new AbortController().signal)).rejects.toMatchObject({code:'invalid_response'})
})
