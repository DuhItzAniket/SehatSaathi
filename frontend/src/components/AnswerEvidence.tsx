import type { Answer } from '../api'
import type { Copy } from '../i18n'

function safeLink(value:string):string|undefined {
  try {
    const url=new URL(value)
    if(url.protocol==='https:'&&!url.username&&!url.password)return url.href
  }catch { /* Malformed links remain plain text. */ }
}
export function AnswerEvidence({answer,t}:{answer:Pick<Answer,'limitations'|'evidence_items'>;t:Copy}) {
  return <div className="answer-evidence">
    {answer.limitations.length>0&&<ul className="answer-limits" aria-label={t.answerLimits}>{answer.limitations.map((limit,index)=><li key={index}>{limit}</li>)}</ul>}
    {answer.evidence_items.length>0&&<details><summary>{t.source}</summary><ul className="sources">{answer.evidence_items.map((source,index)=><li key={`${source.source_id}-${index}`}>
      <strong>{source.relationship==='official_navigation'?t.navigationSource:t.supportingSource}</strong>
      {safeLink(source.url)?<a href={safeLink(source.url)} target="_blank" rel="noopener noreferrer">{source.title}<span className="sr-only"> — {t.newTab}</span></a>:<span>{source.title}</span>}
      <span>{source.publisher}</span><span>{source.section}</span><span>{t.verified}: <time dateTime={source.verified_at}>{source.verified_at}</time></span>
    </li>)}</ul></details>}
  </div>
}
