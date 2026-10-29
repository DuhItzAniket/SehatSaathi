"""Hindi text admission and source-bound overlays; no speech or new clinical rule."""
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATHS = {'data/locales/hi.json', 'data/locales/en.json', 'data/locale-drafts/hi.json', 'data/locales/resources/hi.json'}
HI_UNAVAILABLE = 'यह योजना जाँच अभी उपलब्ध नहीं है। सरकारी स्वास्थ्य केंद्र या अस्पताल में JSY के बारे में पूछें।'


def read(root, path):
    return json.loads((root/path).read_text(encoding='utf-8'))


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def load_hindi(root=ROOT):
    try:
        review = read(root, 'data/locales/admissions/hi.json')
        if (review['locale'] != 'hi' or review['stage'] != 'development_text_preview'
                or review['reviewer'] != 'Codex (AI)' or review['method'] != 'ai_meaning_review'
                or any(review[k] is not False for k in ('native_speaker_approval', 'clinical_approval', 'speech_enabled'))
                or set(review['bindings']) != PATHS):
            return None
        date.fromisoformat(review['reviewed_on'])
        for path, expected in review['bindings'].items():
            if digest(read(root, path)) != expected:
                return None
        pack = read(root, 'data/locales/hi.json')
        if pack != read(root, 'data/locale-drafts/hi.json') or pack['speech']['asr']['configured_for_preflight'] or pack['speech']['playback']['mode'] != 'disabled':
            return None
        resource = read(root, 'data/locales/resources/hi.json')
        if resource['locale'] != 'hi' or resource['scheme']['unavailable'] != HI_UNAVAILABLE:
            return None
        return resource, review
    except (OSError, ValueError, KeyError, TypeError):
        return None


def translate_hindi_scheme(packet, root=ROOT):
    admitted = load_hindi(root)
    if not admitted:
        return None
    resource, review = admitted
    try:
        if (digest(packet) != review['scheme_packet_digest']
                or digest(read(root, 'data/schemes/jsy-up-public-review-v1.json')) != review['scheme_review_digest']):
            return None
        result = deepcopy(packet)
        strings = resource['scheme']
        result['messages']['hi'] = {key: strings[f'messages.{key}'] for key in packet['messages']['en']}
        result['limitations']['hi'] = [strings[f'limitations.{i}'] for i in range(len(packet['limitations']['en']))]
        docs = result['documents']
        docs['introductions']['hi'] = strings['documents.introduction']
        docs['limitations']['hi'] = [strings[f'documents.limitations.{i}'] for i in range(len(docs['limitations']['en']))]
        for item in docs['items']:
            for choice in item['choices']:
                choice['labels']['hi'] = strings[f'documents.{item["id"]}.{choice["id"]}.label']
        application = result['application']
        application['limitations']['hi'] = [strings[f'application.limitations.{i}'] for i in range(len(application['limitations']['en']))]
        for step in application['steps']:
            step['titles']['hi'] = strings[f'application.{step["id"]}.title']
            step['texts']['hi'] = strings[f'application.{step["id"]}.text']
        return result
    except (OSError, ValueError, KeyError, TypeError):
        return None
