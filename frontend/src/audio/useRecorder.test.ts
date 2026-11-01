import { act,cleanup,renderHook } from '@testing-library/react'
import { createElement,StrictMode,type PropsWithChildren } from 'react'
import { afterEach,expect,it,vi } from 'vitest'
import type { RecordingCallbacks } from './recorder'
import { useRecorder } from './useRecorder'
const fake=vi.hoisted(()=>({callbacks:null as RecordingCallbacks|null,cancel:vi.fn()}))
vi.mock('./recorder',()=>({BoundedRecorder:class {constructor(callbacks:RecordingCallbacks){fake.callbacks=callbacks}start(){fake.callbacks!.onStarted()}stop(){}cancel(){fake.cancel()}}}))
afterEach(cleanup)
it('records and reviews words after StrictMode rehearses effect cleanup',async()=>{
 const wrapper=({children}:PropsWithChildren)=>createElement(StrictMode,null,children)
 const transcribe=vi.fn(async()=>({request_id:'test',session_id:'test',text:'Synthetic heard words',language:null,confidence:null,requires_confirmation:true}))
 const {result}=renderHook(()=>useRecorder(),{wrapper})
 act(()=>result.current.start(transcribe))
 expect(result.current.state.status).toBe('recording')
 await act(async()=>fake.callbacks!.onComplete(new Blob(['synthetic'])))
 expect(result.current.state.status).toBe('review')
 expect(result.current.state.transcript).toBe('Synthetic heard words')
 act(()=>result.current.reset())
 expect(result.current.state.status).toBe('idle')
 act(()=>result.current.start())
 expect(result.current.state.status).toBe('recording')
 act(()=>fake.callbacks!.onComplete(new Blob(['synthetic practice'])))
 expect(result.current.state.status).toBe('practice')
})
it('keeps the returned transcript editable without sending it automatically',async()=>{
 const transcribe=vi.fn(async()=>({request_id:'test',session_id:'test',text:'Synthetic heard words',language:null,confidence:null,requires_confirmation:true}))
 const {result}=renderHook(()=>useRecorder())
 act(()=>result.current.start(transcribe))
 await act(async()=>fake.callbacks!.onComplete(new Blob(['synthetic'])))
 expect(result.current.state.status).toBe('review')
 act(()=>result.current.edit('Corrected words'))
 expect(result.current.state.transcript).toBe('Corrected words')
 expect(transcribe).toHaveBeenCalledTimes(1)
})
it('aborts upload and ignores a transcript arriving after reset',async()=>{
 let finish!:(value:any)=>void
 let signal!:AbortSignal
 const transcribe=vi.fn((_blob:Blob,s:AbortSignal)=>{signal=s;return new Promise<any>(r=>{finish=r})})
 const {result}=renderHook(()=>useRecorder())
 act(()=>result.current.start(transcribe))
 act(()=>fake.callbacks!.onComplete(new Blob(['synthetic'])))
 expect(result.current.state.status).toBe('uploading')
 act(()=>result.current.reset())
 expect(signal.aborted).toBe(true)
 await act(async()=>finish({text:'Late words'}))
 expect(result.current.state.status).toBe('idle')
 expect(result.current.state.transcript).toBe('')
})

it('auto submits once and retains editable text after a failed send',async()=>{
 const {result}=renderHook(()=>useRecorder())
 const submit=vi.fn(async()=>false)
 const transcribe=vi.fn(async()=>({text:'Synthetic question'} as any))
 act(()=>result.current.start(transcribe,submit))
 await act(async()=>{fake.callbacks!.onComplete(new Blob(['s']));fake.callbacks!.onComplete(new Blob(['s']))})
 expect(submit).toHaveBeenCalledExactlyOnceWith('Synthetic question')
 expect(transcribe).toHaveBeenCalledTimes(1)
 expect(result.current.state.status).toBe('review')
})
it('does not auto submit a late transcript after cancellation',async()=>{
 let finish!:(value:any)=>void
 const {result}=renderHook(()=>useRecorder());const submit=vi.fn(async()=>true)
 act(()=>result.current.start(()=>new Promise(r=>{finish=r}),submit))
 act(()=>fake.callbacks!.onComplete(new Blob(['s'])))
 act(()=>result.current.reset())
 await act(async()=>finish({text:'Late question'}))
 expect(submit).not.toHaveBeenCalled()
 expect(result.current.state.status).toBe('idle')
})
