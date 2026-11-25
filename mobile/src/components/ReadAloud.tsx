// Read-aloud helpers for people who cannot read well: speak a short text in the
// app language (POST /api/tts), speak a button's name on press-and-hold, and a
// header speaker that explains the current screen.
import { useCallback, useEffect, useState } from 'react'
import { LoaderCircle, Square, Volume2 } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n, type Lang, type MessageKey } from '../i18n'
import { ClipCache, clipCache } from '../lib/clipCache'
import { useLongPress, type LongPressHandlers } from '../lib/useLongPress'
import type { Screen } from '../lib/types'

export interface SayOptions {
  language?: Lang
  /** Keep the clip in memory (UI labels and public text only, never the conversation). */
  cache?: boolean
  /** Do not show an error toast when the voice fails. */
  quiet?: boolean
}

/** Returns say(text): stops other audio and speaks `text`. Resolves when the clip starts (or fails). */
export function useSay() {
  const { api, player, live, settings, showToast } = useApp()
  const { lang } = useI18n()
  return useCallback(
    async (text: string, options: SayOptions = {}): Promise<boolean> => {
      const clean = text.trim()
      if (!clean) return false
      const language = options.language ?? lang
      player.unlock()
      // Live mode must not record (or queue its own reply) while this plays.
      if (live.active) live.pause()
      player.stop()
      const epoch = player.epoch
      const key = ClipCache.key(settings.voice, language, clean)
      try {
        let blob = options.cache ? clipCache.get(key) : undefined
        if (!blob) {
          blob = await api.tts(clean, language, settings.voice)
          if (options.cache) clipCache.set(key, blob)
        }
        // Something else (a reply, another clip) took over while it loaded.
        if (player.epoch !== epoch) return false
        player.playClip(blob)
        return true
      } catch {
        if (!options.quiet) showToast('errTts')
        return false
      }
    },
    [api, lang, live, player, settings.voice, showToast],
  )
}

/** Press-and-hold handlers that speak `text` (a button's visible name). */
export function useHoldToSay(text: string | null | undefined, language?: Lang): LongPressHandlers {
  const say = useSay()
  return useLongPress(text ? () => void say(text, { cache: true, quiet: true, language }) : null)
}

export const GUIDE_KEY: Record<Screen | 'detail', MessageKey> = {
  chat: 'guideChat',
  schemes: 'guideSchemes',
  health: 'guideHealth',
  hospitals: 'guideHospitals',
  emergency: 'guideEmergency',
  settings: 'guideSettings',
  detail: 'guideDetail',
}

/** Header speaker: reads a short spoken guide of the current screen. */
export function GuideButton({ screen }: { screen: Screen | 'detail' }) {
  const { t } = useI18n()
  const { player } = useApp()
  const say = useSay()
  const [state, setState] = useState<'idle' | 'loading' | 'playing'>('idle')
  useEffect(() => player.subscribe((s) => setState((cur) => (s === 'idle' && cur === 'playing' ? 'idle' : cur))), [player])
  const hold = useHoldToSay(t('guideButton'))
  const onClick = async () => {
    if (state !== 'idle') {
      player.stop()
      setState('idle')
      return
    }
    setState('loading')
    const ok = await say(t(GUIDE_KEY[screen]), { cache: true })
    setState(ok && (player.isPlaying || player.isActive) ? 'playing' : 'idle')
  }
  return (
    <button
      type="button"
      className={`icon-btn guide-btn${state !== 'idle' ? ' on' : ''}`}
      onClick={onClick}
      aria-label={state === 'idle' ? t('guideButton') : t('stopAudio')}
      aria-pressed={state !== 'idle'}
      {...hold}
    >
      {state === 'loading' ? (
        <LoaderCircle size={26} className="spin" aria-hidden="true" />
      ) : state === 'playing' ? (
        <Square size={22} aria-hidden="true" />
      ) : (
        <Volume2 size={28} aria-hidden="true" />
      )}
    </button>
  )
}
