"""Decode bounded audio in memory, with file/network protocols disabled."""
from dataclasses import dataclass
from io import BytesIO
import json
import shutil
import subprocess
import wave

MAX_AUDIO_BYTES = 4194304
MAX_AUDIO_SECONDS = 30
DEMUXERS = {'audio/webm':'matroska','audio/ogg':'ogg','audio/mp4':'mov','audio/wav':'wav'}


class InvalidAudio(ValueError):
    pass


@dataclass(frozen=True)
class ValidatedAudio:
    wav_bytes: bytes
    seconds: float


def decoder_available() -> bool:
    return bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


def run_media(command: list[str], data: bytes, timeout: int) -> bytes:
    try:
        result = subprocess.run(command,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=timeout,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return result.stdout
    except (OSError, subprocess.SubprocessError):
        raise InvalidAudio('audio_decode_failed') from None


def validate_audio(data: bytes, mime: str) -> ValidatedAudio:
    mime = mime.split(';')[0].strip().lower()
    if not data or len(data) > MAX_AUDIO_BYTES or mime not in DEMUXERS:
        raise InvalidAudio('audio_size_or_type')
    signatures = {
        'audio/webm':data.startswith(bytes.fromhex('1a45dfa3')),
        'audio/ogg':data.startswith(b'OggS'),
        'audio/mp4':len(data)>12 and data[4:8]==b'ftyp',
        'audio/wav':data.startswith(b'RIFF') and data[8:12]==b'WAVE',
    }
    if not signatures[mime] or not decoder_available():
        raise InvalidAudio('audio_format_unavailable')
    source = ['-protocol_whitelist','pipe','-f',DEMUXERS[mime],'-i','pipe:0']
    probe = run_media([shutil.which('ffprobe'),'-v','error','-max_alloc','16777216',*source,'-show_entries','stream=codec_type,channels,sample_rate','-of','json'],data,4)
    try:
        streams = json.loads(probe)['streams'] if len(probe) <= 16384 else []
        if len(streams)!=1 or streams[0]['codec_type']!='audio' or not 1<=int(streams[0]['channels'])<=2 or not 8000<=int(streams[0]['sample_rate'])<=96000:
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        raise InvalidAudio('audio_stream_invalid') from None
    # Decode one second beyond the limit to detect overlong input. Output is capped
    # by time, mono channels and sample rate; duration does not trust container tags.
    pcm = run_media([shutil.which('ffmpeg'),'-v','error','-xerror','-nostdin','-max_alloc','16777216','-threads','1','-filter_threads','1',*source,'-map','0:a:0','-t','31','-ac','1','-ar','16000','-f','s16le','pipe:1'],data,8)
    seconds = len(pcm)/32000
    if not 0.05 <= seconds <= MAX_AUDIO_SECONDS or len(pcm)%2:
        raise InvalidAudio('audio_duration_invalid')
    output = BytesIO()
    with wave.open(output,'wb') as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(pcm)
    return ValidatedAudio(output.getvalue(),seconds)
