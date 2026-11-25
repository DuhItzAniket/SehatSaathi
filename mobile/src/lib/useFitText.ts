// Short labels under pictures and in the bottom menu must never break in the
// middle of a word (long Tamil, Telugu and Kannada words otherwise split into
// meaningless pieces). This shrinks the label's font in small steps until its
// longest word fits, down to a minimum; only if it still does not fit is the
// word allowed to break (the stylesheet's overflow-wrap rule).
import { useLayoutEffect, useRef } from 'react'

export const FIT_MIN_PX = 11
const STEP_PX = 0.5

/** Fits `el` (which must have max-width: 100%) once; exported for tests. */
export function fitText(el: HTMLElement, min = FIT_MIN_PX) {
  el.style.fontSize = ''
  el.style.overflowWrap = 'normal'
  if (!el.clientWidth) {
    el.style.overflowWrap = ''
    return
  }
  let size = parseFloat(getComputedStyle(el).fontSize) || 0
  while (el.scrollWidth > el.clientWidth + 1 && size > min) {
    size = Math.max(min, size - STEP_PX)
    el.style.fontSize = `${size}px`
  }
  // Still too wide at the smallest size: let the stylesheet break the word.
  if (el.scrollWidth > el.clientWidth + 1) el.style.overflowWrap = ''
}

/** Ref for a short label that shrinks to keep its words whole. */
export function useFitText<T extends HTMLElement>(text: string, min = FIT_MIN_PX) {
  const ref = useRef<T>(null)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    let alive = true
    let frame = 0
    const run = () => {
      if (alive && ref.current) fitText(ref.current, min)
    }
    run()
    const onResize = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(run)
    }
    window.addEventListener('resize', onResize)
    // Web fonts can change the width after the first layout.
    document.fonts?.ready?.then(run, () => {})
    return () => {
      alive = false
      cancelAnimationFrame(frame)
      window.removeEventListener('resize', onResize)
    }
  }, [text, min])
  return ref
}
