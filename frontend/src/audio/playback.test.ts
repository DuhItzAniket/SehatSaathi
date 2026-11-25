import {act,cleanup,renderHook} from '@testing-library/react'
import {afterEach,expect,it,vi} from 'vitest'
import {useSpeech} from './useSpeech'
const fake=vi.hoisted(()=>({synthesize:vi.fn()}))
vi.mock('./localVoice',()=>({synthesizeLocal:fake.synthesize}))
afterEach(()=>{cleanup();vi.unstubAllGlobals();vi.useRealTimers();vi.clearAllMocks()})
function setup(){
  const node={buffer:null,connect:vi.fn(),start:vi.fn(),stop:vi.fn(),onended:null as null|(()=>void)}
  const context={state:'running',resume:vi.fn(async()=>{}),close:vi.fn(async()=>{}),decodeAudioData:vi.fn(async()=>({})),createBufferSource:()=>node,destination:{}}
  vi.stubGlobal('Worker',class {})
  vi.stubGlobal('AudioContext',class {constructor(){return context}})
  fake.synthesize.mockResolvedValue(new ArrayBuffer(100))
  return {node,context}
}
it('waits for actual local playback completion before resolving',async()=>{
  const {node}=setup();const {result}=renderHook(()=>useSpeech());let done=false
  act(()=>{void result.current.read('Synthetic Kannada prompt','kn').then(ok=>{done=ok})})
  await act(async()=>{})
  expect(node.start).toHaveBeenCalledOnce();expect(done).toBe(false)
  act(()=>node.onended?.());await act(async()=>{})
  expect(done).toBe(true);expect(result.current.speakingId).toBeNull()
})
it('cancels pending synthesis and never starts late audio',async()=>{
  const {node}=setup();let finish!:(value:ArrayBuffer)=>void
  fake.synthesize.mockImplementation(()=>new Promise(r=>{finish=r}))
  const {result}=renderHook(()=>useSpeech());let ok:unknown
  act(()=>{void result.current.read('Synthetic Hindi prompt','hi').then(value=>{ok=value})})
  await act(async()=>{})
  act(()=>result.current.stop())
  await act(async()=>finish(new ArrayBuffer(100)))
  expect(ok).toBe(false);expect(node.start).not.toHaveBeenCalled()
})
it('reports synthesis failure and does not claim successful playback',async()=>{
  setup();fake.synthesize.mockRejectedValue(new Error('synthetic failure'))
  const {result}=renderHook(()=>useSpeech());let ok:unknown
  await act(async()=>{ok=await result.current.read('Synthetic prompt','hi')})
  expect(ok).toBe(false);expect(result.current.error).toBe(true)
})
it('reports an installed voice engine throwing synchronously as a playback failure',async()=>{
  setup()
  vi.stubGlobal('SpeechSynthesisUtterance',class {})
  vi.stubGlobal('speechSynthesis',{getVoices:()=>[{localService:true,lang:'en-IN'}],addEventListener:vi.fn(),removeEventListener:vi.fn(),cancel:vi.fn(),speak:()=>{throw new Error('synthetic engine failure')}})
  const {result}=renderHook(()=>useSpeech());let ok:unknown
  await act(async()=>{ok=await result.current.read('Synthetic prompt','en')})
  expect(ok).toBe(false);expect(result.current.error).toBe(true);expect(result.current.speakingId).toBeNull()
})
