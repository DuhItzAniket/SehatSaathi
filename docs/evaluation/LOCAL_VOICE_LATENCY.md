# Local voice processing measurements

Phase 086 · 1 November 2026. Independent measurement of the installed laptop speech route, while cloud-provider evaluation phases remain pending.

Ran `scripts/measure_local_voice.py` once with 20 repetitions of a freshly generated Windows voice saying the fixed public app-help phrase. All 20 transcriptions matched exactly. The 4.908-second sample is synthetic; it is not a participant recording or a language-accuracy dataset. Results are retained in [the measured JSON](local-voice-latency.json).

| Processing stage | p50 | p95 | Maximum |
| --- | --- | --- | --- |
| Media validation/decoding | 0.3013 s | 1.5521 s | 2.1311 s |
| Worker start/model load/transcription | 1.3580 s | 1.9480 s | 4.4372 s |
| Local answer composition | 0.0042 s | 0.0074 s | 0.0112 s |
| Combined processing | 1.6712 s | 3.7408 s | 4.6043 s |

Percentiles use nearest rank over all 20 samples, with no discarded warm-up or outlier. Stage percentiles cannot be added to obtain the total percentile. Model/decoder preflight took 2.5794 seconds separately. First-call total processing was 3.7408 seconds. Subsequent worker p50 was 1.3580 seconds and p95 4.4372 seconds across 19 calls; the different sample size changes the nearest-rank position.

Every transcription launches a new process and loads the model. There is no persistent warm inference worker. The operating system may already have cached model files from the earlier smoke tests, so this is a fresh-process measurement, not a cold-machine benchmark. Browser rehearsal and other verification also ran on the laptop; this is representative development contention, not an isolated performance lab. The slower sample is retained.

Recording time, user review, HTTP transport, rendering and speech playback are excluded from these stage measurements. Separately, the actual HTTP smoke for the same synthetic phrase took 1.719 seconds for one transcription, with confirmation and session-clear checks. Do not present either measurement as a universal tap-to-answer promise. No phone, rural-network, human speech, Hinglish or cloud latency percentile is established. A presenter should expect a short processing pause and always review the words.
