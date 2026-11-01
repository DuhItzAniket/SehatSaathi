# Team presentation handout

[Download the Word guide](SehatSaathi_Team_Demo_Guide_2026-11-02.docx) for the 2 November 2026 laptop demonstration. The matching copy is in the user-facing Downloads/SehatSaathi folder. The four pages cover roles/setup, a five-minute demonstration, architecture/privacy, likely questions and fallback actions. It includes automatic quiet-pause stopping and explicit transcript confirmation.

Source: `tools/presentation/build_handout.py`, run with the Codex bundled Python and python-docx. The skill artifact marker was run once before creation. The packaged LibreOffice renderer was attempted and failed because soffice.exe is not installed. The installed Microsoft Word then rendered the DOCX to an internal PDF; bundled pypdfium2 rendered all four pages to PNG for visual inspection. A default template title border was removed and the final four pages were rendered and inspected again. No clipping, missing Hindi glyphs, broken rows or extra pages remained. Render intermediates are ignored in work, not deliverables.

The OOXML content and paragraph-border checks passed, and the Downloads copy matches the committed document's SHA-256. No participant data, key, personal names or invented reviewer approval is included. The document describes the actual local demo; cloud AI and additional languages remain in progress. Current JSY and care refresh deadlines are included.

CI repair, 2 November: the source-boundary checker now inspects the exact reviewed DOCX as OOXML, including text split across runs and relationship targets. Unknown or changed binaries remain rejected. Four regression tests cover the document boundary. Full verification passed with 575 backend and 190 frontend tests.

Phase 140 revision updates automatic submission, Hindi quick choices, experimental Groq speech and its dated usage cap. The bundled python-docx builder and Word renderer preserve the four-page layout. The Downloads copy is the forwarding artifact; only the reviewed DOCX is committed, not intermediate PDF/PNG files.
