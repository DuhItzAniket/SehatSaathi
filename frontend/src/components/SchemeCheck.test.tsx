import { act,cleanup,render,screen,waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach,expect,it,vi } from 'vitest'
import { SchemeCheck } from './SchemeCheck'
import type { Screening } from '../api'

afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
function network({failAt=0,delayAt=0,unavailable=false}={}) {
 const requests:any[]=[]
 let release:()=>void=()=>{}
 let sessions=0
 const fetch=vi.fn(async(path:string,options:RequestInit={})=>{
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:`synthetic-session-${++sessions}`,ownership_token:'synthetic-token',expires_in_seconds:1800}))
  if(options.method==='DELETE')return new Response(null,{status:204})
  const body=JSON.parse(options.body as string);requests.push(body)
  const n=requests.length
  if(n===delayAt)await new Promise<void>(resolve=>{release=resolve})
  if(n===failAt)return new Response(JSON.stringify({error_code:'request_failed'}),{status:503})
  const missing=['delivery_state','pregnancy_delivery','delivery_facility'].filter(k=>body.facts[k]===undefined)
  const status=unavailable?'unavailable':body.facts.delivery_state==='other'?'outside_supported_scope':missing.length?'needs_information':'potential_match'
  const result:Screening={application_guidance:null,document_checklist:status==='potential_match'?{scope:'partial_source_notes',introduction:'Synthetic document introduction.',items:[{id:'test-card',choices:[{id:'test-card',label:'Synthetic test card',evidence:{source_id:'test',title:'Synthetic document source',publisher:'Synthetic',url:'https://nhm.gov.in/synthetic-test',section:'Synthetic section',verified_at:'2026-10-11',relationship:'supports_answer'}}]}],limitations:['Synthetic partial list; confirm locally.']}:null,request_id:body.request_id,scheme_id:'jsy-up-public-v1',rule_version:unavailable?null:'a'.repeat(64),response_language:body.response_language,status,
   display_text:status==='potential_match'?'Synthetic possible match; not approval.':status==='outside_supported_scope'?'Synthetic unsupported branch; not rejection.':'Synthetic incomplete or unavailable.',
   missing_fields:status==='needs_information'?missing:[],limitations:unavailable?[]:['Synthetic source limit.'],evidence_items:unavailable?[]:[{source_id:'synthetic',title:'Synthetic source',publisher:'Test publisher',url:'https://example.org/synthetic',section:'Test section',verified_at:'2026-10-10',relationship:'supports_answer'}]}
  return new Response(JSON.stringify(result))
 })
 vi.stubGlobal('fetch',fetch)
 return {requests,fetch,release:()=>release()}
}
const setup=()=>{const user=userEvent.setup();render(<SchemeCheck language="en" online onClose={()=>{}}/>);return user}

it('asks one relevant question at a time and keeps source limits with the result',async()=>{
 const {requests}=network();const user=setup()
 const firstQuestion=await screen.findByRole('heading',{name:'In which state is the delivery care?'})
 await waitFor(()=>expect(firstQuestion).toHaveFocus())
 expect(screen.queryByRole('button',{name:'Yes'})).toBeNull()
 await user.click(screen.getByRole('button',{name:'Uttar Pradesh'}))
 await screen.findByRole('heading',{name:'Is this about a pregnant woman’s delivery?'})
 expect(screen.queryByRole('button',{name:'Government Primary Health Centre (PHC)'})).toBeNull()
 await user.click(screen.getByRole('button',{name:'Yes'}))
 await user.click(await screen.findByRole('button',{name:'Government Primary Health Centre (PHC)'}))
 expect(await screen.findByText('Synthetic possible match; not approval.')).toBeInTheDocument()
 expect(screen.queryByRole('button',{name:'Not sure'})).toBeNull()
 expect(screen.getByText('Synthetic source limit.')).toBeInTheDocument()
 expect(screen.getByRole('heading',{name:'Documents to ask about'})).toBeInTheDocument()
 expect(screen.getByText('Synthetic test card')).toBeInTheDocument()
 expect(screen.getByText('Synthetic partial list; confirm locally.')).toBeInTheDocument()
 expect(requests.map(r=>r.facts)).toEqual([{}, {delivery_state:'IN-UP'}, {delivery_state:'IN-UP',pregnancy_delivery:true}, {delivery_state:'IN-UP',pregnancy_delivery:true,delivery_facility:'government_phc'}])
 await user.click(screen.getByRole('button',{name:'Start again / another person'}))
 await screen.findByRole('button',{name:'Uttar Pradesh'})
 expect(screen.queryByText('Synthetic test card')).toBeNull()
})
it('stops at an unsupported state without asking about pregnancy',async()=>{
 const {requests}=network();const user=setup()
 await user.click(await screen.findByRole('button',{name:'Another state or place'}))
 expect(await screen.findByText('Synthetic unsupported branch; not rejection.')).toBeInTheDocument()
 expect(screen.queryByRole('button',{name:'Yes'})).toBeNull()
 expect(requests).toHaveLength(2)
})
it('lets the user stop at not sure without submitting a false answer',async()=>{
 const {requests}=network();const user=setup()
 await user.click(await screen.findByRole('button',{name:'Not sure'}))
 expect(screen.getByRole('heading',{name:'It is okay to be unsure'})).toHaveFocus()
 expect(screen.queryByRole('button',{name:'Not sure'})).toBeNull()
 expect(requests).toHaveLength(1)
})
it('clears facts for another person and ignores the previous late response',async()=>{
 const {requests,release}=network({delayAt:2});const user=setup()
 await user.click(await screen.findByRole('button',{name:'Uttar Pradesh'}))
 await user.click(screen.getByRole('button',{name:'Start again / another person'}))
 await screen.findByRole('heading',{name:'In which state is the delivery care?'})
 await act(async()=>release())
 expect(screen.queryByRole('button',{name:'Yes'})).toBeNull()
 expect(requests.at(-1).facts).toEqual({})
 expect(requests.at(-1).session_id).not.toBe(requests[1].session_id)
})
it('retries a failed request with the chosen facts intact',async()=>{
 const {requests}=network({failAt:2});const user=setup()
 await user.click(await screen.findByRole('button',{name:'Uttar Pradesh'}))
 await screen.findByRole('alert')
 await user.click(screen.getByRole('button',{name:'Try again'}))
 await screen.findByRole('button',{name:'Yes'})
 expect(requests[1].facts).toEqual(requests[2].facts)
})
it('withdraws questions when the server reports unavailable',async()=>{
 network({unavailable:true});setup()
 await screen.findByText('Synthetic incomplete or unavailable.')
 expect(screen.queryByRole('button',{name:'Not sure'})).toBeNull()
 expect(screen.queryByText('Synthetic source')).toBeNull()
})
it('uses a new empty session when the language key changes',async()=>{
 const {requests}=network();const user=userEvent.setup()
 const view=render(<SchemeCheck key="en" language="en" online onClose={()=>{}}/>)
 await user.click(await screen.findByRole('button',{name:'Uttar Pradesh'}))
 await screen.findByRole('button',{name:'Yes'})
 view.rerender(<SchemeCheck key="hi-en" language="hi-en" online onClose={()=>{}}/>)
 await screen.findByRole('heading',{name:'Delivery ki dekhbhaal kis rajya mein hai?'})
 expect(requests.at(-1).response_language).toBe('hi-en')
 expect(requests.at(-1).facts).toEqual({})
 expect(requests.at(-1).session_id).not.toBe(requests[1].session_id)
})
it('unmount aborts work and removes its session',async()=>{
 const {fetch}=network();const view=render(<SchemeCheck language="en" online onClose={()=>{}}/>)
 await screen.findByRole('button',{name:'Uttar Pradesh'});view.unmount()
 expect(fetch.mock.calls.some(([,options])=>options?.method==='DELETE')).toBe(true)
})
it('offers an offline retry without sending facts until connected',async()=>{
 const {requests}=network();const user=userEvent.setup()
 const view=render(<SchemeCheck language="en" online={false} onClose={()=>{}}/>)
 expect(screen.getByRole('button',{name:'Try again'})).toBeDisabled()
 expect(requests).toHaveLength(0)
 view.rerender(<SchemeCheck language="en" online onClose={()=>{}}/>)
 await user.click(screen.getByRole('button',{name:'Try again'}))
 await screen.findByRole('button',{name:'Uttar Pradesh'})
 expect(requests[0].facts).toEqual({})
})
