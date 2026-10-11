import { cleanup,render,screen,within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach,expect,it } from 'vitest'
import { SchemeDocuments } from './SchemeDocuments'
import { text } from '../i18n'
import type { Screening } from '../api'
afterEach(cleanup)

const source={source_id:'synthetic',title:'Synthetic document source',publisher:'Test publisher',url:'https://nhm.gov.in/synthetic-test',section:'Synthetic section',verified_at:'2026-10-11',relationship:'supports_answer' as const}
const checklist:NonNullable<Screening['document_checklist']>={scope:'partial_source_notes',introduction:'Synthetic introduction.',limitations:['Synthetic incomplete list; confirm locally.'],items:[{id:'card',choices:[{id:'a',label:'Synthetic card A',evidence:source},{id:'b',label:'Synthetic alternative B',evidence:{...source,section:'Alternative synthetic section'}}]}]}

it('keeps each synthetic alternative with its own accessible source and no upload fields',async()=>{
 const user=userEvent.setup()
 render(<SchemeDocuments checklist={checklist} t={text('en')}/>)
 const section=screen.getByRole('region',{name:'Documents to ask about'})
 expect(within(section).getByText('One of these source-listed options')).toBeInTheDocument()
 expect(within(section).getByText('Synthetic incomplete list; confirm locally.')).toBeInTheDocument()
 expect(section.querySelector('input')).toBeNull()
 const details=section.querySelectorAll('details')
 await user.click(details[1].querySelector('summary')!)
 expect(within(details[1]).getByText('Alternative synthetic section')).toBeVisible()
 expect(within(details[1]).getByRole('link')).toHaveAttribute('rel','noopener noreferrer')
})
it('uses the Hinglish heading and does not imply an alternative for a single choice',()=>{
 render(<SchemeDocuments checklist={{...checklist,items:[{id:'card',choices:[checklist.items[0].choices[0]]}]}} t={text('hi-en')}/>)
 expect(screen.getByRole('region',{name:'In kagazon ke baare mein poochhein'})).toBeInTheDocument()
 expect(screen.queryByText('Source mein diye in vikalpon mein se ek')).toBeNull()
})
