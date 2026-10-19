# Hindi interface and help draft

Phase 129 · 19 October 2026 · Authored by Codex as an **AI translation draft**.

The complete Hindi draft is ready for phase 130 review and integration. It is inactive. Runtime language choices remain English, Hinglish and Kannada. This checkpoint records no native-reader approval, participant observations or speech measurements.

## Inventory and version binding

| Item | Recorded scope |
| --- | --- |
| Draft | `data/locale-drafts/hi.json` |
| Identity | `hi`, label `हिन्दी`, document language `hi-IN`, Devanagari, left to right |
| Interface | All 173 English UI keys, including language memory, optional location and scheme discovery |
| Help answers | All 8 English answer keys, including the inactive emergency-contact wording |
| Baseline | Complete `data/locales/en.json` at phase 128 |
| Provenance | `data/locale-drafts/manifest.json`: Codex, `ai_draft`, 19 October, review pending |
| Speech | ASR not configured, no language hint, evaluation not measured; playback disabled, no voice language or answer catalogue |

Canonical JSON SHA-256 values use sorted keys, UTF-8 and compact separators:

- English baseline: `2c016ea7228f449abb9ac3cd6fe3089fd91ef041f3647fc076813597ec221e71`
- Hindi draft: `efeb45089fcf247e27de4aa98ee3bf95503312249f90448a3c5e6ed3c00761f5`

These bind the exact versions used for drafting. They do not establish correct meaning or readability. If English or Hindi changes, inspect the affected text before deliberately updating its manifest entry. English changes must also be considered against every other retained draft and any separate runtime review bindings.

## Drafting choices

Hindi is a separate pack from Roman Hinglish (`hi-en`, `hi-Latn-IN`). The new text uses Devanagari, with existing brand/provider names and facility abbreviations retained where the baseline requires them. It is not a transliteration of the Hinglish file.

- Use direct actions such as `भेजें` (Send), `सुनें` (Listen) and `दूसरा स्थान चुनें` (Choose another place). Help and error messages name the same translated controls as their buttons.
- Distinguish recording, conversion to written words, editing and sending. Use “this phone or computer” for on-device behavior and “the computer running this app” for the optional local transcription server.
- Preserve existing literal values and names: 112, 30, 2,000, JSY, PHC, CHC, FRU, Groq, myScheme and SehatSaathi. No new contact number, medical instruction or scheme criterion is introduced.
- Retain Uttar Pradesh and the government-facility/general-ward restrictions in scheme interface labels. Hindi does not broaden coverage to other states. Missing app coverage and an incomplete check do not establish ineligibility.
- Retain the separation between the browsing area and the delivery-care location, explicit place selection, person/language resets, optional language memory, failure to save/forget, and the browser's own location service.
- Translate every key even when its feature is disabled. Cloud/local recording labels and voice-ready text provide catalogue completeness only; they cannot enable a provider or Hindi speech.

The scope baseline still combines general preview messages with a narrow admitted JSY flow. Phase 130 must check these messages together against the capabilities it actually enables. This draft does not silently change that shared product scope.

## What remains for phase 130

1. Perform and honestly label a meaning comparison against the exact baseline. Check negation, uncertainty, units, privacy boundaries and clear/forget instructions. Preserve the user's authorization for AI review without claiming an independent or native reviewer.
2. Revisit vocabulary such as `पात्रता`, `सत्र`, `प्रथम रेफ़रल इकाई` and `जनरल वार्ड` for clarity. Keep facility identities precise; comprehension with rural Hindi speakers remains unmeasured.
3. Prepare explicit supported input aliases and canonical button mappings with labelled synthetic cases. A translated sample question is not yet a recognized runtime input. Keep these fixtures separate from team-collected human examples.
4. Translate and bind the backend scheme result states, source limits, document notes, registration guidance and unavailable messages before advertising Hindi scheme support. This interface draft does not include that content overlay. Do not reuse an English or Hinglish result as a Hindi answer.
5. Give emergency-contact navigation its own reviewed aliases and exact source-bound answer admission if it is included. Having an `emergencyNavigation` string in this draft does not activate a route. Clinical symptom assessment and the inactive health cards remain separate work.
6. Register Hindi deliberately in the backend, API contract and frontend with exact admission records and matching capabilities. Verify that Hindi and Hinglish remain separate choices, stored preferences and request languages.
7. Check the real supported journeys at narrow phone widths and enlarged text: Devanagari glyphs and combining marks, line wrapping, long facility labels, keyboard/focus, offline/retry, new-person resets, source details and location/language independence. Phase 129 does not claim these browser or actual phone checks.
8. Keep Hindi ASR and playback disabled until actual language/device evaluation supports each advertised mode. The broader speech checkpoints remain pending.

## Engineering checks and boundaries

Run `python scripts/language_pack.py validate data/locale-drafts/hi.json`, `python scripts/validate_locale_drafts.py` and the normal `scripts/verify.py` using the project virtual environment. The retained-draft tests now exercise both Hindi and Kannada: changed baseline/draft bindings, missing/blank translations, altered numbers/names, false review flags and attempts to configure ASR or a complete playback catalogue.

The enabled registry, public `Language` contract, frontend pack imports, runtime aliases and capability advertisement are unchanged. A file in the draft folder cannot enable a language. No Hindi admission, human dataset, source refresh, external account or provider request is added. Exact verification results and the Git inventory are recorded in [phase 129](../phases/129.md).

To roll back, revert the phase commit's Hindi file, manifest addition, test coverage and documentation together. Preserve the earlier Kannada entry and its independent runtime admission.
