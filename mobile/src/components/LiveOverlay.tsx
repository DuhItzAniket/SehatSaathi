import { useEffect, useRef, type MutableRefObject } from 'react'
import { ChevronDown, Maximize2, Mic, X } from 'lucide-react'
import { useApp } from '../appContext'
import { NATIVE_NAMES, useI18n, type MessageKey } from '../i18n'
import type { LivePhase, LiveState } from '../lib/live'
import { Orb } from './Orb'
import { ActionChips, ReplyLanguage } from './ChatScreen'
import { AnswerPictos } from './AnswerVisuals'

const STATUS: Record<LivePhase, MessageKey> = {
  off: 'liveIdle',
  idle: 'liveIdle',
  listening: 'liveListening',
  thinking: 'liveThinking',
  speaking: 'liveSpeaking',
  error: 'errGeneric',
}

function useLevel(levelRef: MutableRefObject<(l: number) => void>, target: MutableRefObject<HTMLElement | null>) {
  useEffect(() => {
    let smooth = 0
    levelRef.current = (level: number) => {
      smooth = smooth * 0.6 + level * 0.4
      target.current?.style.setProperty('--lvl', smooth.toFixed(3))
    }
    return () => {
      levelRef.current = () => {}
    }
  }, [levelRef, target])
}

interface Props {
  state: LiveState
  compact: boolean
  onExpand: () => void
  onCompact: () => void
  levelRef: MutableRefObject<(l: number) => void>
}

export function LiveOverlay({ state, compact, onExpand, onCompact, levelRef }: Props) {
  const { t, lang } = useI18n()
  const { live, assistant, run } = useApp()
  const orbRef = useRef<HTMLButtonElement | null>(null)
  useLevel(levelRef, orbRef as MutableRefObject<HTMLElement | null>)

  const status = state.phase === 'error' ? t(state.errorKey ?? 'errGeneric') : t(STATUS[state.phase])
  const notice = state.notice && state.phase !== 'error' ? t(state.notice) : null
  const messages = assistant.messages
  const lastReply = [...messages].reverse().find((m) => m.role === 'assistant')
  const lastUser = [...messages].reverse().find((m) => m.role === 'user')
  // The pill names the language of the current answer (it follows the question),
  // falling back to what was heard, then to the app language.
  const pillLang = (lastReply?.text ? lastReply.language : undefined) ?? lastUser?.language ?? lang
  const replyRef = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const el = replyRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [lastReply?.text])

  if (compact) {
    return (
      <div className="live-pill" role="region" aria-label={t('micLabel')} data-phase={state.phase}>
        <Orb ref={orbRef} phase={state.phase} size="mini" label={status} onClick={() => live.tap()} />
        <button type="button" className="live-pill-text" onClick={onExpand} aria-label={t('liveExpand')}>
          <span aria-live="polite">{status}</span>
          <Maximize2 size={20} aria-hidden="true" />
        </button>
        <button type="button" className="icon-btn end-mini" onClick={() => live.end()} aria-label={t('liveEnd')}>
          <X size={24} aria-hidden="true" />
        </button>
      </div>
    )
  }

  const showText = lastUser || lastReply
  return (
    <div className="live" role="dialog" aria-modal="true" aria-label={t('micLabel')} data-phase={state.phase}>
      <div className="live-top">
        <button type="button" className="icon-btn on-dark" onClick={onCompact} aria-label={t('close')}>
          <ChevronDown size={30} aria-hidden="true" />
        </button>
        <span className="live-lang" lang={pillLang}>{NATIVE_NAMES[pillLang]}</span>
      </div>

      <div className="live-text" ref={replyRef}>
        {showText ? (
          <>
            {lastUser && (lastUser.text || lastUser.status === 'streaming') && (
              <p className="live-user">
                <span className="live-label">{t('youSaid')}</span>
                {lastUser.text || '…'}
              </p>
            )}
            {lastReply && lastReply.text && (
              <>
                {lastReply.status === 'done' && lastReply.kind === 'answer' && <ReplyLanguage message={lastReply} offerSwitch />}
                <p className={`live-reply${lastReply.emergency ? ' emergency' : ''}`} lang={lastReply.language}>
                  {lastReply.text}
                </p>
                {lastReply.status === 'done' && lastReply.kind === 'answer' && (
                  <AnswerPictos sources={lastReply.sources} emergency={lastReply.emergency} language={lastReply.language} />
                )}
              </>
            )}
            {lastReply?.status === 'error' && <p className="live-error">{t(lastReply.errorKey ?? 'errGeneric')}</p>}
          </>
        ) : (
          <p className="live-greeting">{t('greeting')}</p>
        )}
      </div>

      <div className="live-center">
        <Orb ref={orbRef} phase={state.phase} size="hero" tone="dark" label={status} onClick={() => live.tap()} />
        <p className="live-status" aria-live="polite">{status}</p>
        {notice && <p className="live-notice">{notice}</p>}
      </div>

      {lastReply && lastReply.status === 'done' && (lastReply.actions.length > 0 || lastReply.emergency) && (
        <div className="live-chips">
          <ActionChips message={lastReply} onRun={run} big />
        </div>
      )}

      <div className="live-bottom">
        <button type="button" className="btn big end-btn" onClick={() => live.end()}>
          <X size={28} aria-hidden="true" />
          {t('liveEnd')}
        </button>
      </div>
    </div>
  )
}

export function LiveFab() {
  const { t } = useI18n()
  const { startLive } = useApp()
  return (
    <button type="button" className="fab" onClick={startLive} aria-label={t('micLabel')}>
      <Mic size={30} aria-hidden="true" />
    </button>
  )
}
