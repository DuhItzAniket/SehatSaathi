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
