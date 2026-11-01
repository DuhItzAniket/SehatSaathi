import create from 'espeak-ng'
import wasmUrl from 'espeak-ng/dist/espeak-ng.wasm?url'

// A disposable worker confines the synchronous synthesizer and its in-memory FS.
// Only same-origin engine assets load. Text is never sent to a speech service.
self.onmessage = async (event: MessageEvent<{text:string;language:string}>) => {
  const {text,language}=event.data
  if(!['en','hi','kn','hi-en'].includes(language)||!text.trim()||text.length>4000){self.postMessage({error:true});return}
  const bytes=new TextEncoder().encode(text+'\n');let position=0
  try {
    const engine=await create({
      locateFile:(name:string)=>name.endsWith('.wasm')?wasmUrl:name,
      arguments:['-v',language==='hi-en'?'en':language,'-s','155','-w','/speech.wav','--stdin'],
      stdin:()=>position<bytes.length?bytes[position++]:null,
      print:()=>{},printErr:()=>{},
    })
    const wav=engine.FS.readFile('/speech.wav')
    if(wav.length<44||wav.length>16_000_000)throw new Error('invalid_audio')
    const buffer=new Uint8Array(wav).buffer
    self.postMessage({buffer},{transfer:[buffer]})
  } catch {self.postMessage({error:true})}
}
