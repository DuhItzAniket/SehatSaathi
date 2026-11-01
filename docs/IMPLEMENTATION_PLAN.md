# SehatSaathi implementation plan

Version 2.0 · 3 October 2026 · English/Hinglish first

29 October demo amendment: the user requested completion for a laptop presentation. Prioritize the working local assistant, Hindi text integration, recovery/privacy checks and release rehearsal. Retain the 136 durable checkpoints; missing real-device, participant and account evidence remains pending. No cloud deployment is needed to demonstrate this laptop build. Phase 130 admits Hindi text with explicit AI meaning review and the same canonical source/rule boundaries; Hindi speech remains disabled.

## 1. Product decision

Open directly into a calm, useful assistant. The user should understand three actions without exploring a menu: choose a language, tap the sphere to speak, or type. The first screen must not require an account, location, or medical vocabulary. Keep a clearly labelled help action available even when the assistant is unavailable.

The product is an information and navigation companion. It can explain reviewed public information and official scheme steps. It cannot diagnose, prescribe, promise eligibility, or claim to submit applications. The first engineering release is explicitly a development preview. Real health/scheme coverage, automatic urgent routing, cloud voice, and generative answers become available only as their evidence and tests exist.

### What changes from the supplied plan

1. English is the initial language; Hinglish uses simple Roman Hindi mixed with English. UI language, input language evidence, and speech language are separate fields.
2. The listening sphere is the main control. Its animation follows actual input/output state. A microphone glyph and text explain what tapping does; animation never carries meaning alone.
3. First build a coherent vertical slice from typing through the API to a truthful response, with cancellation and reset. Add the rest behind the same contracts.
4. Begin with local product-help cards and official source links. Do not manufacture medical advice to fill an attractive demo.
5. Do not enable a cloud LLM for personal health narratives. General demo generation must receive curated public topics/evidence through a separate gated path.
6. Build plain lexical retrieval before installing an embedding model. Add E5/FAISS only when admitted content and measured retrieval failures justify it.
7. Use the existing private GitHub repository and numbered checkpoint records. A completed checkpoint means an actual change, its verification, a documentation entry, a commit, and a verified push.

## 2. Core journeys

### Speak

Tap the sphere → brief explanation of the configured speech service → user permission → recording with timer and stop control → upload if the approved service is available → editable recognised words → Send → short response → optional Listen/Stop.

Record no more than 30 seconds and 4 MiB. Stop microphone tracks on stop, reset, error, leaving the page, and unmount. A local microphone practice mode may display input level and let the user hear their recording; label it clearly and never invent its transcript. If transcription is not configured, explain this before asking for a microphone and offer typing.

Use a staged turn-based pipeline initially. Full duplex/streaming voice requires interruption handling, early safety checks, separate latency measurements, and more provider cost control; it is a later milestone. The sphere can still feel responsive by reflecting the microphone's measured volume.

### Type

Select English or Hinglish → enter a short question → Send → one concise answer or one follow-up. Keep the current draft in memory during a network failure. Offer retry without duplicating a turn. Never clear the user's draft until the request succeeds. No personal question goes into the URL.

### Understand an answer

Show the answer first, then optional source details and supported steps. Distinguish app instructions, source links, reviewed information, missing evidence, and errors. Never show an empty source badge that implies verification. A result may be limited without being a technical failure.

### Start again

Clear cancels playback/recording/requests, clears visible conversation, and invalidates session context. A late reply from an old request must not reappear. Expiry and account-free ownership are enforced on the server. Changing the person clears all person-bound attributes.

## 3. Visual and accessibility direction

- Warm ivory surface, deep indigo text and sphere, terracotta accents. Original sparse Indian block-print art appears as a small border, with source/prompt provenance documented.
- A large soft sphere is interactive, keyboard reachable, labelled, and visually distinct in ready, listening, working, and speaking states. Reduced-motion mode removes breathing/spinning effects.
- Single-column mobile layout; bounded desktop workspace rather than a marketing landing page. Keep typing close to the sphere and use everyday labels.
- At least 48-pixel primary touch targets, 16-pixel body text, visible focus, sufficient contrast, semantic forms, status announcements, and no colour-only warnings.
- Test 360-pixel width, narrow landscape, 200% text/zoom, keyboard navigation, screen-reader announcements, and network errors. A polished desktop screenshot is not mobile acceptance.
- No sound starts automatically. Expose stop playback. Only locally available matching voices are used by default; unavailable language audio remains visibly unavailable.

## 4. Architecture

```mermaid
flowchart TD
    UI[React assistant and language pack] -->|confirmed typed text| API[FastAPI boundary]
    UI -->|approved audio route| ASR[Bounded transcriber adapter]
    ASR --> REVIEW[Transcript review]
    REVIEW --> API
    API --> OWN[Session ownership, rate limits, idempotency]
    OWN --> NORM[Preserved raw text plus safe normalization]
    NORM --> SAFE[Reviewed safety rules or explicit unavailable status]
    SAFE --> DIALOGUE[Intent, beneficiary and required fields]
    DIALOGUE --> SCHEME[Deterministic three-valued screening]
    DIALOGUE --> RETRIEVE[Admitted evidence only]
    SCHEME --> COMPOSE[Local cards and supported structured fields]
    RETRIEVE --> COMPOSE
    RETRIEVE -->|public synthetic mode only| GENERATE[Gated provider adapter]
    GENERATE --> VALIDATE[Schema, references, numeric and scope checks]
    VALIDATE --> COMPOSE
    COMPOSE --> UI
    UI -->|user gesture| TTS[Available matching local speech voice]
```

### Components and rationale

| Component | Initial implementation | Extension |
| --- | --- | --- |
| Client | React, TypeScript, Vite, plain CSS | PWA shell and tested language packs |
| API | FastAPI, strict Pydantic schemas | Same API for future streaming transport |
| Sessions | Random bearer ownership token, memory only, bounded TTL | Shared ephemeral store only when multiple workers are needed |
| Knowledge | Versioned JSON; source and review manifests | SQLite relations, immutable search index |
| Scheme logic | Validated AST, typed units, true/false/unknown | New reviewed rules without changing evaluator code |
| Language | Registry and pack resources | Text, aliases, ASR hints, TTS, tests and independent review per language |
| Retrieval | Scope-filtered lexical baseline and rank fusion interface | Pinned E5 revision, BM25/FAISS comparison |
| Speech | MediaRecorder + provider interface; local practice | Optional local CPU worker; Groq after account/privacy preflight; no silent fallback |
| Responses | Product-help cards and explicit insufficient-evidence answers | Reviewed health/scheme cards; bounded public-demo generation |
| Budgets | SQLite aggregate reservation ledger, disabled by default | Persistent volume or manual re-arming after ephemeral-host restart |
| Delivery | GitHub, locks, CI, one-origin container | Private demonstration deployment followed by evaluated pilot |

A browser bearer token stays only in memory and is never a query parameter. Same-origin calls, a restrictive CORS policy, request size limits, no raw access logs, and no query/body logging reduce exposure. Reopening the page starts a new session. There is no permanent personal profile.

Phase 126 amendment, 14 October 2026: an explicit Remember action may save one enabled locale code in this browser. A separate Forget removes it. Current language changes alone do not overwrite the saved choice, and conversation clearing keeps it. No conversation, token, audio, area or scheme facts are stored with the preference. English remains the fallback for missing, unavailable or invalid saved choices. See [the reviewed storage scope](privacy/LANGUAGE_PREFERENCE.md).

## 5. Language pack contract

Each pack has a stable locale key, readable label, text direction, UI catalogue, response templates, native speech strings, candidate input languages, and separate review states for UI, medical content, aliases and voices. Hinglish is a product locale (`hi-en`), not an ASR model-language identifier. It is never blindly passed to an API expecting ISO 639-1 codes. HTML uses a valid script/language tag where appropriate.

Adding Kannada or another language requires: a complete UI catalogue; reviewed aliases preserving negation and units; approved answer-card translations; a speech capability check; native listeners; and the same regression suite in that language. Hidden/planned packs do not appear as supported options. Changing a pack never changes clinical numbers or scheme rules.

## 6. Content and safety

Admission requires exact source URL, publisher, version, retrieval date, checksum where a file exists, permitted use, jurisdiction, effective dates, reviewed fields, and reviewer evidence. Missing permissions keep a record out of distributable content. A source landing page is not proof of every linked PDF. Clinical approval cannot be replaced by an AI-written reviewer name.

Health cards and urgent rules start empty. Provide verified general emergency contact information through a user-selected help action, independently of automatic classification. The app must say it cannot assess an emergency until its detector has a qualified signed-off ruleset and test suite. False negatives and negation/code-mixing remain explicit risks.

Scheme screening uses all/any/not/eq/in/gte/lte operations with typed values and units. Unknown stays unknown. Source conflicts, wrong jurisdiction, expired rules, and missing reviewed fields disable the affected capability. Ask one necessary question at a time. Do not ask for Aadhaar, bank details, documents, phone numbers, or a universal profile.

Generation is optional. Free general-information mode cannot transmit raw personal narratives, even after simple redaction. Any permitted generated draft needs allowed citations, exact structured critical values, a length limit, and scope checks before display or speech. Automated checks are not semantic or clinical proof. Failure returns a local card or an explicit knowledge gap.

## 7. Build sequence and checkpoints

The detailed **136-phase roadmap** is in [ROADMAP.md](ROADMAP.md). Phase IDs are durable checkpoints, not equal-sized days or a promise of 120 trivial commits. Order follows dependencies; independent engineering can continue around an external gate. Never mark a human review or provider experiment complete without evidence.

1. **001–004:** source review, revised design, roadmap, SDLC tooling.
2. **005–013:** reproducible client/server foundations, strict contracts, languages, sessions, safe local conversation.
3. **014–022:** mobile interface, sphere, typed/voice states, playback, cancellation, sources and accessibility.
4. **023–035:** knowledge admission, rules, retrieval, provider privacy/cost boundaries, transcription route, contract synchronization and offline handling.
5. **036–042:** integrated regression tests, browser verification, CI, packaging, operations and actual evidence report.
6. **043–070:** source and dataset acquisition, independent language/content review, first admitted health and scheme records, trained intent/retrieval experiments.
7. **071–090:** actual provider preflight, measured speech and generation, failure/adversarial evaluation, cost and privacy review.
8. **091–110:** target-device/usability testing, private deployment, release gates and college demo.
9. **111–120:** language expansion process, Kannada candidate pack, reviewed extension tests, final handover and maintenance.

## 8. Definition of a completed phase

The phase document records the requirement, change, affected files (also visible in Git), actual command/manual check and result, limitations, next action and rollback. Tests distinguish synthetic fixtures from live-provider or human evaluation. Each commit has a plain sentence describing the change, includes its phase document and ledger update, and is pushed before proceeding. A failed push is recorded as unsynchronized work, never as completed remote delivery. No empty commits to reach a count.

## 9. Release gates and unresolved inputs

| Gate | Evidence needed | Current default |
| --- | --- | --- |
| Real health answers | Licensed/admitted source + qualified card review | Disabled |
| Automatic urgent routing | Reviewed rules, uncertainty policy, critical suite | Disabled; explicit contact help remains available |
| Real eligibility screening | Source comparison, current rule, unit/boundary tests | Disabled |
| Personal cloud audio | Account/retention/terms review and disclosure | Disabled |
| Public demo generation | Account preflight, public-only routing, validated output and caps | Disabled |
| English/Hinglish release | Native audience copy review and device tests | Development drafts |
| Additional languages | Complete pack and per-language release evidence | Planned |
| Public rural pilot | Content, privacy, device, usability and operational sign-off | Not released |

These are prerequisites to claiming the corresponding capability works, not reasons to stop independent implementation. No paid billing, auto-recharge, account signup, public medical launch, or official application submission is implied by the build.

## 10. Evaluation and operations

Automated tests cover ownership/expiry, idempotency, request bounds, unknown eligibility, unit mismatch, beneficiary reset, evidence currency, synthetic safety routing, denied provider transmission, budget restart, recorder cleanup, stale responses, and locale completeness. Browser tests cover the actual root journey and mobile geometry. Provider results require real synthetic requests; speech quality requires consented recordings and critical word/number analysis. Human usability outcomes remain blank until measured.

Do not publish aggregate accuracy without the dataset, sample count, split policy and per-language breakdown. A passing synthetic suite verifies code behavior only. Maintain an incident/rollback runbook and preserve compatible code, knowledge version and configuration together. Store no personal prompts, audio, transcripts or session replay in analytics. At handoff, state what works, what is mocked, what is disabled, and the next unblocked phase.

## Independent extension, 4 October 2026

The user confirmed that no independent content reviewers are available and asked to continue independent features. Phases 121–122 add optional local English speech around those gates. Existing IDs and incomplete reviews are preserved. The original 120 checkpoints remain; the roadmap now has 122. This adds experimental server-local transcription without claiming Hinglish speech accuracy, medical readiness or cloud approval.

## Phase 048 review revision, 4 October 2026

The user's later instruction replaces the independent-human-review requirement for the JSY source review with a documented AI source review. Codex records its own identity, method, field decisions, source conflicts, source currency limits and exact content digest. The result does not claim independence or clinical qualification. This revision takes precedence over the earlier independent-review wording for phase 048. It does not mark later human studies or implementation phases complete. The requested stopping point is immediately after committing and pushing phase 048, pending the user's approval to continue.

## Resumption, 9 October 2026

The user approved proceeding from phase 049. The earlier stop after phase 048 is satisfied. Health-source work starts with scoped government-authored prevention and health-worker navigation text in the 2025 STOP Diarrhoea guidance. The parent immunisation FAQ remains held for unresolved rights. Each later source/card checkpoint keeps its own evidence and commit.

## Scoped card review revision, 9 October 2026

The user's instruction to act as the reviewer applies to the narrow general hygiene/navigation cards as well as the earlier scheme draft. Phase 052 records an AI source and wording review; phase 054 will record an AI translation review. Original human-review criteria remain in the requirement-change history. These checkpoints cannot be described as qualified clinical review or native-user validation, and they do not activate clinical answers or mark human studies complete. The production admission policy remains unchanged.

## Interface review revision, 9 October 2026

Phases 055–056 use the user's requested AI self-review for interface wording and observed browser behavior. Preserve their original target-user/native-reader criteria in the requirement history. These reviews may fix unclear controls and record engineering evidence, but do not measure audience comprehension or complete participant studies. Language packs retain draft status until release evidence exists.

## Emergency policy review revision, 10 October 2026

Phase 058 uses the user's requested AI self-review, recorded against exact packet/policy versions. This replaces that checkpoint's qualified-reviewer requirement without claiming clinical qualification or independent review. Emergency detection, source permissions/currentness, admission and real language evaluation remain separate work. Phase 059 synthetic engineering cases must never be reported as clinical or participant validation.

## First ruleset scope, 10 October 2026

Phase 060 admits explicit emergency-contact requests in English/Hinglish, with source-bound AI review, raw-text regression cases and a manual contact action. See [the admission record](sources/emergency/NAVIGATION_ADMISSION.md). This is an implementation scope decision within the user's continued-build instruction, not a user waiver of clinical evidence. The original clinical symptom-assessment admission remains pending: source scope/currentness, a text interpretation layer and clinical detection evidence are still required. The phase ledger preserves the previous criterion. `clinical_rules_enabled` stays false; capabilities advertise only the narrower `explicit_emergency_navigation` route.

## First scheme rule, 10 October 2026

Phase 061 implements the complete published-criteria predicate for the JSY government-facility branch in Uttar Pradesh. The [AI admission review](sources/JSY_RULE_ADMISSION.md) binds fields, attributed sources, both response languages and a maintenance deadline. This is an informational comparison, not a benefit award. Private/home delivery, other locations, amounts and application instructions remain unsupported. Effective policy dates stay unknown rather than borrowing review dates. The structured scheme registry in `data/schemes/` is separate from the still-empty clinical/retrieval manifest; its runtime checks and offline ledger validator govern admission. Phase 062 connects the [session-owned screening API](SCHEME_SCREENING.md) to guided questions in the assistant.

## Guided scheme questions, 10 October 2026

Phase 062 exposes the admitted rule through one explicit choice at a time. The API decides which fields remain relevant; the UI does not infer attributes from free text. Unknown choices stop the check without a negative eligibility decision. A separate memory-only session isolates facts from ordinary chat. Person reset, close, global clear, expiry and language change discard this check and suppress stale replies. Language change starts fresh, with that behavior disclosed in the interface. English/Hinglish copy and phone-sized browser behavior have an [AI review record](evaluation/SCHEME_FLOW_REVIEW.md); actual user comprehension is unmeasured.

## Supported document notes, 11 October 2026

Phase 063 adds a partial checklist after a matching government-facility result. Two card names from the saved national guideline have individual source bindings and AI review in both languages. The UI directs users to confirm their local list with the health worker; it does not turn an older national passage into a complete current Uttar Pradesh requirement. No alternative documents are admitted. Future alternatives need their own evidence and review decisions. Document possession is not collected or used in the eligibility predicate. The review deadline remains 3 November; changing the rule or notes invalidates the combined admission. See [the review and exclusions](sources/JSY_DOCUMENT_REVIEW.md). Phase 064 remains the separate application-navigation checkpoint.

## Registration navigation and independent checks, 12 October 2026

Phase 064 adds two sourced ASHA registration/facility navigation actions, with individual evidence and local-confirmation limits. It supplies no online application channel or submission function. The next sequential collection phases still require actual human-authored examples; none are available. Continue independent output-validation engineering in phases 081–082 while preserving the incomplete provider/account and dataset phases. Those validators must have synthetic tests and cannot imply a live generator, semantic accuracy or completed provider smoke tests.

## Language and region expansion, 12 October 2026

The user requested preparation and implementation of the discussed multilingual and regional experience. Follow [LANGUAGE_REGION_PLAN.md](LANGUAGE_REGION_PLAN.md): Kannada first, Hindi as a separate early addition, then the other requested languages in documented waves. Append phases 123–136 without renumbering existing checkpoints. Phase 112 records product selection and evidence gaps rather than claiming participant research. Regional suggestions never override explicit language choice, and browsing location never supplies scheme facts. The five-button design initially displays only enabled languages. New packs, speech modes and state-specific schemes need their own actual implementation and verification. Resume this independent language work before returning to phase 082.

## Foundation-first priority, 12 October 2026

The user asked which earlier phases should precede the new language work and authorized proceeding in the best dependency order. [BUILD_PRIORITY.md](BUILD_PRIORITY.md) supersedes the immediately previous next-phase order: finish the independent phase 082 critical-text validator, then 124 quick language choices and 125 manual region selection, with Kannada meaning/content review before wider language activation. Phases needing real human examples, provider accounts or actual devices remain pending. Phase 082 uses exact reviewed statement sequences bound to public context and current sources; it permits no paraphrasing of critical passages and makes no semantic-accuracy or live-generation claim.

## Optional location implementation, 14 October 2026

Phase 127 chooses local point-in-polygon matching against a pinned, attributed Karnataka state outline. Loading that static module precedes the user-triggered browser location request. The app asks for confirmation before changing the browsing area, discards coordinates after reducing them to a region, and retains manual selection on uncertainty or failure. It never infers language preference, residence or scheme facts. Bengaluru remains manual until city-level evidence exists. [The implementation record](privacy/DEVICE_LOCATION.md) documents source dates, licensing, uncertainty margin, cancellation limits and actual verification. Same-origin geolocation permission policy enables the feature while browser permission remains explicit. Phase 128 can next add scheme discovery limited to already admitted packets.

## Scheme discovery by delivery location, 19 October 2026

Phase 128 implements a separate [discovery step](SCHEME_DISCOVERY.md) before personal screening. The assistant asks where delivery care will happen, lists only the admitted JSY Uttar Pradesh branch with its evidence and limits, and requires an explicit launch. Other places receive a coverage-gap message. The confirmed delivery state is the only initial screening fact; browsing area, device coordinates and language never fill eligibility fields. Changing place or person resets the full journey. Shared admission loading and runtime rechecks preserve source versions and translation withdrawal behavior. This adds no jurisdiction, medical content or eligibility criteria. Next independent work is phase 129, an inactive Devanagari Hindi draft; team data, speech evidence and provider configuration remain separate unfinished work.

## Hindi draft boundary, 19 October 2026

Phase 129 prepares the complete [Hindi interface/help draft](evaluation/HINDI_DRAFT.md) under `data/locale-drafts`, with exact English/draft bindings and explicit AI authorship. Hindi uses `hi` with Devanagari; Roman Hinglish keeps its existing identity. The draft includes current location, language-memory and scheme-discovery labels while preserving their scopes and literal values. It enables no runtime locale, input alias, content translation or speech capability. Phase 130 brings together the meaning review, source-bound supported flows, deliberate admission and browser checks. Future languages follow the same draft-to-reviewed-capability sequence without changing canonical scheme rules.

## 1 November voice and presentation amendment

The user requested assistant-like end-of-speech behavior and a team document for 2 November. Append checkpoints 137 and 138 without renumbering earlier work. The local voice path uses 3.5 seconds of quiet after sustained audio activity to stop capture and start transcription. This is audio-level detection, not semantic sentence understanding. Confirmation remains explicit; practice mode remains manual. The team handout must describe the actual release, not planned cloud or language capabilities.

## 2 November direct voice amendment

The user replaces the previous mandatory transcript-review step with automatic submission after speaking. Phase 139 records explicit advance consent (`auto_send_consented`) separately from manual transcript review. The recognized question remains visible with the answer; failed sends retain editable words, with no automatic retries. Hindi takes the quick-button place; Hinglish stays in the dropdown even when selected. Phase 140 prepares explicitly selected Groq speech for English, Hindi and Kannada. This demo engineering scope does not complete native-speaker, clinical, participant or phone evaluations. Tamil remains a separate capability until implemented and checked.

## 2 November spoken conversation amendment

The user requested spoken replies, voice answers to follow-up questions and automatic listening between turns. Phase 141 adds cancellable local playback, preferring installed local voices with a same-origin eSpeak engine when needed. Phase 142 adds explicit continuous-mode consent, an audio/listening state machine, bounded silence and context-dependent local command handling. Retrieval is not used to guess answers to structured questions; unknown commands require clarification. Hospital places require spoken confirmation before leaving for Maps. Unrestricted clinical generation remains outside this navigation demo.
