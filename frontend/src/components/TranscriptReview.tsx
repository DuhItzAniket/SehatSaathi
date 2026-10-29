import type { Copy } from '../i18n'
import { useEffect, useRef } from 'react'
export function TranscriptReview({text,onEdit,onConfirm,onRecordAgain,t,busy=false,sendLabel}:{text:string;onEdit:(value:string)=>void;onConfirm:()=>void;onRecordAgain:()=>void;t:Copy;busy?:boolean;sendLabel?:string}) {
  const input = useRef<HTMLTextAreaElement>(null)
  useEffect(()=>{input.current?.focus()},[])
  return <section className="transcript-review" aria-labelledby="transcript-title">
    <h2 id="transcript-title">{t.review}</h2><p>{t.reviewHint}</p>
    <label className="sr-only" htmlFor="transcript">{t.review}</label>
    <textarea ref={input} disabled={busy} id="transcript" value={text} rows={3} maxLength={2000} onChange={e=>onEdit(e.target.value)}/>
    <div className="dialog-actions"><button className="primary-button" disabled={busy||!text.trim()} onClick={onConfirm}>{sendLabel ?? t.send}</button><button className="text-button" disabled={busy} onClick={onRecordAgain}>{t.recordAgain}</button></div>
  </section>
}
