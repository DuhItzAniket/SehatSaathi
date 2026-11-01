"""Deployment configuration is separate from code and browser input."""
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
from threading import BoundedSemaphore
from backend.app.budget import BudgetLedger
from backend.app.media import decoder_available
from backend.app.provider_policy import ProviderApproval, ProviderDenied, ProviderPolicy
from backend.app.transcriber import GroqTranscriber

CHARGES = {'groq_requests':1,'groq_audio_seconds':30}
DISCLOSURES = {
    'en':'Your recording will be sent to Groq to turn speech into text. Groq may retain audio and text for reliability or abuse checks for up to 30 days, or longer if legally required. Speech recognition is experimental and may make mistakes. Your recognized question is sent automatically after you finish speaking. Avoid names, identity numbers and private details in this preview.',
    'hi-en':'Aapki recording ko text banane ke liye Groq ko bheja jaayega. Reliability ya abuse ki jaanch ke liye Groq audio aur text ko 30 din tak, ya kanooni zaroorat par zyada samay tak rakh sakta hai. Yeh prayogik suvidha shabd galat pehchan sakti hai. Bolne ke baad pehchana gaya sawal apne aap bheja jaayega. Is preview mein naam, ID number aur private details na bolein.',
    'hi':'आपकी रिकॉर्डिंग को लिखित शब्दों में बदलने के लिए Groq को भेजा जाएगा। सेवा की विश्वसनीयता या दुरुपयोग की जाँच के लिए Groq आवाज़ और लिखित शब्दों को 30 दिन तक, या कानूनी ज़रूरत होने पर अधिक समय तक रख सकता है। यह प्रयोगात्मक सुविधा है और शब्द गलत पहचान सकती है। बोलने के बाद पहचाना गया सवाल अपने आप भेजा जाएगा। इस डेमो में नाम, पहचान संख्या या निजी जानकारी न बोलें।',
    'kn':'ನಿಮ್ಮ ಧ್ವನಿಯನ್ನು ಪಠ್ಯಕ್ಕೆ ಬದಲಿಸಲು ದಾಖಲೆಯನ್ನು Groq ಗೆ ಕಳುಹಿಸಲಾಗುತ್ತದೆ. ಸೇವೆಯ ವಿಶ್ವಾಸಾರ್ಹತೆ ಅಥವಾ ದುರುಪಯೋಗದ ಪರಿಶೀಲನೆಗಾಗಿ Groq ಧ್ವನಿ ಮತ್ತು ಪಠ್ಯವನ್ನು 30 ದಿನಗಳವರೆಗೆ, ಅಥವಾ ಕಾನೂನಿನ ಅಗತ್ಯವಿದ್ದರೆ ಹೆಚ್ಚು ಕಾಲ ಉಳಿಸಬಹುದು. ಇದು ಪ್ರಾಯೋಗಿಕ ಸೌಲಭ್ಯ; ಪದಗಳನ್ನು ತಪ್ಪಾಗಿ ಗುರುತಿಸಬಹುದು. ನೀವು ಮಾತನಾಡಿದ ನಂತರ ಗುರುತಿಸಿದ ಪ್ರಶ್ನೆಯನ್ನು ಸ್ವಯಂಚಾಲಿತವಾಗಿ ಕಳುಹಿಸಲಾಗುತ್ತದೆ. ಈ ಡೆಮೊದಲ್ಲಿ ಹೆಸರು, ಗುರುತಿನ ಸಂಖ್ಯೆ ಅಥವಾ ಖಾಸಗಿ ವಿವರಗಳನ್ನು ಹೇಳಬೇಡಿ.',

}


class SpeechRuntime:
    mode = 'cloud'
    provider = 'Groq'
    languages = ('en', 'hi', 'kn', 'hi-en')
    disclosures = DISCLOSURES

    def __init__(self, policy=None, adapter=None, budget=None, clock=None):
        self.policy = policy or ProviderPolicy()
        self.adapter, self.budget = adapter, budget
        self.clock = clock or (lambda:datetime.now(timezone.utc))
        self.capacity = BoundedSemaphore(2)

    def current_approval(self):
        return self.policy.approval('groq','transcription',self.clock().date())

    def disclosure_version(self):
        return self.current_approval().disclosure_version

    def authorize(self, *, consent, disclosure_version, language):
        if language not in self.languages:
            raise ProviderDenied('speech_language_unavailable')
        return self.policy.authorize_audio(consent=consent, disclosure_version=disclosure_version, today=self.clock().date())

    def reserve(self, attempt_id):
        return self.budget.reserve(attempt_id, CHARGES, self.clock())

    def available(self):
        try:
            approval = self.current_approval()
            return bool(approval.personal_audio_allowed and self.adapter and self.budget
                        and decoder_available() and self.budget.available(CHARGES,self.clock()))
        except ProviderDenied:
            return False

    @classmethod
    def from_environment(cls):
        if os.environ.get('SEHAT_ENABLE_TRANSCRIPTION') != '1':
            return cls()
        engine = os.environ.get('SEHAT_SPEECH_ENGINE', 'groq')
        if engine == 'local-whisper':
            from backend.app.local_transcriber import LocalTranscriber
            try:
                adapter = LocalTranscriber(Path(os.environ['SEHAT_LOCAL_SPEECH_PYTHON']),
                                           Path(os.environ['SEHAT_LOCAL_SPEECH_MODEL']))
                return LocalSpeechRuntime(adapter, ready=adapter.preflight())
            except (OSError, ValueError, KeyError):
                return cls()
        if engine != 'groq':
            return cls()
        try:
            approval_bytes = Path(os.environ['SEHAT_PROVIDER_APPROVAL_FILE']).read_bytes()
            evidence_bytes = Path(os.environ['SEHAT_APPROVAL_EVIDENCE_FILE']).read_bytes()
            if len(approval_bytes)>16384 or len(evidence_bytes)>1048576:
                return cls()
            approval = ProviderApproval.model_validate_json(approval_bytes)
            digest = sha256(evidence_bytes).hexdigest()
            key = os.environ.get('GROQ_API_KEY','')
            if not key or approval.evidence_id != digest:
                return cls()
            policy = ProviderPolicy(approvals=[approval],trusted_evidence=[digest],transcription_enabled=True)
            return cls(policy,GroqTranscriber(key),BudgetLedger(Path(os.environ['SEHAT_BUDGET_FILE'])))
        except (OSError, KeyError, ValueError):
            return cls()


class LocalSpeechRuntime(SpeechRuntime):
    mode = 'local'
    provider = 'Local Whisper'
    languages = ('en',)
    disclosures = {
        'en': 'Your recording will be sent to the computer running SehatSaathi, where speech is turned into text. It is not sent to a cloud speech service. The app does not save the audio. The text stays in this temporary conversation until it is cleared or expires. English speech is experimental and may get words wrong. Your recognized question is sent automatically after you finish speaking. Check the question shown with the answer. Avoid names, identity numbers and private details in this preview.'
    }

    def __init__(self, adapter, *, ready=False):
        super().__init__(adapter=adapter)
        self.ready = ready
        self.capacity = BoundedSemaphore(1)

    def available(self):
        return bool(self.ready and self.adapter and decoder_available())

    def disclosure_version(self):
        return 'local-whisper-en-auto-v2'

    def authorize(self, *, consent, disclosure_version, language):
        if not self.available() or not consent or disclosure_version != self.disclosure_version() or language not in self.languages:
            raise ProviderDenied('audio_consent_required')

    def reserve(self, attempt_id):
        # No cloud charges. Route-level ownership, attempt cache and rate caps still apply.
        return True
