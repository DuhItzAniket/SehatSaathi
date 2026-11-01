import { isLanguage, packs } from './i18n'

// Planning metadata is not the API capability registry. Only enabled packs can be used.
export const languageCandidates = [
  { id: 'en', label: 'English', htmlLang: 'en-IN', script: 'Latn' },
  { id: 'hi-en', label: 'Hinglish', htmlLang: 'hi-Latn-IN', script: 'Latn' },
  { id: 'kn', label: 'ಕನ್ನಡ', htmlLang: 'kn-IN', script: 'Knda' },
  { id: 'hi', label: 'हिन्दी', htmlLang: 'hi-IN', script: 'Deva' },
  { id: 'ta', label: 'தமிழ்', htmlLang: 'ta-IN', script: 'Taml' },
  { id: 'te', label: 'తెలుగు', htmlLang: 'te-IN', script: 'Telu' },
  { id: 'mr', label: 'मराठी', htmlLang: 'mr-IN', script: 'Deva' },
  { id: 'bn', label: 'বাংলা', htmlLang: 'bn-IN', script: 'Beng' },
  { id: 'gu', label: 'ગુજરાતી', htmlLang: 'gu-IN', script: 'Gujr' },
  { id: 'ml', label: 'മലയാളം', htmlLang: 'ml-IN', script: 'Mlym' },
  { id: 'pa', label: 'ਪੰਜਾਬੀ', htmlLang: 'pa-Guru-IN', script: 'Guru' },
  { id: 'or', label: 'ଓଡ଼ିଆ', htmlLang: 'or-IN', script: 'Orya' },
  { id: 'as', label: 'অসমীয়া', htmlLang: 'as-IN', script: 'Beng' },
  { id: 'mai', label: 'मैथिली', htmlLang: 'mai-IN', script: 'Deva' },
] as const

export type CandidateLanguage = typeof languageCandidates[number]['id']
const candidateIds = new Set<string>(languageCandidates.map(language => language.id))

export const regionProfiles = [
  { id: 'IN-KA', label: 'Karnataka', priority: ['kn', 'en', 'te', 'ta', 'hi'] },
  { id: 'IN-KA-BENGALURU', label: 'Bengaluru, Karnataka', priority: ['kn', 'en', 'te', 'ta', 'hi'] },
] as const satisfies readonly { id: string; label: string; priority: readonly CandidateLanguage[] }[]
// These are product suggestions, not measured speaker rankings or scheme jurisdictions.
export type RegionId = typeof regionProfiles[number]['id']

function availableLanguages(enabled?: readonly CandidateLanguage[]): CandidateLanguage[] {
  const values = enabled ?? Object.keys(packs).filter(isLanguage)
  const available = [...new Set(values)].filter(id => candidateIds.has(id))
  if (!available.length) throw new Error('no_enabled_languages')
  return available
}

function browserCandidate(tag: string): CandidateLanguage | undefined {
  try {
    const locale = new Intl.Locale(tag)
    if (locale.language === 'hi' && locale.script === 'Latn') return 'hi-en'
    return languageCandidates.find(candidate => candidate.id === locale.language
      && (!locale.script || candidate.script === locale.script))?.id
  } catch {
    return undefined
  }
}

/** Call at startup only. Region is intentionally absent from this decision. */
export function initialLanguage(options: {
  explicitChoice?: unknown
  browserLanguages?: readonly string[]
  enabled?: readonly CandidateLanguage[]
} = {}): CandidateLanguage {
  const enabled = availableLanguages(options.enabled)
  if (typeof options.explicitChoice === 'string') {
    const chosen = enabled.find(id => id === options.explicitChoice)
    if (chosen) return chosen
  }
  for (const tag of options.browserLanguages ?? []) {
    const candidate = browserCandidate(tag)
    if (candidate && enabled.includes(candidate)) return candidate
  }
  return enabled.includes('en') ? 'en' : enabled[0]
}

/** Returns display order only. Never changes the selected language or scheme facts. */
export function languageSuggestions(options: {
  selected: CandidateLanguage
  regionId?: string | null
  enabled?: readonly CandidateLanguage[]
}): CandidateLanguage[] {
  const enabled = availableLanguages(options.enabled)
  if (!enabled.includes(options.selected)) throw new Error('selected_language_not_enabled')
  const region = regionProfiles.find(profile => profile.id === options.regionId)
  const priorities: readonly CandidateLanguage[] = region?.priority ?? []
  const ranked = [...new Set([...priorities, ...enabled])].filter(id => enabled.includes(id) && id !== 'hi-en').slice(0, 5)
  if (options.selected !== 'hi-en' && !ranked.includes(options.selected)) ranked[ranked.length - 1] = options.selected
  const displayOrder = [[], [0], [0, 1], [1, 0, 2], [3, 1, 0, 2], [3, 1, 0, 2, 4]][ranked.length]
  return displayOrder.map(index => ranked[index])
}
