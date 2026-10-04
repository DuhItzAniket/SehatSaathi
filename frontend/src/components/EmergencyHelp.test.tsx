import { render,screen } from '@testing-library/react'
import { expect,it } from 'vitest'
import { EmergencyHelp } from './EmergencyHelp'
import { text } from '../i18n'
it('offers a user-initiated India 112 link with its government source',()=>{
 render(<EmergencyHelp t={text('en')}/>)
 expect(screen.getByRole('link',{name:'Call 112'})).toHaveAttribute('href','tel:112')
 expect(screen.getByRole('link',{name:/Official source/})).toHaveAttribute('href','https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss')
 expect(screen.getByText('Ministry of Home Affairs, Government of India')).toBeInTheDocument()
})
