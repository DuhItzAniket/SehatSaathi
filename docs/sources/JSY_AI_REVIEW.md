# Phase 048: JSY source review

**Decision: review complete, with unresolved fields retained.** Reviewed by Codex on 4 October 2026 as an AI source review, under the user's revised requirement. No independent human or clinical review is claimed.

The corrected [version 2 draft](drafts/jsy-v2.json) and [review record](reviews/jsy-048.json) are the outputs. The record binds the exact bytes of the original and corrected drafts with SHA-256 digests, identifies every source version, and records a decision for all 13 fields and eight payment rows. The original version 1 remains unchanged.

## Requirement change

The user explicitly removed the independent-reviewer requirement for this informal project and asked Codex to perform phase 048, then stop for approval. The roadmap now states this acceptance criterion honestly. This changes who performs this source review; it does not establish missing facts, resolve conflicting documents by assumption, or assert that later implementation/testing phases have occurred.

## Sources inspected

| Source | Inspection and relevance |
| --- | --- |
| [NHM JSY page](https://nhm.gov.in/nhm/index1.php?lang=1&level=3&lid=309&sublinkid=841) | Checked the previously acquired 4 October, 07:31 UTC HTML snapshot against its recorded digest. Read the description, eligibility table, payment table and footnotes. Web retrieval/search also exposed the same substantive content. |
| [2013 amendment](https://nhm.gov.in/images/pdf/programmes/jsy/imp-govt-orders/JSY_removal_of_conditionalities_13.5.13.pdf) | Verified stored digest; read pages 1–2 and visually inspected pages 2–4. Confirmed table alignment, footnotes and the date in the scanned letters. |
| [Legacy guideline](https://nhm.gov.in/WriteReadData/l892s/97827133331523438951.pdf) | Verified stored digest; visually inspected pages 3 and 6, including sections 4.3–4.6 and 4.11. Clinical annexes were outside this review. |
| [NHM orders index](https://nhm.gov.in/index1.php?lang=1&level=1&lid=557&sublinkid=805) | The retrieved index still lists the removal-of-conditionalities item. Listing a document does not certify the currency of every related provision. |

Two direct attempts to refresh the JSY page returned an HTTP 200 response containing a 69-byte database error. The later attempt's timestamp and digest are recorded. The error was not ingested as source content, and no existing acquisition record was overwritten. A bounded official-source search did not establish a newer controlling replacement; it does not prove that no newer national or state order exists.

## Decisions and corrections

**Four descriptive fields supported:** name, abbreviation, country and the English description. The description now explicitly refers to eligible women, avoiding a universal payment promise.

**Eight payment observations supported:** the amendment and saved NHM table agree on the following institutional-delivery packages. These are source observations, not individual eligibility or payment decisions.

| Category | Area | Mother, INR | ASHA, INR |
| --- | --- | ---: | ---: |
| LPS | Rural | 1,400 | 600 |
| LPS | Urban | 1,000 | 400 |
| HPS | Rural | 700 | 600 |
| HPS | Urban | 600 | 400 |

Corrected the draft to preserve the ASHA package components: rural 300 + 300 and urban 200 + 200 for antenatal care and facilitating institutional delivery. Keep those packages separate from the mother's amount. The draft now labels each row's limited scope and stores stable row identifiers for review tracking.

**Nine fields remain unresolved:** complete eligibility, document checklist, application steps, application URL, current jurisdiction mapping, the complete rule's effective-from/expiry dates, Hinglish wording and the current home-delivery branch. Their null values have specific evidence gaps; absence of evidence is not treated as ineligibility.

## Answers to the six review questions

1. **Currency:** The acquired amendment is dated 13 May 2013 and takes effect from 8 May 2013. This confirms that amendment's chronology. It does not establish the validity interval of a complete present-day rule or every state implementation.
2. **Private facilities:** The amendment's LPS row is broad; the NHM page lists a BPL/SC/ST condition for accredited private facilities. The older guideline also conflicts internally: page 3 note 1 requires certification while page 6 section 4.11 describes a broader LPS exception. Keep this branch unresolved until an applicable controlling order clarifies it.
3. **Amounts:** All eight recipient-specific observations match the two cited tables. Corrected the missing ASHA components. Do not use combined table totals as the mother's benefit or infer facility-specific ASHA entitlement from the amount alone.
4. **Geography:** Retain the sources' category labels. Do not automatically map historical state names or reorganized territories to current jurisdiction IDs without applicable evidence.
5. **Documents and application:** The legacy forms and referral requirements do not establish a complete current state-specific checklist or application channel. Keep these fields unavailable.
6. **Review window:** Bind this decision to the exact draft/source digests. Set 3 November 2026 as a project-selected 30-day recheck deadline, with an earlier recheck if sources change and before activation. This is an engineering review interval, not an official scheme expiry.

## Consequence for implementation

Phase 048 is complete under the revised AI-review criterion. The source-supported description and corrected observations are ready for later implementation decisions. The draft stays outside the shipped knowledge directory; all its capability flags remain false. Phase 061 remains the separate scheme-rule implementation/admission checkpoint. No application behavior changed in this phase.

Validation checks source hashes, page references, exact draft digests, complete review coverage, explicit AI identity, inactive status and component totals. Automated checks cannot determine the semantic truth of a source; that comparison is recorded above. The five regression cases exercise changed drafts, false independence, missing field decisions, unintended admission and incorrect ASHA component totals.

## Verification result

The full local verification passed: 127 backend tests, 30 frontend tests, source/review validation, OpenAPI synchronization, generated types, TypeScript and the production build. The five new regression cases passed. No source record was added to the runtime knowledge manifest.
