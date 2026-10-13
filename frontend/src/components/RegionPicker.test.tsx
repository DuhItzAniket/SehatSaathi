import { useState } from 'react'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it } from 'vitest'
import { RegionPicker } from './RegionPicker'
import { text } from '../i18n'
import type { RegionId } from '../languageSuggestions'

afterEach(cleanup)
function Picker() {
  const [region, setRegion] = useState<RegionId | null>(null)
  return <RegionPicker regionId={region} onChange={setRegion} t={text('en')}/>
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
