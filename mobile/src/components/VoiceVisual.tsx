// Audio-reactive glow and waveform around the voice orb (canvas 2D, one
// requestAnimationFrame loop, paused while the page is hidden). It reads live
// levels from the shared meter: the microphone while listening, the reply
// audio while the assistant speaks. Thinking shows a gentle shimmer.
import { useEffect, useRef } from 'react'
import { BANDS, meter } from '../lib/meter'

export type VisualPhase = 'ready' | 'wake' | 'listening' | 'thinking' | 'speaking' | 'idle' | 'error' | 'off'

type RGB = [number, number, number]
interface Palette {
  glow: RGB
  glow2: RGB
  ring: RGB
  ring2: RGB
  dots: RGB
}

const SAFFRON: RGB = [236, 133, 43]
const TURMERIC: RGB = [232, 178, 52]
const TERRACOTTA: RGB = [184, 76, 42]
const MAROON: RGB = [125, 31, 46]
const PEACOCK: RGB = [16, 128, 138]
const PEACOCK_LIGHT: RGB = [72, 190, 196]
const INDIGO: RGB = [86, 92, 178]
const IVORY: RGB = [255, 238, 204]

function palette(phase: VisualPhase, dark: boolean): Palette {
  switch (phase) {
    case 'speaking':
      return { glow: dark ? PEACOCK_LIGHT : PEACOCK, glow2: TURMERIC, ring: dark ? PEACOCK_LIGHT : PEACOCK, ring2: TURMERIC, dots: dark ? IVORY : PEACOCK }
    case 'thinking':
      return { glow: INDIGO, glow2: TURMERIC, ring: INDIGO, ring2: TURMERIC, dots: dark ? IVORY : INDIGO }
    case 'error':
      return { glow: [140, 140, 150], glow2: [170, 160, 150], ring: [140, 140, 150], ring2: [170, 160, 150], dots: [140, 140, 150] }
    case 'listening':
      return { glow: SAFFRON, glow2: TURMERIC, ring: dark ? SAFFRON : TERRACOTTA, ring2: TURMERIC, dots: dark ? IVORY : MAROON }
    default:
      return { glow: SAFFRON, glow2: TURMERIC, ring: TERRACOTTA, ring2: TURMERIC, dots: dark ? TURMERIC : TERRACOTTA }
  }
}

const rgba = (c: RGB, a: number) => `rgba(${c[0]},${c[1]},${c[2]},${Math.max(0, Math.min(1, a)).toFixed(3)})`

const POINTS = 72
const DOTS = 48

function drawBlob(
  ctx: CanvasRenderingContext2D,
  c: number,
  base: number,
  amp: number,
  bands: Float32Array,
  t: number,
  offset: number,
  color: RGB,
  alpha: number,
) {
  const xs = new Float32Array(POINTS)
  const ys = new Float32Array(POINTS)
  for (let i = 0; i < POINTS; i++) {
    const a = (i / POINTS) * Math.PI * 2 - Math.PI / 2
    // Mirror the spectrum left/right so the shape stays balanced.
    const u = i <= POINTS / 2 ? i / (POINTS / 2) : (POINTS - i) / (POINTS / 2)
    const pos = u * (BANDS - 1)
    const lo = Math.floor(pos)
    const hi = Math.min(BANDS - 1, lo + 1)
    const v = bands[lo] + (bands[hi] - bands[lo]) * (pos - lo)
    const wobble = 0.5 + 0.5 * Math.sin(a * 3 + t * 2.3 + offset) * Math.sin(a * 2 - t * 1.6 + offset)
    const r = base + amp * v * (0.65 + 0.35 * wobble)
    xs[i] = c + r * Math.cos(a)
    ys[i] = c + r * Math.sin(a)
  }
  ctx.beginPath()
  ctx.moveTo((xs[POINTS - 1] + xs[0]) / 2, (ys[POINTS - 1] + ys[0]) / 2)
  for (let i = 0; i < POINTS; i++) {
    const n = (i + 1) % POINTS
    ctx.quadraticCurveTo(xs[i], ys[i], (xs[i] + xs[n]) / 2, (ys[i] + ys[n]) / 2)
  }
  ctx.closePath()
  ctx.fillStyle = rgba(color, alpha * 0.28)
  ctx.fill()
  ctx.lineWidth = 2
  ctx.strokeStyle = rgba(color, alpha)
  ctx.stroke()
}

interface Props {
  phase: VisualPhase
  /** Diameter of the orb button in CSS px. */
  core: number
  /** Canvas size relative to the core. */
  scale?: number
  tone?: 'light' | 'dark'
}

export function VoiceVisual({ phase, core, scale = 2.3, tone = 'light' }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const phaseRef = useRef(phase)
  phaseRef.current = phase

  useEffect(() => {
    const canvas = canvasRef.current
    let ctx: CanvasRenderingContext2D | null = null
    try {
      ctx = canvas?.getContext('2d') ?? null
    } catch {
      ctx = null
    }
    if (!canvas || !ctx) return
    const g = ctx
    const size = Math.round(core * scale)
    const dpr = Math.min(2, window.devicePixelRatio || 1)
    canvas.width = Math.round(size * dpr)
    canvas.height = Math.round(size * dpr)
    g.setTransform(dpr, 0, 0, dpr, 0, 0)
    const dark = tone === 'dark'
    const c = size / 2
    const R = core / 2
    const smooth = new Float32Array(BANDS)
    const target = new Float32Array(BANDS)
    let level = 0
    let raf = 0
    let lastDraw = 0
    const motion = window.matchMedia?.('(prefers-reduced-motion: reduce)')

    const frame = (now: number) => {
      raf = requestAnimationFrame(frame)
      const reduce = !!motion?.matches
      if (reduce && now - lastDraw < 200) return
      lastDraw = now
      const ph = phaseRef.current
      const t = now / 1000
      const reactive = ph === 'listening' || ph === 'speaking' || ph === 'wake'

      // 1. Levels: real audio when it flows, otherwise calm values.
      let targetLevel = 0
      target.fill(0)
      if (reactive) {
        meter.read()
        if (ph === 'speaking' && meter.pending) {
          // The reply clip is still being decoded: a soft speech-like pulse.
          targetLevel = 0.42 + 0.22 * Math.sin(t * 7.1) * Math.sin(t * 2.3)
          for (let i = 0; i < BANDS; i++) target[i] = 0.35 + 0.3 * Math.sin(i * 0.55 + t * 5.2) * Math.sin(t * 2.9 + i * 0.2)
        } else {
          const k = ph === 'wake' ? 0.45 : 1
          targetLevel = meter.level * k
          for (let i = 0; i < BANDS; i++) target[i] = meter.bands[i] * k
        }
      }
      level += (targetLevel - level) * (targetLevel > level ? 0.45 : 0.12)
      for (let i = 0; i < BANDS; i++) smooth[i] += (target[i] - smooth[i]) * (target[i] > smooth[i] ? 0.5 : 0.16)

      const pal = palette(ph, dark)
      const breath = reduce ? 0.5 : 0.5 + 0.5 * Math.sin(t * 1.7)
      g.clearRect(0, 0, size, size)

      // 2. Glow.
      let amount: number
      let radius: number
      switch (ph) {
        case 'listening':
        case 'speaking':
          amount = 0.45 + 0.55 * level
          radius = R * (1.38 + 0.55 * level)
          break
        case 'wake':
          amount = 0.4 + 0.15 * breath + 0.4 * level
          radius = R * (1.36 + 0.08 * breath + 0.3 * level)
          break
        case 'thinking':
          amount = 0.5 + (reduce ? 0 : 0.14 * Math.sin(t * 3.2))
          radius = R * 1.45
          break
        case 'error':
          amount = 0.25
          radius = R * 1.25
          break
        default:
          amount = 0.32 + 0.18 * breath
          radius = R * (1.32 + 0.1 * breath)
      }
      if (reduce) radius = R * 1.4
      radius = Math.min(c, radius)
      const glow = g.createRadialGradient(c, c, R + 4, c, c, radius)
      glow.addColorStop(0, rgba(pal.glow, (dark ? 0.9 : 0.8) * amount))
      glow.addColorStop(0.45, rgba(pal.glow2, (dark ? 0.42 : 0.34) * amount))
      glow.addColorStop(1, rgba(pal.glow, 0))
      g.fillStyle = glow
      g.beginPath()
      g.arc(c, c, radius, 0, Math.PI * 2)
      g.fill()

      // 3. Waveform membrane (two layers) while audio flows.
      if (reactive && !reduce) {
        const amp = R * (ph === 'wake' ? 0.18 : 0.3)
        drawBlob(g, c, R + 3, amp, smooth, t, 0, pal.ring, 0.55 + 0.35 * level)
        drawBlob(g, c, R + 1, amp * 0.8, smooth, t * 1.35, 2.1, pal.ring2, 0.4 + 0.35 * level)
      }

      // 4. Thinking: a shimmering arc of light circling the orb.
      if (ph === 'thinking') {
        const start = reduce ? 0 : (t * 2.6) % (Math.PI * 2)
        for (let s = 0; s < 14; s++) {
          g.beginPath()
          g.arc(c, c, R + 4, start - s * 0.12, start - s * 0.12 + 0.13)
          g.lineWidth = 4.5
          g.lineCap = 'round'
          g.strokeStyle = rgba(s < 2 ? IVORY : pal.ring2, (1 - s / 14) * 0.9)
          g.stroke()
        }
      }

      // 5. Ring of kolam dots that swell with the sound.
      const ringR = Math.min(c - 6, R * 1.48)
      for (let i = 0; i < DOTS; i++) {
        const a = (i / DOTS) * Math.PI * 2 - Math.PI / 2
        let v: number
        if (reactive) {
          const u = i <= DOTS / 2 ? i / (DOTS / 2) : (DOTS - i) / (DOTS / 2)
          v = smooth[Math.min(BANDS - 1, Math.round(u * (BANDS - 1)))]
        } else if (ph === 'thinking' && !reduce) {
          v = Math.pow(Math.max(0, Math.cos(a + Math.PI / 2 - t * 2.6)), 10) * 0.9
        } else {
          v = 0.06 * breath
        }
        const dist = ringR + v * R * 0.1
        g.beginPath()
        g.arc(c + dist * Math.cos(a), c + dist * Math.sin(a), 1.3 + 3 * v, 0, Math.PI * 2)
        g.fillStyle = rgba(pal.dots, (dark ? 0.35 : 0.3) + 0.6 * v)
        g.fill()
      }
    }

    const start = () => {
      if (!raf && document.visibilityState !== 'hidden') raf = requestAnimationFrame(frame)
    }
    const stop = () => {
      if (raf) cancelAnimationFrame(raf)
      raf = 0
    }
    const onVisibility = () => (document.visibilityState === 'hidden' ? stop() : start())
    document.addEventListener('visibilitychange', onVisibility)
    start()
    return () => {
      stop()
      document.removeEventListener('visibilitychange', onVisibility)
    }
  }, [core, scale, tone])

  const size = Math.round(core * scale)
  return <canvas ref={canvasRef} className="voice-visual" style={{ width: size, height: size }} aria-hidden="true" />
}
