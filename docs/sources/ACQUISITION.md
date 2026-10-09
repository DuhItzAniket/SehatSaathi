# Acquired source register

Phase 049 adds the [first health-source acquisition](HEALTH_ACQUISITION.md): a distinct DHS Kerala compilation of the 2025 MoHFW STOP Diarrhoea guidance. Exact bytes and scoped reuse evidence are recorded separately from the JSY sources below.

The first scheme artifact is the official 28-page JSY features/FAQ PDF. [acquired.json](acquired.json) records its exact URL, final URL, UTC retrieval time, 517,508-byte size, SHA-256, access method, local path and permission evidence. The printed edition and official effective dates are unknown. Its 2012 PDF creation metadata must not be treated as an effective date.

Original bytes are stored locally under ignored `data/raw/sources`, named by their checksum. They are not bundled into the web app or pushed to GitHub. For reproducible acquisition from the repository root:

```text
python scripts/fetch_approved_source.py nhm-jsy-guideline-legacy
```

Use the project virtual environment interpreter. The tool accepts only an artifact ID in the permission ledger with a permitted text-reuse decision. It checks HTTPS origin, size, PDF signature and the previously inspected checksum. Changed remote bytes stop acquisition for renewed review. It never activates content, overwrites conflicting stored bytes or replaces the evidence ledger automatically.

The permission-held parent immunisation FAQ was passed to this command as a negative check; it was rejected before download. The JSY artifact's local bytes and size were checked against the returned metadata, and Git confirmed the raw path is ignored.

Selected text must carry attribution to the Government of India, Ministry of Health and Family Welfare, Maternal Health Division, with document title, exact source link and retrieval date. Logos and artwork are not included in the selected reuse scope. The next step compares extracted sections, tables and footnotes with the original and with the currently served scheme page. Acquisition does not establish current eligibility or independent scheme review.
