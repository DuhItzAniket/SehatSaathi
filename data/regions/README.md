# Approximate browsing-area boundaries

Only Karnataka is currently bundled. The outline supports an optional area suggestion for arranging language buttons. It is not used to decide residence, scheme eligibility, an emergency, travel directions or an official jurisdiction. Bengaluru remains a manual product-region choice; this state file cannot establish city membership.

## Source and attribution

- **geoBoundaries / William & Mary geoLab**, India ADM1 `IND-ADM1-1811400`, pinned release commit `9469f09`: [source metadata](https://www.geoboundaries.org/api/current/gbOpen/IND/ADM1/) and [downloaded simplified GeoJSON](https://github.com/wmgeolab/geoBoundaries/raw/9469f09/releaseData/gbOpen/IND/ADM1/geoBoundaries-IND-ADM1_simplified.geojson).
- Source credited by that metadata: **DataMeet India community, Election Commission of India**. [DataMeet dataset repository](https://github.com/datameet/maps).
- The pinned metadata reports **CC BY 2.5 IN** for the original source: [licence](https://creativecommons.org/licenses/by/2.5/in/). geoBoundaries' [usage guidance](https://www.geoboundaries.org/) specifies **CC BY 4.0** with acknowledgement: [licence](https://creativecommons.org/licenses/by/4.0/). Both attributions/licence links are retained in the app's Map source disclosure and this record. DataMeet's current repository separately describes its data under CC BY 4.0; that does not rewrite the older metadata field.
- Citation: Runfola, D. et al. (2020), *geoBoundaries: A global database of political administrative boundaries*, PLoS ONE 15(4), e0231866. [Publication](https://doi.org/10.1371/journal.pone.0231866).

Downloaded and inspected 14 October 2026 by Codex. The actual source contains 36 features and is 5,103,747 bytes. SHA-256 is in `provenance.json`. Selected the unique feature with `shapeISO: IN-KA`, named `Karnātaka`, ID `1811400B56841107211215`. Kept its 4,917 polygon vertices unchanged; removed other states and unneeded properties; added the existing product ID `IN-KA`. There was no additional rounding, simplification or inferred city boundary. Selection/extraction is the adaptation; no source endorsement is claimed.

The upstream year field says **2011**, while source update/build metadata says **2023**. These values are preserved as upstream metadata, not presented as evidence of an official current boundary. A 5 km refusal margin plus the browser's reported accuracy reduces risky boundary matches; this chosen engineering margin is not a measured error bound. Poor fixes, borderline points and unlisted areas fall back to manual selection. The user must confirm even an interior match.

## Reproduce and review

Download the pinned GeoJSON to ignored `work/location-source.geojson`, then run:

```powershell
.venv/Scripts/python.exe scripts/prepare_region_boundary.py work/location-source.geojson
.venv/Scripts/python.exe scripts/validate_region_boundary.py
```

The first command refuses changed source bytes and requires the exact selected feature/properties. The validator checks packet identity, polygon structure and source/use-review fields. It runs in normal verification/CI. Hashes establish identity, not geographic accuracy. Data stays separate from clinical/scheme admissions.

To extend coverage, obtain a permitted boundary for the exact area level, retain attribution and version evidence, review geometry and uncertainty policy, and add tests and an authored region profile. No live service or mutable upstream URL is consulted by the user's app. Coordinate processing happens within the browser after the static lookup module loads.
