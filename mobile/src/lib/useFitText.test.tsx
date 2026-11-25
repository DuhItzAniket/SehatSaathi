// Synthetic layout test: jsdom has no text layout, so the label's widths are
// simulated from its font size.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { render } from '@testing-library/react'
import { FIT_MIN_PX, fitText, useFitText } from './useFitText'

/** A label whose longest word is `wordPx` wide at 14 px, in a box `boxPx` wide. */
function fakeLabel(wordPx: number, boxPx: number) {
  const el = document.createElement('span')
  document.body.appendChild(el)
  const size = () => parseFloat(el.style.fontSize) || 14
  Object.defineProperty(el, 'clientWidth', { get: () => boxPx })
  Object.defineProperty(el, 'scrollWidth', {
    // With overflow-wrap: normal a long word overflows; otherwise it breaks.
    get: () => (el.style.overflowWrap === 'normal' ? Math.max(boxPx, (wordPx * size()) / 14) : boxPx),
  })
  return el
}

describe('fitText', () => {
  beforeEach(() => {
    // jsdom does not compute font sizes; the label's stylesheet size is 14 px.
    const real = window.getComputedStyle
    vi.spyOn(window, 'getComputedStyle').mockImplementation((el: Element) => {
      const style = real(el)
      return new Proxy(style, { get: (target, key) => (key === 'fontSize' ? '14px' : Reflect.get(target, key)) })
    })
  })
  afterEach(() => vi.restoreAllMocks())

  it('leaves a label that fits alone and keeps words whole', () => {
    const el = fakeLabel(60, 80)
    fitText(el)
    expect(el.style.fontSize).toBe('')
    expect(el.style.overflowWrap).toBe('normal')
  })

  it('shrinks the font until the longest word fits', () => {
    const el = fakeLabel(90, 80)
    fitText(el)
    const px = parseFloat(el.style.fontSize)
    expect(px).toBeLessThan(14)
    expect(px).toBeGreaterThanOrEqual(FIT_MIN_PX)
    expect((90 * px) / 14).toBeLessThanOrEqual(81)
    expect(el.style.overflowWrap).toBe('normal')
  })

  it('lets the word break only when even the smallest size is too wide', () => {
    const el = fakeLabel(200, 80)
    fitText(el)
    expect(el.style.fontSize).toBe(`${FIT_MIN_PX}px`)
    expect(el.style.overflowWrap).toBe('')
  })

  it('does nothing before layout (no width yet)', () => {
    const el = fakeLabel(200, 0)
    fitText(el)
    expect(el.style.fontSize).toBe('')
    expect(el.style.overflowWrap).toBe('')
  })
})

describe('useFitText', () => {
  it('attaches to the rendered label', () => {
    function Label() {
      const ref = useFitText<HTMLSpanElement>('Fever')
      return <span ref={ref}>Fever</span>
    }
    const { getByText } = render(<Label />)
    // jsdom reports no width, so the stylesheet rules stay in charge.
    expect(getByText('Fever').style.overflowWrap).toBe('')
  })
})
