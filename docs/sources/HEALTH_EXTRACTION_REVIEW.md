# Health extraction inspection

Phase 050, 9 October 2026. Codex performed this AI source inspection. It is not a claim of a human study or clinical qualification.

## What was checked

The [acquired guidance](HEALTH_ACQUISITION.md) was extracted with pypdf 6.10.0, retaining all 97 PDF page boundaries. The source and extraction digests are in [extraction.json](extraction.json). Rendered PDF pages 1, 13–17, 21 and 73 were inspected; other pages have not all been visually checked. The [structured inspection](health-extraction-review.json) records exact sections, qualifiers and exclusions.

| Candidate passage | Exact location | Result |
| --- | --- | --- |
| Children washing hands before meals | PDF 14, printed 10, section 7.1.3(iv) | Prose is legible and extraction order matches. Preserve soap, water, timing and school/Anganwadi setting. |
| Caregiver handwashing | PDF 21, printed 17, key-message box | Preserve all three occasions: before food preparation, before feeding, after cleaning a child's stool. Soap is explicit; page 14 supports water. |
| Asking a health worker | PDF 21, printed 17, contact bullet | Preserve ASHA or ANM and the childhood-diarrhoea context. This does not establish appointment availability or a triage pathway. |

## A meaningful extraction failure

All pages contain some extracted text, but this does **not** mean the document was fully extracted. The clinical flowchart on PDF page 16 is absent from its text. Page 17 has only 127 extracted characters—the headings—while its rendered image contains two dense age-specific treatment tables. Those charts and surrounding treatment protocols are excluded. No OCR, diagnosis rules or medication advice was inferred from them.

The Hindi slogan also contains character substitutions. The contents page has a broken bookmark. Source locators therefore use inspected PDF page numbers and section names; the selected printed pages have a four-page offset. The appended statistics start on PDF page 73 and stay outside the card scope.

## Qualifiers that must survive future work

The return-to-care bullet on page 21 is conditional on signs developing during treatment. It is not a complete initial emergency assessment. Feeding instructions include an already-breastfed condition. The ORS storage instruction has a no-diarrhoea condition; it does not recommend preventive administration. Campaign distribution quantities on page 13 must not become a child's dosage or a present-day promise of stock.

The first cards will cover only the three passages above. Do not attach treatment instructions, infer a cure, promise prevention, supply an uninspected handwashing duration, or convert campaign dates into current guidance. These narrow hygiene/navigation drafts are separate from the unfinished clinical and emergency features.

## Verification and next step

Verified the exact source/extract binding, all 97 page records, selected text anchors and the observed 127-character chart-page gap. The production knowledge manifest still has zero records. Phase 051 drafts concise English cards with a source mapping for each sentence. Clinical currentness remains unresolved; source extraction alone does not activate a card.
