# Privacy verification

Synthetic tests check owned-session isolation, failed cross-session deletion, no echo of submitted validation values, no application-log echo, request size bounds, foreign-origin rejection and no-store/nosniff/no-referrer headers, including early rejections. The client test checks that text and bearer secrets stay out of URLs and browser storage, with credentials omitted and caching disabled.

Source checks reject known provider-key/private-key patterns, accidentally tracked raw recordings/runtime databases, non-UTF-8 text, client references to server secret names and unreviewed browser persistence. This deliberately small scanner is not a penetration test or proof that every possible secret is absent. Logs from hosting proxies and platform infrastructure require separate configuration and review.

Hidden-page handling now explicitly pauses local recording playback as well as microphone and speech synthesis. Clearing also cancels pending work. JavaScript and Python memory cannot provide guaranteed forensic erasure; the app avoids durable conversation storage and expires server context rather than claiming secure wiping.

Phase 126 adds an explicit, optional language preference. Only an enabled locale code is stored, and only after Remember is pressed. A separate Forget removes it; clearing a conversation keeps it. [The reviewed storage scope](privacy/LANGUAGE_PREFERENCE.md) explains failure behavior and the exact source-bound exception to the persistence checker. Questions, recordings, tokens, area choices and scheme facts remain excluded.

Provider retention/account settings remain unverified, so cloud capabilities stay disabled in the running preview. Clinical data and real user recordings were not used in these checks.
