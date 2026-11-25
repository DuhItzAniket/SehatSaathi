import { PauseDetector } from './pauseDetector'
export type RecordingCallbacks={onStarted:()=>void;onComplete:(blob:Blob)=>void;onError:(key:string)=>void;onMeter:(level:number,seconds:number)=>void}
export class BoundedRecorder {
  private generation=0
  private recorder:MediaRecorder|null=null
  private stream:MediaStream|null=null
  private context:AudioContext|null=null
  private timeout:ReturnType<typeof setTimeout>|null=null
  private interval:ReturnType<typeof setInterval>|null=null
  private frame=0
  constructor(private callbacks:RecordingCallbacks,private maxSeconds=30,private maxBytes=4194304,private stopAfterPause=false,private idleSeconds=0){}
  async start() {
    this.cancel()
    const generation=this.generation
    const active=()=>generation===this.generation
    try {
      if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==='undefined') throw new Error('unsupported')
      const stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true},video:false})
      if(!active()) {stream.getTracks().forEach(t=>t.stop());return}
      this.stream=stream
      const mime=['audio/webm;codecs=opus','audio/ogg;codecs=opus','audio/mp4'].find(x=>MediaRecorder.isTypeSupported(x))
      const recorder=new MediaRecorder(stream,mime?{mimeType:mime}:undefined)
      this.recorder=recorder
      const chunks:Blob[]=[]
      let bytes=0
      recorder.ondataavailable=e=>{
        if(!active()) return
        bytes+=e.data.size
        if(bytes>this.maxBytes) {this.cancel();this.callbacks.onError('voiceError');return}
        if(e.data.size) chunks.push(e.data)
      }
      recorder.onerror=()=>{if(active()){this.cancel();this.callbacks.onError('microphoneError')}}
      recorder.onstop=()=>{
        if(!active()) return
        this.release()
        const blob=new Blob(chunks,{type:recorder.mimeType||chunks[0]?.type||'application/octet-stream'})
        if(!blob.size) this.callbacks.onError('emptyRecording')
        else this.callbacks.onComplete(blob)
      }
      recorder.start(250)
      this.callbacks.onStarted()
      const started=performance.now()
      const pause=new PauseDetector()
      this.timeout=setTimeout(()=>this.stop(),this.maxSeconds*1000)
      this.interval=setInterval(()=>{
        const seconds=(performance.now()-started)/1000
        if(this.idleSeconds&&seconds>=this.idleSeconds&&!pause.heardActivity){this.cancel();this.callbacks.onError('emptyRecording');return}
        this.callbacks.onMeter(0,seconds)
      },250)
      try {
        this.context=new AudioContext()
        const analyser=this.context.createAnalyser();analyser.fftSize=2048
        // Some browsers suspend the context until explicitly resumed after permission.
        void this.context.resume().catch(()=>{})
        this.context.createMediaStreamSource(stream).connect(analyser)
        const samples=new Uint8Array(analyser.fftSize)
        const meter=()=>{
          if(!active()||recorder.state!=='recording') return
          analyser.getByteTimeDomainData(samples)
          let energy=0;for(const value of samples) energy+=((value-128)/128)**2
          const rms=Math.sqrt(energy/samples.length)
          const now=performance.now()
          this.callbacks.onMeter(Math.min(1,rms*5),(now-started)/1000)
          if(this.stopAfterPause&&this.context?.state==='running'&&pause.update(rms,now)) {this.stop();return}
          this.frame=requestAnimationFrame(meter)
        }
        meter()
      } catch { /* Recording still works if the browser cannot expose a level meter. */ }
    } catch {
      if(active()) {this.release();this.callbacks.onError('microphoneError')}
    }
  }
  private release() {
    if(this.timeout) clearTimeout(this.timeout)
    if(this.interval) clearInterval(this.interval)
    cancelAnimationFrame(this.frame)
    this.timeout=null;this.interval=null
    this.stream?.getTracks().forEach(t=>t.stop());this.stream=null
    if(this.context) {void this.context.close().catch(()=>{});this.context=null}
  }
  stop() {
    if(this.recorder?.state==='recording') this.recorder.stop()
    this.release()
  }
  cancel() {
    this.generation++
    if(this.recorder) {this.recorder.onstop=null;this.recorder.ondataavailable=null;this.recorder.onerror=null}
    this.stop();this.recorder=null
  }
}
