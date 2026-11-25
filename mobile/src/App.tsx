import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from 'react'
import { AppContext, type AppServices, type AppValue, type SendOptions, type ServerStatus } from './appContext'
import { I18nProvider, NATIVE_NAMES, applyDocumentLanguage, translate, type Lang, type MessageKey } from './i18n'
import { Api, ApiError } from './lib/api'
import { performAction, type ActionContext } from './lib/actions'
import { Assistant, type TurnResult } from './lib/assistant'
import { AudioPlayer } from './lib/audioQueue'
import { audioReady, getAudioContext } from './lib/audioContext'
import { BurstListener } from './lib/burst'
import { LiveController, type LiveDeps, type LiveState } from './lib/live'
import { MIC_CONSTRAINTS, UtteranceRecorder, micErrorKey } from './lib/recorder'
import { loadSettings, saveSettings, type Settings } from './lib/settings'
import { WakeController, type WakeCheck, type WakeState } from './lib/wake'
import {
  dial,
  exitApp,
  isNative,
  micPermissionGranted,
  onAppVisibility,
  onBackButton,
  openMaps,
  setDarkSurface,
  setKeepAwake,
} from './lib/native'
import type { Action, KbKind, Screen } from './lib/types'
import { BottomNav, ConnectionBanner, Header, Toast } from './components/Chrome'
import { CallSheet, LanguageSheet } from './components/Sheets'
import { ChatScreen } from './components/ChatScreen'
import { KbScreen, kbCache } from './components/KbScreen'
import { HospitalsScreen } from './components/HospitalsScreen'
import { EmergencyScreen } from './components/EmergencyScreen'
import { SettingsScreen } from './components/SettingsScreen'
import { FirstRun } from './components/FirstRun'
import { LiveOverlay, LiveFab } from './components/LiveOverlay'
import { TilesSheet } from './components/PictureHome'

const native = isNative()

interface WakeHooks {
  enabled: () => boolean
  canListen: () => boolean
  onServer: (reachable: boolean) => void
  onWake: (live: LiveController, turn: Promise<TurnResult>) => void
  turnOptions: () => { language: Lang; voice: Settings['voice']; screen: Screen }
}

function createServices(
  baseUrl: () => string,
  liveDeps: Omit<LiveDeps, 'recorder' | 'assistant' | 'player'>,
  hooks: WakeHooks,
): AppServices {
  const api = new Api(baseUrl)
  const player = new AudioPlayer()
  const assistant = new Assistant(api, player)
  const recorder = new UtteranceRecorder()
  const live = new LiveController({ recorder, assistant, player, ...liveDeps })
  const listener = new BurstListener()

  // Sends a hands-free clip with wake=true. Resolves as soon as the PC says
  // whether the wake word was there; the rest of the turn keeps streaming.
  const check = (blob: Blob, signal: AbortSignal) =>
    new Promise<WakeCheck>((resolve) => {
      let decided = false
      const turn: Promise<TurnResult> = assistant.sendVoice(
        blob,
        { ...hooks.turnOptions(), speak: true },
        {
          wake: true,
          signal,
          onAction: (a) => live.handleAction(a),
          onWake: (awaiting) => {
            decided = true
            resolve({ kind: 'woken', awaiting, turn })
          },
        },
      )
      turn.then(
        (r) => {
          if (decided) return
          if (r.status === 'error') resolve({ kind: 'error', key: r.errorKey ?? 'errGeneric' })
          else resolve({ kind: 'not_woken' })
        },
        () => {
          if (!decided) resolve({ kind: 'error', key: 'errGeneric' })
        },
      )
    })

  const wake = new WakeController({
    listener,
    check,
    enabled: hooks.enabled,
    canListen: () =>
      hooks.canListen() && !live.active && !player.isPlaying && !player.isActive && !assistant.busy && !recorder.recording,
    audioReady,
    probe: () => api.health().then(() => true, () => false),
    onWake: (c) => hooks.onWake(live, c.turn),
    onServer: hooks.onServer,
  })
  // Only one recording at a time: live mode and the place search take the mic.
  recorder.onClaim = () => wake.yieldMic()
  recorder.onRelease = () => queueMicrotask(() => wake.refresh())
  player.subscribe(() => wake.refresh())
  return { api, player, assistant, recorder, live, wake, listener }
}

export default function App() {
  const [settings, setSettings] = useState<Settings>(() => loadSettings(native))
  const settingsRef = useRef(settings)
  settingsRef.current = settings
  const [screen, setScreen] = useState<Screen>('chat')
  const screenRef = useRef(screen)
  screenRef.current = screen
  const stackRef = useRef<Screen[]>([])
  const [kbDetail, setKbDetail] = useState<string | null>(null)
  const [server, setServer] = useState<ServerStatus>({ state: 'unknown' })
  const [callNumber, setCallNumber] = useState<string | null>(null)
  const [langSheet, setLangSheet] = useState(false)
  const [tilesSheet, setTilesSheet] = useState(false)
  const [toast, setToast] = useState<{ text: string; id: number } | null>(null)
  const [liveState, setLiveState] = useState<LiveState>({ phase: 'off' })
  const [liveCompact, setLiveCompact] = useState(false)
  const [wakeState, setWakeState] = useState<WakeState>({ phase: 'off' })
  const [playerBusy, setPlayerBusy] = useState(false)
  const blockedRef = useRef(false)
  const [, rerender] = useReducer((x: number) => x + 1, 0)
  const levelRef = useRef<(level: number) => void>(() => {})
  const actionsRef = useRef<ActionContext | null>(null)

  const services = useMemo(
    () =>
      createServices(() => settingsRef.current.serverUrl, {
        options: () => ({
          language: settingsRef.current.language,
          voice: settingsRef.current.voice,
          screen: screenRef.current,
          speak: true,
          autoListen: settingsRef.current.autoListen,
        }),
        onAction: (a) => actionsRef.current && performAction(a, actionsRef.current),
        onAfterSpeech: (list) => list.forEach((a) => actionsRef.current && performAction(a, actionsRef.current)),
        onLevel: (l) => levelRef.current(l),
        onActiveChange: (active) => void setKeepAwake(active),
        endOnSilence: () => settingsRef.current.handsFree && settingsRef.current.micReady,
        onEnd: (reason) => {
          if (reason === 'silence' && settingsRef.current.handsFree && settingsRef.current.micReady) {
            setToast({ text: translate(settingsRef.current.language, 'wakeResumed'), id: Date.now() })
          }
        },
      }, {
        enabled: () => {
          const s = settingsRef.current
          return s.onboarded && s.handsFree && s.micReady
        },
        canListen: () => !blockedRef.current,
        onServer: (reachable) =>
          setServer((s) => (reachable ? (s.state === 'ok' ? s : { ...s, state: 'ok' }) : s.state === 'down' ? s : { state: 'down', info: s.info })),
        onWake: (liveController, turn) => {
          setLiveCompact(false)
          liveController.adoptTurn(turn)
        },
        turnOptions: () => ({ language: settingsRef.current.language, voice: settingsRef.current.voice, screen: screenRef.current }),
      }),
    [],
  )

  const { api, assistant, player, live, wake, recorder, listener } = services

  useEffect(() => assistant.subscribe(rerender), [assistant])
  useEffect(() => live.subscribe(setLiveState), [live])
  useEffect(() => wake.subscribe(setWakeState), [wake])
  useEffect(() => player.subscribe(() => setPlayerBusy(player.isPlaying || player.isActive)), [player])
  useEffect(() => () => wake.dispose(), [wake])
  useEffect(() => saveSettings(settings), [settings])
  const darkSurface = liveState.phase !== 'off' && !liveCompact
  useEffect(() => setDarkSurface(darkSurface), [darkSurface])
  useEffect(() => applyDocumentLanguage(settings.language), [settings.language])

  const t = useCallback((key: MessageKey, vars?: Record<string, string>) => translate(settingsRef.current.language, key, vars), [])

  const showToast = useCallback((key: MessageKey, vars?: Record<string, string>) => {
    setToast({ text: t(key, vars), id: Date.now() })
  }, [t])

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 2600)
    return () => clearTimeout(timer)
  }, [toast])

  const updateSettings = useCallback((patch: Partial<Settings>) => setSettings((s) => ({ ...s, ...patch })), [])

  // Hands-free starts once the microphone permission has been granted.
  useEffect(() => {
    const granted = () => {
      if (!settingsRef.current.micReady) {
        settingsRef.current = { ...settingsRef.current, micReady: true }
        updateSettings({ micReady: true })
      }
    }
    recorder.onGranted = granted
    listener.onGranted = granted
    if (!settingsRef.current.micReady) void micPermissionGranted().then((ok) => ok && granted())
  }, [listener, recorder, updateSettings])

  const checkSeq = useRef(0)
  const checkServer = useCallback(
    async (url?: string) => {
      const seq = ++checkSeq.current
      setServer((s) => ({ state: 'checking', info: s.info }))
      try {
        const target = url === undefined ? api : new Api(() => url)
        const info = await target.health()
        if (seq === checkSeq.current) setServer({ state: 'ok', info })
        return true
      } catch {
        if (seq === checkSeq.current) setServer({ state: 'down' })
        return false
      }
    },
    [api],
  )

  useEffect(() => {
    if (settings.onboarded) void checkServer()
  }, [settings.serverUrl, settings.onboarded, checkServer])

  const goTo = useCallback((next: Screen) => {
    if (next !== screenRef.current) stackRef.current = [...stackRef.current.slice(-9), screenRef.current]
    setKbDetail(null)
    setScreen(next)
  }, [])

  const goBack = useCallback((): boolean => {
    if (kbDetailRef.current) {
      setKbDetail(null)
      return true
    }
    const previous = stackRef.current.pop()
    if (previous) {
      setScreen(previous)
      return true
    }
    if (screenRef.current !== 'chat') {
      setScreen('chat')
      return true
    }
    return false
  }, [])
  const kbDetailRef = useRef(kbDetail)
  kbDetailRef.current = kbDetail

  const openKb = useCallback(
    async (id: string) => {
      const lang = settingsRef.current.language
      let kind: KbKind | undefined = kbCache.kindOf(id)
      if (!kind) {
        try {
          const entry = await api.kbItem(id, lang)
          kbCache.put(entry, lang)
          kind = entry.kind
        } catch {
          kind = 'scheme'
        }
      }
      const target: Screen = kind === 'health' ? 'health' : 'schemes'
      if (target !== screenRef.current) stackRef.current = [...stackRef.current.slice(-9), screenRef.current]
      setScreen(target)
      setKbDetail(id)
    },
    [api],
  )

  const actions: ActionContext = useMemo(
    () => ({
      navigate: (s) => {
        goTo(s)
        if (live.active) setLiveCompact(true)
      },
      setLanguage: (language: Lang) => {
        updateSettings({ language })
        setToast({ text: translate(language, 'languageChanged', { name: NATIVE_NAMES[language] }), id: Date.now() })
      },
      requestCall: (number) => {
        live.hold()
        setCallNumber(number)
      },
      openMaps: (query) => {
        showToast('openingMaps')
        if (live.active) live.end()
        void openMaps(query)
      },
      openKb: (id) => {
        void openKb(id)
        if (live.active) setLiveCompact(true)
      },
      stop: () => {
        live.end()
        player.stop()
      },
      repeat: () => {
        const last = assistant.lastAnswer()
        if (!last) return
        if (live.active) live.pause() // never record while the repeat plays
        void assistant.speakText(last.text, last.language, settingsRef.current.voice).catch(() => showToast('errTts'))
      },
      clear: () => {
        assistant.clear()
        showToast('conversationCleared')
      },
      back: () => {
        goBack()
      },
    }),
    [assistant, goBack, goTo, live, openKb, player, showToast, updateSettings],
  )
  actionsRef.current = actions

  const run = useCallback((action: Action) => performAction(action, actionsRef.current!), [])

  const afterTurn = useCallback(
    async (result: TurnResult) => {
      if (result.errorKey === 'errServer') setServer({ state: 'down' })
      else if (result.status === 'ok') setServer((s) => (s.state === 'ok' ? s : { ...s, state: 'ok' }))
      await player.whenIdle()
      result.afterSpeech.forEach((a) => performAction(a, actionsRef.current!))
    },
    [player],
  )

  const sendText = useCallback(
    (text: string, options: SendOptions = {}) => {
      player.unlock()
      if (live.active) live.end()
      if (screenRef.current !== 'chat') goTo('chat')
      const s = settingsRef.current
      const speak = Boolean(options.speak)
      void assistant
        .sendText(
          text,
          { language: s.language, voice: s.voice, screen: 'chat', speak, picture: options.picture, topic: options.topic },
          { onAction: (a) => performAction(a, actionsRef.current!) },
        )
        .then((result) => {
          if (speak && result.voiceFailed) showToast('errTts')
          return afterTurn(result)
        })
        .catch((e) => {
          if (e instanceof ApiError && e.key === 'errServer') setServer({ state: 'down' })
        })
    },
    [afterTurn, assistant, goTo, live, player, showToast],
  )

  const startLive = useCallback(() => {
    player.unlock()
    setLiveCompact(false)
    live.start()
  }, [live, player])

  // Release the microphone and stop speaking when the app is hidden; resume
  // hands-free listening when it comes back.
  useEffect(
    () =>
      onAppVisibility((visible) => {
        if (!visible) {
          if (live.active) live.end()
          player.stop()
        }
        wake.setVisible(visible)
      }),
    [live, player, wake],
  )

  // Some browsers keep audio analysis suspended until the first tap.
  useEffect(() => {
    const onDown = () => {
      const ctx = getAudioContext()
      if (ctx && ctx.state !== 'running') void ctx.resume().then(() => wake.refresh(), () => {})
    }
    window.addEventListener('pointerdown', onDown, { capture: true })
    const ctx = getAudioContext()
    const onState = () => wake.refresh()
    ctx?.addEventListener('statechange', onState)
    return () => {
      window.removeEventListener('pointerdown', onDown, { capture: true })
      ctx?.removeEventListener('statechange', onState)
    }
  }, [wake])

  // Asks for the microphone from a tap (shows Android's permission prompt once).
  const requestMic = useCallback(async (): Promise<boolean> => {
    getAudioContext()
    try {
      const stream = await navigator.mediaDevices.getUserMedia(MIC_CONSTRAINTS)
      stream.getTracks().forEach((t) => t.stop())
      settingsRef.current = { ...settingsRef.current, micReady: true }
      updateSettings({ micReady: true })
      return true
    } catch (error) {
      showToast(micErrorKey(error) === 'errMicDenied' ? 'errMicDenied' : 'errMicUnsupported')
      return false
    }
  }, [showToast, updateSettings])

  const setHandsFree = useCallback(
    (on: boolean) => {
      settingsRef.current = { ...settingsRef.current, handsFree: on }
      updateSettings({ handsFree: on })
      if (!on) {
        wake.refresh() // releases the microphone now
        showToast('wakeOffToast')
        return
      }
      const finish = () => {
        wake.retry()
        showToast('wakeOnToast')
      }
      if (settingsRef.current.micReady) finish()
      else void requestMic().then((ok) => ok && finish())
    },
    [requestMic, showToast, updateSettings, wake],
  )

  const wakeChipTap = useCallback(() => {
    const s = settingsRef.current
    const phase = wake.state.phase
    if (!s.handsFree) return setHandsFree(true)
    if (!s.micReady || phase === 'error') {
      void requestMic().then((ok) => ok && wake.retry())
      return
    }
    if (phase === 'needs_tap') {
      const ctx = getAudioContext()
      void (ctx?.resume() ?? Promise.resolve()).then(() => wake.retry(), () => wake.retry())
      return
    }
    setHandsFree(false)
  }, [requestMic, setHandsFree, wake])

  // Android back button.
  const backRef = useRef<() => void>(() => {})
  backRef.current = () => {
    if (callNumber) return closeCall(false)
    if (langSheet) return setLangSheet(false)
    if (tilesSheet) return setTilesSheet(false)
    if (live.active && !liveCompact) return live.end()
    if (goBack()) return
    exitApp()
  }
  useEffect(() => onBackButton(() => backRef.current()), [])

  const closeCall = (confirmed: boolean) => {
    const number = callNumber
    setCallNumber(null)
    if (confirmed && number) {
      if (live.active) live.end()
      void dial(number)
    } else if (live.active) {
      live.resume()
    }
  }

  // Hands-free may listen only when nothing else needs the person's attention.
  blockedRef.current = Boolean(callNumber || langSheet || tilesSheet) || !settings.onboarded
  useEffect(() => {
    wake.setServerReachable(server.state !== 'down')
    wake.refresh()
  })

  const value: AppValue = {
    ...services,
    native,
    settings,
    updateSettings,
    screen,
    server,
    checkServer,
    actions,
    run,
    sendText,
    requestMic,
    startLive,
    showToast,
    kbDetail,
    setKbDetail,
    wakeState,
    playerBusy,
    setHandsFree,
    wakeChipTap,
    openTiles: () => setTilesSheet(true),
  }

  if (!settings.onboarded) {
    return (
      <I18nProvider lang={settings.language}>
        <AppContext.Provider value={value}>
          <FirstRun />
          {toast && <Toast key={toast.id} text={toast.text} />}
        </AppContext.Provider>
      </I18nProvider>
    )
  }

  const liveOn = liveState.phase !== 'off'

  return (
    <I18nProvider lang={settings.language}>
      <AppContext.Provider value={value}>
        <div className="app" data-screen={screen}>
          <Header onLanguage={() => setLangSheet(true)} onSettings={() => goTo('settings')} />
          {server.state === 'down' && <ConnectionBanner />}
          <main className="screen" id="main">
            {screen === 'chat' && <ChatScreen liveOn={liveOn} />}
            {screen === 'schemes' && <KbScreen kind="scheme" />}
            {screen === 'health' && <KbScreen kind="health" />}
            {screen === 'hospitals' && <HospitalsScreen />}
            {screen === 'emergency' && <EmergencyScreen />}
            {screen === 'settings' && <SettingsScreen />}
          </main>
          {screen !== 'chat' && !liveOn && <LiveFab />}
          <BottomNav screen={screen} onSelect={goTo} />
          {liveOn && (
            <LiveOverlay
              state={liveState}
              compact={liveCompact}
              onExpand={() => setLiveCompact(false)}
              onCompact={() => setLiveCompact(true)}
              levelRef={levelRef}
            />
          )}
          {callNumber && <CallSheet number={callNumber} onClose={closeCall} />}
          {langSheet && <LanguageSheet onClose={() => setLangSheet(false)} />}
          {tilesSheet && <TilesSheet onClose={() => setTilesSheet(false)} />}
          {toast && <Toast key={toast.id} text={toast.text} />}
        </div>
      </AppContext.Provider>
    </I18nProvider>
  )
}
