from backend.app.contracts import Capabilities
from backend.app.languages import capabilities as language_capabilities
from backend.app.emergency_navigation import load_rule
from backend.app.scheme_screening import load_scheme
from backend.app.demo_care import load_care

KB_VERSION = 'development-care-navigation-v4'


def get_capabilities(speech=None) -> Capabilities:
    enabled = bool(speech and speech.available())
    return Capabilities(
        profile='LOCAL_PREVIEW', languages=language_capabilities(), text_enabled=True,
        recording_practice_enabled=True, transcription_enabled=enabled,
        transcription_provider=speech.provider if enabled else None,
        transcription_mode=speech.mode if enabled else None,
        transcription_languages=list(speech.languages) if enabled else [],
        cloud_disclosure=speech.disclosures['en'] if enabled and speech.mode == 'cloud' else None,
        disclosure_version=speech.disclosure_version() if enabled else None,
        transcription_disclosures=speech.disclosures if enabled else {}, generation_enabled=False,
        clinical_rules_enabled=False, coverage=['app_help', 'official_scheme_navigation']
            + (['explicit_emergency_navigation'] if load_rule() else [])
            + (['jsy_up_public_screen_api'] if load_scheme() else [])
            + (['demo_care_navigation', 'requested_adult_information_en_hinglish'] if load_care() else []),
        kb_version=KB_VERSION, max_audio_seconds=30, max_audio_bytes=4194304,
        max_text_characters=2000,
    )
