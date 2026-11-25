// One AudioContext for the whole app (level meters, hands-free listening and
// the reply visualiser). Browsers start it suspended until a tap; Android's
// WebView in this app allows it to start without one.

let sharedContext: AudioContext | null = null

export function getAudioContext(): AudioContext | null {
  try {
    if (!sharedContext) {
      const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
      if (!Ctor) return null
      sharedContext = new Ctor()
    }
    if (sharedContext.state === 'suspended') void sharedContext.resume().catch(() => {})
    return sharedContext
  } catch {
    return null
  }
}

/** True when audio analysis can run now (the context is not waiting for a tap). */
export function audioReady(): boolean {
  const ctx = getAudioContext()
  return !!ctx && ctx.state === 'running'
}
