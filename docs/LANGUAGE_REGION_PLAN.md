# Language and region expansion

Decision: 12 October 2026. Prepared by Codex under the user's request to prepare and proceed with regional language support. This is a product decision and engineering plan; no participant demand study or native-speaker review has occurred.

## Rollout

Keep English and Roman Hinglish working. Kannada is the first additional language, based on the original Karnataka focus and the user's Bengaluru example. Prepare Hindi in Devanagari early; it is a separate locale from Hinglish. Follow with Tamil/Telugu, Marathi/Bengali, Gujarati/Malayalam/Punjabi, then Odia/Assamese/Maithili. These are development waves, not population rankings. Change priority if actual pilot users need another language.

| Product ID | Display name | Document tag | Wave |
| --- | --- | --- | --- |
| en | English | en-IN | Existing |
| hi-en | Hinglish | hi-Latn-IN | Existing |
| kn | ಕನ್ನಡ | kn-IN | First |
| hi | हिन्दी | hi-IN | Early companion |
| ta | தமிழ் | ta-IN | Second |
| te | తెలుగు | te-IN | Second |
| mr | मराठी | mr-IN | Third |
| bn | বাংলা | bn-IN | Third |
| gu | ગુજરાતી | gu-IN | Fourth |
| ml | മലയാളം | ml-IN | Fourth |
| pa | ਪੰਜਾਬੀ | pa-Guru-IN | Fourth |
| or | ଓଡ଼ିଆ | or-IN | Fifth |
| as | অসমীয়া | as-IN | Fifth |
| mai | मैथिली | mai-IN | Fifth |

Malayalam is the language name. Punjabi initially means the Gurmukhi script variant; another script needs its own pack. Product IDs and document tags are not provider model IDs. No ASR/TTS support is inferred from this table.

## Separate three choices

1. **Language preference:** what the person chooses to read/use. An explicit choice wins over browser hints and all location changes.
2. **Browsing region:** optional state/city used for language suggestions and service discovery. Unknown is valid. No mandatory location prompt on entry.
3. **Scheme location:** the place relevant to the particular question, such as delivery care. Ask explicitly in the scheme flow; never populate eligibility facts from GPS, IP, browser language or browsing region.

Example: a Kannada speaker visiting Bengaluru can ask about childbirth support for someone receiving care in Uttar Pradesh. All three choices must coexist. Region changes must not clear or silently reinterpret the current scheme facts. Changing language currently resets the scheme check with an explanation; preserve that behavior until a separately tested migration exists.

## Language suggestions below the sphere

Use native-script labels below “Tap to speak”, an obvious selected state, and an always-visible “All languages” control. Show only enabled UI languages. Planned packs must not masquerade as working options. Voice availability is reported separately.

The Bengaluru product example uses preference order Kannada, English, Telugu, Tamil, Hindi. It is manually authored, not a demographic top-five claim. At five available choices, visual positions are priority 4, 2, 1, 3, 5. This yields Tamil / English / Kannada / Telugu / Hindi. The first regional suggestion occupies the centre initially; it need not be the user's chosen language. Keep selection visually distinct from regional suggestion.

Filter unavailable languages before filling from enabled choices, remove duplicates, and retain the selected language even if it falls outside the five suggestions. With fewer than five enabled locales, show fewer buttons. Never substitute Hinglish for Hindi implicitly. Keep the same ordering during conversation turns. Recompute only after an explicit region/language change or a new capability configuration, not from continuous location updates. DOM and visual order must match. Use at least 48px touch targets, visible focus and wrapping at narrow widths/large text; do not shrink labels to force one row.

## Initial language and persistence

Phase 126 implementation decision: restore a valid, explicitly saved enabled language; otherwise start in English. This replaces the earlier proposal to use browser-language hints at startup. The pure hint policy remains available for later separately verified work, but the current App does not apply it. Region alone never changes the active language. In particular, `hi-IN` must not activate Roman Hinglish. Once a person picks a language, do not re-run initial selection after asynchronous region discovery.

Persistence is a separate phase: remember only the chosen locale when the user opts in, with a visible forget action for shared devices. Keep browsing region in memory initially. Never persist conversations, scheme facts, transcripts or precise coordinates. Revalidate saved locale IDs against enabled packs; storage unavailable/malformed must not break startup.

## Region selection and optional device location

Build manual state selection first, with “Skip” and “Change region”. Initially offer only authored region profiles; do not invent a nationwide ranking table. Unknown/unlisted places get general enabled-language suggestions.

Phase 127 implements “Use my location” after a clear user action, with [the documented local lookup](privacy/DEVICE_LOCATION.md). A pinned Karnataka state polygon loads before a single fresh browser fix. The app reduces the fix to a state suggestion and asks for confirmation; it neither sends coordinates to a geocoding service nor saves them. The browser may use its own location service, as the disclosure explains. Bengaluru stays manual because a state outline cannot establish city membership. Permission denied, timeout, offline, poor/stale fixes, near-border results and unsupported places retain manual selection. Cancelling discards later callbacks; the browser API cannot abort the underlying permission prompt. No IP lookup or background watch is used.

## Regional scheme coverage

The existing `jsy-up-public` packet concerns one Uttar Pradesh government-facility branch. Phase 128 adds [scheme discovery](SCHEME_DISCOVERY.md): ask where delivery care will happen, then list that branch only when its parent and requested language content are admitted. Keep its ID, evidence and rule scope intact. Only the explicit delivery-place choice is passed to screening after the user starts the listed check; browsing area and GPS do not supply it. Other places receive a coverage-gap message with no personal screening questions. Changing place or person starts discovery afresh. Translation or region selection cannot expand a rule's jurisdiction. Another state's rule needs actual source acquisition and field-level review. No new state rule is claimed.

## Implementation checkpoints

Preserve existing phase IDs. Complete 112 as the product selection/plan decision; its original participant-demand wording is retained in roadmap history. Work independently of blocked provider/data phases.

- **123:** typed suggestion policy and candidate catalogue, with regression tests; no UI activation or geolocation.
- **113:** complete inactive Kannada interface/help draft with exact English baseline binding, disabled speech and explicit AI authorship.
- **114–117:** language review, separate content review, actual speech evaluation and cross-language tests. AI review may be recorded under the user's earlier instruction, but actual audience/speech observations cannot be invented.
- **124–126:** accessible quick buttons, manual browsing-region selection, and explicit preference persistence. Test reset/races, device width, zoom, keyboard and offline flows.
- **127:** optional location only after the geocoding choice and privacy behavior are documented and tested.
- **128:** catalogue selection by confirmed scheme location without changing eligibility predicates or admitting unsupported states.
- **129–130:** Hindi draft and bounded preview integration/review, separate from Hinglish.
- **131–134:** remaining language draft waves with individual pack manifests; a batch is complete only when every named draft is complete.
- **135:** per-language text integration and cross-language regression; publish capability matrices, not a blanket multilingual claim.
- **136:** per-language speech evaluation with actual provider/device evidence; leave unmeasured modes disabled.

Phase 082 critical-value generation validation is complete as an offline module. None of the language work completes the human dataset, provider, clinical admission or pilot phases.

## Acceptance examples

- English chosen explicitly + Karnataka selected: English remains active, suggestions may change.
- Kannada planned but inactive + Bengaluru: no Kannada button or Kannada API request.
- Browser `hi-IN` while only English/Hinglish are enabled: English fallback, not a Hinglish assumption.
- Saved unsupported locale, denied location or unknown region: app remains usable with enabled choices.
- Bengaluru browsing region + Uttar Pradesh delivery answer: the scheme evaluates the explicit delivery answer only.
- All supported scripts must fit without clipped labels at 360px and enlarged text before activation.

## Evidence and limits

As of 19 October, English, Hinglish and the separately admitted Kannada development text preview are enabled. Phases 124–127 supply quick language choices, optional manual area selection, explicit locale-only memory and optional confirmed device-location suggestions. Phase 128 adds discovery using an explicit scheme location, separate from browsing area. Three enabled packs do not produce a five-language or demographic ranking. Unknown/unlisted places use general suggestions. The local geometry is approximate, versioned source data; automated and synthetic browser checks establish implementation behavior, not official boundary or physical-device accuracy. Human training samples, native-user observations and actual target-device measurements remain unavailable while the team collects material. Kannada speech and health answers remain disabled. This plan introduces no new medical or eligibility facts.

## Priority update after user review

19 October update: phase 129 completes the inactive [Hindi Devanagari draft](evaluation/HINDI_DRAFT.md), with all current interface/help keys and exact baseline bindings. English, Hinglish and Kannada remain the runtime choices. Phase 130 is the next review/integration checkpoint; Hindi speech, new state coverage and team-collected data are not supplied by the draft.

On 12 October the user asked to prioritize earlier unfinished work where better for the project. Finish 082 before 124, then follow [BUILD_PRIORITY.md](BUILD_PRIORITY.md). The language rollout and capability boundaries above remain unchanged; the new order avoids leaving the reference/critical-text foundation half finished.
