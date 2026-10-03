# One person at a time

Each owned session has its own ephemeral beneficiary context, random ID and revision. A reviewed flow must explicitly open a scope and supply its minimal required field allowlist. Changing scope discards old facts; only allowed fields can be set. Unknown decisions select one next field without requesting a general profile.

Changing the person clears facts, pending questions, active scope and cached answers. It rotates the context ID and revision. Late writes using an old revision fail. Session rate limits survive the switch. The store operation requires the same bearer ownership as other session work.

This is an engineering foundation. No current UI flow collects beneficiary facts or exposes an eligibility result. When a reviewed flow is connected, its requests must carry the revision and check it again after asynchronous work. Do not infer that a new person shares age, income or location with the previous one. Never configure identity, bank or document-number questions for this preview.
