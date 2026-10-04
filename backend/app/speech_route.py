import asyncio
import hashlib
from contextlib import suppress
from typing import Literal
from uuid import UUID
from fastapi import Header, Request
from backend.app.budget import BudgetDenied
from backend.app.contracts import Language, TranscriptEnvelope
from backend.app.media import InvalidAudio, validate_audio
from backend.app.provider_policy import ProviderDenied
from backend.app.sessions import SessionError
from backend.app.transcriber import SpeechFailure


def install_speech_route(app, store, runtime, token_from):
    @app.post('/api/transcriptions',response_model=TranscriptEnvelope,openapi_extra={'requestBody':{'required':True,'content':{'application/octet-stream':{'schema':{'type':'string','format':'binary'}}}}})
    async def transcribe(request: Request, x_session_id: str = Header(min_length=20,max_length=100), x_attempt_id: str = Header(min_length=36,max_length=36), x_language: Language = Header(), x_voice_consent: Literal['yes'] = Header(), x_disclosure_version: str = Header(min_length=1,max_length=100), authorization: str | None = Header(default=None)):
        try:
            UUID(x_attempt_id)
        except ValueError:
            raise SessionError('invalid_request',422) from None
        token = token_from(authorization)
        with store.lock:
            session = store.get(x_session_id,token,touch=False)
            revision = session.beneficiary.revision
        if not runtime.available():
            raise SessionError('speech_unavailable',503)
        try:
            runtime.authorize(consent=x_voice_consent=='yes',disclosure_version=x_disclosure_version,language=x_language)
        except ProviderDenied:
            raise SessionError('audio_consent_required',403) from None
        if not runtime.capacity.acquire(blocking=False):
            raise SessionError('speech_busy',429)
        try:
            audio = await request.body()
            if not audio or len(audio)>4194304:
                raise SessionError('invalid_audio',422)
            mime = request.headers.get('content-type','')
            fingerprint = hashlib.sha256(audio+x_language.encode()+mime.encode()+x_disclosure_version.encode()).hexdigest()
            with store.lock:
                session = store.get(x_session_id,token)
                prior = session.transcriptions.get(x_attempt_id)
                if prior:
                    if prior[0]!=fingerprint:
                        raise SessionError('turn_conflict',409)
                    if prior[1] is None:
                        raise SessionError('speech_attempt_used',409)
                    return prior[1]
                if len(session.transcriptions)>=32:
                    raise SessionError('conversation_limit',409)
                store.rate_limit(session)
                session.transcriptions[x_attempt_id]=(fingerprint,None)
            validated = await asyncio.to_thread(validate_audio,audio,mime)
            with store.lock:
                session = store.get(x_session_id,token,touch=False)
                if session.beneficiary.revision!=revision:
                    raise SessionError('session_unavailable')
            if await request.is_disconnected():
                raise SessionError('request_cancelled',409)
            try:
                runtime.authorize(consent=True,disclosure_version=x_disclosure_version,language=x_language)
            except ProviderDenied:
                raise SessionError('speech_unavailable',503) from None
            if not runtime.reserve(x_attempt_id):
                raise SessionError('speech_attempt_used',409)
            job = asyncio.create_task(runtime.adapter.transcribe(validated.wav_bytes,'audio/wav',x_language))
            try:
                while True:
                    done, _ = await asyncio.wait({job}, timeout=0.25)
                    with store.lock:
                        session = store.get(x_session_id,token,touch=False)
                        if session.beneficiary.revision != revision:
                            raise SessionError('session_unavailable')
                    if await request.is_disconnected():
                        raise SessionError('request_cancelled',409)
                    if done:
                        result = await job
                        break
            finally:
                if not job.done():
                    job.cancel()
                # Retrieve failures too when a clear/disconnect wins the race.
                with suppress(asyncio.CancelledError, SpeechFailure):
                    await job
            with store.lock:
                session = store.get(x_session_id,token,touch=False)
                if session.beneficiary.revision!=revision:
                    raise SessionError('session_unavailable')
                envelope = TranscriptEnvelope(request_id=x_attempt_id,session_id=x_session_id,text=result.text,language=result.language)
                session.transcriptions[x_attempt_id]=(fingerprint,envelope)
            return envelope
        except InvalidAudio:
            raise SessionError('invalid_audio',422) from None
        except BudgetDenied:
            raise SessionError('speech_budget_unavailable',503) from None
        except SpeechFailure:
            raise SessionError('speech_unavailable',503) from None
        finally:
            runtime.capacity.release()
