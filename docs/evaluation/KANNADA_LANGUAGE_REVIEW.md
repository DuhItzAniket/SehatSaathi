# Kannada language review — phase 114

## Phase 128 addendum — scheme discovery by relevant place

15 October 2026, Codex AI self-review. Compared seven new interface strings in English, Hinglish and Kannada against the discovery and screening controls. There are now 173 UI strings and eight unchanged answer templates. The comparison covers meaning and implementation only; native-user comprehension remains unmeasured.

| Keys | English reading of Kannada and review decision |
| --- | --- |
| `schemeFind`, `schemeDiscoveryHelp` | Find childbirth support; select the place where delivery care will happen, even if you are elsewhere now. This asks for the relevant place without using the browsing area or GPS. |
| `schemeFinding`, `schemeFound` | Checking which support information is available; select the check below to answer its questions. Availability is not a benefit decision. |
| `schemeNoCoverage` | A check for this place has not been added. This does not mean the person cannot receive support; ask the local government health centre about childbirth support. It states a gap in the app, not exclusion from JSY. |
| `schemeDiscoveryUnavailable` | This check is unavailable now; try later or ask the government health centre about JSY. No stale or unreviewed substitute is offered. |
| `schemeChangePlace` | Select another place. Changing the place or person clears the existing screening facts. |

The existing `schemeUP`/`schemeElsewhere`/`schemeUnsure` choices retain their meanings. An explicit Uttar Pradesh choice followed by opening its listed check supplies only `delivery_state: IN-UP`; pregnancy and facility remain separate questions. The new wrapper resets on language change; the existing screening component's thirteen canonical button mappings are unchanged. Reviewed its optional initial-place and restart props before rebinding its source digest. No rule, translated source passage, emergency alias or speech capability changed. Complete locale, draft, review and preview bindings were updated after comparison.

## Phase 127 addendum — optional device location

14 October 2026, Codex AI self-review. Compared all 17 added location strings in English, Hinglish and Kannada with the actual area panel. The catalogue now has 166 UI strings; the eight answer templates are unchanged. This is an interface meaning comparison, not native-reader approval or a geolocation accuracy study.

| Keys | English reading of Kannada and decision |
| --- | --- |
| `locationTitle`, `locationHelp`, `locationUse` | Device location is optional; only Karnataka can currently be suggested; the person can choose an area above; use my location. No automatic permission request or city coverage is implied. |
| `locationDisclosure` | The browser may use its own location service. The app checks the area on this device and does not send or save the exact location. This distinguishes app processing from the browser's location service. |
| `locationFinding`, `locationCancel` | Finding the area; the person can stop and choose manually; stop the location check. Cancellation stops app use of later results, not the browser's underlying location service. |
| `locationConfirm`, `locationAccept`, `locationManual` | Does this area seem right; use this area; I will choose it myself. A suggestion is not a confirmed area or scheme fact. |
| `locationDenied`, `locationOffline`, `locationTimeout`, `locationUnavailable` | Permission was not given, there is no internet, the check took too long, or location is unavailable. Each offers manual selection; denial additionally explains allowing browser permission and retrying. |
| `locationUncertain`, `locationUnsupported` | The location was not precise enough or is near an area boundary; no supported area could be matched. Neither claims that the person is outside Karnataka or ineligible for a scheme. |
| `locationSource`, `locationMapNote` | Map source; approximate Karnataka outline extracted from the credited source. It does not claim an official or current city boundary. |

Existing region wording continues to separate browsing area, selected language and scheme location. Source, licence and publisher names remain linked in their original form. No medical statement, numerical claim, rule value, emergency alias or speech capability changed. Complete pack/draft/review/admission digests were rebound after comparison. Native comprehension and physical-device measurements remain pending.

## Phase 126 addendum — optional language memory

14 October 2026, Codex AI self-review. The phase 114 findings below describe the original inactive draft; phase 117 separately admitted the Kannada development text preview. This addendum reviews ten new interface strings against English and the actual preference controls. The current inventory contains 149 UI strings and eight unchanged answers. Native-reader comprehension and Kannada speech remain unmeasured.

| New keys | English reading of the Kannada and review decision |
| --- | --- |
| `languageRemember`, `languageForget`, `languageSaved`, `languageMemoryHelp` | Remember this language; delete the saved language; language saved for the next visit; save only this language for the next visit in this browser. These refer to a browser preference, not a conversation or an account. |
| `languageSavedInvalid`, `languageReadFailed` | The saved language could not be used/read. Choose a language for this visit, or delete an unusable saved choice. Neither error claims deletion or successful persistence. |
| `languageForgotten` | The saved language was deleted; the current language remains for this visit. Deletion leaves the active draft intact. |
| `languageSaveFailed`, `languageForgetFailed` | Saving failed and a previous choice may remain; deletion failed, so retry or clear this site's browser data. Neither claims that a failed write/remove succeeded. |
| `privacyLanguage` | Remember only on request; a new language needs another press of Remember. Clearing conversation retains the preference; the separate delete-saved-language button removes it. Questions, audio, area and scheme answers are not saved with the preference. |

The same product meaning was compared in English and Hinglish. The saved label uses the catalogue's native language name. No numbers, medical claims, scheme values, source rules, aliases or answer strings changed. The complete baseline, retained draft, review inventory and separately admitted preview bindings were deliberately updated together after this comparison. This remains AI review, not native, clinical or official approval.

Reviewed 13 October 2026 by Codex, **AI self-review**. Kannada remains inactive. This review compares language and interface intent; it does not establish native-speaker approval, medical accuracy, rural-user comprehension or speech quality.

## Requirement and exact scope

The original phase criterion was “Native reviewer approves UI, aliases and canonical mapping”. The user explicitly asked Codex to act as reviewer because independent reviewers are unavailable. This checkpoint therefore records an AI comparison, corrections, proposed mappings and remaining evidence. The original criterion is preserved as `original_acceptance` in the roadmap data; the displayed criterion now describes the actual AI review. No human approval has been invented.

Read and compared **all 139 UI strings and all eight preview answers** with the English baseline. Read their consumers in App, VoiceSphere, the scheme flow and the language/region controls. The scheme controls map labels to explicit button values; chat wording never sets those values. The enabled preview router currently lacks Kannada input support. This phase adds an inactive resource proposal and an offline checker, with no production import.

Exact bindings are in [`data/locale-reviews/kn.json`](../../data/locale-reviews/kn.json): canonical JSON SHA-256 for English, Kannada and the proposed resources, plus text SHA-256 for this document and SchemeCheck. The complete sorted key inventory records review coverage. The separate draft manifest still says `review: pending`, meaning final language/release review is pending; `ui_review` stays `draft`. Binding checks establish version identity, not correct translation.

## Findings and corrections

| Keys | Finding and final choice | English reading of the corrected Kannada |
| --- | --- | --- |
| `clear`, `expired`, `answers.help` | Name the conversation in `ಸಂಭಾಷಣೆ ಅಳಿಸಿ, ಮತ್ತೆ ಪ್ರಾರಂಭಿಸಿ`; use the same complete label in help and expiry. | Delete the conversation and start again. |
| `review`, `reviewHint` | Say `ನಿಮ್ಮ ಮಾತಿನ ಬರಹ ಪರಿಶೀಲಿಸಿ` and tell the person to press the writing, correct mistakes and then use `ಕಳುಹಿಸಿ`. | Check the written version of your speech; correct it before Send. This does not undo audio processing. |
| `emergencyBody` | Correct the grammatical construction and describe contacting people who provide help, rather than literally “contacting help”. Preserve 112, India and both inability statements. | The app cannot assess the emergency or contact help providers on your behalf. |
| `coverageBody`, `answers.schemes` | Correct the subject/case in the inability statements. Keep the limits on treatment, eligibility decisions and emergency assessment. | The preview cannot decide whether you qualify. |
| `schemeUnknownBody` | Replace the isolated technical adjective for ineligibility with `ಆ ವ್ಯಕ್ತಿ ಯೋಜನೆಗೆ ಅರ್ಹರಲ್ಲ ಎಂದು ಇದರ ಅರ್ಥವಲ್ಲ`. | An incomplete check does not mean the person is not eligible for the scheme. |
| `regionChoose` | Replace the formal parenthetical for optional with `ಬೇಕಿದ್ದರೆ`. | Choose an area if you want to. |
| `tooLong` in English, Hinglish and Kannada | The API and both text inputs allow 2,000 characters, while all three packs said less than 2,000. Correct the shared wording to 2,000 or fewer. | Your question may contain at most 2,000 characters. |

Nine Kannada UI values and two answer values changed. English and Hinglish change only the character-limit wording. The complete English baseline and Kannada draft hashes were explicitly rebound after inspecting this shared correction. Source claims, rule values, contact number and capability settings did not change.

## Meaning checks across the catalogue

The machine-readable inventory includes every key, including currently unused labels. The groups below describe what was compared; they are not population-comprehension scores.

| Group | Comparison and remaining limit |
| --- | --- |
| Entry, navigation, examples and language controls | Labels describe speaking options, typing and choosing a language. Help points below the round button. Native `ಕನ್ನಡ` is a planned label, not an enabled choice. Sample questions are requests for app help, scheme navigation or coverage. |
| Recording and transcript controls | Stop recording, stop answer audio and delete a practice recording remain distinct. A practice clip stays on the device; converting a recording into words and sending the checked words are separate actions. Familiarity with borrowed terms such as microphone and recording is unmeasured. |
| Processing destinations and consent | `recordingLocal` names the computer running the app, not the user's phone. `recordingCloud` keeps Groq. `agreeRecord` is affirmative consent. These conditional strings do not enable Kannada transcription. |
| Errors and recovery | Offline text permits continued typing; failed connection preserves the draft; microphone and transcription errors offer typing. An expired conversation points to the actual Clear label. |
| Privacy and expiry | Preserve temporary-session scope, no device conversation persistence, no generative-AI transmission, and nearby listeners hearing playback. The two 30-minute periods remain separate client/server behavior, with the disconnected-server condition retained. Translation does not independently audit every privacy guarantee. |
| Source labels and limits | An official navigation website is distinct from evidence supporting an answer. Source checked is not a guarantee of eligibility or medical correctness. |
| Emergency UI and preview answer | Preserve India, 112, inability to assess/call, explicit contact action and the outside-India qualifier. This is comparison with existing English wording; no new source admission, telephone validation or emergency classifier is added. |
| Scheme UI | Preserve Uttar Pradesh, government/private/home distinctions, general-ward qualifiers, one person at a time, explicit buttons, restart/language reset and uncertainty distinct from ineligibility. No Karnataka rule is inferred from Kannada. |
| Region UI | The person chooses their own language. Browsing region only affects suggestions, while the scheme asks for its relevant location. Region choice is optional and temporary. |
| Numbers, names and technical terms | Preserve 112, 30 seconds, both 30-minute periods, 2,000, JSY, PHC, CHC, FRU, Groq, myScheme and SehatSaathi. Automated literal checks supplement this comparison. Facility terms and eligibility vocabulary still need audience testing. |

### Back-translations of the eight preview answers

These English readings were written by the same AI reviewer. They make the comparison inspectable; they are not an independent translation check.

| Answer | English reading and decision |
| --- | --- |
| `greeting` | Namaste; ask how the app works or see official scheme websites; reviewed health answers are still being prepared. Retained. |
| `help` | Press the round microphone for voice options, or type and press Send; choose language below the round button; use the complete Clear label to remove this conversation. Corrected Clear label. |
| `schemes` | Explore schemes at the official myScheme website; check eligibility and application details there; this preview cannot decide eligibility. Corrected grammar, preserved limits. |
| `health` | Reviewed health information is not yet available; the assistant cannot assess symptoms or suggest treatment; a qualified health professional can help with a personal concern. Retained; not a diagnosis or treatment claim. |
| `unknown` | Reviewed information is not yet available for that answer; ask how the app works or see official scheme websites. Retained. |
| `out_of_scope` | Can help explore this app and official scheme websites; cannot diagnose, prescribe, book appointments or submit applications. Retained all four prohibitions. |
| `limit` | A development-stage preview with limited facilities/coverage. Retained; actual user understanding of preview terminology is unmeasured. |
| `emergencyNavigation` | In India call 112 for an emergency; cannot call for you or assess the emergency; choose the named urgent-help control; outside India use the local emergency number. Retained existing English scope. |

## Inactive input aliases

[`resources/kn.json`](../../data/locale-drafts/resources/kn.json) contains five AI-authored examples. They are not human training or evaluation samples and are not imported by the live router.

| Full input | Proposed preview answer key | Meaning / limit |
| --- | --- | --- |
| `ಇದು ಹೇಗೆ ಕೆಲಸ ಮಾಡುತ್ತದೆ?` | `help` | Exact displayed app-help sample. |
| `ಈ ಆ್ಯಪ್ ಹೇಗೆ ಬಳಸುವುದು?` | `help` | How to use this app. |
| `ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಲು ಸಹಾಯ ಮಾಡಿ` | `schemes` | Scheme navigation; no decision, submission or state inference. |
| `ಆರೋಗ್ಯದ ಪ್ರಶ್ನೆಗಳಿಗೆ ಸಹಾಯ ಮಾಡಬಹುದೇ?` | `health` | Exact coverage question; returns the unavailable-health-information answer. |
| `ನಮಸ್ತೆ` | `greeting` | A greeting by itself. |

The offline matcher uses NFC, case folding, whitespace normalization and leading/trailing ASCII space/period/question/exclamation removal. It preserves all words, numbers, quotation marks and Kannada script. It does not use a keyword, prefix, fuzzy match or transliteration. Eighteen labelled synthetic cases include negation, quoted/reported questions, extra requests, symptoms, place names, standalone yes/no, unsupported Romanized Kannada and empty input. Nonmatches return no alias; this says nothing about the person's actual intent or urgency. No emergency input alias is proposed here.

## Canonical scheme-button mapping

The proposed values were compared with the current SchemeCheck component and strict `ScreeningFacts` model. They record **explicit UI choices only**. They do not parse a typed or spoken answer and are not a second rule engine.

| Kannada UI key / label | Canonical field | Exact value |
| --- | --- | --- |
| `schemeUP` — ಉತ್ತರ ಪ್ರದೇಶ | `delivery_state` | `IN-UP` |
| `schemeElsewhere` — ಬೇರೆ ರಾಜ್ಯ ಅಥವಾ ಸ್ಥಳ | `delivery_state` | `other` |
| `schemeYes` — ಹೌದು | `pregnancy_delivery` | `true` |
| `schemeNo` — ಇಲ್ಲ | `pregnancy_delivery` | `false` |
| `schemeSubcentre` — ಸರ್ಕಾರಿ ಉಪಕೇಂದ್ರ | `delivery_facility` | `government_subcentre` |
| `schemePHC` — ಸರ್ಕಾರಿ ಪ್ರಾಥಮಿಕ ಆರೋಗ್ಯ ಕೇಂದ್ರ (PHC) | `delivery_facility` | `government_phc` |
| `schemeCHC` — ಸರ್ಕಾರಿ ಸಮುದಾಯ ಆರೋಗ್ಯ ಕೇಂದ್ರ (CHC) | `delivery_facility` | `government_chc` |
| `schemeFRU` — ಸರ್ಕಾರಿ ಪ್ರಥಮ ರೆಫರಲ್ ಘಟಕ (FRU) | `delivery_facility` | `government_fru` |
| `schemeDistrict` — ಸರ್ಕಾರಿ ಜಿಲ್ಲಾ ಆಸ್ಪತ್ರೆಯ ಸಾಮಾನ್ಯ ವಾರ್ಡ್ | `delivery_facility` | `government_district_general_ward` |
| `schemeStateHospital` — ಸರ್ಕಾರಿ ರಾಜ್ಯ ಆಸ್ಪತ್ರೆಯ ಸಾಮಾನ್ಯ ವಾರ್ಡ್ | `delivery_facility` | `government_state_general_ward` |
| `schemePrivate` — ಖಾಸಗಿ ಆಸ್ಪತ್ರೆ ಅಥವಾ ಕ್ಲಿನಿಕ್ | `delivery_facility` | `private` |
| `schemeHome` — ಮನೆಯಲ್ಲಿ | `delivery_facility` | `home` |
| `schemeOther` — ಬೇರೆ ರೀತಿಯ ಆರೋಗ್ಯ ಕೇಂದ್ರ | `delivery_facility` | `other` |

`schemeUnsure` — `ಖಚಿತವಾಗಿ ಗೊತ್ತಿಲ್ಲ` — pauses without adding a fact. It must never map to false, other, or ineligible. The district/state rows keep both government status and general-ward scope. FRU remains a distinct facility category, with its acronym retained; its naturalness for rural readers is unresolved.

## Validation and activation boundary

`scripts/validate_locale_review.py` runs with the normal local/CI verifier. It checks exact text/resource/component bindings, full key coverage, declared AI-only status, normalized alias uniqueness, all displayed sample mappings, the 13 canonical button values, the uncertainty action and all synthetic cases. Mutation tests challenge those boundaries. A passing checker cannot determine whether Kannada is fluent or medically correct, and a manually rebound erroneous review can still be wrong.

The draft validator separately requires disabled ASR/playback and an inactive locale. The enabled registry, API language literal, frontend pack imports, live preview routing and scheme source packets remain unchanged. No Kannada API request or usable Kannada browser journey is claimed by this phase. No recording, external translation service, participant data or actual emergency call was used.

## Remaining evidence and next work

1. Phase 115 must separately translate/review actual supported health/scheme content, answer limitations, document notes and application guidance with their evidence. Current UI labels do not provide that coverage. An eventual text preview must omit unsupported capabilities explicitly.
2. Source-bound emergency navigation admission needs its own Kannada wording/alias evidence before adding Kannada to the contact route. This review compares existing text only.
3. Before activation, wire only supported whole-message inputs, test actual API responses, Unicode rendering, long text, keyboard/focus, region behavior, reset/cancellation and missing speech. No transliteration or broad intent understanding is promised.
4. Kannada readers and rural participants still need to assess clarity, borrowed vocabulary, facility terms and comprehension. The team's human-authored collection remains separate from all synthetic examples here.
5. Phase 116 needs actual ASR/TTS provider and phone evidence; both remain disabled. Phase 117 can stage text regressions independently but must retain missing speech evidence.
6. Explain the narrow JSY comparison alongside general coverage limits before expanding available flows. The shared character-limit wording was corrected in this phase; no validation limit changed.

Completion of phase 114 means this documented AI comparison and version-bound engineering checkpoint are complete. It does not complete native review or authorize a public language launch.


## 2 November 2026 voice-choice amendment (AI review)

Codex reviewed the changed SchemeCheck component against the canonical mappings above. The same displayed choices and values remain; an opted-in voice session can now choose the active option by its exact label, a listed alias or its number. Ambiguous and unknown answers ask again. Not sure still pauses without supplying a fact. Delivery place, pregnancy/childbirth and facility remain separate questions; no browsing region or symptom inference supplies these facts. Changing person or language still resets the journey.

The scoped navigation copy now explains voice choices instead of claiming that spoken answers are unused. English yes/no aliases and Kannada ಹೌದು/ಇಲ್ಲ select only a matching active choice. These engineering changes and AI-authored prompts are not native-speaker, clinical or speech-accuracy approval. The original inactive draft evidence and later text admission retain their respective scopes. Experimental demo ASR and local playback are documented separately in VOICE_CONVERSATION.md and LOCAL_PLAYBACK.md.
