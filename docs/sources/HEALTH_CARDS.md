# First health card drafts

Version 1, 9 October 2026. Written by Codex (AI). These drafts are inactive and have not yet completed the card review. They cover general hygiene and health-worker navigation; they are not a treatment library.

Update after phase 052: the English wording completed an [explicit AI source review](HEALTH_AI_REVIEW.md). The original version remains unchanged for traceability. No card was activated.

## English drafts

### When should I wash my hands?

Wash your hands with soap before preparing food, before feeding your child, and after cleaning up your child's poo.

Evidence: PDF page 21, printed page 17, caregiver handwashing bullet. All three occasions and their before/after order are retained.

### Before your child eats

At school or an Anganwadi centre, help children wash their hands with soap and water before eating.

Evidence: PDF page 14, printed page 10, section 7.1.3(iv). Keep the setting, soap, water and before-meal timing. Uninspected poster steps and handwashing duration are not added.

### Who can I ask?

For advice about diarrhoea in your child, contact your ASHA or ANM health worker.

Evidence: PDF page 21, printed page 17, contact bullet. This is general navigation. It must not act as automated urgent assessment, advice to wait, a booking confirmation or a promise of supplies.

## Roman Hinglish drafts (phase 053)

Update after phase 054: these translations completed an [AI meaning review](HINGLISH_HEALTH_REVIEW.md). Native-user understanding and speech quality remain unmeasured; no card was activated.

- **Haath kab dhoyein?** Khana banane se pehle, bachche ko khilane se pehle, aur bachche ki potty saaf karne ke baad sabun se haath dhoyein.
- **Bachche ke khane se pehle:** School ya Anganwadi mein bachchon ko khane se pehle sabun aur paani se haath dhone mein madad karein.
- **Salah kisse lein?** Bachche ko dast hone par salah ke liye apni ASHA ya ANM health worker se baat karein.

The [Hinglish packet](drafts/health/health-hi-en-v1.json) keeps the English card/claim IDs, audiences, source references and scope limits. Its translation pointer records the exact reviewed English digest. Display text uses Roman letters; the language is still `hi-en`, separate from any speech-provider language code. This adds no Hinglish transcription or playback capability.

Checks reject missing cards/claims, changed page mappings, a changed English source, added digit-based numeric values and non-Roman display letters. Numbers written as words, missing negation and other meaning errors still require the phase 054 review; a structural pass cannot certify translation quality.

## Attribution and traceability

Adapted from Government of India, Ministry of Health and Family Welfare, *STOP Diarrhoea 2025 Campaign: Operational Guidelines*, [official DHS Kerala copy](https://dhs.kerala.gov.in/wp-content/uploads/2025/06/document-4-100.pdf), acquired 9 October 2026. This is an attributed adaptation, without an endorsement claim. The exact original file and scope are documented in [HEALTH_ACQUISITION.md](HEALTH_ACQUISITION.md).

The [English packet](drafts/health/health-en-v1.json) stores each displayed sentence once, as a claim with page/section evidence. It also records the exact source version, inspection digest, audience and limits. A later renderer should assemble the answer from those claims, so a separate free-text body cannot quietly diverge from the mapped sentences. Titles are prompts, not additional health claims.

## Checks and next step

`scripts/validate_health_cards.py` rejects missing evidence, changed source/inspection identity, withdrawn permission, out-of-scope pages, duplicate IDs, unknown schema fields and activation flags. It runs with the normal verification command. Structural validation does not prove that a sentence follows from its evidence; phase 052 performs the labelled AI meaning review and binds it to the exact packet bytes.

No medical numbers, treatment, symptom rules, infant feeding advice or campaign promises were added. The app's production knowledge manifest remains empty. Source currentness and real-user understanding have not been established by these drafts.
