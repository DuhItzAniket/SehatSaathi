import { expect, it } from 'vitest'
import boundary from '../../../data/regions/karnataka-boundary.json'
import { BORDER_MARGIN_METRES, classifyPolygon, resolveRegion } from './regionLookup'

// Public city-centre coordinates are synthetic test positions, not device readings.
it.each([[12.9716,77.5946],[12.2958,76.6394],[15.3647,75.124]])('suggests only the supported state for an interior point %s, %s',(lat,lon)=>{
  expect(resolveRegion(lat,lon,100)).toEqual({kind:'suggestion',regionId:'IN-KA'})
})
it.each([[13.0827,80.2707],[28.6139,77.209],[0,0],[90,180],[-90,-180]])('does not assign an unsupported point %s, %s',(lat,lon)=>{
  expect(resolveRegion(lat,lon,100)).toEqual({kind:'unsupported'})
})
it.each([[NaN,77,10],[12,Infinity,10],[91,77,10],[12,181,10],[12,77,-1],[12,77,NaN]])('rejects invalid readings',(...position)=>{
  expect(resolveRegion(...position as [number,number,number])).toEqual({kind:'unavailable'})
})
it('declines coarse fixes and exact boundary points without returning coordinates',()=>{
  expect(resolveRegion(12.9716,77.5946,10001)).toEqual({kind:'uncertain'})
  const [lon,lat]=boundary.geometry.coordinates[0][0]
  expect(resolveRegion(lat,lon,0)).toEqual({kind:'uncertain'})
})
it('handles holes, closed edges and nearby points on either side of a synthetic polygon',()=>{
  const square=[[0,0],[4,0],[4,4],[0,4],[0,0]],hole=[[1,1],[2,1],[2,2],[1,2],[1,1]]
  expect(classifyPolygon(3,3,0,[square,hole])).toBe('inside')
  expect(classifyPolygon(1.5,1.5,0,[square,hole])).toBe('outside')
  expect(classifyPolygon(0.01,3,0,[square])).toBe('border')
  expect(classifyPolygon(-0.01,3,0,[square])).toBe('border')
  expect(classifyPolygon(0,0,0,[square])).toBe('border')
  expect(classifyPolygon(1.01,1.5,0,[square,hole])).toBe('border')
  expect(classifyPolygon(0.1,3,0,[square])).toBe('inside')
  expect(classifyPolygon(0.1,3,10000,[square])).toBe('border')
  expect(BORDER_MARGIN_METRES).toBe(5000)
})
