import { useEffect, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, Mic, Volume2 } from 'lucide-react'
import { useApp } from '../appContext'
import { LANGS, NATIVE_NAMES, useI18n, translate, type Lang, type MessageKey } from '../i18n'
import { Logo } from './Chrome'
import { LanguageButtons } from './Sheets'
import { ServerSettings } from './SettingsScreen'
import { useSay } from './ReadAloud'

/** What the first-run language picker says: the language's name, then the welcome, in that language. */
export function welcomeFor(lang: Lang): string {
  return `${NATIVE_NAMES[lang]}. ${translate(lang, 'welcomeSpoken')}`
}

/** A round speaker that reads a step's explanation aloud. */
function SayStep({ textKey }: { textKey: MessageKey }) {
  const { t } = useI18n()
  const say = useSay()
  return (
    <button type="button" className="say-step" onClick={() => void say(t(textKey), { cache: true })} aria-label={t('guideButton')}>
      <Volume2 size={28} aria-hidden="true" />
    </button>
  )
}

export function FirstRun() {
  const { t, lang } = useI18n()
  const { updateSettings, checkServer, settings, server, player, requestMic } = useApp()
  const say = useSay()
  const [step, setStep] = useState<'language' | 'connect' | 'voice'>('language')
  const [asking, setAsking] = useState(false)

  useEffect(() => {
    if (step === 'connect') void checkServer(settings.serverUrl)
    // Only when the step opens; later checks come from the buttons.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step])

  const finish = () => updateSettings({ onboarded: true })

  const toVoiceStep = () => {
    setStep('voice')
    // Explains hands-free and the microphone permission by voice.
    void say(t('onbVoiceSay'), { cache: true, quiet: true })
  }

  const allowMic = async () => {
    setAsking(true)
    const ok = await requestMic()
    setAsking(false)
    if (ok) finish()
  }

  if (step === 'language') {
    return (
      <div className="first-run">
        <div className="first-run-head">
          <Logo size={64} />
          <p className="first-run-brand">SehatSaathi</p>
          <h1 className="first-run-title">
            {LANGS.map((l) => (
              <span key={l} lang={l}>
                {translate(l, 'language')}
              </span>
            ))}
          </h1>
          <p className="first-run-ear" aria-hidden="true">
            <Volume2 size={22} />
          </p>
        </div>
        <LanguageButtons
          value={undefined}
          onPick={(language) => {
            player.unlock()
            updateSettings({ language })
            // Speaks the chosen language's name and a short welcome in it.
            void say(welcomeFor(language), { language, cache: true, quiet: true })
            setStep('connect')
          }}
        />
      </div>
    )
  }

  if (step === 'voice') {
    return (
      <div className="first-run voice-step">
        <button type="button" className="back-btn" onClick={() => setStep('connect')}>
          <ArrowLeft size={24} aria-hidden="true" />
          {t('back')}
        </button>
        <div className="first-run-head">
          <span className="onb-mic" aria-hidden="true">
            <Mic size={64} strokeWidth={2} />
          </span>
          <h1 className="first-run-title single" lang={lang}>{t('onbVoiceTitle')}</h1>
          <p className="screen-intro onb-voice-text">{t('onbVoiceSay')}</p>
          <SayStep textKey="onbVoiceSay" />
        </div>
        <div className="first-run-foot stack">
          {settings.micReady ? (
            <>
              <p className="onb-ready" role="status">
                <Check size={24} aria-hidden="true" />
                {t('onbMicReady')}
              </p>
              <button type="button" className="btn big primary wide" onClick={finish}>
                {t('continue')}
                <ArrowRight size={26} aria-hidden="true" />
              </button>
            </>
          ) : (
            <>
              <button type="button" className="btn big primary wide" onClick={() => void allowMic()} disabled={asking}>
                <Mic size={26} aria-hidden="true" />
                {t('onbAllowMic')}
              </button>
              <button type="button" className="btn big ghost wide" onClick={finish}>
                {t('skip')}
              </button>
            </>
          )}
        </div>
      </div>
    )
  }

  return (
    <div className="first-run connect">
      <button type="button" className="back-btn" onClick={() => setStep('language')}>
        <ArrowLeft size={24} aria-hidden="true" />
        {t('back')}
      </button>
      <div className="first-run-head left">
        <div className="onb-title-row">
          <h1 className="first-run-title single" lang={lang}>{t('connectTitle')}</h1>
          <SayStep textKey="onbConnectSay" />
        </div>
        <p className="screen-intro">{t('connectHelp')}</p>
      </div>
      <ServerSettings autoTest />
      <div className="first-run-foot">
        <button type="button" className="btn big primary wide" onClick={toVoiceStep}>
          {server.state === 'ok' ? t('continue') : t('skip')}
          <ArrowRight size={26} aria-hidden="true" />
        </button>
      </div>
    </div>
  )
}
