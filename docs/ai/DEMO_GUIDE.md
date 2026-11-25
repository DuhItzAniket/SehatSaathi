# SehatSaathi demo guide (25 November 2026)

A spoken health and government-scheme assistant in English, Hindi, Kannada, Tamil and Telugu. All the AI runs on this laptop: speech recognition, Gemma 4, the knowledge base and the natural voices. The Android phone is the microphone, speaker and screen.

## Before the demo (10 minutes)

1. Plug in the laptop. Turn off sleep and close games, video editors and large browser tabs, because the GPU and RAM are needed.
2. Double-click **Start AI Server.cmd** in the project folder and keep the window open. It checks Ollama, starts the natural-voice worker, loads the models and connects the phone over USB. Wait about 1–2 minutes until the window shows `Uvicorn running`.
3. Connect the phone (Samsung M52) by USB with USB debugging on. The launcher sets up `adb reverse` automatically and reapplies it if the cable is unplugged and plugged back in.
4. Open **SehatSaathi** on the phone, go to Settings and tap **Test connection**. It should show `sehat-gemma4-text` and the speech models.
5. Ask one warm-up question, because the first answer after a restart is slower.

**If USB fails, use Wi-Fi.** Put the phone and laptop on the same hotspot. Run `Start AI Server.cmd` (phone mode) and enter the `http://192.168.x.x:8790` address it prints into Settings → server address. College Wi-Fi often blocks devices from seeing each other, so a phone hotspot is safer.

**Backup without the phone:** open `http://localhost:8790` in Chrome on the laptop. It runs the same app.

## Five-minute script

| Time | Do | Say |
| --- | --- | --- |
| 0:00 | Show the home screen | "Rural users often can't type or read long text. SehatSaathi is voice-first: a big mic, five Indian languages, and everything runs locally on this laptop." |
| 0:30 | Without touching the phone, say **"SeSha, mujhe do din se bukhar hai"** | "Like 'Ok Google', our wake word is SeSha. It understood Hindi even though the app is set to English, and it answers in Hindi with a natural voice." |
| 1:30 | When it listens again, ask a follow-up, e.g. **"kya mujhe doctor ke paas jaana chahiye?"** | "It keeps the conversation going and gives danger signs and when to go to a PHC or call 108. It doesn't diagnose or prescribe." |
| 2:15 | Say **"stop"**, then tap the mic and ask in Kannada or Tamil, e.g. **"ನನಗೆ ಕೆಮ್ಮು ಇದೆ"** | "Speech recognition is routed by language: Whisper for English, AI4Bharat IndicConformer for Indian languages." |
| 3:00 | Say **"SeSha, open schemes"**, then open **Ayushman Bharat PM-JAY** and tap Listen | "Voice also navigates the app. The schemes come from a knowledge base built from official government sources, with every fact cited." |
| 3:45 | Say **"SeSha, call ambulance"** and show the confirm sheet (press **No**) | "Emergencies always ask for confirmation before dialling 108." |
| 4:15 | Show the evaluation slide | Explain the measured numbers in the report (see `docs/ai/REPORT.md`). |

## Likely questions

- **Is it a doctor?** No. It gives general information, home care, danger signs and when to seek care. Red flags (chest pain, unconsciousness, heavy bleeding, snakebite, self-harm) trigger 108/112/14416 advice and Call buttons.
- **Where do the facts come from?** From 58 knowledge-base entries compiled from MoHFW, NHM, NCDC, PM-JAY, ABDM, state health portals and WHO, and fact-checked by a second pass (61 corrections). The model is told to use only that context for scheme rules.
- **Why local, not ChatGPT?** Privacy (no health conversation leaves the PC), no per-request cost, and it works without internet. The only exception is the optional online voice.
- **Which models?** Gemma 4 E4B (text-only build) on the GPU, Whisper large-v3-turbo for English, IndicConformer-600M for Hindi/Kannada/Tamil/Telugu, Indic-TTS and Kokoro voices, and multilingual-E5 plus BM25 retrieval.
- **Is anything stored?** No. Conversations stay in the app's memory. The server logs only timings, and the phone saves only settings.

## If something goes wrong

| Problem | Fix |
| --- | --- |
| The app says it can't reach the PC | Check the server window is open, then Settings → Test connection. Replug USB (the forwarding reapplies within about 8 s). |
| SeSha doesn't react | Say it clearly at the start, then pause briefly. Or tap the big mic instead. Turn hands-free off from the chip if the room is noisy. |
| Answers are slow | Close other heavy apps. The first answer after a start is slower. |
| Voice sounds robotic | The natural-voice worker didn't start. Restart `Start AI Server.cmd`, or choose "Online natural voice" in Settings if internet is available. |
