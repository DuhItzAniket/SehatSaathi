import type { Language } from '../i18n'

export function synthesizeLocal(text:string,language:Language,signal:AbortSignal):Promise<ArrayBuffer>{
  return new Promise((resolve,reject)=>{
    if(signal.aborted){reject(new Error('cancelled'));return}
    const worker=new Worker(new URL('./localVoice.worker.ts',import.meta.url),{type:'module'})
    const cleanup=()=>{clearTimeout(timeout);signal.removeEventListener('abort',abort);worker.terminate()}
    const fail=()=>{cleanup();reject(new Error('local_voice_unavailable'))}
    const abort=()=>{cleanup();reject(new Error('cancelled'))}
    const timeout=setTimeout(fail,20000)
    signal.addEventListener('abort',abort,{once:true})
    worker.onerror=fail
    worker.onmessage=event=>{
      if(!(event.data.buffer instanceof ArrayBuffer)){fail();return}
      cleanup();resolve(event.data.buffer)
    }
    worker.postMessage({text,language})
  })
}
