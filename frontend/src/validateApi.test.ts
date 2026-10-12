import { expect,it } from 'vitest'
import { isAnswer,isTranscript,isScreening } from './validateApi'
it('rejects partial and malformed network envelopes before rendering',()=>{
 expect(isAnswer({display_text:'Only a string'})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:false,language:null,confidence:null})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:null})).toBe(true)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:NaN})).toBe(false)
})
it('rejects malformed screening states, fields and unversioned claims',()=>{
 const result={application_guidance:null,document_checklist:null,request_id:'r',scheme_id:'jsy-up-public-v1',rule_version:'a'.repeat(64),response_language:'en',status:'needs_information',display_text:'Synthetic',missing_fields:['delivery_state'],limitations:['Synthetic limit'],evidence_items:[{source_id:'s',title:'Synthetic',publisher:'Test',url:'https://example.org',section:'test',verified_at:'2026-10-10',relationship:'supports_answer'}]}
 expect(isScreening(result)).toBe(true)
 expect(isScreening({...result,missing_fields:['identity_number']})).toBe(false)
 expect(isScreening({...result,missing_fields:[]})).toBe(false)
 expect(isScreening({...result,status:'eligible'})).toBe(false)
 expect(isScreening({...result,rule_version:null})).toBe(false)
 expect(isScreening({...result,evidence_items:[]})).toBe(false)
 expect(isScreening({...result,limitations:[]})).toBe(false)
})
it('requires bounded and sourced checklist choices on matching results only',()=>{
 const source={source_id:'synthetic',title:'Synthetic',publisher:'Test',url:'https://nhm.gov.in/synthetic-test',section:'Synthetic section',verified_at:'2026-10-11',relationship:'supports_answer'}
 const choice={id:'a',label:'Synthetic card',evidence:source}
 const docs={scope:'partial_source_notes',introduction:'Synthetic partial list.',items:[{id:'a',choices:[choice]}],limitations:['Synthetic limitation.']}
 const result={request_id:'r',scheme_id:'jsy-up-public-v1',rule_version:'a'.repeat(64),response_language:'en',status:'potential_match',display_text:'Synthetic',missing_fields:[],limitations:['Synthetic limit'],evidence_items:[source],application_guidance:null,document_checklist:docs}
 expect(isScreening(result)).toBe(true)
 expect(isScreening({...result,status:'outside_supported_scope'})).toBe(false)
 expect(isScreening({...result,application_guidance:null,document_checklist:undefined})).toBe(false)
 for(const changed of [{...docs,scope:'complete'},{...docs,items:[]},{...docs,limitations:[]},
   {...docs,items:[{id:'a',choices:[]}]}, {...docs,items:[{id:'a',choices:[choice,choice]}]},
   {...docs,items:[{id:'a',choices:[{...choice,evidence:{...source,section:''}}]}]},
   {...docs,items:[{id:'a',choices:[{...choice,evidence:{...source,url:'javascript:alert(1)'}}]}]},
   {...docs,items:[{id:'a',choices:[{...choice,evidence:{...source,url:'https://nhm.gov.in.evil.example/test'}}]}]}]){
  expect(isScreening({...result,application_guidance:null,document_checklist:changed})).toBe(false)
 }
})
it('rejects unsupported application channels and incomplete step evidence',()=>{
 const source={source_id:'synthetic',title:'Synthetic',publisher:'Test',url:'https://nhm.gov.in/synthetic',section:'Synthetic page',verified_at:'2026-10-12',relationship:'supports_answer'}
 const step={id:'s',title:'Synthetic step',text:'Synthetic text',evidence:source}
 const guidance={scope:'local_registration_help',channel:'asha_in_person',steps:[step],limitations:['Synthetic limit']}
 const response={request_id:'r',scheme_id:'jsy-up-public-v1',rule_version:'a'.repeat(64),response_language:'en',status:'potential_match',display_text:'Synthetic',missing_fields:[],limitations:['Synthetic limit'],evidence_items:[source],document_checklist:null,application_guidance:guidance}
 expect(isScreening(response)).toBe(true)
 expect(isScreening({...response,status:'outside_supported_scope'})).toBe(false)
 for(const value of [undefined,{...guidance,channel:'online_submission'},{...guidance,steps:[]},{...guidance,steps:[step,step]},{...guidance,limitations:[]},{...guidance,steps:[{...step,text:''}]},{...guidance,steps:[{...step,evidence:{...source,section:''}}]},{...guidance,steps:[{...step,evidence:{...source,url:'https://evil.example'}}]}])expect(isScreening({...response,application_guidance:value})).toBe(false)
})
