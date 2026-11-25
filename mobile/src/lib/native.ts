// Thin wrappers over Capacitor plugins with browser fallbacks, so the same
// build runs on Android and in a desktop browser.
import { Capacitor, SystemBars, SystemBarsStyle, registerPlugin } from '@capacitor/core'
import { App } from '@capacitor/app'
import { AppLauncher } from '@capacitor/app-launcher'
import { KeepAwake } from '@capacitor-community/keep-awake'
import { mapsSearchUrl, telUrl } from './actions'

export function isNative(): boolean {
  try {
    return Capacitor.isNativePlatform()
  } catch {
    return false
  }
}

/** Opens a URL outside the app (Maps, browser, dialer). */
export async function openExternal(url: string): Promise<void> {
  if (isNative()) {
    try {
      const { completed } = await AppLauncher.openUrl({ url })
      if (completed) return
    } catch {
      /* fall back to the WebView, which hands non-app URLs to Android */
    }
    window.location.href = url
    return
  }
  if (url.startsWith('tel:')) {
    window.location.href = url
    return
  }
  window.open(url, '_blank', 'noopener,noreferrer')
}

export function dial(number: string): Promise<void> {
  return openExternal(telUrl(number))
}

export function openMaps(query: string): Promise<void> {
  return openExternal(mapsSearchUrl(query))
}

let wakeLock: { release: () => Promise<void> } | null = null

/** Keeps the screen on during live voice mode (best effort). */
export async function setKeepAwake(on: boolean): Promise<void> {
  try {
    if (isNative()) {
      if (on) await KeepAwake.keepAwake()
      else await KeepAwake.allowSleep()
      return
    }
    const nav = navigator as Navigator & { wakeLock?: { request: (t: 'screen') => Promise<{ release: () => Promise<void> }> } }
    if (on && nav.wakeLock && !wakeLock) wakeLock = await nav.wakeLock.request('screen')
    if (!on && wakeLock) {
      await wakeLock.release()
      wakeLock = null
    }
  } catch {
    /* not supported: the screen may dim, which is acceptable */
  }
}

/** Android hardware back button. Returns an unsubscribe function. */
export function onBackButton(handler: () => void): () => void {
  if (!isNative()) return () => {}
  const pending = App.addListener('backButton', () => handler())
  return () => {
    void pending.then((h) => h.remove()).catch(() => {})
  }
}

/**
 * Called when the app goes to the background (or the tab is hidden).
 * Not Android's 'pause' event: that also fires while the system microphone
 * permission dialog is on top, which would cancel the first recording.
 * 'appStateChange' turns inactive only when the activity is really stopped.
 */
export function onAppHidden(handler: () => void): () => void {
  const onVisibility = () => {
    if (document.visibilityState === 'hidden') handler()
  }
  document.addEventListener('visibilitychange', onVisibility)
  let pending: Promise<{ remove: () => Promise<void> }> | null = null
  if (isNative()) pending = App.addListener('appStateChange', ({ isActive }) => {
    if (!isActive) handler()
  })
  return () => {
    document.removeEventListener('visibilitychange', onVisibility)
    void pending?.then((h) => h.remove()).catch(() => {})
  }
}

let barsOutside = false
let darkSurface = false

function applyBarStyle() {
  // When the bars sit outside the page they keep the ivory theme colour, so
  // their icons stay dark even over the dark live overlay.
  const dark = darkSurface && !barsOutside
  void SystemBars.setStyle({ style: dark ? SystemBarsStyle.Dark : SystemBarsStyle.Light }).catch(() => {})
}

/** Status bar icons: dark on the ivory app, light on the dark live overlay. */
export function setDarkSurface(dark: boolean) {
  if (!isNative()) return
  darkSurface = dark
  applyBarStyle()
}

/**
 * True when the WebView already sits between the system bars although the
 * bar sizes were injected as --safe-area-inset-* (Android without edge-to-edge,
 * e.g. Android 13): honouring them would pad the header and navigation twice.
 */
export function barsOutsidePage(insetTop: number, insetBottom: number, viewportHeight: number, screenHeight: number): boolean {
  if (insetTop + insetBottom < 1 || screenHeight <= 0) return false
  return viewportHeight <= screenHeight - insetTop - insetBottom + 4
}

/**
 * Decides once, at start-up (before any keyboard can shrink the viewport),
 * whether the injected safe-area insets must be ignored.
 */
export function watchSystemBarInsets() {
  if (!isNative() || typeof MutationObserver === 'undefined') return
  const root = document.documentElement
  const decide = () => {
    const cs = getComputedStyle(root)
    const top = parseFloat(cs.getPropertyValue('--safe-area-inset-top')) || 0
    const bottom = parseFloat(cs.getPropertyValue('--safe-area-inset-bottom')) || 0
    if (top + bottom < 1) return false
    const portrait = window.innerHeight >= window.innerWidth
    const long = Math.max(window.screen.width, window.screen.height)
    const short = Math.min(window.screen.width, window.screen.height)
    barsOutside = barsOutsidePage(top, bottom, window.innerHeight, portrait ? long : short)
    root.classList.toggle('bars-outside', barsOutside)
    if (barsOutside) applyBarStyle()
    return true
  }
  if (decide()) return
  const observer = new MutationObserver(() => {
    if (decide()) observer.disconnect()
  })
  observer.observe(root, { attributes: true, attributeFilter: ['style'] })
  setTimeout(() => observer.disconnect(), 15000)
}

export function exitApp() {
  if (isNative()) void App.exitApp().catch(() => {})
}

/**
 * Foreground/background changes in both directions (hands-free listening
 * pauses in the background and resumes in the foreground).
 */
export function onAppVisibility(handler: (visible: boolean) => void): () => void {
  const onVisibility = () => handler(document.visibilityState !== 'hidden')
  document.addEventListener('visibilitychange', onVisibility)
  let pending: Promise<{ remove: () => Promise<void> }> | null = null
  if (isNative()) pending = App.addListener('appStateChange', ({ isActive }) => handler(isActive))
  return () => {
    document.removeEventListener('visibilitychange', onVisibility)
    void pending?.then((h) => h.remove()).catch(() => {})
  }
}

const MicPermission = registerPlugin<{ check(): Promise<{ granted: boolean }> }>('MicPermission')

/** Best-effort check of the microphone permission without asking for it. */
export async function micPermissionGranted(): Promise<boolean> {
  if (isNative()) {
    try {
      // Android's own permission state (the WebView's Permissions API does not report it).
      if ((await MicPermission.check()).granted) return true
    } catch {
      /* older build without the plugin: fall through */
    }
  }
  try {
    const status = await navigator.permissions?.query({ name: 'microphone' as PermissionName })
    return status?.state === 'granted'
  } catch {
    return false
  }
}
