# Safety policy foundation

Automatic urgent routing remains unavailable in the app. The production corpus contains no clinical policies. Tests use invented boolean signal names and invented response text, with an explicitly synthetic admission policy.

The runner consumes typed, confirmed facts. It does not extract symptoms, negate natural-language statements or determine whether a person is safe. Future signal extraction needs independent clinical/language review and critical-case tests before connection.

Each urgent record contains its expression, priority and response inside the body covered by the content review digest. Admission runs for the current date, jurisdiction and language before evaluation. Malformed admitted payloads disable the runner. Higher priority matches are selected first; unresolved facts stay visible. Matched and unresolved results take precedence over ordinary answers. `no_match` is not an assurance that no emergency exists.

Manual emergency contact help remains separate from automatic detection. No clinical risk label, diagnosis or treatment recommendation is inferred by the current keyword demo.
