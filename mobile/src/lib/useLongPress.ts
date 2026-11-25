// Press-and-hold (~500 ms) on any button runs a callback (the app speaks the
// button's name) without breaking the normal tap: a long press swallows the
// click that follows it, a short tap goes through untouched, and moving the
// finger (scrolling) cancels the hold.
import { useCallback, useEffect, useRef, type MouseEvent, type PointerEvent } from 'react'

export const LONG_PRESS_MS = 500
/** Finger movement (px) that counts as a scroll, not a hold. */
export const LONG_PRESS_SLOP = 10

export interface LongPressHandlers {
  onPointerDown: (e: PointerEvent<HTMLElement>) => void
  onPointerMove: (e: PointerEvent<HTMLElement>) => void
  onPointerUp: () => void
  onPointerCancel: () => void
  onPointerLeave: () => void
  onContextMenu: (e: MouseEvent<HTMLElement>) => void
  onClickCapture: (e: MouseEvent<HTMLElement>) => void
}

export function useLongPress(onLongPress: (() => void) | null | undefined, ms = LONG_PRESS_MS): LongPressHandlers {
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const start = useRef<{ x: number; y: number } | null>(null)
  const fired = useRef(false)
  const callback = useRef(onLongPress)
  callback.current = onLongPress

  const clear = useCallback(() => {
    if (timer.current) clearTimeout(timer.current)
    timer.current = null
    start.current = null
  }, [])

  useEffect(() => clear, [clear])

  const onPointerDown = useCallback(
    (e: PointerEvent<HTMLElement>) => {
      fired.current = false
      clear()
      if (!callback.current) return
      if (e.pointerType === 'mouse' && e.button !== 0) return
      start.current = { x: e.clientX, y: e.clientY }
      timer.current = setTimeout(() => {
        timer.current = null
        start.current = null
        fired.current = true
        callback.current?.()
      }, ms)
    },
    [clear, ms],
  )

  const onPointerMove = useCallback(
    (e: PointerEvent<HTMLElement>) => {
      const from = start.current
      if (!from) return
      if (Math.abs(e.clientX - from.x) > LONG_PRESS_SLOP || Math.abs(e.clientY - from.y) > LONG_PRESS_SLOP) clear()
    },
    [clear],
  )

  const onContextMenu = useCallback((e: MouseEvent<HTMLElement>) => {
    // Android shows a context menu / text selection on a long touch.
    if (callback.current) e.preventDefault()
  }, [])

  const onClickCapture = useCallback((e: MouseEvent<HTMLElement>) => {
    if (fired.current) {
      fired.current = false
      e.preventDefault()
      e.stopPropagation()
    }
  }, [])

  return {
    onPointerDown,
    onPointerMove,
    onPointerUp: clear,
    onPointerCancel: clear,
    onPointerLeave: clear,
    onContextMenu,
    onClickCapture,
  }
}
