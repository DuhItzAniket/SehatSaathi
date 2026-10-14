import { act, cleanup, renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { useDeviceRegion } from './useDeviceRegion'

let success:PositionCallback
const locate=vi.fn((callback:PositionCallback)=>{success=callback})
const fix=()=>success({timestamp:Date.now(),coords:{latitude:12.9716,longitude:77.5946,accuracy:100}} as GeolocationPosition)
beforeEach(()=>{vi.clearAllMocks();vi.stubGlobal('isSecureContext',true);vi.stubGlobal('navigator',{onLine:true,geolocation:{getCurrentPosition:locate}})})
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})

it.each(['cancel','pagehide','hidden','offline','unmount'])('discards pending and late results after %s',async action=>{
  const {result,unmount}=renderHook(useDeviceRegion)
  expect(locate).not.toHaveBeenCalled()
  act(()=>result.current.start());await waitFor(()=>expect(locate).toHaveBeenCalledOnce())
  act(()=>{
    if(action==='cancel')result.current.cancel()
    if(action==='pagehide')window.dispatchEvent(new Event('pagehide'))
    if(action==='hidden'){vi.spyOn(document,'hidden','get').mockReturnValue(true);document.dispatchEvent(new Event('visibilitychange'))}
    if(action==='offline')window.dispatchEvent(new Event('offline'))
    if(action==='unmount')unmount()
    fix()
  })
  expect(result.current.state.kind).toBe(action==='offline'?'offline':action==='unmount'?'locating':'idle')
})
it('discards a received but unconfirmed suggestion when hidden and can retry',async()=>{
  const {result}=renderHook(useDeviceRegion)
  act(()=>result.current.start());await waitFor(()=>expect(locate).toHaveBeenCalledOnce())
  act(fix);expect(result.current.state).toEqual({kind:'suggestion',regionId:'IN-KA'})
  const hidden=vi.spyOn(document,'hidden','get').mockReturnValue(true)
  act(()=>document.dispatchEvent(new Event('visibilitychange')));expect(result.current.state).toEqual({kind:'idle'})
  hidden.mockReturnValue(false);act(()=>result.current.start());await waitFor(()=>expect(locate).toHaveBeenCalledTimes(2))
  act(fix);expect(result.current.state).toEqual({kind:'suggestion',regionId:'IN-KA'})
})
