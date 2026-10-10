import type { SpeechCapabilities } from './api'
import { isLanguage } from './i18n'

export type VoiceCapabilities = Pick<SpeechCapabilities, 'transcription_enabled' | 'transcription_provider' | 'transcription_mode' | 'transcription_languages' | 'disclosure_version' | 'transcription_disclosures'> & Partial<Pick<SpeechCapabilities,'coverage'>>

export function isVoiceCapabilities(value: unknown): value is VoiceCapabilities {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return false
  const item = value as Record<string, unknown>
  if(item.coverage!==undefined&&(!Array.isArray(item.coverage)||item.coverage.length>20||!item.coverage.every(v=>typeof v==='string'&&v.length<100)))return false
  if (typeof item.transcription_enabled !== 'boolean' || !Array.isArray(item.transcription_languages)) return false
  if (!item.transcription_languages.every(isLanguage) || new Set(item.transcription_languages).size !== item.transcription_languages.length) return false
  if (!item.transcription_disclosures || typeof item.transcription_disclosures !== 'object' || Array.isArray(item.transcription_disclosures)) return false
  if (!item.transcription_enabled) return item.transcription_mode === null && item.transcription_provider === null && item.disclosure_version === null && item.transcription_languages.length === 0
  if (!((item.transcription_mode === 'local' && item.transcription_provider === 'Local Whisper') || (item.transcription_mode === 'cloud' && item.transcription_provider === 'Groq'))) return false
  if (typeof item.disclosure_version !== 'string' || !item.disclosure_version.trim() || item.disclosure_version.length > 100 || !item.transcription_languages.length) return false
  const disclosures = item.transcription_disclosures as Record<string, unknown>
  return item.transcription_languages.every(language => typeof disclosures[language] === 'string' && (disclosures[language] as string).trim().length > 0 && (disclosures[language] as string).length <= 2000)
}
