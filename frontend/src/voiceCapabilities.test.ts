import { expect, it } from 'vitest'
import { isVoiceCapabilities } from './voiceCapabilities'

const local = { transcription_enabled: true, transcription_mode: 'local', transcription_provider: 'Local Whisper', transcription_languages: ['en'], disclosure_version: 'local-v1', transcription_disclosures: { en: 'Synthetic local disclosure' } }

it('requires a known mode, provider, language and matching nonempty disclosure', () => {
  expect(isVoiceCapabilities(local)).toBe(true)
  for (const change of [
    { transcription_mode: 'unexpected' }, { transcription_mode: 'cloud' },
    { transcription_provider: 'unexpected' }, { transcription_languages: ['unknown'] },
    { transcription_languages: ['en', 'en'] }, { transcription_languages: [] },
    { disclosure_version: '' }, { transcription_disclosures: {} },
    { transcription_disclosures: { en: ' ' } }, { transcription_disclosures: null },
  ]) expect(isVoiceCapabilities({ ...local, ...change })).toBe(false)
})

it('does not accept an enabled provider disguised as disabled', () => {
  expect(isVoiceCapabilities({ ...local, transcription_enabled: false })).toBe(false)
  expect(isVoiceCapabilities({ ...local, transcription_enabled: false, transcription_mode: null, transcription_provider: null, transcription_languages: [], disclosure_version: null, transcription_disclosures: {} })).toBe(true)
})
