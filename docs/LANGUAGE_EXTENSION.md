# Adding a language

Phase 111 is implemented independently of the pilot-release sequence. The user confirmed that no reviewers are available yet and asked to continue independent features. This kit prepares future language work; it does not complete phases 048, 052, 055–056, 110 or 112–117.

## What the code separates

| Concern | Location | Meaning |
| --- | --- | --- |
| Enabled product locales and default | `data/locales/registry.json` | A file alone does not enable a language |
| Strict API language IDs | `Language` in `backend/app/contracts.py` | Unsupported locales are rejected; registry must agree |
| UI and local help cards | Each locale's `ui` and `answers` | Complete message-key parity; no silent English fallback |
| Page language and direction | `html_lang`, `direction` | Applied to the HTML root when selected |
| ASR hint | `speech.asr.language_hint` | An ISO language hint or null for model detection; never a product ID by assumption |
| ASR engineering configuration | `configured_for_preflight` | Does not approve or enable a provider account |
| Speech wording | `speech.playback.answers` | Can differ from the displayed writing system |
| Local voice language | `speech.playback.language` | Used only with matching local device voices |
| Draft/review/evaluation labels | UI and speech metadata | Honest status; actual evidence is still required separately |
| Scheme and health facts | Admitted content records | Shared canonical rules and values, reviewed translations per language |

English uses `en-IN` for local preview playback and `en` as its ASR hint. Hinglish uses `hi-en` as its product ID, `hi-Latn-IN` for document language, no forced ASR hint, and disabled playback until suitable spoken wording and listening review exist. Neither pack claims measured ASR or completed human review.

## 1. Make an inactive scaffold

From the repository root with the project Python environment:

```text
python scripts/language_pack.py scaffold --id NEW_ID --label "Language label" --html-lang BCP47_TAG --output work/language-drafts/NEW_ID.json
```

Use an actual chosen language/script tag, not the placeholders above. The tool writes empty translation fields, disables speech and refuses to overwrite an existing file or write directly into `data/locales`. It never registers a language. A newly scaffolded pack intentionally fails completeness validation until its text is supplied.

The phase's manual check used the reserved synthetic `qaa` test ID, not a claimed new language. It verified empty fields, disabled playback, failed validation and overwrite refusal.

## 2. Prepare and review the pack

Translate every UI and answer key in plain language. Preserve limitations, user consent, emergency-contact wording and the difference between typing, recording, reviewing and sending. Do not translate or invent medical facts inside generic UI resources. Source-backed content needs separate clinical/scheme and language review.

Populate speech wording independently when Roman text is unsuitable for the chosen voice. Leave playback disabled until it can be tested. Select an ASR hint only from current provider documentation and actual language evaluation. Null means no hint; it does not prove mixed-language accuracy. New cloud disclosures must receive their own language/privacy review before being added to `SpeechRuntime.DISCLOSURES`.

Keep reviewer identities, review dates, exact pack digest and unresolved copy issues in the language's evidence record. A JSON status flag alone is not review evidence. A complete pack still needs native audience reading/listening tests and actual device checks.

Validate structure with:

```text
python scripts/language_pack.py validate work/language-drafts/NEW_ID.json
```

The validator checks key parity, nonempty strings, metadata and separated speech settings. It is not a full BCP-47 registry validator, native-language evaluator or pronunciation test.

## 3. Register deliberately

After the intended review stage is satisfied:

1. Place the completed pack at `data/locales/NEW_ID.json`.
2. Add the ID to `registry.json` and the API `Language` literal. Keep English as the default unless a separate product decision changes it.
3. Add an explicit import and entry to `frontend/src/i18n.ts`. The backend rejects a registry/API mismatch; TypeScript checks catalogue shape against English. Client response validation uses the registered pack IDs.
4. Export OpenAPI and regenerate client types using the commands in [OPERATIONS.md](OPERATIONS.md). Review the contract changes.
5. Add independently authored sample inputs and measured language tests. The current intent baseline recognizes only its existing English/Hinglish patterns; registering display strings does not give it new-language understanding. Until supported input evidence exists, the local unknown response remains the truthful fallback.
6. Keep cloud speech unavailable for this locale until both ASR configuration and a reviewed disclosure exist, followed by account preflight and live synthetic tests. No silent provider or language fallback is implemented.
7. Run the full verification command and browser checks in the new language. Include long text, missing voices, keyboard/focus, right-to-left layout when applicable, transcript editing, cancellation and source details.

Registration changes catalogues, contract IDs and explicit imports. It does not require altering the scheme evaluator, beneficiary model, evidence admission rules or retrieval business logic. Their records still need corresponding reviewed language coverage. The existing CSS has not been validated for a right-to-left release merely because the HTML direction is supported.

## 4. Release and withdraw

Name only individually tested capabilities. UI availability, ASR quality, speech playback, health-card translation and scheme coverage are separate results. An enabled preview locale can still have no clinical coverage.

To withdraw a language, remove it from the registry, API literal and frontend imports together, regenerate contracts, rebuild and verify rejection of its requests. Do not route its requests to English silently. Withdraw a specific speech/content capability separately when only that evidence fails. Record the exact change and user-visible limitation in the phase history.

## Verification in phase 111

Regression checks cover incomplete packs, invalid Hinglish-as-ISO hints, separate speech strings, unregistered candidates remaining hidden, existing English/Hinglish answers and mocked provider payloads. No next language has been selected, translated, reviewed or measured by this phase.

## Regional suggestions (phase 123)

`frontend/src/languageSuggestions.ts` contains candidate metadata and pure selection functions. It does not register packs. Calls default to the actual enabled UI registry; the explicit enabled-set argument exists for capability integration and hypothetical test configurations. Runtime callers must pass only actual enabled packs, never the candidate catalogue. `initialLanguage` is a startup-only decision using an explicit choice, supported browser tags, then English (or the first enabled locale if English is withdrawn). It has no region parameter. `languageSuggestions` returns visual order only and retains the selected enabled locale among at most five unique choices. Unknown region profiles use enabled choices. Karnataka/Bengaluru priorities are authored product suggestions, not speaker statistics.

The pure policy has no browser storage, geolocation, network, scheme facts or UI effects. Phases 124–125 now use it for enabled quick choices and an optional manual region in App. Opt-in persistence remains pending. Planned locale metadata cannot enable ASR, TTS, content or an API language. See [the rollout and acceptance cases](LANGUAGE_REGION_PLAN.md).

## First inactive Kannada draft (phase 113)

The full AI-authored candidate is tracked under `data/locale-drafts/kn.json`, outside the enabled catalogue. Its manifest binds the complete English baseline and draft by canonical JSON digest. Run `python scripts/validate_locale_drafts.py` after any locale edits; the standard verifier and CI run it too. Do not automatically regenerate draft digests after English text changes: inspect and update the affected translation, document the change, then deliberately rebind it. [The drafting record](evaluation/KANNADA_DRAFT.md) lists integration and review work still required. A passing draft check is not permission to add its ID to the enabled registry.

## AI language comparison (phase 114)

The [Kannada review](evaluation/KANNADA_LANGUAGE_REVIEW.md) and `data/locale-reviews/kn.json` bind the full English/Kannada catalogues, the review document, current scheme component and `data/locale-drafts/resources/kn.json`. That proposal contains five whole-message preview aliases, 13 explicit scheme-button mappings, a pause-without-fact uncertainty action and 18 labelled synthetic cases. No production module imports it.

Run `python scripts/validate_locale_review.py` after editing a bound file; normal verification/CI includes it. A changed binding requires inspecting the affected meanings and updating evidence deliberately. The checker catches stale versions, missing key coverage and mapping errors; it cannot establish native fluency or clinical accuracy. Keep `ui_review: draft`, the draft manifest's final review pending, and unmeasured speech disabled. Phase 115 handles actual source-bound content; integration and real language/device checks remain separate.

## Inactive Hindi draft (phase 129)

The [Hindi drafting record](evaluation/HINDI_DRAFT.md) covers the complete 173-key interface and eight help answers in `data/locale-drafts/hi.json`. It uses `hi` / `hi-IN` and Devanagari, separately from Roman Hinglish. Its manifest entry binds the exact English baseline and Hindi draft, with AI authorship, pending review and disabled speech. The same draft validator and mutation checks cover both retained languages. Runtime choices remain English, Hinglish and the separately admitted Kannada text preview. Phase 130 must supply the Hindi meaning review, supported aliases, content overlays, admission and browser evidence before enabling its text flows.
