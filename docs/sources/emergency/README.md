# Emergency source packet

Prepared 10 October 2026. Phase 057 is evidence preparation, not an enabled emergency detector. Start with `packet-v1.json`; it contains three source records, six scoped passages and ten synthetic questions for policy review.

## Evidence and access

- [MHA ERSS description](https://www.mha.gov.in/en/commoncontent/emergency-response-support-system-erss): full page read using the web reader. The 112 home/about sites timed out in both web and local retrieval. MHA provides an alternative official contact source. No dispatch or phone-call experiment was performed.
- [NHM patient transport page](https://www.nhm.gov.in/index1.php?lang=1&level=2&lid=189&sublinkid=1217): full page read using the web reader. Local download timed out. The packet does not invent a raw-file checksum for either web observation.
- [MoHFW guidance hosted by NHM Odisha](https://nhmodisha.gov.in/wp-content/uploads/2024/02/Emergency-OGs-at-HWC.pdf): downloaded with TLS certificate validation, 863,167 bytes, 98 PDF pages. SHA-256 `7091a0da2b42db36389e343c1709eeb28c9d9b96395e1b5fb83f2d20e30f1329`. Registered in `../acquired.json`. Metadata dates from March 2021; this is not treated as an effective date or proof of currentness. The current [NHSRC listing](https://nhsrcindia.org/operational-guidelines-management-common-emergencies-burns-and-trauma-hwc) lists the same title; byte identity was not checked.

The downloaded PDF remains in ignored `data/raw/emergency/`. No full text, logos, artwork or page screenshots are committed. Reuse permission is unresolved; short attributed analysis is for development review only. A public clinical release cannot inherit an approval from this packet.

## Inspection

Extracted all pages with pypdf. Rendered and visually inspected the cover and PDF pages 11, 18, 19 and 20 with Poppler. Printed pages 5, 12, 13 and 14 correspond to the latter four pages. Checked the shaded list heading and the continued paragraph between pages 19–20; preserved professional-training qualifiers. This is a selected-page review, not a whole-document clinical audit. The packet deliberately contains no drug doses, numerical diagnostic thresholds or public procedure instructions.

## Interpretation questions

Official source facts and app interpretation are different evidence. The sources do not specify how software should interpret negation, uncertainty, tense, family-member references, mixed languages or incomplete speech transcripts. The ten synthetic examples are questions for phase 058, not medically labelled cases or real participant data. Phase 059 will define an explicitly synthetic regression set after policy review.

## Reproduce the checks

Run `.venv/Scripts/python.exe scripts/validate_emergency_packet.py` and `.venv/Scripts/python.exe -m pytest backend/tests/test_emergency_packet.py`. The full verification script also runs both. Downloaded-byte integrity is checked when the local raw file exists. Clean CI checks registry bindings without pretending to redownload the source. Mutations cover accidental activation, missing mappings, changed digests, invalid pages, duplicate IDs, fabricated web digests, unlabelled participant data and extra fields.

Next: review the proposed assertion/negation/ambiguity behavior under the user's AI self-review instruction. Runtime sources and clinical capabilities remain unchanged.
