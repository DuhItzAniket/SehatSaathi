# Content admission

Production content starts empty. Synthetic fixtures live only in tests. The running conversation still uses app-help cards and the official navigation link.

`KnowledgeRecord` requires an exact source, section, publisher, version, source checksum, jurisdiction, language and effective dates. Redistribution requires explicit permission evidence. Approval binds the entire content manifest through SHA-256, so text, scope or provenance changes invalidate it.

A maintainer must independently verify the actual source bytes/checksum, permissions, review evidence and qualified reviewer identity before adding them to a controlled roster. The admission function checks metadata against that roster. It cannot establish expertise, licensing or source authenticity by itself. Do not create approval records in response to user chat input or let AI-generated names enter the roster.

Expired, future, conflicted, restricted, unreviewed, changed and synthetic records are excluded by default. Duplicate IDs reject the corpus. Clinical roles are required for health and urgent content; scheme roles for scheme content. Re-run admission at query time so a long-running process cannot serve a record after expiry. An unavailable corpus produces an explicit knowledge gap.

Future acquisition phases must preserve exact documents and permission/review evidence outside personal-data stores. No source has been admitted by this engineering phase.
