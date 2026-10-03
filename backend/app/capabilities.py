from backend.app.contracts import Capabilities
from backend.app.languages import capabilities as language_capabilities

KB_VERSION = 'development-help-v1'


def get_capabilities() -> Capabilities:
    return Capabilities(
        profile='LOCAL_PREVIEW', languages=language_capabilities(), text_enabled=True,
        recording_practice_enabled=True, transcription_enabled=False,
        transcription_provider=None, cloud_disclosure=None, generation_enabled=False,
        clinical_rules_enabled=False, coverage=['app_help', 'official_scheme_navigation'],
        kb_version=KB_VERSION, max_audio_seconds=30, max_audio_bytes=4194304,
        max_text_characters=2000,
    )
