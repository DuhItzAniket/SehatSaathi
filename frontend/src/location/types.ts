import type { RegionId } from '../languageSuggestions'

export type AreaResult = { kind: 'suggestion'; regionId: RegionId }
  | { kind: 'uncertain' | 'unsupported' | 'unavailable' }
export type LocationResult = AreaResult | { kind: 'denied' | 'offline' | 'timeout' }
export type LocationState = LocationResult | { kind: 'idle' | 'locating' }
