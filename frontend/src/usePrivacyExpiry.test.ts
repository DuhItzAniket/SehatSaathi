import { act,cleanup,renderHook } from '@testing-library/react'
import { afterEach,expect,it,vi } from 'vitest'
import { usePrivacyExpiry } from './usePrivacyExpiry'
afterEach(()=>{cleanup();vi.useRealTimers()})
it('expires visible content after inactivity and clears on page departure',()=>{
  vi.useFakeTimers()
  const clear=vi.fn()
  renderHook(()=>usePrivacyExpiry(clear,1000))
  act(()=>vi.advanceTimersByTime(800))
  act(()=>window.dispatchEvent(new Event('pointerdown')))
  act(()=>vi.advanceTimersByTime(800))
  expect(clear).not.toHaveBeenCalled()
  act(()=>vi.advanceTimersByTime(201))
  expect(clear).toHaveBeenCalledTimes(1)
  act(()=>window.dispatchEvent(new Event('pagehide')))
  expect(clear).toHaveBeenCalledTimes(2)
})
