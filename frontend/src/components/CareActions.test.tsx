import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import { CareActions } from './CareActions'
import { careCopy, hospitalSearchUrl } from '../careCopy'

afterEach(cleanup)
it.each(['en','hi-en','kn','hi'] as const)('opens only a fixed search origin with an explicitly entered place in %s',async language=>{
 const onAsk=vi.fn(); const user=userEvent.setup();const copy=careCopy[language]
 render(<CareActions answer={{response_language:language,next_actions:['open_hospital_search','javascript:alert(1)']}} busy={false} onAsk={onAsk}/>)
 const link=screen.getByRole('link',{name:copy.hospitals})
 expect(link).toHaveAttribute('href',hospitalSearchUrl(''))
 await user.type(screen.getByRole('textbox',{name:copy.place}),'Bengaluru & query=private')
 const url=new URL(link.getAttribute('href')!)
 expect(url.origin).toBe('https://www.google.com')
 expect([...url.searchParams.keys()]).toEqual(['api','query'])
 expect(url.searchParams.get('query')).toBe('hospitals in Bengaluru & query=private')
 expect(link).toHaveAttribute('rel','noopener noreferrer')
 expect(link).toHaveAttribute('referrerpolicy','no-referrer')
 expect(onAsk).not.toHaveBeenCalled()
 expect(screen.getAllByRole('link')).toHaveLength(1)
 cleanup()
 render(<CareActions answer={{response_language:language,next_actions:['open_hospital_search']}} busy={false} onAsk={onAsk}/>)
 expect(screen.getByRole('textbox')).toHaveValue('')
})
it('asks for an explicit general topic and disables further turns while busy',async()=>{
 const onAsk=vi.fn();const user=userEvent.setup()
 const answer={response_language:'en' as const,next_actions:['ask_adult_fever','ask_adult_cough']}
 const {rerender}=render(<CareActions answer={answer} busy={false} onAsk={onAsk}/>)
 await user.click(screen.getByRole('button',{name:careCopy.en.fever}))
 expect(onAsk).toHaveBeenCalledWith('General information about fever in adults')
 rerender(<CareActions answer={answer} busy onAsk={onAsk}/>)
 expect(screen.getByRole('button',{name:careCopy.en.cough})).toBeDisabled()
})
