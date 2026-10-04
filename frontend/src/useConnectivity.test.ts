import { act,cleanup,renderHook } from '@testing-library/react'
import { afterEach,expect,it,vi } from 'vitest'
import { useConnectivity } from './useConnectivity'
import { useConversation } from './useConversation'
afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
it('keeps an offline draft and waits for an explicit send after reconnect',async()=>{
 const online=vi.spyOn(navigator,'onLine','get').mockReturnValue(false)
 const fetch=vi.fn();vi.stubGlobal('fetch',fetch)
 const {result}=renderHook(()=>({online:useConnectivity(),chat:useConversation('en')}))
 act(()=>result.current.chat.setDraft('Synthetic offline draft'))
 await act(()=>result.current.chat.send())
 expect(result.current.online).toBe(false)
 expect(result.current.chat.draft).toBe('Synthetic offline draft')
 expect(result.current.chat.error).toBe('offline')
 expect(fetch).not.toHaveBeenCalled()
 online.mockReturnValue(true)
 act(()=>window.dispatchEvent(new Event('online')))
 expect(result.current.online).toBe(true)
 expect(result.current.chat.draft).toBe('Synthetic offline draft')
 expect(fetch).not.toHaveBeenCalled()
})
