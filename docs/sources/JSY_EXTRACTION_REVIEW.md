# JSY extraction and source comparison

4 October 2026 · draft preparation only · no approved eligibility rule

## Evidence

| ID | Exact source | Use |
| --- | --- | --- |
| Legacy | [28-page NHM guideline](https://nhm.gov.in/WriteReadData/l892s/97827133331523438951.pdf) | Historical baseline, cover and PDF page 3 inspected visually |
| Amendment | [13 May 2013 government letter and enclosure](https://nhm.gov.in/images/pdf/programmes/jsy/imp-govt-orders/JSY_removal_of_conditionalities_13.5.13.pdf) | Superseding age/parity decision; PDF pages 2–5 inspected visually |
| Landing | [Currently served NHM JSY page](https://nhm.gov.in/nhm/index1.php?lang=1&level=3&lid=309&sublinkid=841) | Current web comparison retrieved on the review date |

The newly discovered amendment is government-authored MoHFW JSY text. The NHM attribution policy applies to the selected text; signatures and imagery are excluded. Its permission screen and actual acquisition metadata were added to the same ledgers. The current page also has a checksum snapshot, rather than an unsupported claim that today's web text will stay the same.

## Extraction limits

`pypdf 6.10.0` preserved one-based PDF page boundaries. [extraction.json](extraction.json) records per-page character counts, source/extract hashes and the inspected pages. The amendment's pages 4 and 5 yield **no text**; page 3 contains garbled existing OCR. Direct inspection of the images confirmed the effective date, 8 May 2013, on pages 3 and 4. A text-only import would omit that evidence. No new OCR was performed.

Poppler warned about missing Symbol/ArialUnicode display fonts on the text PDF pages. The inspected numbers, headings and table relationships were readable. This review does not certify all pages or clinical annexes. Administrative forms and professional care instructions in the legacy document are excluded from the proposed scheme card.

## Field comparison

| Field | Finding | Draft consequence |
| --- | --- | --- |
| Minimum age / live births | Legacy section 4.3/4.6 includes limits. Amendment page 2 removes them for HPS institutional delivery, and for home delivery across states. | Never copy the old restrictions into an executable rule; obtain independent currentness review. |
| Mother vs ASHA payment | Legacy page 3 and amendment page 2 have separate recipient columns. The web table agrees with the amendment's institutional amounts. | Do not report the combined total as money paid to the mother. Keep currency, recipient and rural/urban scope separate. |
| ASHA figures | Legacy HPS rural value is 200; amendment and web value are 600. Legacy urban ASHA is 200; amendment and web are 400. | Legacy incentives are superseded evidence, not an active value. |
| Private facilities in LPS | Amendment page 2 appears broad, while the current page lists a BPL/SC/ST condition for accredited private institutions. Legacy notes also qualify private access. | Unresolved conflict; keep private-facility eligibility null and inactive. |
| Home-delivery assistance | Amendment includes its own table and changed conditions. The current landing summary omits that branch. | Omission is not proof of withdrawal or currentness; no active home-delivery rule. |
| Geography | Legacy names and current administrative boundaries need mapping and state confirmation. | No automatic LPS/HPS classification from a user's state yet. |
| Documents and application | Old guideline includes forms and process details; current page is incomplete for present local practice. | Current checklist and application steps stay null. |

This is a source comparison, not current benefit advice. A government order explains some differences but does not resolve every conflict or establish a complete current state-specific process. Phase 047 can prepare a reviewable record with explicit unknown fields; phase 048 originally required independent review. The later user-authorized AI review and current conclusions are recorded in [JSY_AI_REVIEW.md](JSY_AI_REVIEW.md).

## Reproduce the extraction

Install optional source tooling separately with `python -m pip install --require-hashes -r tools/sources/requirements.lock`. This dependency is not installed in the application container. Acquire the registered PDF, then run:

```text
python scripts/extract_source.py nhm-jsy-guideline-legacy
python scripts/extract_source.py nhm-jsy-amendment-2013
```

Originals and extracted text remain in ignored `data/raw`. The script checks source digests and prints quality metadata; it never changes approval or adds content to the live manifest. Re-render pages with an available PDF renderer when checking tables or image-only pages. Compare the same bytes identified by the register.
