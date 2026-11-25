import { forwardRef, useEffect, useState } from 'react'
import { CircleAlert, Mic, Volume2 } from 'lucide-react'
import { Mandala } from './Motifs'
import { VoiceVisual, type VisualPhase } from './VoiceVisual'

interface OrbProps {
  phase: VisualPhase
  size?: 'hero' | 'large' | 'mini'
  label: string
  onClick: () => void
  tone?: 'light' | 'dark'
}

/** Core (button) diameter in px, a little smaller on short screens. */
function coreSize(size: 'hero' | 'large', height: number): number {
  if (size === 'hero') return height < 700 ? 128 : height < 900 ? 140 : 152
  return height < 700 ? 112 : 128
}

function useViewportHeight() {
  const [h, setH] = useState(() => (typeof window === 'undefined' ? 800 : window.innerHeight))
  useEffect(() => {
    const onResize = () => setH(window.innerHeight)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [])
  return h
}

function OrbIcon({ phase, px }: { phase: VisualPhase; px: number }) {
  if (phase === 'thinking') return <span className="orb-dots"><i /><i /><i /></span>
  const Icon = phase === 'speaking' ? Volume2 : phase === 'error' ? CircleAlert : Mic
  return <Icon size={px} strokeWidth={2.2} />
}

/**
 * The voice orb: a large mic button (the hero of the app) with a mandala
 * behind it and an audio-reactive glow and waveform around it.
 */
export const Orb = forwardRef<HTMLButtonElement, OrbProps>(function Orb({ phase, size = 'large', label, onClick, tone = 'light' }, ref) {
  const height = useViewportHeight()
  if (size === 'mini') {
    return (
      <button ref={ref} type="button" className="orb orb-mini" data-phase={phase} onClick={onClick} aria-label={label}>
        <span className="orb-halo" aria-hidden="true" />
        <span className="orb-ring" aria-hidden="true" />
        <span className="orb-core" aria-hidden="true">
          <OrbIcon phase={phase} px={24} />
        </span>
      </button>
    )
  }
  const core = coreSize(size, height)
  return (
    <div className={`orb-stage orb-${size} tone-${tone}`} data-phase={phase} style={{ width: core, height: core }}>
      <Mandala className="orb-mandala" />
      <VoiceVisual phase={phase} core={core} tone={tone} />
      <button ref={ref} type="button" className="orb-button" data-phase={phase} onClick={onClick} aria-label={label}>
        <span className="orb-core" aria-hidden="true">
          <OrbIcon phase={phase} px={Math.round(core * 0.36)} />
        </span>
      </button>
    </div>
  )
})
