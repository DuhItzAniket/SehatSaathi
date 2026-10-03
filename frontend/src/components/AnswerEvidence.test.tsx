import { cleanup,render,screen } from '@testing-library/react'
import { afterEach,expect,it } from 'vitest'
import { AnswerEvidence } from './AnswerEvidence'
import { text } from '../i18n'
import type { Answer } from '../api'
afterEach(cleanup)
const answer={limitations:['Limited preview'],evidence_items:[{source_id:'s',title:'Official site',publisher:'Example publisher',url:'https://example.org/',section:'Navigation',verified_at:'2026-10-03',relationship:'official_navigation'}]} as Answer
it('labels navigation separately and presents provenance without inventing support',()=>{
 render(<AnswerEvidence answer={answer} t={text('en')}/>)
 expect(screen.getByText('Official website to continue')).toBeInTheDocument()
 expect(screen.getByRole('link')).toHaveAttribute('rel','noopener noreferrer')
 expect(screen.queryByText('Source used for this answer')).toBeNull()
})
it('does not activate an unsafe URL or imply sources for empty evidence',()=>{
 const {rerender}=render(<AnswerEvidence answer={{...answer,evidence_items:[{...answer.evidence_items[0],url:'javascript:alert(1)'}]}} t={text('en')}/>)
 expect(screen.queryByRole('link')).toBeNull()
 rerender(<AnswerEvidence answer={{...answer,evidence_items:[]}} t={text('en')}/>)
 expect(screen.queryByText('Sources')).toBeNull()
})
