import { useId } from 'react'
import type { Screening } from '../api'
import type { Copy } from '../i18n'
import { AnswerEvidence } from './AnswerEvidence'

export function SchemeDocuments({checklist,t}:{checklist:NonNullable<Screening['document_checklist']>;t:Copy}) {
  const titleId=useId()
  return <section className="scheme-documents" aria-labelledby={titleId}>
    <h3 id={titleId}>{t.schemeDocuments}</h3>
    <p>{checklist.introduction}</p>
    <ul className="document-items">{checklist.items.map(item=><li key={item.id}>
      {item.choices.length>1&&<p>{t.schemeDocumentOptions}</p>}
      {item.choices.map(choice=><div key={choice.id}>
        <strong>{choice.label}</strong>
        <AnswerEvidence answer={{limitations:[],evidence_items:[choice.evidence]}} t={t}/>
      </div>)}
    </li>)}</ul>
    <AnswerEvidence answer={{limitations:checklist.limitations,evidence_items:[]}} t={t}/>
  </section>
}
