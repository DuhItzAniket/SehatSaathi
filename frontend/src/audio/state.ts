export type AudioStatus = 'idle'|'permission'|'recording'|'uploading'|'review'|'practice'|'error'
export type AudioState = {status:AudioStatus;epoch:number;transcript:string;blob:Blob|null;error:string}
export type AudioEvent = {type:'RESET'|'START';epoch:number}|{type:'RECORDING'|'UPLOADING';epoch:number}|{type:'PRACTICE';epoch:number;blob:Blob}|{type:'TRANSCRIPT';epoch:number;text:string}|{type:'EDIT';text:string}|{type:'FAIL';epoch:number;error:string}
export const initialAudio:AudioState={status:'idle',epoch:0,transcript:'',blob:null,error:''}
export function audioReducer(state:AudioState,event:AudioEvent):AudioState {
  if(event.type==='RESET') return {...initialAudio,epoch:event.epoch}
  if(event.type==='START') return {...initialAudio,epoch:event.epoch,status:'permission'}
  if(event.type==='EDIT') return state.status==='review'?{...state,transcript:event.text}:state
  if(event.epoch!==state.epoch) return state
  if(event.type==='RECORDING'&&state.status==='permission') return {...state,status:'recording'}
  if(event.type==='UPLOADING'&&state.status==='recording') return {...state,status:'uploading'}
  if(event.type==='PRACTICE'&&state.status==='recording') return {...state,status:'practice',blob:event.blob}
  if(event.type==='TRANSCRIPT'&&state.status==='uploading') return event.text.trim()?{...state,status:'review',transcript:event.text}:{...state,status:'error',error:'voiceError'}
  if(event.type==='FAIL') return {...initialAudio,epoch:state.epoch,status:'error',error:event.error}
  return state
}
