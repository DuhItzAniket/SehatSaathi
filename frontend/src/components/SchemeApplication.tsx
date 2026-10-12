import type { Screening } from '../api'
import type { Copy } from '../i18n'
import { AnswerEvidence } from './AnswerEvidence'

export function SchemeApplication({guidance,t}:{guidance:NonNullable<Screening['application_guidance']>;t:Copy}) {
  return <details className="scheme-application">
    <summary>{t.schemeApplication}</summary>
    <ol>{guidance.steps.map(step=><li key={step.id}>
      <h4>{step.title}</h4>
      <p>{step.text}</p>
      <AnswerEvidence answer={{limitations:[],evidence_items:[step.evidence]}} t={t}/>
    </li>)}</ol>
    <AnswerEvidence answer={{limitations:guidance.limitations,evidence_items:[]}} t={t}/>
  </details>
}
