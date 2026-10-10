import { act,cleanup,render,screen,within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach,beforeEach,expect,it,vi } from 'vitest'
import App from './App'
import type { Answer,SpeechCapabilities } from './api'
import type { RecordingCallbacks } from './audio/recorder'
const recording=vi.hoisted(()=>({callbacks:null as RecordingCallbacks|null}))
vi.mock('./audio/recorder',()=>({BoundedRecorder:class{constructor(callbacks:RecordingCallbacks){recording.callbacks=callbacks}start(){recording.callbacks!.onStarted()}stop(){}cancel(){}}}))
beforeEach(()=>{
 Object.defineProperty(HTMLDialogElement.prototype,'showModal',{configurable:true,value:vi.fn(function(this:HTMLDialogElement){this.open=true})})
 Object.defineProperty(HTMLDialogElement.prototype,'close',{configurable:true,value:vi.fn(function(this:HTMLDialogElement){this.open=false})})
})
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
function network(cloud:boolean|'local'=false,failFirst=false,emergencyAction=false){
 const turns:any[]=[]
 const capabilities:SpeechCapabilities={profile:'LOCAL_PREVIEW',languages:[],text_enabled:true,recording_practice_enabled:true,transcription_enabled:Boolean(cloud),transcription_mode:cloud==='local'?'local':cloud?'cloud':null,transcription_languages:cloud?['en']:[],transcription_provider:cloud==='local'?'Local Whisper':cloud?'Groq':null,cloud_disclosure:cloud?'Synthetic disclosure':null,disclosure_version:cloud?'synthetic-v1':null,transcription_disclosures:cloud?{en:cloud==='local'?'Synthetic local computer disclosure':'Synthetic Groq disclosure'}:{},generation_enabled:false,clinical_rules_enabled:false,coverage:['app_help'],kb_version:'test',max_audio_seconds:30,max_audio_bytes:4194304,max_text_characters:2000}
 const fetch=vi.fn(async(path:string,options:RequestInit={})=>{
  if(path==='/api/capabilities')return new Response(JSON.stringify(capabilities))
  if(path==='/api/sessions')return new Response(JSON.stringify({session_id:'synthetic-session',ownership_token:'synthetic-token',expires_in_seconds:1800}))
  if(options.method==='DELETE')return new Response(null,{status:204})
  if(path==='/api/transcriptions'){
   const headers=options.headers as Record<string,string>
   expect(headers['X-Voice-Consent']).toBe('yes')
   return new Response(JSON.stringify({request_id:headers['X-Attempt-Id'],session_id:'synthetic-session',text:'Heard synthetic words',language:null,confidence:null,requires_confirmation:true}))
  }
  const body=JSON.parse(options.body as string);turns.push(body)
  if(failFirst&&turns.length===1)return new Response('{}',{status:503})
  const answer:Answer={request_id:body.request_id,turn_id:body.turn_id,session_id:body.session_id,answer_id:crypto.randomUUID(),kb_version:'test',kind:'answer',response_language:body.response_language,display_text:'Synthetic app response',speech_text:null,speech_language:null,evidence_items:[],limitations:['Synthetic test only'],next_actions:emergencyAction?['open_emergency_help']:[]}
  return new Response(JSON.stringify(answer))
 })
 vi.stubGlobal('fetch',fetch)
 return {turns,fetch}
}
it('opens contact options from an answer only after a user click',async()=>{
 network(false,false,true)
 const user=userEvent.setup();render(<App/>)
 await user.type(screen.getByRole('textbox',{name:'Or type your question'}),'emergency number')
 await user.click(screen.getByRole('button',{name:'Send'}))
 await screen.findByText('Synthetic app response')
 expect(screen.queryByRole('dialog')).toBeNull()
 await user.click(within(screen.getByRole('region',{name:'Conversation'})).getByRole('button',{name:'Need urgent help?'}))
 const dialog=screen.getByRole('dialog')
 expect(within(dialog).getByRole('link',{name:'Call 112'})).toHaveAttribute('href','tel:112')
})
it('sends a sample question, shows the reply and clears the whole conversation',async()=>{
 const {turns}=network()
 const user=userEvent.setup();render(<App/>)
 await user.click(screen.getByRole('button',{name:'How it works'}))
 expect(screen.getByRole('textbox',{name:'Or type your question'})).toHaveValue('How does this work?')
 await user.click(screen.getByRole('button',{name:'Send'}))
 expect(await screen.findByText('Synthetic app response')).toBeInTheDocument()
 expect(turns[0].input_mode).toBe('text')
 await user.click(within(screen.getByRole('contentinfo')).getByRole('button',{name:'Clear and start again'}))
 expect(screen.queryByText('Synthetic app response')).toBeNull()
 expect(screen.getByRole('textbox',{name:'Or type your question'})).toHaveValue('')
})
it('focuses the preserved draft after closing voice options without sending it',async()=>{
 const {turns,fetch}=network()
 const user=userEvent.setup();render(<App/>)
 const input=screen.getByRole('textbox',{name:'Or type your question'})
 await user.type(input,'A sample question')
 const launch=screen.getByRole('button',{name:'Tap to speak'})
 await user.click(launch)
 // Native dialog close restores the opener before typing can take focus.
 vi.spyOn(HTMLDialogElement.prototype,'close').mockImplementation(function(this:HTMLDialogElement){this.open=false;launch.focus()})
 await user.click(screen.getByRole('button',{name:'I’ll type instead'}))
 expect(input).toHaveFocus()
 expect(input).toHaveValue('A sample question')
 expect(screen.queryByRole('dialog')).toBeNull()
 expect(turns).toHaveLength(0)
 expect(fetch.mock.calls.some(([path])=>path==='/api/transcriptions')).toBe(false)
})
it('preserves a failed draft, retries the same turn and switches the UI language',async()=>{
 const {turns}=network(false,true)
 const user=userEvent.setup();render(<App/>)
 await user.type(screen.getByRole('textbox',{name:'Or type your question'}),'Synthetic retry')
 await user.click(screen.getByRole('button',{name:'Send'}))
 expect(await screen.findByRole('alert')).toHaveTextContent('Your question is still here')
 expect(screen.getByRole('textbox')).toHaveValue('Synthetic retry')
 await user.click(screen.getByRole('button',{name:'Send'}))
 await screen.findByText('Synthetic app response')
 expect(turns[0].turn_id).toBe(turns[1].turn_id)
 await user.selectOptions(screen.getByRole('combobox'), 'hi-en')
 expect(document.documentElement.lang).toBe('hi-Latn-IN')
 expect(screen.getByRole('heading',{level:1})).toHaveTextContent('Main kaise madad')
})
it('requires consent, then edited transcript confirmation before sending a voice question',async()=>{
 const {turns}=network(true)
 const user=userEvent.setup();render(<App/>)
 await user.click(screen.getByRole('button',{name:'Tap to speak'}))
 await user.click(await screen.findByRole('button',{name:'I agree — start recording'}))
 expect(turns).toHaveLength(0)
 await act(async()=>recording.callbacks!.onComplete(new Blob(['synthetic-audio'],{type:'audio/webm'})))
 const transcript=await screen.findByRole('textbox',{name:'Check your words'})
 expect(transcript).toHaveValue('Heard synthetic words')
 await user.clear(transcript);await user.type(transcript,'Corrected synthetic words')
 expect(turns).toHaveLength(0)
 await user.click(within(screen.getByRole('region',{name:'Check your words'})).getByRole('button',{name:'Send'}))
 await screen.findByText('Synthetic app response')
 expect(turns[0].text).toBe('Corrected synthetic words')
 expect(turns[0].input_mode).toBe('voice')
 expect(turns[0].transcript_confirmed).toBe(true)
 expect(screen.queryByRole('textbox',{name:'Check your words'})).toBeNull()
})

it('describes local processing and leaves the resulting words for confirmation',async()=>{
 const {turns}=network('local')
 const user=userEvent.setup();render(<App/>)
 await user.click(screen.getByRole('button',{name:'Tap to speak'}))
 expect(await screen.findByText('Synthetic local computer disclosure')).toBeInTheDocument()
 await user.click(screen.getByRole('button',{name:'I agree — start recording'}))
 expect(screen.getByText('Recording. The computer running this app will turn your voice into words.')).toBeInTheDocument()
 expect(screen.queryByText('Recording. Groq will turn your voice into words.')).toBeNull()
 await act(async()=>recording.callbacks!.onComplete(new Blob(['synthetic-audio'],{type:'audio/webm'})))
 expect(await screen.findByRole('textbox',{name:'Check your words'})).toHaveValue('Heard synthetic words')
 expect(turns).toHaveLength(0)
})

it('offers typing or practice when local speech has no Hinglish support',async()=>{
 const {fetch}=network('local')
 const user=userEvent.setup();render(<App/>)
 await user.selectOptions(screen.getByRole('combobox'),'hi-en')
 await user.click(screen.getByRole('button',{name:'Bolne ke liye tap karein'}))
 expect(await screen.findByText(/Is bhasha mein bolkar sawal/)).toBeInTheDocument()
 expect(screen.queryByText('Synthetic local computer disclosure')).toBeNull()
 expect(fetch.mock.calls.some(([path])=>path==='/api/transcriptions')).toBe(false)
})

it('keeps the Hinglish sample editable, sends in Hinglish and clears it',async()=>{
 const {turns}=network()
 const user=userEvent.setup();render(<App/>)
 await user.selectOptions(screen.getByRole('combobox'),'hi-en')
 await user.click(screen.getByRole('button',{name:'Kaise kaam karta hai'}))
 const input=screen.getByRole('textbox',{name:'Ya apna sawal likhein'})
 expect(input).toHaveValue('Yeh kaise kaam karta hai?')
 expect(turns).toHaveLength(0)
 await user.click(screen.getByRole('button',{name:'Bolne ke liye tap karein'}))
 await user.click(screen.getByRole('button',{name:'Main likhunga / likhungi'}))
 expect(input).toHaveFocus()
 expect(input).toHaveValue('Yeh kaise kaam karta hai?')
 await user.click(screen.getByRole('button',{name:'Bhejein'}))
 await screen.findByText('Synthetic app response')
 expect(turns[0].response_language).toBe('hi-en')
 expect(turns[0].text).toBe('Yeh kaise kaam karta hai?')
 await user.click(within(screen.getByRole('contentinfo')).getByRole('button',{name:'Baatcheet hataakar phir shuru karein'}))
 expect(screen.queryByText('Synthetic app response')).toBeNull()
 expect(input).toHaveValue('')
 expect(screen.getByText('Aapke sawal aur jawab hat gaye hain. Ab phir se shuru kar sakte hain.')).toBeInTheDocument()
})
