import { useEffect, useRef, useState } from 'react'
import { requestDeviceRegion } from './requestDeviceRegion'
import type { LocationState } from './types'

export function useDeviceRegion() {
  const [state, setState] = useState<LocationState>({ kind: 'idle' })
  const pending = useRef<(() => void) | null>(null)
  const cancel = () => { pending.current?.(); pending.current = null; setState({ kind: 'idle' }) }
  const start = () => {
    if (state.kind === 'locating') return
    pending.current?.()
    setState({ kind: 'locating' })
    pending.current = requestDeviceRegion(setState)
  }
  useEffect(() => {
    const hide = () => { if (document.hidden) cancel() }
    const offline = () => {
      pending.current?.(); pending.current = null
      setState(previous => previous.kind === 'locating' || previous.kind === 'suggestion' ? { kind: 'offline' } : previous)
    }
    document.addEventListener('visibilitychange', hide)
    window.addEventListener('pagehide', cancel)
    window.addEventListener('offline', offline)
    return () => {
      pending.current?.()
      document.removeEventListener('visibilitychange', hide)
      window.removeEventListener('pagehide', cancel)
      window.removeEventListener('offline', offline)
    }
  }, [])
  return { state, start, cancel }
}
