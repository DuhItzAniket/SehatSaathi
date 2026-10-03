import { expect,it } from 'vitest'
import { matchingLocalVoice } from './useSpeech'
const voice=(lang:string,localService:boolean)=>({lang,localService} as SpeechSynthesisVoice)
it('does not silently use a remote or wrong-language voice',()=>{
  expect(matchingLocalVoice([voice('en-IN',false),voice('hi-IN',true)],'en-IN')).toBeUndefined()
  expect(matchingLocalVoice([voice('en-US',true)],'hi-IN')).toBeUndefined()
})
it('prefers the requested locale and then the same spoken language',()=>{
  const voices=[voice('en-US',true),voice('en-IN',true)]
  expect(matchingLocalVoice(voices,'en-IN')?.lang).toBe('en-IN')
  expect(matchingLocalVoice(voices,'en-GB')?.lang).toBe('en-US')
})
