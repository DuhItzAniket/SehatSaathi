import type { components } from './generated/api'
import { isLanguage } from './i18n'
type Answer=components['schemas']['AnswerEnvelope']
type Transcript=components['schemas']['TranscriptEnvelope']
type Screening=components['schemas']['ScreeningResponse']
type Discovery=components['schemas']['DiscoveryResponse']
const object=(value:unknown):value is Record<string,unknown>=>Boolean(value)&&typeof value==='object'&&!Array.isArray(value)
const shortString=(value:unknown,max=2000):value is string=>typeof value==='string'&&value.length<=max
const list=(value:unknown):value is string[]=>Array.isArray(value)&&value.length<=20&&value.every(v=>shortString(v))
const evidence=(value:unknown)=>Array.isArray(value)&&value.length<=20&&value.every(source=>object(source)
 &&['source_id','title','publisher','url','verified_at','section'].every(key=>shortString(source[key]))
 &&['supports_answer','official_navigation'].includes(source.relationship as string))
export function isAnswer(value:unknown):value is Answer {
 if(!object(value))return false
 return ['request_id','turn_id','session_id','answer_id','kb_version'].every(key=>shortString(value[key],100)&&Boolean(value[key]))
  &&['answer','clarification','urgent','insufficient_evidence','out_of_scope','error'].includes(value.kind as string)
  &&isLanguage(value.response_language)
  &&shortString(value.display_text,1800)&&Boolean(value.display_text.trim())
  &&(value.speech_text===null||shortString(value.speech_text,1800))
  &&(value.speech_language===null||shortString(value.speech_language,30))
  &&list(value.limitations)&&list(value.next_actions)
  &&evidence(value.evidence_items)
}
export function isScreening(value:unknown):value is Screening {
 if(!object(value)||!['potential_match','needs_information','outside_supported_scope','unavailable'].includes(value.status as string))return false
 if(!shortString(value.request_id,100)||!value.request_id||value.scheme_id!=='jsy-up-public-v1'||!isLanguage(value.response_language))return false
 if(!shortString(value.display_text,1800)||!value.display_text.trim()||!list(value.limitations)||!evidence(value.evidence_items))return false
 if(!list(value.missing_fields)||new Set(value.missing_fields).size!==value.missing_fields.length||value.missing_fields.some(v=>!['delivery_state','pregnancy_delivery','delivery_facility'].includes(v)))return false
 if(value.document_checklist!==null&&(value.status!=='potential_match'||!isChecklist(value.document_checklist)))return false
 if(value.application_guidance!==null&&(value.status!=='potential_match'||!isApplication(value.application_guidance)))return false
 return (value.status==='needs_information'?value.missing_fields.length>0:value.missing_fields.length===0)
  &&(value.status==='unavailable'?value.rule_version===null&&Array.isArray(value.evidence_items)&&value.evidence_items.length===0:
    typeof value.rule_version==='string'&&/^[a-f0-9]{64}$/.test(value.rule_version)&&Array.isArray(value.evidence_items)&&value.evidence_items.length>0&&value.limitations.length>0)
}
export function isDiscovery(value:unknown):value is Discovery {
 if(!object(value)||!shortString(value.request_id,100)||!value.request_id||!isLanguage(value.response_language))return false
 if(!['IN-UP','other'].includes(value.location as string)||!Array.isArray(value.items))return false
 if(value.status==='no_coverage')return value.location==='other'&&value.items.length===0
 if(value.status==='unavailable')return value.location==='IN-UP'&&value.items.length===0
 if(value.status!=='available'||value.location!=='IN-UP'||value.items.length!==1)return false
 const item=value.items[0]
 return object(item)&&item.scheme_id==='jsy-up-public-v1'&&item.location===value.location
  &&typeof item.rule_version==='string'&&/^[a-f0-9]{64}$/.test(item.rule_version)
  &&Array.isArray(item.evidence_items)&&item.evidence_items.length>0&&item.evidence_items.length<=5&&item.evidence_items.every(isSchemeSource)
  &&list(item.limitations)&&item.limitations.length>0&&item.limitations.length<=8&&item.limitations.every(v=>Boolean(v.trim()))
}
function isSchemeSource(source:unknown):boolean {
 if(!object(source)||!evidence([source])||source.relationship!=='supports_answer')return false
 if(!['source_id','title','publisher','section','verified_at'].every(k=>typeof source[k]==='string'&&Boolean(source[k].trim())))return false
 try{const url=new URL(source.url as string);return url.protocol==='https:'&&url.hostname==='nhm.gov.in'&&!url.username&&!url.password}catch{return false}
}
function isApplication(value:unknown):boolean {
 if(!object(value)||value.scope!=='local_registration_help'||value.channel!=='asha_in_person')return false
 if(!list(value.limitations)||!value.limitations.length||value.limitations.length>8||value.limitations.some(v=>!v.trim()))return false
 if(!Array.isArray(value.steps)||!value.steps.length||value.steps.length>8)return false
 const ids=new Set<string>()
 for(const step of value.steps){
  if(!object(step)||!shortString(step.id,80)||!step.id.trim()||ids.has(step.id))return false
  ids.add(step.id)
  if(!shortString(step.title,200)||!step.title.trim()||!shortString(step.text,700)||!step.text.trim()||!isSchemeSource(step.evidence))return false
 }
 return true
}
function isChecklist(value:unknown):boolean {
 if(!object(value)||value.scope!=='partial_source_notes'||!shortString(value.introduction,1000)||!value.introduction.trim())return false
 if(!list(value.limitations)||!value.limitations.length||value.limitations.length>8||value.limitations.some(v=>!v.trim()))return false
 if(!Array.isArray(value.items)||!value.items.length||value.items.length>12)return false
 const items=new Set<string>(),choices=new Set<string>()
 for(const item of value.items){
  if(!object(item)||!shortString(item.id,80)||!item.id.trim()||items.has(item.id))return false
  items.add(item.id)
  if(!Array.isArray(item.choices)||!item.choices.length||item.choices.length>8)return false
  for(const choice of item.choices){
   if(!object(choice)||!shortString(choice.id,80)||!choice.id.trim()||choices.has(choice.id)||!shortString(choice.label,200)||!choice.label.trim())return false
   choices.add(choice.id)
   if(!isSchemeSource(choice.evidence))return false
  }
 }
 return true
}
export function isTranscript(value:unknown):value is Transcript {
 return object(value)&&shortString(value.request_id,100)&&shortString(value.session_id,100)
  &&shortString(value.text)&&Boolean(value.text.trim())&&value.requires_confirmation===true
  &&(value.language===null||shortString(value.language,50))
  &&(value.confidence===null||(typeof value.confidence==='number'&&Number.isFinite(value.confidence)))
}
