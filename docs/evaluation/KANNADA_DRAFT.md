# Kannada interface draft

Phase 113, 12 October 2026. Authored by Codex as an **AI translation draft**. Kannada is inactive. This record is not phase 114 language review, native-user testing, source admission or speech evaluation.

Update, 13 October: [phase 114 AI language review](KANNADA_LANGUAGE_REVIEW.md) is now recorded separately. It compares all current UI/answer keys, corrects nine Kannada UI values and two answers, and binds inactive aliases and explicit scheme-button mappings. Native review, runtime activation and speech evaluation remain pending.

## Inventory and provenance

- `data/locale-drafts/kn.json`: 139 UI strings and 8 local help/coverage answers after phase 125, matching the English catalogues exactly by key.
- `data/locale-drafts/manifest.json`: author, date, pending final language/release review, canonical JSON SHA-256 for both the complete English baseline and complete Kannada draft. The separate `data/locale-reviews/kn.json` records the completed AI comparison without claiming human approval.
- `scripts/validate_locale_drafts.py`: checks those bindings, completeness, literal numbers and named technical tokens, draft status and disabled speech. Runs in the standard verification command and CI.
- The baseline is the repository's `data/locales/en.json`, not an independently acquired clinical or scheme source. This draft adds no new benefit rule, health card or contact number.

Canonical JSON hashing sorts keys and uses UTF-8 with compact separators. It avoids line-ending changes invalidating a binding. Any actual baseline/draft text change still requires an explicit manifest update and reconsideration of affected translations. A matching hash proves version identity only.

## Drafting choices

Use Kannada script, familiar verbs and explicit distinctions between recording, converting speech to text, checking words and sending. Keep the brand SehatSaathi, provider name Groq, JSY and facility abbreviations intact. Keep existing literal values such as 112, 30 and 2,000. This is a translation of existing interface statements, not independent verification of those statements.

The scope sentence continues to say Uttar Pradesh. Kannada language does not turn that rule into a Karnataka scheme. The uncertain-result wording says an incomplete check does not mean the person is ineligible. The current language/person-reset explanation is preserved. No treatment instructions or new application requirements are included.

## Review and integration backlog

1. Phase 114 completed the AI comparison of meaning, plainness and interface vocabulary against the exact bound baseline. Actual Kannada audience comprehension remains unmeasured. Any later changed string needs renewed comparison and deliberate rebinding.
2. Check terms for assessment, recording, referral unit, published rules and eligibility with intended users when available. Matching names/numbers cannot detect a mistranslated negation, unit or qualifier.
3. Phase 124 updates the help answer to point below the round button in all three packs and adds the all-languages label. The exact English/draft hashes were rebound on 13 October for these two intentional text changes (including English playback help). This is draft maintenance, not phase 114 meaning review or activation.
4. The baseline contains generic coverage wording alongside a narrow JSY information check. Review this scope wording across all languages before expanding available flows; preserve that the app makes no benefit decision.
5. The draft's scheme labels do not translate the backend packet's questions/results, source limitations, document notes or application guidance. Phase 115 must handle those separately, or Kannada must explicitly lack that capability when activated. Do not silently show an English scheme flow.
6. Phase 114 adds five inactive whole-message alias proposals, including the three displayed sample questions, with synthetic negative cases. They are not admitted runtime aliases and do not provide broad Kannada intent understanding. No human training examples have been created.
7. Check Kannada glyph rendering, line breaking, 360px layout, enlarged text, keyboard/focus, source details and actual request/response behavior after registration. No Kannada browser journey has been claimed for this inactive file.
8. ASR is not configured; the hint is null. Playback is disabled with no speech catalogue. Groq/local-recording status text exists only for key parity and enables nothing. Phase 116 needs actual speech/device evidence.

## Validation and release boundary

The catalogue structure and version bindings pass. Synthetic mutation tests reject changed baseline text, changed draft text, altered literal values/names and false speech/review flags. These checks cannot establish naturalness, correct clinical meaning, understanding of Kannada input or pronunciation.

`registry.json`, API `Language`, frontend `packs` and enabled capabilities remain English/Hinglish only. A candidate file and regional suggestion metadata cannot enable Kannada. On eventual registration, migrate/archive this inactive manifest entry with explicit activation evidence; do not remove the draft-status checks just to make activation pass.

Phase 125 maintenance, 13 October: nine region-panel UI keys were added as AI draft translations, including Karnataka/Bengaluru labels and the separation between browsing region and scheme location. English/draft hashes were explicitly rebound to these catalogue additions. The pending phase 114 review must include these new strings; no meaning review, native-language test or activation is implied by matching hashes.

Phase 114 subsequently included all nine region strings. It also corrected the shared 2,000-character message in English, Hinglish and Kannada to match the existing inclusive input/API limit. The draft and AI review now bind that revised English baseline; neither the input limit nor an enabled language changed.
