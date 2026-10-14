import boundary from '../../../data/regions/karnataka-boundary.json'
import type { AreaResult } from './types'

type Point = readonly number[] // GeoJSON order: longitude, latitude.
type Ring = readonly Point[]
export const BORDER_MARGIN_METRES = 5000
export const MAX_ACCURACY_METRES = 10000
const METRES_PER_DEGREE = Math.PI * 6371008.8 / 180

function insideRing(longitude: number, latitude: number, ring: Ring): boolean {
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i], [xj, yj] = ring[j]
    if ((yi > latitude) !== (yj > latitude)
      && longitude < (xj - xi) * (latitude - yi) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

function distanceToSegment(longitude: number, latitude: number, a: Point, b: Point): number {
  // Local equirectangular distance is used only for a conservative refusal margin.
  const xScale = METRES_PER_DEGREE * Math.cos(latitude * Math.PI / 180)
  const ax = (a[0] - longitude) * xScale, ay = (a[1] - latitude) * METRES_PER_DEGREE
  const bx = (b[0] - longitude) * xScale, by = (b[1] - latitude) * METRES_PER_DEGREE
  const dx = bx - ax, dy = by - ay, lengthSquared = dx * dx + dy * dy
  const ratio = lengthSquared === 0 ? 0 : Math.max(0, Math.min(1, -(ax * dx + ay * dy) / lengthSquared))
  return Math.hypot(ax + ratio * dx, ay + ratio * dy)
}

/** A polygon can include holes. Near its edge, never offer an area as a match. */
export function classifyPolygon(longitude: number, latitude: number, accuracy: number, rings: readonly Ring[]): 'inside' | 'outside' | 'border' {
  for (const ring of rings) {
    for (let i = 1; i < ring.length; i++) {
      if (distanceToSegment(longitude, latitude, ring[i - 1], ring[i]) <= accuracy + BORDER_MARGIN_METRES) return 'border'
    }
  }
  return insideRing(longitude, latitude, rings[0]) && !rings.slice(1).some(ring => insideRing(longitude, latitude, ring))
    ? 'inside' : 'outside'
}

/** Resolve only a product area. No coordinates escape in the returned value. */
export function resolveRegion(latitude: number, longitude: number, accuracy: number): AreaResult {
  if (![latitude, longitude, accuracy].every(Number.isFinite)
    || Math.abs(latitude) > 90 || Math.abs(longitude) > 180 || accuracy < 0) return { kind: 'unavailable' }
  if (accuracy > MAX_ACCURACY_METRES) return { kind: 'uncertain' }
  const result = classifyPolygon(longitude, latitude, accuracy, boundary.geometry.coordinates)
  if (result === 'border') return { kind: 'uncertain' }
  return result === 'inside' ? { kind: 'suggestion', regionId: 'IN-KA' } : { kind: 'unsupported' }
}
