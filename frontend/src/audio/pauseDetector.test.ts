import { expect, it } from 'vitest'
import { PauseDetector } from './pauseDetector'

it('does not stop initial silence or a short click',()=>{
  const pause=new PauseDetector()
  expect(pause.update(0,10000)).toBe(false)
  pause.update(.1,11000)
  pause.update(0,11100)
  expect(pause.update(0,20000)).toBe(false)
})
it('waits the full 3.5 seconds after sustained activity',()=>{
  const pause=new PauseDetector()
  pause.update(.03,0);pause.update(.03,250)
  expect(pause.update(0,3749)).toBe(false)
  expect(pause.update(0,3750)).toBe(true)
})
it('extends the pause when speech resumes',()=>{
  const pause=new PauseDetector()
  pause.update(.03,0);pause.update(.03,300)
  expect(pause.update(0,3000)).toBe(false)
  pause.update(.04,3500)
  expect(pause.update(0,6999)).toBe(false)
  expect(pause.update(0,7000)).toBe(true)
})
it('keeps continuous sound recording and ignores invalid measurements',()=>{
  const pause=new PauseDetector()
  for(let time=0;time<=30000;time+=100) expect(pause.update(.1,time)).toBe(false)
  expect(pause.update(Number.NaN,35000)).toBe(false)
  expect(pause.update(0,Number.NaN)).toBe(false)
})
