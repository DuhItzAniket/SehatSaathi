import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { ArrowRight, BookOpen, Globe, Languages, LoaderCircle, MapPin, Mic, Phone, RotateCw, SendHorizontal, Square, Volume2 } from 'lucide-react'
import { useApp } from '../appContext'
import { NATIVE_NAMES, useI18n, type MessageKey } from '../i18n'
import type { Message } from '../lib/assistant'
import { openExternal } from '../lib/native'
import { toBlocks } from '../lib/text'
import type { Action, ActionChip, Screen } from '../lib/types'
import { Diya } from './Motifs'
import { Orb } from './Orb'
import { AnswerPictos, EmergencyBanner } from './AnswerVisuals'
import { PICTO_IDS, Picto, type PictoId } from './Pictograms'
import { PictureTiles, TilesButton } from './PictureHome'
import { useHoldToSay } from './ReadAloud'
import type { VisualPhase } from './VoiceVisual'

const SCREEN_LABEL: Record<Screen, MessageKey> = {
  chat: 'navChat',
  schemes: 'navSchemes',
  health: 'navHealth',
  hospitals: 'navHospitals',
  emergency: 'navEmergency',
  settings: 'settings',
}

function chipLabel(chip: ActionChip, t: ReturnType<typeof useI18n>['t']): string {
  if (chip.label) return chip.label
  switch (chip.type) {
    case 'call':
      return t('actionCall', { number: chip.number })
    case 'open_maps':
      return t('actionMaps')
    case 'navigate':
      return t(SCREEN_LABEL[chip.screen])
    case 'open_kb':
      return t('actionOpen')
    case 'set_language':
      return NATIVE_NAMES[chip.language]
    case 'repeat':
      return t('listen')
    case 'stop':
      return t('stopAudio')
    case 'clear':
      return t('clearConversation')
    case 'back':
      return t('back')
  }
}

function ChipIcon({ chip }: { chip: Action }) {
  const size = 20
  switch (chip.type) {
    case 'call':
      return <Phone size={size} aria-hidden="true" />
    case 'open_maps':
      return <MapPin size={size} aria-hidden="true" />
    case 'open_kb':
      return <BookOpen size={size} aria-hidden="true" />
    case 'set_language':
      return <Globe size={size} aria-hidden="true" />
    default:
      return <ArrowRight size={size} aria-hidden="true" />
  }
}

function isPicto(id: string | undefined): id is PictoId {
  return typeof id === 'string' && (PICTO_IDS as readonly string[]).includes(id)
}

export function chipsFor(message: Message): ActionChip[] {
  const chips = [...message.actions]
  if (message.emergency && !chips.some((c) => c.type === 'call')) chips.unshift({ type: 'call', number: '108' })
  return chips
}

function ChipButton({ chip, onRun }: { chip: ActionChip; onRun: (a: Action) => void }) {
  const { t } = useI18n()
  const label = chipLabel(chip, t)
  const hold = useHoldToSay(label)
  return (
    <button type="button" className={`chip chip-${chip.type}`} onClick={() => onRun(chip)} {...hold}>
      <ChipIcon chip={chip} />
      <span>{label}</span>
    </button>
  )
}

export function ActionChips({
  message,
  onRun,
  big = false,
  hideEmergencyCall = false,
}: {
  message: Message
  onRun: (a: Action) => void
  big?: boolean
  /** The emergency banner already has the Call 108 button. */
  hideEmergencyCall?: boolean
}) {
  let chips = chipsFor(message)
  if (hideEmergencyCall && message.emergency) chips = chips.filter((c) => !(c.type === 'call' && c.number === '108'))
  if (!chips.length) return null
  return (
    <div className={`chips${big ? ' big' : ''}`}>
      {chips.map((chip, i) => (
        <ChipButton key={i} chip={chip} onRun={onRun} />
      ))}
    </div>
  )
}

export function SpeakButton({ text, language, big = false }: { text: string; language: Message['language']; big?: boolean }) {
  const { t } = useI18n()
  const { assistant, player, settings, showToast, live } = useApp()
  const [state, setState] = useState<'idle' | 'loading' | 'playing'>('idle')
  useEffect(
    () =>
      player.subscribe((s) => {
        setState((cur) => (s === 'idle' && cur === 'playing' ? 'idle' : cur))
      }),
    [player],
  )
  const onClick = async () => {
    player.unlock()
    if (state !== 'idle') {
      player.stop()
      setState('idle')
      return
    }
    // Live mode must not keep recording (or queueing its own reply) while this plays.
    if (live.active) live.pause()
    setState('loading')
    try {
      await assistant.speakText(text, language, settings.voice)
      setState(player.isPlaying || player.isActive ? 'playing' : 'idle')
    } catch {
      setState('idle')
      showToast('errTts')
    }
  }
  return (
    <button type="button" className={big ? 'btn big secondary' : 'text-btn'} onClick={onClick} aria-pressed={state !== 'idle'}>
      {state === 'loading' ? <LoaderCircle size={20} className="spin" aria-hidden="true" /> : state === 'playing' ? <Square size={18} aria-hidden="true" /> : <Volume2 size={20} aria-hidden="true" />}
      {state === 'idle' ? t('listen') : t('stopAudio')}
    </button>
  )
}

/** Shows the answer's language when it differs from the app's, with a one-tap switch. */
export function ReplyLanguage({ message, offerSwitch }: { message: Message; offerSwitch: boolean }) {
  const { t, lang } = useI18n()
  const { actions } = useApp()
  if (message.language === lang || !message.text.trim()) return null
  const name = NATIVE_NAMES[message.language]
  return (
    <div className="reply-lang">
      <span className="lang-tag" lang={message.language}>
        <Languages size={16} aria-hidden="true" />
        <span>{t('replyIn', { name })}</span>
      </span>
      {offerSwitch && (
        <button type="button" className="chip switch-lang" onClick={() => actions.setLanguage(message.language)}>
          <Globe size={18} aria-hidden="true" />
          <span>{t('switchAppLang', { name })}</span>
        </button>
      )}
    </div>
  )
}

function AssistantMessage({ message, retry, latest, topic }: { message: Message; retry?: () => void; latest: boolean; topic?: string }) {
  const { t } = useI18n()
  const { run } = useApp()
  const blocks = toBlocks(message.text)
  return (
    <article className={`msg assistant${message.kind === 'command' ? ' command' : ''}`} lang={message.language} aria-busy={message.status === 'streaming'}>
      {/* In an emergency the red Call 108 banner comes before anything else. */}
      {message.emergency && <EmergencyBanner language={message.language} />}
      {message.kind === 'answer' && message.status !== 'streaming' && <ReplyLanguage message={message} offerSwitch={latest} />}
      {message.status === 'streaming' && !message.text && <p className="thinking shimmer">{t('thinking')}</p>}
      {blocks.map((b, i) =>
        b.kind === 'p' ? (
          <p key={i}>{b.text}</p>
        ) : (
          <ul key={i}>
            {b.items.map((item, j) => (
              <li key={j}>{item}</li>
            ))}
          </ul>
        ),
      )}
      {message.status === 'error' && (
        <div className="msg-error" role="alert">
          <span>{t(message.errorKey ?? 'errGeneric')}</span>
          {retry && (
            <button type="button" className="btn small" onClick={retry}>
              <RotateCw size={18} aria-hidden="true" />
              {t('retry')}
            </button>
          )}
        </div>
      )}
      {message.status === 'done' && message.kind === 'answer' && (
        <AnswerPictos sources={message.sources} emergency={message.emergency} language={message.language} topic={topic} />
      )}
      {message.status === 'done' && <ActionChips message={message} onRun={run} hideEmergencyCall />}
      {message.sources.length > 0 && (
        <details className="sources">
          <summary>
            {t('sources')} ({message.sources.length})
          </summary>
          <ul>
            {message.sources.map((s) => (
              <li key={s.id || s.title}>
                {s.url ? (
                  <a
                    href={s.url}
                    onClick={(e) => {
                      e.preventDefault()
                      void openExternal(s.url!)
                    }}
                  >
                    {s.title}
                  </a>
                ) : (
                  s.title
                )}
                {s.publisher && <span className="publisher"> — {s.publisher}</span>}
              </li>
            ))}
          </ul>
        </details>
      )}
      {message.status === 'done' && message.text.trim() && message.kind === 'answer' && (
        <div className="msg-tools">
          <SpeakButton text={message.text} language={message.language} />
        </div>
      )}
    </article>
  )
}

/** "Say SeSha to talk" chip with a small live indicator (hands-free state). */
export function WakeChip() {
  const { t } = useI18n()
  const { settings, wakeState, wakeChipTap, playerBusy, assistant } = useApp()
  let text: string
  let tone: string
  if (!settings.handsFree) {
    text = t('wakeOffChip')
    tone = 'off'
  } else if (!settings.micReady) {
    text = t('wakeMicNeeded')
    tone = 'attention'
  } else {
    switch (wakeState.phase) {
      case 'waiting':
        text = t('wakeChip')
        tone = 'live'
        break
      case 'checking':
        text = t('wakeHeard')
        tone = 'busy'
        break
      case 'backoff':
        text = t('wakeRetry')
        tone = 'warn'
        break
      case 'needs_tap':
        text = t('wakeTapToStart')
        tone = 'attention'
        break
      case 'error':
        text = t(wakeState.errorKey ?? 'errMicDenied')
        tone = 'warn'
        break
      default:
        // Paused (or not started yet): say why instead of inviting "SeSha".
        text = t(playerBusy ? 'wakePausedSpeaking' : assistant.busy ? 'wakePausedAnswering' : 'wakePaused')
        tone = 'paused'
    }
  }
  return (
    <button type="button" className={`wake-chip wc-${tone}`} aria-pressed={settings.handsFree} onClick={wakeChipTap} data-phase={wakeState.phase}>
      <span className="wake-dot" aria-hidden="true" />
      <span className="wake-text" aria-live="polite">{text}</span>
    </button>
  )
}

export function ChatScreen({ liveOn }: { liveOn: boolean }) {
  const { t } = useI18n()
  const { assistant, sendText, startLive, playerBusy, wakeState } = useApp()
  const [draft, setDraft] = useState('')
  const listRef = useRef<HTMLDivElement>(null)
  const messages = assistant.messages
  const last = messages[messages.length - 1]
  let lastAssistantIndex = -1
  for (let i = messages.length - 1; i >= 0; i--) {
    if (messages[i].role === 'assistant') {
      lastAssistantIndex = i
      break
    }
  }
  // The orb tells the truth: speaking while a clip plays, a shimmer while the
  // PC checks a hands-free clip, a soft reaction while hands-free listens.
  const orbPhase: VisualPhase = playerBusy
    ? 'speaking'
    : wakeState.phase === 'checking'
      ? 'thinking'
      : wakeState.phase === 'waiting'
        ? 'wake'
        : 'ready'

  useEffect(() => {
    const el = listRef.current
    if (!el) return
    // The welcome screen starts at the top (greeting first); a conversation
    // follows the newest message.
    el.scrollTo({ top: messages.length ? el.scrollHeight : 0, behavior: 'auto' })
  }, [messages.length, last?.text, last?.status])

  const submit = (e?: FormEvent) => {
    e?.preventDefault()
    const text = draft.trim()
    if (!text) return
    setDraft('')
    sendText(text)
  }

  const onKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
      e.preventDefault()
      submit()
    }
  }

  return (
    <div className="chat">
      <div className="chat-list" ref={listRef}>
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="namaste">
              <Diya size={36} />
              <h1 className="greeting">
                <span className="namaste-word">{t('namaste')}</span>
                <span className="greeting-ask">{t('greetingAsk')}</span>
              </h1>
            </div>
            {/* Stays visible above the suggestions even when a long language overflows. */}
            <PictureTiles />
            <p className="disclaimer">{t('disclaimer')}</p>
          </div>
        ) : (
          messages.map((m, i) =>
            m.role === 'user' ? (
              <div key={m.id} className={`msg user${isPicto(m.picture) ? ' with-picto' : ''}`} lang={m.language}>
                {isPicto(m.picture) ? (
                  <Picto id={m.picture} size={44} />
                ) : (
                  m.viaVoice && <Mic size={16} aria-label={t('youSaid')} className="via-voice" />
                )}
                <span>{m.text || '…'}</span>
              </div>
            ) : (
              <AssistantMessage
                key={m.id}
                message={m}
                latest={i === lastAssistantIndex}
                topic={messages[i - 1]?.role === 'user' ? messages[i - 1].topic : undefined}
                retry={
                  m.status === 'error' && messages[i - 1]?.role === 'user' && messages[i - 1].text && !messages[i - 1].viaVoice
                    ? () => {
                        const asked = messages[i - 1]
                        // A picture or "Ask about this" question stays spoken and keeps its pictures.
                        sendText(
                          asked.text,
                          asked.picture || asked.topic ? { speak: true, picture: asked.picture, topic: asked.topic } : undefined,
                        )
                      }
                    : undefined
                }
              />
            ),
          )
        )}
      </div>

      <div className="composer-wrap">
        {!liveOn && (
          <div className="orb-dock">
            {messages.length > 0 && <TilesButton />}
            <Orb phase={orbPhase} size="large" label={t('micLabel')} onClick={startLive} />
            <span className="orb-caption" aria-hidden="true">{t(orbPhase === 'speaking' ? 'liveSpeaking' : 'tapToSpeak')}</span>
            <WakeChip />
          </div>
        )}
        <form className="composer" onSubmit={submit}>
          <textarea
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={onKeyDown}
            placeholder={t('typePlaceholder')}
            aria-label={t('typePlaceholder')}
            rows={1}
            maxLength={2000}
            enterKeyHint="send"
          />
          <button type="submit" className="send-btn" disabled={!draft.trim()} aria-label={t('send')}>
            <SendHorizontal size={24} aria-hidden="true" />
          </button>
        </form>
      </div>
    </div>
  )
}
