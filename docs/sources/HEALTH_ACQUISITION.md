# First health source

Acquired 9 October 2026. This is source preparation for the development project; no health card is enabled by acquiring it.

## Exact artifact

- Publisher: Government of India, Ministry of Health and Family Welfare.
- Title: *STOP Diarrhoea 2025 Campaign: Operational Guidelines*.
- Download host: [Directorate of Health Services, Government of Kerala](https://dhs.kerala.gov.in/wp-content/uploads/2025/06/document-4-100.pdf).
- Artifact ID: `mohfw-stop-diarrhoea-2025-dhs-copy`.
- Size: 2,735,347 bytes; 97 PDF pages.
- SHA-256: `23ee04d34ea9bf385ae3bdc8b95b87975ac99631872722b5fcfbe8df3809092a`.
- Precise download timestamp, method and local checksum-named path: [acquired.json](acquired.json).

The NHM guidelines index lists the 2025 guidance. Its [national PDF](https://www.nhm.gov.in/New_Updates_2018/NHM_Components/RMNCHA/CH/Schemes/IDCF/IDCF-2025/Guidance_Document_on-STOP_Diarrhoea_Campaign_2025.pdf) was readable through web text retrieval as a 72-page document, but direct local downloads repeatedly timed out. The Kerala copy was downloaded successfully and then downloaded again through the existing checksum-enforcing acquisition command. Its cover names the national ministry. Pages 73–97 append statistical tables; this compilation has its own identity. No byte-for-byte equality with the national download is claimed.

## Permission scope and selection

The [NHM policy](https://nhm.gov.in/index4.php?lang=1&level=0&lid=13&linkid=8) allows attributed reproduction and excludes identified third-party material. Its relevant paragraph was re-read through web retrieval on 9 October and compared with the hash-verified local snapshot from 4 October. A direct policy refresh timed out; the earlier snapshot and date remain unchanged. See [permissions.json](permissions.json) for the bounded engineering reuse decision.

Select only government-authored prose in sections 7.1.2–7.1.3 on PDF page 14 and the key-message box on PDF page 21 (printed page 17). These describe hygiene and health-worker navigation in a childhood-diarrhoea context. The policy applies to the selected ministry work; no permission is inferred for unrelated Kerala website content. No separate third-party copyright notice was found in the guideline text. The cover and key-message page were rendered and inspected.

Exclude logos, drawings, signatures, page images, professional treatment tables and appended statistics. The full original stays locally for inspection, outside Git and the application image. The earlier JSI-produced parent immunisation FAQ remains held; selecting this document does not change that decision.

## Currentness and next checkpoint

The cover specifies preparatory and implementation periods in June–July 2025. These are historical campaign dates, not a current offer of supplies or a validity period for every clinical statement. Publication metadata is not an official effective date. A bounded search also found leads for a 2026 campaign; those leads have not been acquired or clinically compared. Do not call this the latest clinical guidance.

Phase 050 must compare selected text with rendered pages and record exclusions, reading order and qualifiers. Later card drafts must retain source attribution and explicit AI authorship/review status. Medication doses, dehydration assessment, infant feeding changes and automated emergency routing are outside the selected first-card scope.

## Reproduce acquisition

From the repository root with the project environment:

```text
python scripts/fetch_approved_source.py mohfw-stop-diarrhoea-2025-dhs-copy
```

The existing command checks the recorded permission, origin, size, PDF signature and exact digest. Changed remote bytes require a new inspection; the command does not admit content or rewrite the register.
