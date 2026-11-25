import { describe, expect, it } from 'vitest'
import { barsOutsidePage } from './native'

describe('barsOutsidePage (synthetic screen sizes)', () => {
  it('detects a WebView laid out between the bars (Android 13, Galaxy M52 sizes)', () => {
    expect(barsOutsidePage(34, 48, 832, 915)).toBe(true)
  })

  it('keeps the insets when the page is drawn behind the bars (edge-to-edge)', () => {
    expect(barsOutsidePage(34, 48, 915, 915)).toBe(false)
  })

  it('keeps the insets when an edge-to-edge page only lost a little height', () => {
    expect(barsOutsidePage(24, 16, 905, 915)).toBe(false)
  })

  it('does nothing without injected insets', () => {
    expect(barsOutsidePage(0, 0, 700, 915)).toBe(false)
  })
})
