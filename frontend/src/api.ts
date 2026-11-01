import type { Language } from './i18n'
import type { components } from './generated/api'
import { isAnswer, isTranscript, isScreening, isDiscovery } from './validateApi'
export type Evidence = components['schemas']['EvidenceItem']
export type Answer = components['schemas']['AnswerEnvelope']
export type SpeechCapabilities = components['schemas']['Capabilities']
export type Transcript = components['schemas']['TranscriptEnvelope']
export type Session = components['schemas']['SessionResponse']
export type Screening = components['schemas']['ScreeningResponse']
export type ScreeningFacts = components['schemas']['ScreeningFacts']
export type Discovery = components['schemas']['DiscoveryResponse']
export type SchemeLocation = components['schemas']['DiscoveryRequest']['location']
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
  async send(text:string, language:Language, turnId:string, signal:AbortSignal, inputMode:'text'|'voice'='text', autoSendConsented=false):Promise<Answer> {
    const session = await this.ensureSession(language, signal)
    const answer = await json<unknown>('/api/turns', {method:'POST', headers:{'Content-Type':'application/json',Authorization:`Bearer ${session.ownership_token}`}, signal,
      body:JSON.stringify({request_id:crypto.randomUUID(),turn_id:turnId,session_id:session.session_id,text,response_language:language,input_mode:inputMode,transcript_confirmed:!autoSendConsented,auto_send_consented:autoSendConsented})})
    if (!isAnswer(answer) || answer.turn_id !== turnId || answer.session_id !== session.session_id || answer.response_language !== language || typeof answer.display_text !== 'string' || !Array.isArray(answer.evidence_items)) throw new ApiError('invalid_response')
    return answer
  }
  async screen(facts:ScreeningFacts, language:Language, signal:AbortSignal):Promise<Screening> {
    const session=await this.ensureSession(language,signal)
    const requestId=crypto.randomUUID()
    const result=await json<unknown>('/api/schemes/jsy-up-public/screen',{method:'POST',signal,
      headers:{'Content-Type':'application/json',Authorization:`Bearer ${session.ownership_token}`},
      body:JSON.stringify({request_id:requestId,session_id:session.session_id,response_language:language,facts})})
    if(!isScreening(result)||result.request_id!==requestId||result.response_language!==language)throw new ApiError('invalid_response')
    return result
  }
  async discover(location:SchemeLocation, language:Language, signal:AbortSignal):Promise<Discovery> {
    const session=await this.ensureSession(language,signal)
    const requestId=crypto.randomUUID()
    const result=await json<unknown>('/api/schemes/childbirth/discover',{method:'POST',signal,
      headers:{'Content-Type':'application/json',Authorization:`Bearer ${session.ownership_token}`},
      body:JSON.stringify({request_id:requestId,session_id:session.session_id,response_language:language,location})})
    if(!isDiscovery(result)||result.request_id!==requestId||result.response_language!==language||result.location!==location)throw new ApiError('invalid_response')
    return result
  }
  async transcribe(blob:Blob, language:Language, disclosureVersion:string, signal:AbortSignal):Promise<Transcript> {
    const session=await this.ensureSession(language,signal)
    const attemptId=crypto.randomUUID()
    const transcript=await json<unknown>('/api/transcriptions',{method:'POST',signal,body:blob,headers:{
      'Content-Type':blob.type,Authorization:`Bearer ${session.ownership_token}`,
      'X-Session-Id':session.session_id,'X-Attempt-Id':attemptId,'X-Language':language,
      'X-Voice-Consent':'yes','X-Disclosure-Version':disclosureVersion,
    }})
    if(!isTranscript(transcript)||transcript.request_id!==attemptId||transcript.session_id!==session.session_id||transcript.requires_confirmation!==true||typeof transcript.text!=='string'||!transcript.text.trim()||transcript.text.length>2000)throw new ApiError('invalid_transcript')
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
