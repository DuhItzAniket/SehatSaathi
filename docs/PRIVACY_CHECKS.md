# Privacy verification

Synthetic tests check owned-session isolation, failed cross-session deletion, no echo of submitted validation values, no application-log echo, request size bounds, foreign-origin rejection and no-store/nosniff/no-referrer headers, including early rejections. The client test checks that text and bearer secrets stay out of URLs and browser storage, with credentials omitted and caching disabled.

Source checks reject known provider-key/private-key patterns, accidentally tracked raw recordings/runtime databases, non-UTF-8 text, client references to server secret names and unreviewed browser persistence. This deliberately small scanner is not a penetration test or proof that every possible secret is absent. Logs from hosting proxies and platform infrastructure require separate configuration and review.

Hidden-page handling now explicitly pauses local recording playback as well as microphone and speech synthesis. Clearing also cancels pending work. JavaScript and Python memory cannot provide guaranteed forensic erasure; the app avoids durable storage and expires server context rather than claiming secure wiping.

Provider retention/account settings remain unverified, so cloud capabilities stay disabled in the running preview. Clinical data and real user recordings were not used in these checks.
