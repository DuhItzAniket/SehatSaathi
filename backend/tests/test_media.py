"""Locally generated silence only; no human audio or cloud calls."""
from io import BytesIO
import shutil
import subprocess
import wave
import pytest
from backend.app.media import InvalidAudio, decoder_available, validate_audio


def synthetic_wav(seconds=0.1):
    output=BytesIO()
    with wave.open(output,'wb') as wav:
        wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000)
        wav.writeframes(b'\0\0'*round(16000*seconds))
    return output.getvalue()


@pytest.mark.parametrize('data,mime',[(b'','audio/wav'),(b'x'*4194305,'audio/webm'),(b'<html>','audio/webm'),(b'RIFFxxxxWAVE','text/html'),(b'not audio','audio/mp4')],ids=['empty','oversize','wrong-signature','unsupported-mime','fake-mp4'])
def test_bad_input_rejected_before_decoder(data,mime):
    with pytest.raises(InvalidAudio):validate_audio(data,mime)


@pytest.mark.skipif(not decoder_available(),reason='FFmpeg and ffprobe required for native media tests')
def test_actual_decode_measures_duration_and_rejects_long_or_truncated_audio():
    result=validate_audio(synthetic_wav(),'audio/wav')
    assert result.seconds==0.1 and result.wav_bytes[:4]==b'RIFF'
    with pytest.raises(InvalidAudio):validate_audio(synthetic_wav(31),'audio/wav')
    with pytest.raises(InvalidAudio):validate_audio(b'RIFFxxxxWAVE','audio/wav')


@pytest.mark.skipif(not decoder_available(),reason='FFmpeg and ffprobe required for native media tests')
@pytest.mark.parametrize('format,codec,mime,extra',[('webm','libopus','audio/webm',[]),('ogg','libopus','audio/ogg',[]),('mp4','aac','audio/mp4',['-movflags','frag_keyframe+empty_moov'])])
def test_browser_container_formats_decode(format,codec,mime,extra):
    encoded=subprocess.run([shutil.which('ffmpeg'),'-v','error','-f','wav','-i','pipe:0','-c:a',codec,*extra,'-f',format,'pipe:1'],input=synthetic_wav(),capture_output=True,check=True,timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).stdout
    assert 0.05<=validate_audio(encoded,mime).seconds<0.3
