import { afterEach,expect,it,vi } from 'vitest'
import { BoundedRecorder } from './recorder'
afterEach(()=>{vi.unstubAllGlobals();vi.restoreAllMocks();vi.useRealTimers()})
function fixture() {
  const stop=vi.fn()
  const stream={getTracks:()=>[{stop}]}
  class FakeRecorder {
    static isTypeSupported(){return true}
    state='inactive';mimeType='audio/webm';ondataavailable:any;onstop:any;onerror:any
    start(){this.state='recording'}
    stop(){this.state='inactive';this.ondataavailable?.({data:new Blob(['synthetic'])});this.onstop?.()}
  }
  vi.stubGlobal('MediaRecorder',FakeRecorder)
  vi.stubGlobal('AudioContext',undefined)
  Object.defineProperty(navigator,'mediaDevices',{value:{getUserMedia:vi.fn().mockResolvedValue(stream)},configurable:true})
  const callbacks={onStarted:vi.fn(),onComplete:vi.fn(),onError:vi.fn(),onMeter:vi.fn()}
  return {stop,stream,callbacks}
}
it('stops at the configured time and releases tracks',async()=>{
  vi.useFakeTimers();const {stop,callbacks}=fixture()
  const recorder=new BoundedRecorder(callbacks,30)
  await recorder.start();vi.advanceTimersByTime(30000)
  expect(stop).toHaveBeenCalled();expect(callbacks.onComplete).toHaveBeenCalledOnce()
  expect(callbacks.onComplete.mock.calls[0][0].size).toBeGreaterThan(0)
})
it('discards data on cancellation',async()=>{
  const {stop,callbacks}=fixture();const recorder=new BoundedRecorder(callbacks)
  await recorder.start();recorder.cancel()
  expect(stop).toHaveBeenCalled();expect(callbacks.onComplete).not.toHaveBeenCalled()
})
it('releases a microphone granted after cancellation',async()=>{
  const {stream,stop,callbacks}=fixture();let resolve:any
  navigator.mediaDevices.getUserMedia=vi.fn(()=>new Promise<MediaStream>(r=>{resolve=r}))
  const recorder=new BoundedRecorder(callbacks);const pending=recorder.start();recorder.cancel()
  resolve(stream);await pending
  expect(stop).toHaveBeenCalled();expect(callbacks.onStarted).not.toHaveBeenCalled()
})
it('rejects oversized recording data before completion',async()=>{
  const {callbacks}=fixture();const recorder=new BoundedRecorder(callbacks,30,2)
  await recorder.start();recorder.stop()
  expect(callbacks.onError).toHaveBeenCalledWith('voiceError');expect(callbacks.onComplete).not.toHaveBeenCalled()
})

function meterFixture() {
  let now=0, loud=true, frame:FrameRequestCallback|undefined
  const close=vi.fn(async()=>{})
  vi.spyOn(performance,'now').mockImplementation(()=>now)
  vi.stubGlobal('requestAnimationFrame',vi.fn((callback:FrameRequestCallback)=>{frame=callback;return 1}))
  vi.stubGlobal('cancelAnimationFrame',vi.fn(()=>{frame=undefined}))
  vi.stubGlobal('AudioContext',class {
    state='running';close=close;resume=vi.fn(async()=>{})
    createAnalyser(){return {fftSize:2048,getByteTimeDomainData:(data:Uint8Array)=>data.fill(loud?144:128)}}
    createMediaStreamSource(){return {connect:vi.fn()}}
  })
  return {close, step:(time:number,sound:boolean)=>{now=time;loud=sound;frame?.(now)}}
}
it('finishes a metered recording once after a pause and releases the microphone',async()=>{
  const {callbacks,stop}=fixture();const meter=meterFixture()
  const recorder=new BoundedRecorder(callbacks,30,4194304,true)
  await recorder.start();meter.step(250,true);meter.step(3749,false)
  expect(callbacks.onComplete).not.toHaveBeenCalled()
  meter.step(3750,false);meter.step(8000,false)
  expect(callbacks.onComplete).toHaveBeenCalledOnce()
  expect(stop).toHaveBeenCalled();expect(meter.close).toHaveBeenCalledOnce()
})
it('keeps practice manual and discards a cancelled metered recording',async()=>{
  const {callbacks}=fixture();const meter=meterFixture()
  const recorder=new BoundedRecorder(callbacks)
  await recorder.start();meter.step(300,true);meter.step(4000,false)
  expect(callbacks.onComplete).not.toHaveBeenCalled()
  recorder.cancel();meter.step(8000,false)
  expect(callbacks.onComplete).not.toHaveBeenCalled()
})
it('discards initial silence after ten seconds without uploading it',async()=>{
  vi.useFakeTimers();const {callbacks,stop}=fixture();const meter=meterFixture()
  meter.step(0,false)
  const recorder=new BoundedRecorder(callbacks,30,4194304,true,10)
  await recorder.start();meter.step(10000,false);vi.advanceTimersByTime(250)
  expect(callbacks.onError).toHaveBeenCalledExactlyOnceWith('emptyRecording')
  expect(callbacks.onComplete).not.toHaveBeenCalled();expect(stop).toHaveBeenCalled()
})
it('allows speech to continue beyond the initial-silence deadline',async()=>{
  vi.useFakeTimers();const {callbacks}=fixture();const meter=meterFixture()
  const recorder=new BoundedRecorder(callbacks,30,4194304,true,10)
  await recorder.start();meter.step(250,true);meter.step(11000,true);vi.advanceTimersByTime(250)
  expect(callbacks.onError).not.toHaveBeenCalled();expect(callbacks.onComplete).not.toHaveBeenCalled()
  recorder.cancel()
})
