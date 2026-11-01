"""Groq transcription adapter. Invoke only after consent, policy and budget gates."""
import asyncio
from dataclasses import dataclass
import json
import httpx
from backend.app.contracts import Language
from backend.app.languages import PACKS

# Experimental provider capability, independent of native-user evaluation status.
GROQ_ASR_HINTS = {"en":"en", "hi-en":None, "hi":"hi", "kn":"kn"}

ENDPOINT = 'https://api.groq.com/openai/v1/audio/transcriptions'
MIME_EXTENSIONS = {'audio/webm':'webm','audio/ogg':'ogg','audio/mp4':'mp4','audio/wav':'wav'}


class SpeechFailure(Exception):
    def __init__(self, code='speech_unavailable'):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str | None = None


class GroqTranscriber:
    def __init__(self, api_key: str, *, transport=None):
        self._key = api_key
        self._transport = transport

    async def transcribe(self, audio: bytes, mime: str, language: Language) -> Transcript:
        mime = mime.split(';')[0].lower()
        if not self._key:
            raise SpeechFailure('speech_unavailable')
        if mime not in MIME_EXTENSIONS or not audio or len(audio) > 4194304 or language not in PACKS:
            raise SpeechFailure('invalid_audio')
        if language not in GROQ_ASR_HINTS:
            raise SpeechFailure('speech_unavailable')
        hint = GROQ_ASR_HINTS[language]
        data = {'model':'whisper-large-v3','response_format':'json','temperature':'0'}
        if hint is not None:
            data['language'] = hint
        # Hinglish is not an ISO-639-1 API code. Leave detection to the multilingual model.
        try:
            async with asyncio.timeout(20):
                async with httpx.AsyncClient(timeout=httpx.Timeout(15,connect=5),follow_redirects=False,trust_env=False,transport=self._transport) as client:
                    async with client.stream('POST',ENDPOINT,headers={'Authorization':'Bearer '+self._key},data=data,files={'file':('recording.'+MIME_EXTENSIONS[mime],audio,mime)}) as response:
                        if response.status_code != 200:
                            raise SpeechFailure('speech_rate_limited' if response.status_code==429 else 'speech_unavailable')
                        body = bytearray()
                        async for chunk in response.aiter_bytes():
                            body.extend(chunk)
                            if len(body) > 16384:
                                raise SpeechFailure('invalid_transcript')
            payload = json.loads(body)
            text = payload.get('text') if isinstance(payload,dict) else None
            if not isinstance(text,str) or not text.strip() or len(text) > 2000:
                raise SpeechFailure('invalid_transcript')
            return Transcript(text.strip())
        except (httpx.HTTPError, TimeoutError):
            raise SpeechFailure('speech_unavailable') from None
        except (ValueError, UnicodeError):
            raise SpeechFailure('invalid_transcript') from None
