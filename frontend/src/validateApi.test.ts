import { expect,it } from 'vitest'
import { isAnswer,isTranscript,isScreening } from './validateApi'
it('rejects partial and malformed network envelopes before rendering',()=>{
 expect(isAnswer({display_text:'Only a string'})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:false,language:null,confidence:null})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:null})).toBe(true)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:NaN})).toBe(false)
})
it('rejects malformed screening states, fields and unversioned claims',()=>{
 const result={request_id:'r',scheme_id:'jsy-up-public-v1',rule_version:'a'.repeat(64),response_language:'en',status:'needs_information',display_text:'Synthetic',missing_fields:['delivery_state'],limitations:['Synthetic limit'],evidence_items:[{source_id:'s',title:'Synthetic',publisher:'Test',url:'https://example.org',section:'test',verified_at:'2026-10-10',relationship:'supports_answer'}]}
 expect(isScreening(result)).toBe(true)
 expect(isScreening({...result,missing_fields:['identity_number']})).toBe(false)
 expect(isScreening({...result,missing_fields:[]})).toBe(false)
 expect(isScreening({...result,status:'eligible'})).toBe(false)
 expect(isScreening({...result,rule_version:null})).toBe(false)
 expect(isScreening({...result,evidence_items:[]})).toBe(false)
 expect(isScreening({...result,limitations:[]})).toBe(false)
})
