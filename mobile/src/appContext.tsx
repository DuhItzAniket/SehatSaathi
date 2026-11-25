import { createContext, useContext } from 'react'
import type { Api } from './lib/api'
import type { ActionContext } from './lib/actions'
import type { Assistant } from './lib/assistant'
import type { AudioPlayer } from './lib/audioQueue'
import type { BurstListener } from './lib/burst'
import type { LiveController } from './lib/live'
import type { UtteranceRecorder } from './lib/recorder'
import type { WakeController, WakeState } from './lib/wake'
import type { Settings } from './lib/settings'
import type { Action, HealthInfo, Screen } from './lib/types'
import type { MessageKey } from './i18n/catalog'

export interface ServerStatus {
  state: 'unknown' | 'checking' | 'ok' | 'down'
  info?: HealthInfo
}

export interface SendOptions {
  speak?: boolean
  /** Pictogram id of the tile that asked the question. */
  picture?: string
  /** Knowledge-base entry the question is about (its advice pictures come first). */
  topic?: string
}

export interface AppServices {
  api: Api
  assistant: Assistant
  player: AudioPlayer
  recorder: UtteranceRecorder
  live: LiveController
  wake: WakeController
  listener: BurstListener
}

export interface AppValue extends AppServices {
  native: boolean
  settings: Settings
  updateSettings: (patch: Partial<Settings>) => void
  screen: Screen
  server: ServerStatus
  checkServer: (url?: string) => Promise<boolean>
  actions: ActionContext
  run: (action: Action) => void
  /** Sends a typed (or picture tile) question. speak=true plays the answer aloud. */
  sendText: (text: string, options?: SendOptions) => void
  /** Asks for the microphone from a tap (Android permission prompt). */
  requestMic: () => Promise<boolean>
  startLive: () => void
  showToast: (key: MessageKey, vars?: Record<string, string>) => void
  kbDetail: string | null
  setKbDetail: (id: string | null) => void
  /** Hands-free ("SeSha") listening state. */
  wakeState: WakeState
  /** A reply or Listen clip is playing (or queued). */
  playerBusy: boolean
  /** Turns hands-free on or off (asks for the microphone when needed). */
  setHandsFree: (on: boolean) => void
  /** The Chat screen's "Say SeSha" chip was tapped. */
  wakeChipTap: () => void
  /** Opens the picture tiles in a sheet (after a conversation has started). */
  openTiles: () => void
}

export const AppContext = createContext<AppValue | null>(null)

export function useApp(): AppValue {
  const value = useContext(AppContext)
  if (!value) throw new Error('AppContext missing')
  return value
}
