import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { LanguagePicker } from './LanguagePicker'
import { text } from '../i18n'

afterEach(cleanup)
it('offers only enabled languages even when a region suggests inactive packs', () => {
  render(<LanguagePicker language="en" onChange={vi.fn()} disabled={false} t={text('en')} regionId="IN-KA-BENGALURU"/>)
  expect(screen.getAllByRole('button').map(button => button.textContent)).toEqual(['Hinglish', 'English', 'ಕನ್ನಡ', 'हिन्दी'])
  expect(screen.getByRole('button', { name: 'English' })).toHaveAttribute('aria-pressed', 'true')
  expect(screen.getByRole('button', { name: 'Hinglish' })).toHaveAttribute('lang', 'hi-Latn-IN')
  expect(screen.getByRole('combobox', { name: 'All languages' })).toHaveValue('en')
  expect(screen.getAllByRole('option')).toHaveLength(4)
})
it('supports keyboard selection and the all-languages control', async () => {
  const onChange = vi.fn(); const user = userEvent.setup()
  render(<LanguagePicker language="en" onChange={onChange} disabled={false} t={text('en')}/>)
  screen.getByRole('button', { name: 'Hinglish' }).focus(); await user.keyboard(' ')
  expect(onChange).toHaveBeenLastCalledWith('hi-en')
  await user.selectOptions(screen.getByRole('combobox'), 'hi-en')
  expect(onChange).toHaveBeenLastCalledWith('hi-en')
})
it('disables both paths while the conversation is busy', () => {
  render(<LanguagePicker language="hi-en" onChange={vi.fn()} disabled t={text('hi-en')}/>)
  expect(screen.getByRole('combobox', { name: 'Sabhi bhashayein' })).toBeDisabled()
  for (const button of screen.getAllByRole('button')) expect(button).toBeDisabled()
})
