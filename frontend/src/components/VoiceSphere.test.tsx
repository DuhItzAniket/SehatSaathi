import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import { VoiceSphere } from './VoiceSphere'
import { text } from '../i18n'
afterEach(cleanup)
describe('truthful sphere states', () => {
  it('does not claim to listen when idle', () => {
    render(<VoiceSphere state="ready" onClick={() => {}} t={text('en')}/>)
    expect(screen.getByRole('button', {name:'Open voice options'})).toHaveAttribute('aria-pressed','false')
    expect(screen.queryByText(/Listening to you/)).not.toBeInTheDocument()
  })
  it('labels the recording stop control and elapsed time', () => {
    render(<VoiceSphere state="recording" seconds={12} level={.7} onClick={() => {}} t={text('en')}/>)
    expect(screen.getByRole('button',{name:'Stop recording',pressed:true})).toHaveAttribute('aria-pressed','true')
    expect(screen.getByRole('status')).toHaveTextContent('12s / 30s')
  })
  it('prevents another start while processing', () => {
    render(<VoiceSphere state="processing" onClick={() => {}} t={text('en')}/>)
    expect(screen.getAllByRole('button').every(b=>(b as HTMLButtonElement).disabled)).toBe(true)
  })
})
