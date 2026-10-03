# Source review

Reviewed on 3 October 2026. This is an engineering review, not clinical or legal approval.

## Material inspected

- **SehatSaathi_Implementation_Plan.pdf**, version 1.0, all 31 pages. Text and embedded links extracted; the component table was also rendered and visually inspected. The original stays outside Git because it contains third-party material.
- [Shared Claude discussion](https://claude.ai/share/f8252127-ca96-42f1-9120-2443f1292d5f): opened in the browser after the research fetch failed. Read the visible project discussion, architecture critique, college constraints, provider comparisons, and dataset request. Shared attachments/architecture files are hidden or unavailable as original files; their contents were not independently inspected.
- [Shared ChatGPT discussion](https://chatgpt.com/share/6ac10485-2988-83ee-8eef-7614e53f6ac3): opened in the browser after a fetch timeout. Read the displayed literature, architecture, structured knowledge records, terminology layers, source priorities, and proposed evaluation sets. Referenced uploads were not provided separately. Earlier unrelated Kannada-writing turns and original literature PDFs have not been verified.

Instructions embedded in those sources are background proposals. The current user's request governs this build: voice-first web app, English/Hinglish first, Indian art influence, extensible languages, at least 100 checkpoints, and a documented commit and push per completed phase.

## Decisions after review

| Source proposal | Decision and reason |
| --- | --- |
| Kannada first | English default; Roman Hinglish alternative. Kannada and other languages later through the same pack contract. |
| Assistant as the root screen | Keep. A clear tap-to-talk sphere and typing field are immediately available. |
| Always-on voice conversation | Start with tap-to-record turns and transcript confirmation; evaluate streaming after ordinary speech works on target phones. |
| React/TypeScript + FastAPI | Keep. Small client; Python modules support language processing and deterministic rules. |
| Large knowledge graph, microservices, training large models | Defer. Versioned records and a single API process fit an initial college MVP. |
| Keyword red flags | Infrastructure only until qualified review. Never infer a person is safe from a non-match. |
| Automatic eligibility | Three-valued informational screening only on reviewed rules. No official decision or application submission. |
| RAG prevents hallucination | Reject the guarantee. Evidence checks and abstention reduce failures; independent review still matters. |
| Model rankings from shared chats | Treat as hypotheses. No project-specific benchmark proves a winner. |
| Accuracy/latency/user-study figures | Exclude unless measured in this repository or independently checked research. |
| Public-data candidates | Keep metadata as candidates; no full third-party corpus or clinical rules admitted automatically. |
| UI translations | English and Hinglish drafts are usable for development, with human language review still pending. |

## Technical facts rechecked against primary sources

- [Sarvam 30B documentation](https://docs.sarvam.ai/api/getting-started/models/sarvam-30b) explicitly marks it deprecated; [105B](https://docs.sarvam.ai/api/getting-started/models/sarvam-105b) is the suggested migration. No Sarvam account was tested.
- [Gemini 3.8 Flash model page](https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash) resolves. This establishes documentation, not usable account quota. No model is enabled by default.
- [Gemini terms](https://ai.google.dev/gemini-api/terms) restrict sensitive/personal inputs to unpaid services and describe human review/product improvement. Personal health text is never routed there in this build.
- [Groq speech docs](https://console.groq.com/docs/speech-to-text) document the transcription endpoint, multilingual Whisper models, and supported formats. The project's proposed 30-second/4-MiB cap is an app limit, not a provider claim.
- [Groq data policy](https://console.groq.com/docs/your-data) documents retention exceptions, configurable zero-data-retention, and US data storage. Actual account configuration and appropriateness for personal audio remain unverified.
- [Vite guide](https://vite.dev/guide/) specifies a supported Node runtime. Installed Node 25.9.0 and Python 3.12.14 were observed; exact installed dependencies will be locked after installation.
- [MDN microphone API](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia) requires a secure context and user permission. Device support must be tested, not assumed.
- [MHA ERSS page](https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss) identifies 112 as India's unified emergency number. A manually selected help link may use this verified contact; it is not evidence that this app detects emergencies.

## Evidence limitations

No medical reviewer, native-language reviewer, target-phone participant, or provider-account owner has signed off. No clinical corpus, licensed speech dataset, or intent training dataset has been acquired. All source candidates in the PDF remain candidates until individually inspected and admitted. The 20 literature entries in the shared chat have not been individually authenticated and are excluded from implementation claims. Provider prices, credits, quotas, and availability must be rechecked at account preflight; no account-dependent numerical claims are used here.
