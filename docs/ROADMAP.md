# 145-phase implementation roadmap

Every completed phase has an evidence record in `docs/phases/`. Dependencies are the default sequence; document any independent work performed around an external gate. Git history and the remote commit are the synchronization authority.

| Phase | Checkpoint | Acceptance | Depends on | Status |
| --- | --- | --- | --- | --- |
| 001 | Review the source plan | Record inspected material, verified claims and limits | — | complete |
| 002 | Set product and architecture | Document journeys, language extension and release boundaries | 001 | complete |
| 003 | Create the checkpoint roadmap | At least 100 unique phases with acceptance criteria and dependencies | 002 | complete |
| 004 | Establish SDLC workflow | Checkpoint tool records verification and verifies every push | 003 | complete |
| 005 | Install the frontend foundation | Lock compatible React/TypeScript/Vite dependencies and typecheck | 004 | complete |
| 006 | Install the backend foundation | Lock FastAPI dependencies and run a liveness smoke test | 005 | complete |
| 007 | Define strict API contracts | Reject extra fields, unsupported locales and invalid turn requests | 006 | complete |
| 008 | Create language packs | English and Hinglish catalogs have identical required keys | 007 | complete |
| 009 | Protect ephemeral sessions | Ownership, inactivity expiry and bounded storage are tested | 008 | complete |
| 010 | Define safe errors | Invalid inputs return localizable codes without echoing private data | 009 | complete |
| 011 | Expose capability status | Only available input, language and coverage modes are advertised | 010 | complete |
| 012 | Build local response cards | Product-help and knowledge-gap responses contain no invented advice | 011 | complete |
| 013 | Connect the text pipeline | Owned, idempotent requests return validated local envelopes | 012 | complete |
| 014 | Build the assistant screen | Root opens the intended mobile-first product surface | 013 | complete |
| 015 | Animate the listening sphere | State controls appearance and measured input can drive feedback | 014 | complete |
| 016 | Wire typed conversations | Send, pending, retry and draft preservation work against the API | 015 | complete |
| 017 | Model transcript review | Speech text must be editable and confirmed before sending | 016 | complete |
| 018 | Record bounded microphone turns | Consent, timeout, byte bounds and track cleanup work | 017 | complete |
| 019 | Add speech playback | Matching local voices, stop and replay work or show unavailability | 018 | complete |
| 020 | Handle cancellation and reset | Old responses and audio cannot reappear after clearing | 019 | complete |
| 021 | Show sources and limitations | Evidence provenance and missing coverage are understandable | 020 | complete |
| 022 | Support accessible interaction | Keyboard, labels, focus and reduced motion are implemented | 021 | complete |
| 023 | Enforce knowledge admission | Unreviewed, stale and restricted evidence is excluded | 022 | complete |
| 024 | Evaluate scheme rules | Three-valued logic handles unknowns, types and unit mismatches | 023 | complete |
| 025 | Isolate beneficiary context | Changing the person clears their slots and pending questions | 024 | complete |
| 026 | Run reviewed safety policies | Synthetic tests prove priority and disabled real rules stay disabled | 025 | complete |
| 027 | Retrieve scoped evidence | Filter before ranking; fuse ranks without confidence claims | 026 | complete |
| 028 | Enforce provider routing policy | Personal text cannot reach a free generator | 027 | complete |
| 029 | Persist provider budgets | Atomic reservations and restarts cannot reset caps silently | 028 | complete |
| 030 | Implement speech provider adapter | Documented endpoint, timeout and safe provider failures are tested with mocks | 029 | complete |
| 031 | Validate uploaded audio | Reject malformed, empty, oversized and unsupported media before forwarding | 030 | complete |
| 032 | Expose gated transcription | Consent, ownership, budget and approval evidence precede ASR | 031 | complete |
| 033 | Synchronize API types | Generated client contracts match current OpenAPI | 032 | complete |
| 034 | Handle connectivity and cache boundaries | Offline UI preserves drafts and never caches API content | 033 | complete |
| 035 | Add official help links | Verified source metadata and explicit manual emergency help are visible | 034 | complete |
| 036 | Test the integrated local journey | Synthetic regression suite covers UI/API success and failure paths | 035 | complete |
| 037 | Test privacy and isolation | Cross-session access, payload limits and secret/log boundaries are checked | 036 | complete |
| 038 | Review mobile UI in browser | Inspect 360px and desktop interactions with actual rendered UI | 037 | complete |
| 039 | Automate verification in CI | Clean checkout can install locked dependencies and run checks | 038 | complete |
| 040 | Package the one-origin app | Production build and container recipe serve API and client separately | 039 | complete |
| 041 | Write operating runbooks | Setup, content admission, provider preflight and rollback are executable instructions | 040 | complete |
| 042 | Publish first-build evidence | Record actual results, limitations, commit history and next checkpoint | 041 | complete |
| 043 | Create source acquisition inventory | Every PDF candidate has intended use and an unresolved-field list | 042 | complete |
| 044 | Check source reuse policies | Store exact applicable terms for each selected document | 043 | complete |
| 045 | Acquire first permitted scheme document | Record actual checksum, date, size and access method | 044 | complete |
| 046 | Inspect scheme extraction | Compare tables, exceptions and footnotes with the original | 045 | complete |
| 047 | Draft first scheme record | All proposed fields map to source sections; unknowns remain null | 046 | complete |
| 048 | Review first scheme record | AI source review records supported fields, corrections, currentness limits and exact draft digest; unresolved claims stay explicit | 047 | complete |
| 049 | Acquire first permitted health document | Store provenance and permitted-use evidence | 048 | complete |
| 050 | Inspect health extraction | Confirm reading order and medically significant qualifiers | 049 | complete |
| 051 | Draft English health cards | Plain-language drafts have complete claim-to-source mapping | 050 | complete |
| 052 | Review English health card sources | Document AI source and wording review of each scoped card version with exact digests and unresolved limits; do not claim human clinical qualification | 051 | complete |
| 053 | Draft Hinglish cards | Preserve medical meaning and critical values in Roman text | 052 | complete |
| 054 | Review Hinglish card meaning | Record AI translation review against the exact English version and source scope; preserve qualifiers and disclose missing audience validation | 053 | complete |
| 055 | Review English interface text | Record AI review of English speak, stop, edit, send and clear controls with browser evidence and explicit audience-validation limits | 054 | complete |
| 056 | Review Hinglish interface text | Record AI Hinglish wording and meaning review against English controls, with browser evidence and explicit native-audience validation limits | 055 | complete |
| 057 | Prepare emergency source packet | Actual official guidance and uncertainty cases are assembled | 056 | complete |
| 058 | Review emergency policy | Record AI review of assertion, negation, time, person and ambiguity policy against exact sources, preserving unresolved limits and disabled runtime admission | 057 | complete |
| 059 | Write synthetic safety regression cases | Freeze AI-authored positive, negative, historical and mixed-language cases with manual annotations and policy-version bindings; test structured decisions without claiming language or clinical accuracy | 058 | complete |
| 060 | Admit first emergency navigation ruleset | Source-bound AI review and raw-text cases pass for explicit English/Hinglish contact requests; manual action opens contact options; clinical assessment stays disabled | 059 | complete |
| 061 | Admit first scheme rule | Complete rule AST, field evidence and boundary tests are approved | 060 | complete |
| 062 | Add scheme clarification flow | Only relevant missing attributes are requested one at a time | 061 | complete |
| 063 | Add supported document checklists | Every item and allowed alternative has source evidence | 062 | complete |
| 064 | Add supported application steps | Official channels and steps have provenance without submission claims | 063 | complete |
| 065 | Build intent data collection pack | Twelve intents, negative examples and authorship fields are defined | 064 | complete |
| 066 | Collect English intent examples | Human-authored utterances preserve family/speaker group identities | 065 | pending |
| 067 | Collect Hinglish intent examples | Real mixed phrasing is authored and independently checked | 066 | pending |
| 068 | Freeze development and test splits | Related paraphrases cannot cross the split boundary | 067 | pending |
| 069 | Train intent baseline | Fit TF-IDF on training only and compare keyword baseline | 068 | pending |
| 070 | Report intent evaluation | Per-language confusion matrices and sample counts are measured | 069 | pending |
| 071 | Complete ASR account preflight | Actual account model, quota, retention and billing evidence exists | 070 | pending |
| 072 | Review personal-audio processing | Document provider terms, consent text and processing decision | 071 | pending |
| 073 | Enable the permitted speech route | Real synthetic English recording passes end-to-end | 072 | pending |
| 074 | Test Hinglish transcription | Measure mixed-language and critical-word errors on consented examples | 073 | pending |
| 075 | Test microphone-denied phones | Real device fallback remains usable and understandable | 074 | pending |
| 076 | Test device recording formats | Android and second-browser encodings are accepted or rejected clearly | 075 | pending |
| 077 | Review English voice output | Native listeners verify selected voice on target phones | 076 | pending |
| 078 | Review Hinglish voice output | Native Hindi speech strings and pronunciation are approved | 077 | pending |
| 079 | Choose a general-demo generator | Compare current documented models only after account smoke tests | 078 | complete |
| 080 | Implement public-topic generation | Provider receives permitted canonical topic and admitted public evidence | 079 | pending |
| 081 | Validate generated references | Invented source IDs or links never reach the UI | 080 | complete |
| 082 | Validate critical generated fields | Changed numbers, dates, schemes and units are rejected | 081 | complete |
| 083 | Evaluate evidence entailment | Independent reviewer checks each claim against actual evidence | 082 | pending |
| 084 | Evaluate adversarial prompts | User and document instructions cannot override routing or source scope | 083 | pending |
| 085 | Test provider timeouts and quota limits | Local continuation works without silent provider switching | 084 | pending |
| 086 | Measure voice latency | Record stage-wise p50/p95 and cold/warm behavior | 085 | complete |
| 087 | Verify budget persistence on host | Restart, retry and concurrency cannot bypass global caps | 086 | complete |
| 088 | Resolve approved embedding revision | Record real model revision, license and compatible dimensions | 087 | pending |
| 089 | Build permitted hybrid index | Checksum each admitted artifact and record chunker/retriever versions | 088 | pending |
| 090 | Compare retrieval baselines | Measure answerable/unanswerable recall and abstention by language | 089 | pending |
| 091 | Tune retrieval adequacy | Use development data only; document selected thresholds | 090 | pending |
| 092 | Run frozen retrieval evaluation | Report wrong-source, stale-source and language failures honestly | 091 | pending |
| 093 | Measure accessibility on target devices | Keyboard, screen reader, 200% zoom and contrast are checked | 092 | pending |
| 094 | Measure poor-network behavior | Slow/offline interruptions retain safe input and expose limits | 093 | complete |
| 095 | Measure shared-device privacy | Reset, idle expiry and browser back/reopen reveal no prior conversation | 094 | complete |
| 096 | Prepare usability protocol | Consent, synthetic tasks, stopping rules and sample plan are documented | 095 | complete |
| 097 | Recruit pilot reviewers | Real consent and language coverage exist without storing health narratives | 096 | pending |
| 098 | Run supervised usability sessions | Record observed task completion and misunderstandings with sample size | 097 | pending |
| 099 | Improve observed usability issues | Changes map to actual study findings and are retested | 098 | pending |
| 100 | Prepare private deployment account | Selected host access and no-cost limits are verified | 099 | pending |
| 101 | Deploy a private demonstration | HTTPS origin, secrets and exact code/KB versions are recorded | 100 | pending |
| 102 | Check hosted microphone and audio | Actual HTTPS recording and playback work on declared phones | 101 | pending |
| 103 | Verify host restart and cold start | Local fallbacks and budgets remain correct after restart | 102 | pending |
| 104 | Exercise rollback | Restore a compatible prior code and knowledge version | 103 | pending |
| 105 | Audit shipped dependencies and secrets | Reproducible locks and a clean client/source secret scan are recorded | 104 | complete |
| 106 | Review release coverage | Only individually admitted topics, schemes and languages are advertised | 105 | complete |
| 107 | Run independent final evaluation | Frozen suites run once and failures stay visible in the report | 106 | pending |
| 108 | Prepare college demonstration script | Demonstrate real successes, uncertainty and provider-unavailable behavior | 107 | complete |
| 109 | Write release notes | Separate measured behavior, mocked tests, disabled capabilities and unresolved risks | 108 | complete |
| 110 | Approve the pilot release | Human content, privacy, language and operations sign-offs exist | 109 | pending |
| 111 | Document language extension kit | A new pack can be registered without changing core business rules | 110 | complete |
| 112 | Choose the next language with users | Record the user-directed language order, separate region and language policies, implementation checkpoints and actual evidence gaps | 111 | complete |
| 113 | Draft Kannada interface pack | Complete catalog exists with explicit draft status | 112 | complete |
| 114 | Review Kannada language resources | AI self-review records UI and preview-answer meaning, inactive aliases and canonical mappings; native review and activation remain pending | 113 | complete |
| 115 | Review Kannada health and scheme translations | AI meaning review binds inactive health and scheme translations to exact evidence and critical fields; qualified approval and activation remain pending | 114 | complete |
| 116 | Evaluate Kannada speech options | Measure ASR and TTS on actual phones before declaring support | 115 | pending |
| 117 | Run cross-language regression | English, Hinglish and Kannada text flows preserve canonical facts, person boundaries and unavailable capabilities; speech remains pending | 116 | complete |
| 118 | Plan content maintenance ownership | Named owners, refresh cadence and withdrawal process are assigned | 117 | pending |
| 119 | Rehearse contributor handover | A second contributor reproduces setup and resumes a checkpoint | 118 | pending |
| 120 | Archive final release evidence | Commit final measured report, handover and next-release backlog | 119 | pending |
| 121 | Add an optional local speech worker | Pinned local model, bounded isolated worker and synthetic speech/silence checks are reproducible | 031, 111 | complete |
| 122 | Connect local speech to the assistant | Explicit mode, language capability, consent and transcript review work without cloud fallback | 121, 032, 033 | complete |
| 123 | Build regional language suggestion policy | Only enabled locales are suggested; explicit preference survives region changes; Hindi and Hinglish remain distinct | 112 | complete |
| 124 | Add quick language choices below the sphere | Accessible native labels, selected state and all-languages control pass phone, keyboard and enlarged-text checks | 123 | complete |
| 125 | Add manual browsing-region selection | Skip/change region work without setting scheme facts or changing the active language | 124 | complete |
| 126 | Remember an explicit language choice | Opt-in locale storage, forget action and invalid/unavailable storage cases work without persisting conversation data | 125 | complete |
| 127 | Offer optional device location | User-triggered location with documented geocoding, confirmation, coordinate disposal and denial/offline fallback is verified | 125 | complete |
| 128 | Select scheme coverage by relevant location | Confirmed scheme location selects only admitted packets; browsing region cannot alter eligibility facts | 125, 061 | complete |
| 129 | Draft Hindi in Devanagari | Complete inactive Hindi UI/help pack has baseline bindings and disabled unmeasured speech | 112 | complete |
| 130 | Integrate a bounded Hindi text preview | Hindi has honest review records, supported-flow contracts and browser regression separate from Hinglish | 129, 124 | complete |
| 131 | Draft Tamil and Telugu text packs | Both complete inactive packs have per-language baseline bindings and explicit authorship | 113 | pending |
| 132 | Draft Marathi and Bengali text packs | Both complete inactive packs have per-language baseline bindings and explicit authorship | 131 | pending |
| 133 | Draft Gujarati Malayalam and Punjabi text packs | All three complete inactive packs have per-language baseline bindings and declared scripts | 132 | pending |
| 134 | Draft Odia Assamese and Maithili text packs | All three complete inactive packs have per-language baseline bindings and explicit authorship | 133 | pending |
| 135 | Integrate additional text languages by capability | Each activated locale has reviewed supported flows and per-language regression; inactive capabilities remain excluded | 130, 131, 132, 133, 134, 117 | pending |
| 136 | Evaluate speech for additional languages | Actual language and device evidence supports each advertised ASR/TTS mode; unmeasured modes remain disabled | 135, 116 | pending |
| 137 | Stop voice capture after a quiet pause | After sustained audio activity, 3.5 seconds of quiet stops capture; initial silence, cancellation, manual stop and explicit transcript confirmation remain correct | 086, 109 | complete |
| 138 | Prepare the team presentation handout | A rendered and checked Word document explains the current demo, roles, exact steps, architecture and fallback answers for 2 November | 108, 137 | complete |
| 139 | Send spoken questions automatically and promote Hindi | Hindi replaces Hinglish in quick choices; Hinglish stays in the menu; consented speech submits once after the quiet pause with cancellation and editable failure recovery | 130, 137 | complete |
| 140 | Prepare multilingual cloud speech for the laptop demo | Explicit Groq mode supports English, Hindi and Kannada with localized disclosure, bounded requests, provider tests and an updated team handout; unmeasured accuracy and any deferred language remain explicit | 079, 139 | complete |
| 141 | Add cancellable local spoken replies | English, Hindi and Kannada replies can play locally with completion signals, cancellation and error handling; playback does not contact a cloud TTS provider | 140 | complete |
| 142 | Make voice conversations work across follow-up steps | Opted-in voice mode speaks responses then listens; follow-up choices and hospital places have context and confirmation; stop, silence, errors and page departure end the loop | 141 | complete |
| 143 | Build the local-AI voice assistant | PC server runs language-routed ASR, navigation intents, red-flag safety, cited-knowledge retrieval and a local LLM with streamed natural TTS in en/hi/kn/ta/te; the Android app supports live voice, the SeSha wake word and reply-language follow; measured component and end-to-end evaluation is reported | 142 | complete |
| 144 | Polish safety, voice commands, speed and localisation for the demo | Red-flag detection and Tamil voice commands improve on fresh synthetic dev sets without everyday false alarms; Dravidian language-ID uses one shared encoder pass; the first spoken chunk starts at a clause break; scheme/health titles, summaries and headings are shown in hi/kn/ta/te with an AI-translation note; final evaluation, rehearsal and latency are re-measured | 143 | complete |
| 145 | Make the SeSha wake word reliable | Short wake-word bursts reach the PC; a primed Whisper keyword-spotting pass with prompt-echo rejection finds the wake word and cuts the question audio; detection improves on a varied synthetic wake set without false wake-ups | 144 | complete |
