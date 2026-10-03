import type { Copy } from '../i18n'
export function TranscriptReview({text,onEdit,onConfirm,onRecordAgain,t}:{text:string;onEdit:(value:string)=>void;onConfirm:()=>void;onRecordAgain:()=>void;t:Copy}) {
  return <section className="transcript-review" aria-labelledby="transcript-title">
    <h2 id="transcript-title">{t.review}</h2><p>{t.reviewHint}</p>
    <label className="sr-only" htmlFor="transcript">{t.review}</label>
    <textarea id="transcript" value={text} rows={3} maxLength={2000} onChange={e=>onEdit(e.target.value)}/>
    <div className="dialog-actions"><button className="primary-button" disabled={!text.trim()} onClick={onConfirm}>{t.send}</button><button className="text-button" onClick={onRecordAgain}>{t.recordAgain}</button></div>
  </section>
}
