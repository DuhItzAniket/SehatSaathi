import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { LOCATION_DEADLINE_MS, requestDeviceRegion } from './requestDeviceRegion'

let success: PositionCallback, failure: PositionErrorCallback
const getCurrentPosition=vi.fn((ok:PositionCallback,fail:PositionErrorCallback)=>{success=ok;failure=fail})
const resolveRegion=vi.fn(()=>({kind:'suggestion' as const,regionId:'IN-KA' as const}))
const loadLookup=vi.fn(async()=>({resolveRegion}))
function position(timestamp=Date.now()):GeolocationPosition {
  return {timestamp,coords:{latitude:12.9716,longitude:77.5946,accuracy:100}} as GeolocationPosition
}
beforeEach(()=>{
  vi.useFakeTimers();vi.clearAllMocks()
  vi.stubGlobal('isSecureContext',true)
  vi.stubGlobal('navigator',{onLine:true,geolocation:{getCurrentPosition}})
})
afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();vi.unstubAllGlobals()})
async function begin(){const result=vi.fn();const cancel=requestDeviceRegion(result,loadLookup);await Promise.resolve();return{result,cancel}}

it('loads local geometry before requesting one bounded fix, then returns only an area',async()=>{
  const fetch=vi.fn();vi.stubGlobal('fetch',fetch);const save=vi.spyOn(Storage.prototype,'setItem')
  const {result}=await begin()
  expect(loadLookup).toHaveBeenCalledOnce()
  expect(getCurrentPosition).toHaveBeenCalledWith(expect.any(Function),expect.any(Function),{enableHighAccuracy:false,maximumAge:0,timeout:10000})
  success(position())
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'suggestion',regionId:'IN-KA'})
  expect(resolveRegion).toHaveBeenCalledExactlyOnceWith(12.9716,77.5946,100)
  expect(fetch).not.toHaveBeenCalled();expect(save).not.toHaveBeenCalled();expect(vi.getTimerCount()).toBe(0)
})
it.each([[1,'denied'],[2,'unavailable'],[3,'timeout'],[9,'unavailable']] as const)('maps browser error %s without forwarding its message',async(code,kind)=>{
  const {result}=await begin()
  failure({code,message:'Synthetic private location detail'} as GeolocationPositionError)
  expect(result).toHaveBeenCalledExactlyOnceWith({kind})
  expect(resolveRegion).not.toHaveBeenCalled()
})
it('has an app deadline even if the browser never answers its permission prompt',async()=>{
  const {result}=await begin();vi.advanceTimersByTime(LOCATION_DEADLINE_MS)
  success(position());failure({code:1} as GeolocationPositionError)
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'timeout'})
  expect(resolveRegion).not.toHaveBeenCalled()
})
it('ignores both callbacks after cancellation',async()=>{
  const {result,cancel}=await begin();cancel();success(position());failure({code:1} as GeolocationPositionError)
  expect(result).not.toHaveBeenCalled();expect(resolveRegion).not.toHaveBeenCalled();expect(vi.getTimerCount()).toBe(0)
})
it('can cancel before the boundary module is available without accessing location',async()=>{
  let loaded!:(module:{resolveRegion:typeof resolveRegion})=>void
  const result=vi.fn();const cancel=requestDeviceRegion(result,()=>new Promise(done=>{loaded=done}))
  cancel();loaded({resolveRegion});await Promise.resolve()
  expect(getCurrentPosition).not.toHaveBeenCalled();expect(result).not.toHaveBeenCalled()
})
it.each([['offline',{onLine:false},true,'offline'],['insecure',{onLine:true,geolocation:{getCurrentPosition}},false,'unavailable'],['unsupported',{onLine:true},true,'unavailable']] as const)('falls back for %s without a permission request',async(_label,navigatorValue,secure,kind)=>{
  vi.stubGlobal('navigator',navigatorValue);vi.stubGlobal('isSecureContext',secure)
  const {result}=await begin()
  expect(result).toHaveBeenCalledExactlyOnceWith({kind});expect(loadLookup).not.toHaveBeenCalled();expect(getCurrentPosition).not.toHaveBeenCalled()
})
it('does not request location if geometry cannot load',async()=>{
  const result=vi.fn();requestDeviceRegion(result,async()=>{throw new Error('Synthetic module failure')})
  await Promise.resolve();await Promise.resolve()
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'unavailable'});expect(getCurrentPosition).not.toHaveBeenCalled()
})
it('rechecks connectivity after module loading',async()=>{
  let loaded!:(module:{resolveRegion:typeof resolveRegion})=>void
  const result=vi.fn();requestDeviceRegion(result,()=>new Promise(done=>{loaded=done}))
  vi.stubGlobal('navigator',{onLine:false,geolocation:{getCurrentPosition}});loaded({resolveRegion});await Promise.resolve()
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'offline'});expect(getCurrentPosition).not.toHaveBeenCalled()
})
it.each([Date.now()-120000,Date.now()+120000,NaN])('rejects stale or malformed timestamps',async timestamp=>{
  const {result}=await begin();success(position(timestamp))
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'uncertain'});expect(resolveRegion).not.toHaveBeenCalled()
})
it('handles a throwing browser API without surfacing its details',async()=>{
  getCurrentPosition.mockImplementationOnce(()=>{throw new Error('Synthetic private detail')})
  const {result}=await begin();await Promise.resolve()
  expect(result).toHaveBeenCalledExactlyOnceWith({kind:'unavailable'})
})
