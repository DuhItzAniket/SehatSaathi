# Optional local speech

## Purpose and scope

The optional worker runs Whisper tiny on the computer serving the app. It provides experimental English transcription without a cloud account. It is separate from the default API environment and container. Phase 121 added the worker; phase 122 connected it to the app. Adding the worker does not enable any cloud or medical capability.

The model is the [SYSTRAN CTranslate2 conversion](https://huggingface.co/Systran/faster-whisper-tiny/blob/d90ca5fe260221311c53c58e660288d3deb8d356/README.md) of Whisper tiny, with revision and five artifact hashes in `tools/local-speech/model.json`. Its model card declares MIT. The original [Whisper license](https://github.com/openai/whisper/blob/main/LICENSE) and [faster-whisper license](https://github.com/SYSTRAN/faster-whisper/blob/v1.2.1/LICENSE) apply to their respective components. Model weights are downloaded separately, excluded from Git and the container, and not redistributed here. All five files total 78,205,610 bytes.

The [faster-whisper documentation](https://github.com/SYSTRAN/faster-whisper/tree/v1.2.1) describes CPU int8 execution and local model directories. Our configuration uses two CPU threads, beam size one, English transcription, voice activity filtering and no preceding-turn context. Neither provider benchmarks nor the model's multilingual catalogue are treated as app evaluation results.

## Setup on this Windows preview

From the repository root:

```powershell
uv venv work/local-speech-venv --python .venv/Scripts/python.exe
uv pip sync --python work/local-speech-venv/Scripts/python.exe --require-hashes tools/local-speech/requirements.lock
.venv/Scripts/python.exe scripts/fetch_local_speech_model.py
.venv/Scripts/python.exe scripts/smoke_local_speech.py --worker-python work/local-speech-venv/Scripts/python.exe
```

The first two steps install an isolated optional environment. The third is the only model download step. It fetches a pinned revision, verifies sizes and SHA-256 hashes, and refuses conflicting existing files. Keep the model directory under operator control and restart after changing model files. Do not put personal recordings in the repository.

## Execution and privacy boundaries

- Startup verifies model hashes and runs an actual load check. Missing or incompatible dependencies keep local speech unavailable.
- Normalized mono 16 kHz PCM travels to a short-lived worker through stdin. The transcript returns through stdout. The worker writes no recording or transcript file.
- Inference uses an absolute local model directory, offline Hub settings and disabled telemetry. Python socket connection, lookup and bind events are denied in the worker. This is defense in depth, not an OS network sandbox; deployments needing that guarantee must also deny worker egress at the OS/container boundary.
- Provider keys and application configuration are excluded from the child environment. Worker diagnostics are discarded; errors return a generic unavailable state.
- Each job has a 25-second timeout and a 16 KiB output bound. Timeout or request-task cancellation kills and waits for the worker. Input is at most 4 MiB/30 seconds; output at most 2,000 characters. Silent input is rejected when voice activity filtering finds no speech.
- Only English is accepted by this adapter. No automatic provider fallback occurs. Hinglish typing remains available.

The retained transcript still belongs to the existing short-lived in-memory session. Users must edit/confirm it before submitting a question. This is server-local processing, not browser/on-phone offline processing. OS paging and crash dumps are outside the application's no-file-write guarantee.

## Evidence, 4 October 2026

An actual local Windows run loaded the pinned model, transcribed one generated English app-help sentence exactly, and rejected two seconds of generated silence. The fixture says: “How does this app work? I want to type a question.” No microphone, human recording or cloud transcription was used. Timing is a single local smoke observation, not a latency benchmark.

Eleven automated worker tests cover fragmented output, malformed/oversized output, wrong language, timeout, cancellation, model mismatch and secret-free child configuration. Real speakers, rural accents, medical terms, noise, Hinglish and target phones remain unevaluated. Whisper can produce incorrect words; local execution does not make its content trustworthy.

## Start the app with local speech

For the prepared Windows laptop, double-click `Start Demo.cmd` or run `.venv/Scripts/python.exe -X utf8 scripts/demo.py`. This builds the interface and serves it with the API and explicitly enabled local speech on port 8787. See [LAPTOP_DEMO.md](LAPTOP_DEMO.md). The lower-level development setup below is still available.

Stop the existing owned API process before starting its replacement. In that terminal, set these process-scoped variables and start one localhost API worker:

```powershell
$env:SEHAT_ENABLE_TRANSCRIPTION='1'
$env:SEHAT_SPEECH_ENGINE='local-whisper'
$env:SEHAT_LOCAL_SPEECH_PYTHON=(Join-Path (Get-Location) 'work/local-speech-venv/Scripts/python.exe')
$env:SEHAT_LOCAL_SPEECH_MODEL=(Join-Path (Get-Location) 'data/models/whisper-tiny')
.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8001 --no-access-log
```

The Vite preview on port 5173 uses this API. Capabilities must report `transcription_mode: local`, `transcription_provider: Local Whisper`, and only `en` in `transcription_languages`. Missing configuration or failed model preflight keeps transcription unavailable. Unknown engine names are rejected; local errors do not call Groq. The Docker image remains a transcription-disabled preview and does not contain the optional environment or weights.

In a separate terminal, verify the actual API without using a microphone:

```powershell
.venv/Scripts/python.exe scripts/smoke_local_speech.py --worker-python work/local-speech-venv/Scripts/python.exe --base-url http://127.0.0.1:8001
```

The script first checks the server advertises local mode, then submits only newly generated app-help speech. It checks repeat-upload behavior, editable transcript confirmation, a confirmed local help answer and rejection after session clear. To disable either speech mode, set `SEHAT_ENABLE_TRANSCRIPTION=0` and restart the owned API. Local mode has no billable-provider ledger; disarming a Groq ledger does not stop local work.

One local job may run at a time. The route polls for disconnect, expired/cleared ownership and beneficiary changes while a job runs. Cancellation releases the worker and its capacity. Existing per-session rate and attempt limits remain in force.

Phase 122 passed the full suite: 122 backend tests, 30 frontend tests, contract/type checks and a production build. Its actual HTTP smoke transcribed the 4.9084375-second synthetic clip in 1.563 seconds, including validation and worker startup, on this Windows machine. That single observation has no percentile or device-generalization claim. Browser inspection verified the local disclosure and Hinglish-unavailable message. Real microphone permission, recording hardware and the complete browser speech journey still need a user/device test.
