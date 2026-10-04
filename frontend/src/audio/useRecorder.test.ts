import { act,cleanup,renderHook,waitFor } from '@testing-library/react'
import { afterEach,expect,it,vi } from 'vitest'
import type { RecordingCallbacks } from './recorder'
import { useRecorder } from './useRecorder'
const fake=vi.hoisted(()=>({callbacks:null as RecordingCallbacks|null,cancel:vi.fn()}))
vi.mock('./recorder',()=>({BoundedRecorder:class {constructor(callbacks:RecordingCallbacks){fake.callbacks=callbacks}start(){fake.callbacks!.onStarted()}stop(){}cancel(){fake.cancel()}}}))
afterEach(cleanup)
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
