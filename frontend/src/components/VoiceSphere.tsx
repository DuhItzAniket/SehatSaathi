import type { CSSProperties } from 'react'
import { LoaderCircle, Mic, Square, Volume2 } from 'lucide-react'
import type { Copy } from '../i18n'

export type VoiceState = 'ready' | 'permission' | 'recording' | 'uploading' | 'processing' | 'speaking'

export function VoiceSphere({ state, level = 0, seconds = 0, onClick, t }: {
  state: VoiceState; level?: number; seconds?: number; onClick: () => void; t: Copy
}) {
  const recording = state === 'recording'
  const busy = state === 'processing' || state === 'uploading' || state === 'permission'
  const label = recording ? t.stopRecording : state === 'speaking' ? t.stop : busy ? state === 'permission' ? t.permissionWaiting : t.working : t.tap
  const accessible = recording ? t.recordingLabel : state === 'speaking' ? t.stop : busy ? label : t.readyLabel
  const safeLevel = Number.isFinite(level) ? Math.max(0, Math.min(1, level)) : 0
  return <div className={`voice-stage state-${state}`}>
    <div className="orb-halo" style={{ '--input-level': safeLevel } as CSSProperties}>
      <button className="voice-orb" disabled={busy} aria-label={accessible} onClick={onClick} aria-pressed={recording}>
        <span className="orb-inner"/>
        {recording ? <Square size={30} fill="currentColor"/> : state === 'speaking' ? <Volume2 size={38}/> : busy ? <LoaderCircle className="spinner" size={34}/> : <Mic size={38} strokeWidth={1.5}/>}
      </button>
    </div>
    <button className="voice-label" disabled={busy} onClick={onClick}>{label}</button>
    <p className="voice-caption" role="status">{recording ? `${t.listening} ${Math.floor(seconds)}s / 30s` : state === 'speaking' ? t.speaking : busy ? label : <>English <span>·</span> Hinglish</>}</p>
  </div>
}
