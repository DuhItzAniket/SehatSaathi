import type { components } from './generated/api'
import { isLanguage } from './i18n'
type Answer=components['schemas']['AnswerEnvelope']
type Transcript=components['schemas']['TranscriptEnvelope']
const object=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const shortString=(value:unknown,max=2000):value is string=>typeof value==='string'&&value.length<=max
const list=(value:unknown):value is string[]=>Array.isArray(value)&&value.length<=20&&value.every(v=>shortString(v))
export function isAnswer(value:unknown):value is Answer {
 if(!object(value))return false
 return ['request_id','turn_id','session_id','answer_id','kb_version'].every(key=>shortString(value[key],100)&&Boolean(value[key]))
  &&['answer','clarification','urgent','insufficient_evidence','out_of_scope','error'].includes(value.kind as string)
  &&isLanguage(value.response_language)
  &&shortString(value.display_text,1800)&&Boolean(value.display_text.trim())
  &&(value.speech_text===null||shortString(value.speech_text,1800))
  &&(value.speech_language===null||shortString(value.speech_language,30))
  &&list(value.limitations)&&list(value.next_actions)
  &&Array.isArray(value.evidence_items)&&value.evidence_items.length<=20&&value.evidence_items.every(source=>object(source)
   &&['source_id','title','publisher','url','verified_at','section'].every(key=>shortString(source[key]))
   &&['supports_answer','official_navigation'].includes(source.relationship as string))
}
export function isTranscript(value:unknown):value is Transcript {
 return object(value)&&shortString(value.request_id,100)&&shortString(value.session_id,100)
  &&shortString(value.text)&&Boolean(value.text.trim())&&value.requires_confirmation===true
  &&(value.language===null||shortString(value.language,50))
  &&(value.confidence===null||(typeof value.confidence==='number'&&Number.isFinite(value.confidence)))
}
