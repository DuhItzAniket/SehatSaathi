from uuid import uuid4
import pytest
from pydantic import ValidationError
from backend.app.contracts import TurnRequest


def request(**changes):
    return dict(request_id=str(uuid4()), turn_id=str(uuid4()), session_id='s'*24,
                text='How does this work?', **changes)


@pytest.mark.parametrize('field,value', [('response_language', 'ta'), ('text', ' '), ('text', 'a'*2001), ('extra', 1), ('request_id', 'wrong')])
def test_rejects_invalid_boundary(field, value):
    payload = request()
    payload[field] = value
    with pytest.raises(ValidationError):
        TurnRequest.model_validate(payload)


def test_requires_voice_confirmation():
    with pytest.raises(ValidationError):
        TurnRequest.model_validate(request(input_mode='voice', transcript_confirmed=False))


def test_keeps_raw_input():
    payload = request()
    payload['text'] = '  mujhe 3.5 din se fever hai  '
    assert TurnRequest.model_validate(payload).text == payload['text']

def test_auto_send_consent_is_distinct_from_reviewing_words():
    turn = TurnRequest.model_validate(request(input_mode='voice', transcript_confirmed=False, auto_send_consented=True))
    assert turn.transcript_confirmed is False and turn.auto_send_consented is True
