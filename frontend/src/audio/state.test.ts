import { expect,it } from 'vitest'
import { audioReducer,initialAudio } from './state'
it('requires recording and upload before transcript review',()=>{
  let s=audioReducer(initialAudio,{type:'START',epoch:1})
  expect(audioReducer(s,{type:'TRANSCRIPT',epoch:s.epoch,text:'not yet'})).toBe(s)
  s=audioReducer(s,{type:'RECORDING',epoch:s.epoch})
  s=audioReducer(s,{type:'UPLOADING',epoch:s.epoch})
  s=audioReducer(s,{type:'TRANSCRIPT',epoch:s.epoch,text:'Synthetic words'})
  expect(s.status).toBe('review')
  expect(audioReducer(s,{type:'EDIT',text:'Corrected words'}).transcript).toBe('Corrected words')
})
it('drops late transcripts after reset',()=>{
  const s=audioReducer(initialAudio,{type:'START',epoch:1})
  const cleared=audioReducer(s,{type:'RESET',epoch:2})
  expect(audioReducer(cleared,{type:'TRANSCRIPT',epoch:s.epoch,text:'old private words'})).toBe(cleared)
})
it('never fabricates words from an empty transcript',()=>{
  const s={...initialAudio,status:'uploading' as const,epoch:2}
  expect(audioReducer(s,{type:'TRANSCRIPT',epoch:2,text:' '}).status).toBe('error')
})
