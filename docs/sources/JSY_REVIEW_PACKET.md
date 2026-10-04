# JSY draft for independent review

The concrete draft is [drafts/jsy-v1.json](drafts/jsy-v1.json). It is outside the shipped content directory. Every proposed value has exact source references; missing facts are null with a reason. All capabilities are false and the review field is null.

## What is ready to review

- Official name, abbreviation, country and a short English summary are mapped to the current NHM landing page.
- Eight historical/current-page payment observations retain separate recipient, rural/urban area, state category, currency and per-delivery basis. They are observations for comparison, not an approved benefit calculator.
- Thirteen named fields identify supported draft values and unresolved evidence. Eligibility, documents, application, geography, validity and Hinglish wording remain incomplete.
- The exact source digests are bound into the draft. [JSY_EXTRACTION_REVIEW.md](JSY_EXTRACTION_REVIEW.md) explains the older guideline, amendment, missing OCR and remaining conflict.

Run `python scripts/validate_source_drafts.py` to check reference integrity and inactive status. The command verifies metadata structure, page bounds and source versions. It does not verify semantic correctness, current law or reviewer expertise.

## Required independent review

A real reviewer familiar with official scheme documents must compare the draft with the acquired sources and any applicable newer/state orders. The reviewer should resolve the six questions inside the draft, identify which fields can be supported, and leave other capabilities unavailable. A clinician is additionally needed if future wording makes clinical recommendations; this draft does not add such advice.

Record reviewer identity/role through the actual project review process, reviewed source versions, field decisions, date, expiry/recheck date and the final content digest. Corrections require a new draft version/digest. Do not copy an author's name or official signature from the source document into the project's reviewer roster.

No independent reviewer has yet signed this packet. Phase 048 remains pending. This is a concrete review request package, not a claimed approval. Later admission must use the production schema and its controlled evidence roster; a completed draft check alone cannot activate it.
