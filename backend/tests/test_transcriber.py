import asyncio
import httpx
import pytest
from backend.app.transcriber import ENDPOINT, GroqTranscriber, SpeechFailure


def run(adapter,language='en'):
    return asyncio.run(adapter.transcribe(b'synthetic-audio','audio/webm',language))


def test_documented_endpoint_fields_and_hinglish_auto_detection():
    requests=[]
    def handle(request):
        requests.append(request)
        return httpx.Response(200,json={'text':'  Synthetic transcript  '})
    adapter=GroqTranscriber('synthetic-key',transport=httpx.MockTransport(handle))
    assert run(adapter).text=='Synthetic transcript'
    run(adapter,'hi-en')
    assert str(requests[0].url)==ENDPOINT
    assert b'whisper-large-v3' in requests[0].content
    assert b'name="language"' in requests[0].content
    assert b'name="language"' not in requests[1].content
    assert b'hi-en' not in requests[1].content


@pytest.mark.parametrize('status,payload',[(429,{'message':'private sentinel'}),(302,{}),(200,{'text':''}),(200,{'text':'x'*2001}),(200,{'text':12})])
def test_safe_failures(status,payload):
    adapter=GroqTranscriber('synthetic-key',transport=httpx.MockTransport(lambda _:httpx.Response(status,json=payload)))
    with pytest.raises(SpeechFailure) as exc:run(adapter)
    assert 'private sentinel' not in str(exc.value) and 'synthetic-key' not in str(exc.value)


def test_timeout_and_missing_key_do_not_retry():
    calls=[]
    def handle(request):
        calls.append(request)
        raise httpx.ReadTimeout('private provider details')
    transport=httpx.MockTransport(handle)
    with pytest.raises(SpeechFailure):run(GroqTranscriber('synthetic-key',transport=transport))
    assert len(calls)==1
    with pytest.raises(SpeechFailure):run(GroqTranscriber('',transport=transport))
    assert len(calls)==1

@pytest.mark.parametrize('language', ['en','hi','kn'])
def test_explicit_multilingual_hint_and_fixed_provider(language):
    requests=[]
    def handle(request):
        requests.append(request)
        return httpx.Response(200,json={'text':'Synthetic text'})
    run(GroqTranscriber('synthetic-key',transport=httpx.MockTransport(handle)),language)
    assert len(requests)==1 and str(requests[0].url)==ENDPOINT
    assert ('name="language"\r\n\r\n'+language+'\r\n').encode() in requests[0].content
