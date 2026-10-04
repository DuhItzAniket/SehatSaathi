import type { Language } from './i18n'
export type Evidence = {source_id:string;title:string;publisher:string;url:string;verified_at:string;section:string;relationship:'supports_answer'|'official_navigation'}
export type Answer = {request_id:string;turn_id:string;session_id:string;answer_id:string;kb_version:string;kind:string;response_language:Language;display_text:string;speech_text:string|null;speech_language:string|null;evidence_items:Evidence[];limitations:string[];next_actions:string[]}
export type SpeechCapabilities = {transcription_enabled:boolean;transcription_provider:string|null;disclosure_version:string|null;transcription_disclosures:Record<string,string>}
export type Transcript = {request_id:string;session_id:string;text:string;language:string|null;requires_confirmation:boolean}
export type Session = {session_id:string;ownership_token:string;expires_in_seconds:number}
export class ApiError extends Error { constructor(public code:string) { super(code) } }

async function json<T>(path:string, options:RequestInit = {}):Promise<T> {
  const response = await fetch(path, {...options, credentials:'omit', cache:'no-store'})
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new ApiError(typeof body.error_code === 'string' ? body.error_code : 'request_failed')
  }
  return response.json()
}

export class ConversationApi {
  private session:Session|null = null
  private generation = 0
  private async ensureSession(language:Language, signal:AbortSignal):Promise<Session> {
    if (this.session) return this.session
    const generation = this.generation
    const session = await json<Session>('/api/sessions', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({response_language:language}), signal})
    if (!session.session_id || !session.ownership_token) throw new ApiError('invalid_response')
    if (generation !== this.generation || signal.aborted) {
      void this.removeSession(session)
      throw new DOMException('Cancelled','AbortError')
    }
    this.session = session
    return session
  }
  async send(text:string, language:Language, turnId:string, signal:AbortSignal, inputMode:'text'|'voice'='text'):Promise<Answer> {
    const session = await this.ensureSession(language, signal)
    const answer = await json<Answer>('/api/turns', {method:'POST', headers:{'Content-Type':'application/json',Authorization:`Bearer ${session.ownership_token}`}, signal,
      body:JSON.stringify({request_id:crypto.randomUUID(),turn_id:turnId,session_id:session.session_id,text,response_language:language,input_mode:inputMode,transcript_confirmed:true})})
    if (answer.turn_id !== turnId || answer.session_id !== session.session_id || answer.response_language !== language || typeof answer.display_text !== 'string' || !Array.isArray(answer.evidence_items)) throw new ApiError('invalid_response')
    return answer
  }
  async transcribe(blob:Blob, language:Language, disclosureVersion:string, signal:AbortSignal):Promise<Transcript> {
    const session=await this.ensureSession(language,signal)
    const attemptId=crypto.randomUUID()
    const transcript=await json<Transcript>('/api/transcriptions',{method:'POST',signal,body:blob,headers:{
      'Content-Type':blob.type,Authorization:`Bearer ${session.ownership_token}`,
      'X-Session-Id':session.session_id,'X-Attempt-Id':attemptId,'X-Language':language,
      'X-Voice-Consent':'yes','X-Disclosure-Version':disclosureVersion,
    }})
    if(transcript.request_id!==attemptId||transcript.session_id!==session.session_id||transcript.requires_confirmation!==true||typeof transcript.text!=='string'||!transcript.text.trim()||transcript.text.length>2000)throw new ApiError('invalid_transcript')
    return transcript
  }
  private async removeSession(session:Session) {
    try { await fetch(`/api/sessions/${encodeURIComponent(session.session_id)}`, {method:'DELETE',headers:{Authorization:`Bearer ${session.ownership_token}`},credentials:'omit',cache:'no-store',signal:AbortSignal.timeout(5000)}) } catch { /* Server inactivity expiry remains the fallback. */ }
  }
  async clear() {
    this.generation++
    const session = this.session
    this.session = null
    if (session) await this.removeSession(session)
  }
}
