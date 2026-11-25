# SehatSaathi v2: local-AI voice assistant plan

Written 24 November 2026 for the semester-end NLP demonstration on 25 November.

## Goal

A Gemini-like, voice-first assistant for rural users. They speak in English, Hindi, Kannada, Tamil or Telugu. The app answers basic health questions and explains government health schemes in natural speech, and it can be navigated by voice: "open schemes", "call ambulance", "talk in Tamil", "find hospital near Mysuru". The phone runs a thin Android app. The student's PC runs all of the AI locally.

## Architecture

```mermaid
flowchart LR
  subgraph Phone["Android app (mobile/, Capacitor + React)"]
    MIC[Mic + on-device end-of-speech VAD] --> UP[POST /api/voice]
    PLAY[Sentence audio queue] --> SPK[Speaker]
    UI[Chat · Schemes · Health · Hospitals · Emergency · Settings]
  end
  subgraph PC["Student PC (ai_server/, FastAPI :8790)"]
    DEC[ffmpeg decode + Silero VAD trim] --> ASR{ASR router}
    ASR -->|en| WH[Whisper large-v3 GPU]
    ASR -->|hi kn ta te| IC[IndicConformer-600M CPU]
    WH --> NLU
    IC --> NLU
    NLU[Navigation intent: rules + multilingual-e5 kNN] -->|command| ACT[Action + spoken confirmation]
    NLU -->|question| SAFE[Red-flag detector]
    SAFE --> RAG[Hybrid retrieval: BM25 + dense e5 over cited KB]
    RAG --> LLM[Gemma 4 E4B via Ollama, streamed]
    LLM --> SPLIT[Sentence splitter]
    SPLIT --> TTS{TTS}
    TTS -->|PC voice| LOC[Indic-TTS FastPitch+HiFiGAN / Kokoro]
    TTS -->|online, opt-in| EDGE[Microsoft neural voices]
  end
  UP --> DEC
  ACT --> UI
  LOC --> PLAY
  EDGE --> PLAY
  LLM -. tokens/sources/actions SSE .-> UI
```

## Model choices, measured on this PC

| Component | Choice | Evidence (24 Nov) |
| --- | --- | --- |
| LLM | `gemma4:e4b` (Ollama, Apache-2.0) | Fluent native-script answers in all 5 languages, about 55 tok/s, fully on the GPU. `qwen3.5:4b` produced garbled Kannada/Tamil/Telugu and invented a medicine; `qwen3.5:9b` spills to the CPU at about 10 tok/s. |
| ASR (en, hi) | faster-whisper large-v3, int8_float16 on the GPU | Hindi on the team's recordings: WER 0.20 / CER 0.07. |
| ASR (kn, ta, te) | AI4Bharat IndicConformer-600M (MIT), CPU ONNX | Whisper on the team's recordings: kn CER 1.22, ta CER 0.76, te CER 0.54 (unusable). IndicConformer evaluation in progress. |
| TTS (local) | AI4Bharat Indic-TTS FastPitch+HiFiGAN (hi/kn/ta/te, MOS 3.7–4.0 published) + Kokoro-82M (en), CPU | Setup and measurement in progress; MMS-TTS stays as a labelled fallback. |
| TTS (online, opt-in) | Microsoft Edge neural voices (en-IN, hi-IN, kn-IN, ta-IN, te-IN) | The user approved this as an optional, clearly labelled mode. It sends the reply text to Microsoft. |
| Retrieval | multilingual-e5-base dense + BM25, reciprocal-rank fusion | A bge-m3 ablation is planned (stronger published Dravidian retrieval). |
| Knowledge | `data/kb/health/*.json`, `data/kb/schemes/*.json` | AI-compiled from cited official sources (MoHFW, NHM, PM-JAY, state portals, WHO) and fact-checked by a second agent. Not clinician-reviewed. |

The VRAM budget (6 GB) is roughly: Ollama Gemma 4 E4B about 4.4 GB plus Whisper int8 about 1.5–2 GB at peak. The Indic ASR and the local TTS run on the CPU (16 cores) to leave GPU headroom.

## Safety and honesty

- The assistant gives general health information and does not refuse basic questions. It does not diagnose with certainty or give prescription doses. It always says when to see a doctor or visit a PHC or ASHA, or when to call 108.
- A multilingual red-flag detector runs before the LLM and adds urgent advice plus Call 108/112 actions (Tele-MANAS 14416 for self-harm). The app confirms before dialling.
- Scheme answers come from cited entries and tell the user to check locally. Uncertain claims stay in each entry's `unverified` list and are never spoken.
- No conversation, transcript or audio is stored on the server or the phone. Only settings persist.

## Build phases

1. Research, the cited knowledge base, and API contract (`docs/ai/API_CONTRACT.md`).
2. `ai_server/` streaming pipeline and `mobile/` Android app, each with an independent verification pass.
3. Speech engines: the IndicConformer ASR worker and the local Indic-TTS/Kokoro worker, measured.
4. Integration on the PC and the phone, end-to-end voice turns in all five languages.
5. Evaluation: ASR WER/CER (team recordings and public FLEURS), intent accuracy/F1, retrieval Recall@k/MRR, LLM refusal rate, answer-script fidelity, red-flag recall, TTS round-trip CER, stage latency.
6. Report, demo guide and checkpoint commits.

## Demo setup

1. Double-click **Start AI Server.cmd** on the PC. It checks Ollama, warms the models and prints the addresses.
2. Install `mobile/release/SehatSaathi-debug.apk` on the Android phone.
3. Connect the phone in one of two ways:
   - **USB (most reliable):** `adb reverse tcp:8790 tcp:8790`, then choose "Use USB" in Settings.
   - **Wi-Fi or hotspot:** enter `http://<PC-IP>:8790`.
4. Fallback: open `http://localhost:8790` in Chrome on the laptop. It runs the same app.

## Project-rule revision (recorded in AGENTS.md with the user's approval on 24 November)

> User revision on 24 November 2026 (semester-end NLP demo due 25 November): the project now centres on a local-AI voice assistant, `ai_server/` plus the `mobile/` Android app, in English, Hindi, Kannada, Tamil and Telugu. A local LLM may generate general health information and scheme explanations grounded in the cited `data/kb` entries. It must answer basic health questions instead of refusing, escalate red flags to 108/112/14416, and give no certain diagnoses or prescription doses. Downloading and running local models is approved. In phone mode the AI server may bind to the LAN (the default stays localhost; `adb reverse` is preferred). The online voice is an explicit, labelled choice, never a silent fallback. The existing `backend/` and `frontend/` keep their rules and tests.
