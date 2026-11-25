import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { LONG_PRESS_MS, useLongPress } from './useLongPress'

function HoldButton({ onHold, onTap }: { onHold: (() => void) | null; onTap: () => void }) {
  const hold = useLongPress(onHold)
  return (
    <button type="button" onClick={onTap} {...hold}>
      Synthetic button
    </button>
  )
}

describe('useLongPress', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const setup = (withHold = true) => {
    const onHold = vi.fn()
    const onTap = vi.fn()
    render(<HoldButton onHold={withHold ? onHold : null} onTap={onTap} />)
    return { onHold, onTap, button: screen.getByRole('button') }
  }

  it('runs the callback after ~500 ms and swallows the click that follows', () => {
    const { onHold, onTap, button } = setup()
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    vi.advanceTimersByTime(LONG_PRESS_MS - 1)
    expect(onHold).not.toHaveBeenCalled()
    vi.advanceTimersByTime(1)
    expect(onHold).toHaveBeenCalledTimes(1)
    fireEvent.pointerUp(button)
    fireEvent.click(button)
    expect(onTap).not.toHaveBeenCalled()
  })

  it('lets a normal tap through without speaking', () => {
    const { onHold, onTap, button } = setup()
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    vi.advanceTimersByTime(150)
    fireEvent.pointerUp(button)
    fireEvent.click(button)
    vi.advanceTimersByTime(1000)
    expect(onTap).toHaveBeenCalledTimes(1)
    expect(onHold).not.toHaveBeenCalled()
  })

  it('a swallowed click does not block the next tap', () => {
    const { onHold, onTap, button } = setup()
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    vi.advanceTimersByTime(LONG_PRESS_MS)
    fireEvent.pointerUp(button)
    // Android may not send a click after a long touch at all.
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    fireEvent.pointerUp(button)
    fireEvent.click(button)
    expect(onHold).toHaveBeenCalledTimes(1)
    expect(onTap).toHaveBeenCalledTimes(1)
  })

  it('moving the finger (scrolling) cancels the hold', () => {
    const { onHold, button } = setup()
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    fireEvent.pointerMove(button, { pointerType: 'touch', clientX: 10, clientY: 40 })
    vi.advanceTimersByTime(LONG_PRESS_MS * 2)
    expect(onHold).not.toHaveBeenCalled()
  })

  it('pointer cancel or leaving the button cancels the hold', () => {
    const { onHold, button } = setup()
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    fireEvent.pointerCancel(button)
    fireEvent.pointerDown(button, { pointerType: 'mouse', button: 0, clientX: 10, clientY: 10 })
    fireEvent.pointerLeave(button)
    vi.advanceTimersByTime(LONG_PRESS_MS * 2)
    expect(onHold).not.toHaveBeenCalled()
  })

  it('blocks the context menu only when a callback is set', () => {
    const { button } = setup()
    expect(fireEvent.contextMenu(button)).toBe(false) // default prevented
  })

  it('does nothing without a callback', () => {
    const { onTap, button } = setup(false)
    fireEvent.pointerDown(button, { pointerType: 'touch', clientX: 10, clientY: 10 })
    vi.advanceTimersByTime(LONG_PRESS_MS * 2)
    fireEvent.click(button)
    expect(onTap).toHaveBeenCalledTimes(1)
    expect(fireEvent.contextMenu(button)).toBe(true)
  })
})
