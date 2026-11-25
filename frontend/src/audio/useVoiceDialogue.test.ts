import {act,cleanup,renderHook} from '@testing-library/react'
import {afterEach,expect,it,vi} from 'vitest'
import {useVoiceDialogue} from './useVoiceDialogue'
afterEach(()=>{cleanup();vi.useRealTimers()})
function setup(){
 vi.useFakeTimers()
 let accept!:(text:string)=>Promise<boolean>,finish!:(ok:boolean)=>void
 const answer={answer_id:'hospital-answer',kind:'answer',display_text:'Synthetic hospital navigation',limitations:['Synthetic limit'],next_actions:['open_hospital_search'],evidence_items:[]}
 const audio={reset:vi.fn(),review:vi.fn(),start:vi.fn((_transcribe:unknown,handler:typeof accept)=>{accept=handler})}
 const speech={prepare:vi.fn(),stop:vi.fn(),read:vi.fn(()=>new Promise<boolean>(resolve=>{finish=resolve}))}
 const chat={cancel:vi.fn(),transcribe:vi.fn(),send:vi.fn(async(_mode:string,_question:string,_consent:boolean,onAnswer:(value:unknown)=>void)=>{onAnswer(answer);return true})}
 const openMap=vi.fn(),openScheme=vi.fn()
 const {result}=renderHook(()=>useVoiceDialogue({language:'en',ready:true,version:'v1',audio,speech,chat,openMap,openScheme} as any))
 return {result,audio,speech,chat,openMap,answer,accept:(text:string)=>act(async()=>{await accept(text)}),finish:()=>act(async()=>{finish(true);await Promise.resolve();vi.advanceTimersByTime(500)})}
}
it('speaks before reopening the microphone and handles a place only in its active context',async()=>{
 const f=setup();act(()=>f.result.current.begin());expect(f.audio.start).toHaveBeenCalledTimes(1)
 await f.accept('Hospitals near me');expect(f.speech.read).toHaveBeenCalledOnce();expect(f.audio.start).toHaveBeenCalledTimes(1)
 await f.finish();expect(f.audio.start).toHaveBeenCalledTimes(2)
 await f.accept('Bengaluru');expect(f.chat.send).toHaveBeenCalledTimes(1)
 expect(f.result.current.place?.value).toBe('Bengaluru');expect(f.openMap).not.toHaveBeenCalled()
 await f.finish();await f.accept('yes')
 expect(f.openMap).toHaveBeenCalledExactlyOnceWith('https://www.google.com/maps/search/?api=1&query=hospitals+in+Bengaluru')
 expect(f.result.current.active).toBe(false)
})
it('does not restart after End even if an old playback completion arrives',async()=>{
 const f=setup();act(()=>f.result.current.begin());await f.accept('Hospitals near me')
 act(()=>f.result.current.end());await f.finish()
 expect(f.audio.start).toHaveBeenCalledTimes(1);expect(f.result.current.active).toBe(false)
})
it('uses voice menu choices without turning a new symptom question into adult information',async()=>{
 const f=setup();f.answer.kind='insufficient_evidence';f.answer.next_actions.push('ask_adult_fever')
 act(()=>f.result.current.begin());await f.accept('I have fever')
 expect(f.chat.send.mock.calls[0][1]).toBe('I have fever')
 await f.finish();await f.accept('fever information')
 expect(f.chat.send.mock.calls[1][1]).toBe('General information about fever in adults')
})
it('answers only the current structured option and does not send it as a new chat question',async()=>{
 const f=setup(),select=vi.fn();act(()=>f.result.current.onStep({key:'synthetic-question',prompt:'Synthetic choice',options:[{label:'Yes',select}]}))
 act(()=>f.result.current.begin());await f.finish();await f.accept('one')
 expect(select).toHaveBeenCalledOnce();expect(f.chat.send).not.toHaveBeenCalled()
})
it('stops on a recorder failure instead of retrying or uploading silence indefinitely',()=>{
 const f=setup();act(()=>f.result.current.begin())
 const options=(f.audio.start.mock.calls[0] as unknown as any[])[2]
 expect(options.idleSeconds).toBe(10)
 act(()=>options.onFailure());vi.advanceTimersByTime(60000)
 expect(f.result.current.active).toBe(false);expect(f.audio.start).toHaveBeenCalledTimes(1)
})
it('ends the session at ten minutes even while a request is pending',()=>{
 const f=setup();act(()=>f.result.current.begin())
 act(()=>vi.advanceTimersByTime(10*60*1000))
 expect(f.result.current.active).toBe(false);expect(f.audio.reset).toHaveBeenCalled();expect(f.chat.cancel).toHaveBeenCalled()
})
it('caps automatic recording attempts at ten',async()=>{
 const f=setup();act(()=>f.result.current.begin());await f.accept('hospital')
 for(let i=0;i<10;i++){await f.finish();if(f.result.current.active)await f.accept('repeat')}
 expect(f.audio.start).toHaveBeenCalledTimes(10);expect(f.result.current.active).toBe(false)
})
it('restores an editable question after sending fails',async()=>{
 const f=setup();f.chat.send.mockResolvedValue(false)
 act(()=>f.result.current.begin());await f.accept('synthetic question')
 expect(f.audio.review).toHaveBeenCalledWith('synthetic question');expect(f.result.current.active).toBe(false)
})
