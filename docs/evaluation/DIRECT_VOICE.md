# Direct voice questions — 2 November 2026

The user explicitly requested automatic execution instead of a transcript followed by Send. The consent panel explains the change before recording. The turn contract records `auto_send_consented=true` and `transcript_confirmed=false`; it does not pretend the user reviewed the words. Manual corrections use the original reviewed path.

After sustained sound and 3.5 seconds of quiet, capture stops, transcription runs and one question is submitted. Manual Stop also submits. Initial silence alone does not submit; the 30-second cap remains. Late transcripts after reset are ignored, duplicate recorder completion is ignored, and failed requests retain editable text. Corrected text creates a new turn; retrying the same text reuses its identity even when switching from automatic to manual send. Clear aborts and removes the temporary conversation. The visible question is what the system heard, not a claim of accurate recognition.

Hindi, English and Kannada appear in the quick choices. Hinglish remains available only in All languages, including when selected. Region still arranges suggestions without changing language preference.

Verification: 192 frontend tests and 23 targeted contract/speech-route tests passed; production build passed. Full verification and actual synthetic browser result are recorded in phase 139. No participant audio is used. Existing historical phase 137 evidence describes the earlier manual-confirmation version.

A hospital request produces the hospital-search action directly in its answer. Opening external Google Maps still requires choosing that action; the app does not silently transmit a location or open a popup after transcription. Arbitrary diagnoses and prescriptions remain outside the demo.
