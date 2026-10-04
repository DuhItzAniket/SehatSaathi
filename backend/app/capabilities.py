from backend.app.contracts import Capabilities
from backend.app.languages import capabilities as language_capabilities

KB_VERSION = 'development-help-v1'


def get_capabilities(speech=None) -> Capabilities:
    from backend.app.speech_runtime import DISCLOSURES
    enabled = bool(speech and speech.available())
    return Capabilities(
        profile='LOCAL_PREVIEW', languages=language_capabilities(), text_enabled=True,
        recording_practice_enabled=True, transcription_enabled=enabled,
        transcription_provider="Groq" if enabled else None, cloud_disclosure=DISCLOSURES["en"] if enabled else None,
        disclosure_version=speech.current_approval().disclosure_version if enabled else None,
        transcription_disclosures=DISCLOSURES if enabled else {}, generation_enabled=False,
        clinical_rules_enabled=False, coverage=['app_help', 'official_scheme_navigation'],
        kb_version=KB_VERSION, max_audio_seconds=30, max_audio_bytes=4194304,
        max_text_characters=2000,
    )
