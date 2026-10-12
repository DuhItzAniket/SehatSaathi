import { cleanup,render,screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach,expect,it } from 'vitest'
import { SchemeApplication } from './SchemeApplication'
import { text } from '../i18n'
import type { Screening } from '../api'
afterEach(cleanup)
const guidance:NonNullable<Screening['application_guidance']>={scope:'local_registration_help',channel:'asha_in_person',steps:[{id:'synthetic',title:'Synthetic worker step',text:'Synthetic registration help.',evidence:{source_id:'synthetic',title:'Synthetic official source',publisher:'Test publisher',section:'Synthetic page',url:'https://nhm.gov.in/synthetic-test',verified_at:'2026-10-12',relationship:'supports_answer'}}],limitations:['Synthetic note: no application submitted.']}
it.each(['en','hi-en'] as const)('shows ordered, sourced guidance on request in %s',async language=>{
 const user=userEvent.setup();const view=render(<SchemeApplication guidance={guidance} t={text(language)}/>)
 expect(screen.getByText('Synthetic registration help.')).not.toBeVisible()
 await user.click(screen.getByText(text(language).schemeApplication))
 expect(screen.getByText('Synthetic registration help.')).toBeVisible()
 expect(screen.getByText('Synthetic note: no application submitted.')).toBeVisible()
 await user.click(screen.getByText(text(language).source))
 expect(screen.getByText('Synthetic page')).toBeVisible()
 expect(screen.getByRole('link')).toHaveAttribute('href','https://nhm.gov.in/synthetic-test')
 expect(view.container.querySelector('form,input')).toBeNull()
})
