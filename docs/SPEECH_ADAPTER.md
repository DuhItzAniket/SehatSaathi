# Speech adapter

The implementation uses the [documented Groq transcription endpoint](https://console.groq.com/docs/speech-to-text), checked 4 October 2026: HTTPS multipart upload to `/openai/v1/audio/transcriptions`, model `whisper-large-v3`, JSON response and temperature zero. English supplies `en`; Hinglish omits the language hint rather than sending the product locale as an invalid ISO code. Actual code-mixed recognition quality is unmeasured.

The adapter has a fixed destination, a server-side bearer key, no redirects, no environment proxy inheritance, bounded response size, connection/read timeouts and a total 20-second deadline. It never sends history, filenames from users or an extra medical prompt. Empty, malformed and overlong transcripts fail rather than silently truncating words. No confidence percentage is invented from the response.

There is no automatic retry or fallback. Provider errors return local error codes without keys or response bodies. The adapter is an internal transport: the route must check ownership, disclosure consent, account approval, media validity and budget before calling it. All tests in this phase use HTTP mocks and synthetic bytes. No key was configured and no provider quality or latency measurement was performed.
