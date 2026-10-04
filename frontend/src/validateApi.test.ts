import { expect,it } from 'vitest'
import { isAnswer,isTranscript } from './validateApi'
it('rejects partial and malformed network envelopes before rendering',()=>{
 expect(isAnswer({display_text:'Only a string'})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:false,language:null,confidence:null})).toBe(false)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:null})).toBe(true)
 expect(isTranscript({request_id:'r',session_id:'s',text:'words',requires_confirmation:true,language:null,confidence:NaN})).toBe(false)
})
