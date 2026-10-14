import type { LocationResult } from './types'
import type { resolveRegion } from './regionLookup'

type LookupLoader = () => Promise<{ resolveRegion: typeof resolveRegion }>
export const LOCATION_DEADLINE_MS = 15000

/** Called only by the explicit location action. The returned function ignores late callbacks. */
export function requestDeviceRegion(onResult: (result: LocationResult) => void,
  loadLookup: LookupLoader = () => import('./regionLookup')): () => void {
  let active = true
  let timer: ReturnType<typeof setTimeout> | undefined
  const cancel = () => { active = false; clearTimeout(timer) }
  const finish = (result: LocationResult) => {
    if (!active) return
    cancel(); onResult(result)
  }
  try {
    if (navigator.onLine === false) { finish({ kind: 'offline' }); return cancel }
    if (!window.isSecureContext || !navigator.geolocation || document.hidden) { finish({ kind: 'unavailable' }); return cancel }
    // Covers module loading and a permission prompt left open as well as acquisition.
    timer = setTimeout(() => finish({ kind: 'timeout' }), LOCATION_DEADLINE_MS)
    void loadLookup().then(lookup => {
      if (!active) return
      if (navigator.onLine === false) { finish({ kind: 'offline' }); return }
      if (document.hidden) { cancel(); return }
      navigator.geolocation.getCurrentPosition(position => {
        if (!active) return
        try {
          if (!Number.isFinite(position.timestamp) || Math.abs(Date.now() - position.timestamp) > 30000) {
            finish({ kind: 'uncertain' }); return
          }
          // Reduce synchronously to an area ID. Do not retain, log or transmit position.
          finish(lookup.resolveRegion(position.coords.latitude, position.coords.longitude, position.coords.accuracy))
        } catch { finish({ kind: 'unavailable' }) }
      }, error => finish({ kind: error.code === 1 ? 'denied' : error.code === 3 ? 'timeout' : 'unavailable' }),
      { enableHighAccuracy: false, maximumAge: 0, timeout: 10000 })
    }).catch(() => finish({ kind: 'unavailable' }))
  } catch { finish({ kind: 'unavailable' }) }
  return cancel
}
