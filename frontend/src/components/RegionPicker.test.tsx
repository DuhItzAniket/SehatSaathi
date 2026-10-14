import { useState } from 'react'
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { RegionPicker } from './RegionPicker'
import { text } from '../i18n'
import type { RegionId } from '../languageSuggestions'
import { useDeviceRegion } from '../location/useDeviceRegion'

afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals()})
function Picker() {
  const [region, setRegion] = useState<RegionId | null>(null)
  const location = useDeviceRegion()
  return <RegionPicker regionId={region} onChange={setRegion} t={text('en')} location={location}/>
}
it('offers authored regions and a general fallback without requiring a choice', async () => {
  const user = userEvent.setup(); render(<Picker/>)
  expect(screen.getByRole('radio', { name: 'Other area / no preference' })).not.toBeVisible()
  await user.click(screen.getByText('Choose an area (optional)'))
  expect(screen.getAllByRole('radio')).toHaveLength(3)
  expect(screen.getByRole('radio', { name: 'Other area / no preference' })).toBeChecked()
  await user.click(screen.getByRole('radio', { name: 'Bengaluru, Karnataka' }))
  expect(screen.getByText('Change area: Bengaluru, Karnataka')).toBeInTheDocument()
  await user.click(screen.getByRole('button', { name: 'Skip area choice' }))
  expect(screen.getByRole('radio', { name: 'Other area / no preference' })).not.toBeVisible()
  expect(screen.getByText('Choose an area (optional)')).toHaveFocus()
  await user.click(screen.getByText('Choose an area (optional)'))
  expect(screen.getByRole('radio', { name: 'Other area / no preference' })).toBeChecked()
})
it('uses native keyboard controls and lets an unlisted area use general suggestions', async () => {
  const user = userEvent.setup(); render(<Picker/>)
  await user.tab(); await user.keyboard('{Enter}'); await user.tab(); await user.keyboard('{ArrowDown}')
  expect(screen.getByRole('radio', { name: 'Karnataka' })).toBeChecked()
  await user.keyboard('{ArrowDown}')
  expect(screen.getByRole('radio', { name: 'Bengaluru, Karnataka' })).toBeChecked()
  await user.click(screen.getByRole('radio', { name: 'Other area / no preference' }))
  expect(screen.getByText('Choose an area (optional)')).toBeInTheDocument()
})

function device() {
 let success!:PositionCallback, failure!:PositionErrorCallback
 const locate=vi.fn((ok:PositionCallback,fail:PositionErrorCallback)=>{success=ok;failure=fail})
 vi.stubGlobal('isSecureContext',true);vi.stubGlobal('navigator',{onLine:true,geolocation:{getCurrentPosition:locate}})
 return{locate,fix:()=>success({timestamp:Date.now(),coords:{latitude:12.9716,longitude:77.5946,accuracy:100}} as GeolocationPosition),deny:()=>failure({code:1,message:'Synthetic private coordinates'} as GeolocationPositionError)}
}
it.each(['cancel','skip','collapse','manual','same_manual'])('discards late suggestions after %s',async action=>{
 const {locate,fix}=device();const user=userEvent.setup();render(<Picker/>)
 await user.click(screen.getByText('Choose an area (optional)'))
 await user.click(screen.getByRole('button',{name:'Use my location'}));await waitFor(()=>expect(locate).toHaveBeenCalledOnce())
 if(action==='cancel')await user.click(screen.getByRole('button',{name:'Cancel location check'}))
 if(action==='skip')await user.click(screen.getByRole('button',{name:'Skip area choice'}))
 if(action==='collapse')await user.click(screen.getByText('Choose an area (optional)'))
 if(action==='manual')await user.click(screen.getByRole('radio',{name:'Bengaluru, Karnataka'}))
 if(action==='same_manual')await user.click(screen.getByRole('radio',{name:'Other area / no preference'}))
 await waitFor(()=>expect(screen.queryByRole('button',{name:'Cancel location check'})).toBeNull())
 act(fix)
 expect(screen.queryByRole('button',{name:'Use this area'})).toBeNull()
 expect(screen.getByRole('radio',{name:action==='manual'?'Bengaluru, Karnataka':'Other area / no preference'})).toBeChecked()
})
it('allows a denied request to be retried and lets the user reject its suggestion',async()=>{
 const {locate,fix,deny}=device();const user=userEvent.setup();render(<Picker/>)
 await user.click(screen.getByText('Choose an area (optional)'))
 await user.click(screen.getByRole('button',{name:'Use my location'}));await waitFor(()=>expect(locate).toHaveBeenCalledOnce())
 act(deny);expect(screen.getByText(text('en').locationDenied)).toBeVisible()
 expect(screen.queryByText('Synthetic private coordinates')).toBeNull()
 await user.click(screen.getByRole('button',{name:'Use my location'}));await waitFor(()=>expect(locate).toHaveBeenCalledTimes(2))
 act(fix);await user.click(screen.getByRole('button',{name:'Choose myself'}))
 expect(screen.getByRole('radio',{name:'Other area / no preference'})).toHaveFocus()
 expect(screen.getByRole('radio',{name:'Other area / no preference'})).toBeChecked()
 expect(screen.queryByRole('button',{name:'Use this area'})).toBeNull()
})
it('keeps manual choices usable offline and never asks for device permission',async()=>{
 const {locate}=device();vi.stubGlobal('navigator',{onLine:false,geolocation:{getCurrentPosition:locate}})
 const user=userEvent.setup();render(<Picker/>);await user.click(screen.getByText('Choose an area (optional)'))
 await user.click(screen.getByRole('button',{name:'Use my location'}))
 expect(screen.getByText(text('en').locationOffline)).toBeVisible()
 await user.click(screen.getByRole('radio',{name:'Karnataka'}))
 expect(screen.getByRole('radio',{name:'Karnataka'})).toBeChecked()
 expect(locate).not.toHaveBeenCalled()
})
