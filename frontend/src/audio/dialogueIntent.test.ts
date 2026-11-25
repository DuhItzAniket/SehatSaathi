import {expect,it} from 'vitest'
import {matchVoiceOption,possiblePlace,voiceIntent} from './dialogueIntent'
it('matches whole commands rather than extracting yes or fever from a sentence',()=>{
 expect(voiceIntent('Stop.')).toBe('stop');expect(voiceIntent('हाँ')).toBe('yes');expect(voiceIntent('ನಿಲ್ಲಿಸು')).toBe('stop')
 expect(voiceIntent('I have fever')).toBeUndefined();expect(voiceIntent('yes but not for me')).toBeUndefined()
})
it('only proposes short place-like text and never accepts contact details or a symptom narrative',()=>{
 for(const text of ['Bengaluru','New Delhi','ಬೆಂಗಳೂರು','मैसूर'])expect(possiblePlace(text)).toBe(text)
 for(const text of ['I have fever','my name is Someone','0123456789','https://example.org','no','दर्द है'])expect(possiblePlace(text)).toBeNull()
})
it('uses the active choices and rejects ambiguous labels',()=>{
 const options=[{label:'Yes',select:()=>{}},{label:'No',select:()=>{}}]
 expect(matchVoiceOption('two',options)).toBe(options[1]);expect(matchVoiceOption('No.',options)).toBe(options[1])
 expect(matchVoiceOption('yes and no',options)).toBeUndefined();expect(matchVoiceOption('Yes',[options[0],options[0]])).toBeUndefined()
})
