# Kannada content translation review

## Phase 128 consumer review, 15 October 2026

Codex AI comparison: the parent packet and all nineteen translated values are unchanged. Moved the existing packet-load, version calculation and optional Kannada overlay into `load_localized_scheme`, shared by discovery and screening. Both callers still require current parent admission and the exact Kannada overlay; absent, altered or stale evidence returns unavailable. Screening still computes the version from the original packet before translation, and retains the same outcome, evidence, document and application construction. Discovery exposes only this admitted branch's version, evidence and limits after an explicit place choice. It adds no eligibility decision, source refresh or translated advice. Synthetic cross-language comparisons and missing-overlay/parent cases cover the shared path. Rebound the consumer and document digests after inspecting that refactor; source refresh deadlines and lack of native/official approval remain unchanged.

13 October 2026 · Phase 115 · Codex AI self-review, authorized by the user.

## Result and scope

Three inactive hygiene/navigation cards and all 19 user-facing JSY text values have Kannada drafts and an AI meaning comparison. Kannada remains unavailable in the running app. This checkpoint does not establish native fluency, audience comprehension, clinical approval or government approval. No team examples or recordings were used.

- [Health draft](../sources/drafts/health/health-kn-v2.json) preserves the reviewed English card/claim IDs, evidence pages, source version, use limits and disabled capabilities. The [health review](../sources/reviews/health/health-kn-115.json) binds original and final files and records each claim's back-translation. The advice-card title was clarified during review.
- [Scheme draft](../../data/locale-drafts/content/kn-jsy-up-public.json) preserves the complete rule, canonical answers, field meanings, source/permission metadata, document choices and application-step identities. Its 19 strings cover the title, three outcomes, two overall limits, document introduction/two labels/three limits, two step titles/two step bodies/two application limits, and the separate unavailable message.
- [Content review](../../data/locale-reviews/kn-content.json) records a back-translation and meaning check for every scheme value. It binds the scheme draft, parent admission, health review, this document and the current scheme consumer.

## Meaning comparison

The handwashing cards keep all before/after occasions, soap, the child's context and the school/Anganwadi setting. The navigation card retains ASHA **or** ANM, with no treatment, waiting interval or availability promise. Audience descriptions and use limits were also compared. Original English attribution and engineering qualifier notes stay available for reviewers.

The JSY messages distinguish a possible match, unanswered questions, unsupported scope and unavailable checks. Missing information, missing cards and being outside the supported branch never become benefit rejection. The draft preserves the saved date, government-facility restriction, general-ward canonical choices and Uttar Pradesh scope. Kannada language and Karnataka browsing area cannot change those facts. No payment amount, substitute document or application portal was added.

JSY, MCH, ASHA and ANM identifiers stay in Latin letters alongside Kannada. MCH has not been silently changed to MCP. Native speakers still need to assess terms such as ಭೇದಿ (diarrhoea), ಮಲ (stool), ಅರ್ಹತೆ (eligibility) and ನೋಂದಣಿ (registration), including the usefulness of these acronyms. No spoken-pronunciation finding is recorded.

## Source observations

The reviewed English health packet remains bound to the saved 9 October acquisition and earlier page inspection. On 13 October, reopening the [official DHS Kerala copy of the national 2025 guidance](https://dhs.kerala.gov.in/wp-content/uploads/2025/06/document-4-100.pdf) corroborated the selected school/Anganwadi handwashing passage on PDF page 14 and caregiver handwashing/contact-navigation passage on page 21. Surrounding treatment tables and regimens remain outside these cards. This observation does not establish current clinical validity of the 2025 guidance.

The [NHM JSY page](https://nhm.gov.in/nhm/index1.php?lang=1&level=3&lid=309&sublinkid=841) was reachable on 13 October and still listed Uttar Pradesh in the selected LPS branch and the government facility types used by the existing rule. Its footer date is not treated as a policy effective date. The app's saved **4 October 2026** source date is unchanged. The [legacy guideline URL](https://nhm.gov.in/WriteReadData/l892s/97827133331523438951.pdf) could not be reopened by the web tool in this session; document and registration notes therefore use the existing saved evidence and prior page reviews. PDF page 2 assigns registration/facility assistance to ASHA, and page 3 section 4.2 names JSY and MCH cards. The parent admission validator checks the saved source hashes when raw files exist locally. No current Uttar Pradesh checklist or local process is inferred from this limited evidence.

## Verification and limits

`python -m scripts.validate_content_translations` checks the parent admission, exact rule/evidence projection, complete string/review inventories, Kannada script, digits, protected names, unchanged source versions and exact review bindings. The health validator now supports Kannada alongside English and Roman Hinglish. Mutation tests exercise changed rules, sources, dates, names, missing strings, false approvals and edits after review.

These checks catch structural drift; they cannot prove that a sentence has the right meaning. The AI comparisons above are fallible and are not independent reviews. Source refresh remains due **3 November 2026** for JSY and **8 November 2026** for the health drafts. A translation review does not extend either date. Offline CI validates the parent at its recorded review date; the live scheme still applies its own expiry check.

## Next integration boundary

Bring forward eligible phase 117 text work after this checkpoint. It must explicitly integrate supported capabilities, update language contracts, preserve reset/person/location boundaries, and test the phone journey. The backend currently has an English/Hinglish unavailable response; the prepared Kannada version must be wired explicitly before any Kannada scheme activation. Inactive drafts are not runtime fallback resources.

Phase 116 still needs real Kannada speech/device evidence. Health content, emergency interpretation, speech and unsupported jurisdictions remain disabled. A complete Kannada emergency-contact journey requires its own sourced wording and admission checks. The team data collection continues independently; synthetic validation cases do not count as human language evidence.

### Phase 117 follow-up, 14 October

The prior sections record the phase 115 inactive checkpoint. The scheme consumer was compared again when adding an explicit Kannada overlay. Its unavailable message equals the reviewed Kannada value, the parent rule version stays unchanged, and invalid parent/translation evidence returns unavailable without Hinglish fallback. The consumer and this note were rebound after that comparison. Separate phase 117 admission copies the reviewed text into runtime assets; the historical drafts and AI review records do not themselves grant activation. Health cards remain inactive.
