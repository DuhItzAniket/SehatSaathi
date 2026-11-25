import { useState } from 'react'
import { AudioLines, CircleCheck, Cpu, LoaderCircle, Plug, ShieldCheck, Trash, Usb, Volume2, Wifi, WifiOff } from 'lucide-react'
import { useApp } from '../appContext'
import { useI18n } from '../i18n'
import { normalizeServerUrl, USB_SERVER_URL } from '../lib/settings'
import type { Voice } from '../lib/types'
import { LanguageButtons } from './Sheets'

export function ServerSettings({ autoTest = false }: { autoTest?: boolean }) {
  const { t } = useI18n()
  const { settings, updateSettings, checkServer, server, native } = useApp()
  const [draft, setDraft] = useState(settings.serverUrl)
  const [tested, setTested] = useState(autoTest)

  const apply = async (value: string) => {
    const url = normalizeServerUrl(value) || (native ? USB_SERVER_URL : '')
    setDraft(url)
    updateSettings({ serverUrl: url })
    setTested(true)
    await checkServer(url)
  }

  const llm = server.info?.llm?.model
  const asr = [server.info?.asr?.engine, server.info?.asr?.model].filter(Boolean).join(' ')
  return (
    <div className="server-settings">
      <label className="field-label" htmlFor="server-url">
        {t('serverLabel')}
      </label>
      <div className="field-row">
        <input
          id="server-url"
          className="field"
          type="url"
          inputMode="url"
          autoCapitalize="off"
          autoCorrect="off"
          spellCheck={false}
          value={draft}
          placeholder={native ? 'http://192.168.1.5:8790' : t('thisComputer')}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') void apply(draft)
          }}
        />
      </div>
      <p className="field-help">{t('serverHelp')}</p>
      <div className="button-row">
        <button type="button" className="btn" onClick={() => void apply(USB_SERVER_URL)}>
          <Usb size={22} aria-hidden="true" />
          {t('useUsb')}
        </button>
        <button type="button" className="btn primary" onClick={() => void apply(draft)} disabled={server.state === 'checking'}>
          <Plug size={22} aria-hidden="true" />
          {t('testConnection')}
        </button>
      </div>
      {(tested || server.state !== 'unknown') && (
        <div className={`conn-status ${server.state}`} role="status" aria-live="polite">
          {server.state === 'checking' && (
            <>
              <LoaderCircle size={22} className="spin" aria-hidden="true" />
              {t('checking')}
            </>
          )}
          {server.state === 'ok' && (
            <div className="conn-ok">
              <span className="conn-head">
                <CircleCheck size={22} aria-hidden="true" />
                {t('connected')}
              </span>
              {llm && (
                <span className="conn-detail">
                  <Cpu size={16} aria-hidden="true" /> {t('modelLabel')}: {llm}
                  {server.info?.llm?.ready === false ? ' (…)' : ''}
                </span>
              )}
              {asr && (
                <span className="conn-detail">
                  <Wifi size={16} aria-hidden="true" /> {t('speechLabel')}: {asr}
                </span>
              )}
            </div>
          )}
          {server.state === 'down' && (
            <>
              <WifiOff size={22} aria-hidden="true" />
              {t('errServer')}
            </>
          )}
        </div>
      )}
    </div>
  )
}

function VoiceChoice() {
  const { t } = useI18n()
  const { settings, updateSettings } = useApp()
  const options: { id: Voice; title: string; help: string }[] = [
    { id: 'local', title: t('voiceLocal'), help: t('voiceLocalHelp') },
    { id: 'online', title: t('voiceOnline'), help: t('voiceOnlineHelp') },
  ]
  return (
    <div className="voice-choice" role="radiogroup" aria-label={t('voiceLabel')}>
      {options.map((o) => (
        <button
          key={o.id}
          type="button"
          role="radio"
          aria-checked={settings.voice === o.id}
          className={`choice${settings.voice === o.id ? ' selected' : ''}`}
          onClick={() => updateSettings({ voice: o.id })}
        >
          <span className="choice-radio" aria-hidden="true" />
          <span className="choice-text">
            <span className="choice-title">{o.title}</span>
            <span className="choice-help">{o.help}</span>
          </span>
        </button>
      ))}
    </div>
  )
}

export function SettingsScreen() {
  const { t, lang } = useI18n()
  const { settings, updateSettings, assistant, showToast, setHandsFree, wakeState } = useApp()
  const handsFreeOn = settings.handsFree && settings.micReady
  return (
    <section className="settings">
      <h1 className="screen-title">{t('settings')}</h1>

      <div className="settings-group">
        <h2>{t('language')}</h2>
        <LanguageButtons value={lang} onPick={(language) => updateSettings({ language })} />
      </div>

      <div className="settings-group" id="hands-free">
        <h2>
          <AudioLines size={22} aria-hidden="true" /> {t('wakeSetting')}
        </h2>
        <button
          type="button"
          role="switch"
          aria-checked={handsFreeOn}
          className="switch-row"
          onClick={() => setHandsFree(!handsFreeOn)}
        >
          <span className="switch-text">
            <span className="choice-title">{t('wakeChip')}</span>
            <span className="choice-help">{t('wakeSettingHelp')}</span>
            {settings.handsFree && !settings.micReady && <span className="choice-note">{t('wakeMicNeeded')}</span>}
            {handsFreeOn && wakeState.phase === 'backoff' && <span className="choice-note">{t('wakeRetry')}</span>}
            {handsFreeOn && wakeState.phase === 'error' && <span className="choice-note">{t(wakeState.errorKey ?? 'errMicDenied')}</span>}
          </span>
          <span className={`switch${handsFreeOn ? ' on' : ''}`} aria-hidden="true">
            <span className="knob" />
          </span>
        </button>
      </div>

      <div className="settings-group">
        <h2>{t('connectTitle')}</h2>
        <ServerSettings />
      </div>

      <div className="settings-group">
        <h2>
          <Volume2 size={22} aria-hidden="true" /> {t('voiceLabel')}
        </h2>
        <VoiceChoice />
      </div>

      <div className="settings-group">
        <button
          type="button"
          role="switch"
          aria-checked={settings.autoListen}
          className="switch-row"
          onClick={() => updateSettings({ autoListen: !settings.autoListen })}
        >
          <span className="switch-text">
            <span className="choice-title">{t('autoListen')}</span>
            <span className="choice-help">{t('autoListenHelp')}</span>
          </span>
          <span className={`switch${settings.autoListen ? ' on' : ''}`} aria-hidden="true">
            <span className="knob" />
          </span>
        </button>
      </div>

      <div className="settings-group">
        <button
          type="button"
          className="btn danger-outline wide"
          onClick={() => {
            assistant.clear()
            showToast('conversationCleared')
          }}
        >
          <Trash size={22} aria-hidden="true" />
          {t('clearConversation')}
        </button>
        <p className="privacy-note">
          <ShieldCheck size={20} aria-hidden="true" />
          {t('privacyNote')}
        </p>
      </div>
      <p className="version">SehatSaathi mobile 2.0.0</p>
    </section>
  )
}
