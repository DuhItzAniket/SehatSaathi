# Current multilingual demo — 2 November 2026

Use **Start Multilingual Demo.cmd** in the repository, or `.venv/Scripts/python.exe -X utf8 scripts/demo.py --speech groq`. Open **http://127.0.0.1:8787/** in normal Edge or Chrome and refresh an older tab. Keep the launcher running. This explicitly selected mode needs internet, the ignored local Groq key and advance voice-conversation consent.

English, Hindi and Kannada are quick choices. Hinglish is in All languages only. Speech is experimental; native-speaker accuracy is unmeasured. Tamil is not enabled. Voice replies now play locally in English, Hindi and Kannada, using an installed local voice or bundled eSpeak. Hinglish uses an English voice; pronunciation is basic and unmeasured.

After agreeing and allowing the microphone, speak and pause about 3.5 seconds. The recognized question submits automatically; manual Stop also submits. No Send click is needed. Check the question shown with its answer. Type a correction or record again if wrong; failed sends retain editable words for retry. Clear cancels the temporary conversation. Background noise can require manual Stop. Capture is capped at 30 seconds.

In voice mode, replies play automatically before the microphone opens again. Wait for the listening state before answering. Say stop while listening, or press End voice conversation at any time. Ten seconds without detected speech, an error, ten recordings, ten minutes or leaving the page ends the loop. The microphone stays closed during playback; interrupting by talking over the reply is not supported. Scheme prompts accept the current option number or name. Unknown choices ask again. See [voice conversation behavior](evaluation/VOICE_CONVERSATION.md).

Hospital questions directly receive navigation and a search action. Voice mode asks for a town/village or “near me”, then asks for yes/no confirmation before opening Maps in the same tab and ending the session. The manual link remains available. Groq transcribes; unrestricted medical generation is not enabled.

The cloud setup permits at most 50 attempts/1500 reserved seconds before 4 November 2026 at 00:00 UTC and never resets its budget on restart. Provider Free-plan quota may stop requests earlier. See [provider decision](evaluation/GROQ_DEMO_SPEECH.md). Collected participant recordings are not uploaded.

For separately selected local English speech, use **Start Demo.cmd** or `scripts/demo.py --speech local`. No automatic provider fallback occurs. Stop the current launcher before switching on the same port; `--port 8788` chooses another localhost port. `--check` validates prerequisites without uploading audio and may initialize, but never overwrite, the Groq budget.

Use the [updated team Word guide](demo/SehatSaathi_Team_Demo_Guide_2026-11-02.docx) for the presentation.

## Historical local English instructions

The current flow above supersedes the manual-Send and English-only statements below for the Groq launcher.

Double-click **Start Demo.cmd** in the repository. Keep its terminal open. It checks the installed speech model and decoder, builds the frontend, starts one local server and opens **http://127.0.0.1:8787/** in your default browser. Prefer the installed Edge or Chrome for this rehearsal. The separate Vite development server is not required.

From PowerShell in the repository, the equivalent is:

```powershell
.venv/Scripts/python.exe -X utf8 scripts/demo.py
```

Press **Ctrl+C in that terminal** to stop the server. Run the same launcher again to restart. An occupied port produces a clear error; the launcher never kills an unrelated process. `--port 8788` selects another local port, `--no-browser` leaves navigation manual, and `--check` checks installed speech prerequisites without starting a server or recording. Setup instructions for another computer remain in [OPERATIONS.md](OPERATIONS.md) and [LOCAL_SPEECH.md](LOCAL_SPEECH.md); the launcher does not install or download missing packages/models.

For the presentation itself, follow the [five-minute presenter script](DEMO_SCRIPT.md), including the fallback paths and exact scope.

## Rehearsal

1. Select **English**. A remembered Hinglish or Kannada preference does not enable speech in that language.
2. Tap the sphere or **Tap to speak**, then **I agree — start recording**. Allow microphone access when the browser asks. Keep this tab visible while recording.
3. Say **“Hospitals near me”** and then pause quietly for about **3.5 seconds**, or tap **Stop recording**. The timer and sphere should reflect recording. A short pause follows while this laptop turns the audio into words.
4. Read/edit **Check your words**, then press **Send and get answer**. Recognition alone does not ask the question. The reply offers **Open hospital search**, with an optional town/village field. Google Maps handles the external search; this app has not verified nearby facilities or beds. Your original question and recording do not enter that link.
5. Choose **Listen** to hear the supported answer using an installed local English voice. Use **Stop audio** or **Clear and start again** to stop it.
6. Demonstrate **Find childbirth support**, choose the relevant delivery place, and show either the supported Uttar Pradesh branch or the explicit coverage limit. Use fictional screening answers. Browsing area and device location do not establish scheme facts.
7. Show Hindi/Hinglish/Kannada typing, optional area choice, and explicit language memory. Hindi is हिन्दी; Roman Hinglish is a separate choice. Hindi hospital search and the existing JSY flow work; Hindi microphone input and playback remain unavailable. Clear the conversation before handing the laptop to somebody else.

For the health-information demonstration, type **“I have fever”**, press Send, then choose **Fever: general adult information**. This explicit topic choice returns a short NHS-linked summary. **Cough: general adult information** works similarly. You can also ask **“General information about fever in adults”** directly. Personal symptoms, child/pregnancy context and medicine requests do not automatically select adult self-care advice. The source pages are UK English references; use local Indian services, not NHS service numbers.

Use ordinary short questions without names or identity numbers. This is an experimental English voice-input demonstration with editable transcripts, hospital search, two explicitly requested adult-information topics, app help, official scheme navigation and a limited published-rule comparison. It is **not a general medical chatbot**, a clinical assessment, a benefit award or a finished multilingual speech system. Hindi text is integrated in phase 130; Hindi speech remains unavailable. Unrestricted medical/generated answers remain unavailable. See [the care-response review](evaluation/DEMO_CARE_REVIEW.md) for exact sources, AI review and limits. The new care packet expires on 27 November 2026 unless reviewed again.

The scheme evidence has its own currentness checks (the current JSY window ends 3 November 2026). Do not change the laptop date or extend review dates to keep a demo route available; refresh the evidence when due.

## If the microphone does not work

- Open the root URL above in the normal browser, not an old `/work/...qa.html` tab or an embedded browser that does not expose microphone access.
- Choose English and use the launcher; normal development startup deliberately leaves transcription disabled unless configured.
- If the browser shows a permission prompt, select Allow. If previously blocked, use the browser's site permissions to allow the microphone for this localhost site, then reload.
- Check Windows microphone privacy settings, the selected input device and its mute switch. The app cannot override OS or browser permission.
- Speak clearly for a few seconds; after speech, a quiet pause can stop recording automatically. Background noise or very quiet speech may require manual Stop. keep the tab visible and stay within the 30-second limit. Leaving the tab discards capture for privacy. If transcription fails, retry or type; no fake words are substituted.
- If the launcher reports missing prerequisites, follow LOCAL_SPEECH.md. If the port is occupied, stop your earlier demo with Ctrl+C or choose another port. Keep the laptop awake during the presentation.

## How the app will be hosted

For this laptop, the architecture already works without AWS or Firebase:

```text
Browser (React interface + microphone)
    -> http://127.0.0.1:8787 (FastAPI serves the built interface and /api)
    -> local Whisper worker (audio to editable text)
    -> user checks and sends text
    -> bounded answer/navigation service
    -> browser displays the answer; Listen uses an installed local voice
```

Audio is processed on this laptop. The application does not save it; conversation state is temporary server/browser memory. The downloaded model stays on disk. Source website links need internet when opened; installed local speech and local app routes do not call a cloud speech service.

For remote users, the same frontend and API need a public HTTPS address. The browser sends API requests to that address, and speech processing runs on the server or a deliberately configured speech provider. API keys belong on the server. The web frontend is already the application; users can open its URL on a phone. An installable PWA or a native wrapper is separate later work.

The repository has a container for the bounded web/API preview. Its default does **not** include the optional speech environment/model. A voice-enabled deployment must explicitly provision those, size CPU/memory and test concurrent use, or configure an approved speech provider. Current sessions are process-local; a multi-instance deployment also needs shared session/rate-limit ownership or an equivalent reviewed design. Static file hosting alone cannot run the current Python API and CPU speech worker. No AWS/Firebase project, cloud billing, public URL or production medical capability has been enabled for this demo.

## Verification and remaining human check

See [the dated repair record](repairs/2026-10-28-voice-demo.md) for actual tests. Automated recording tests use generated speech and a synthetic browser microphone. On 28 October the user also confirmed that words appear after recording with the laptop's actual microphone. This is a successful user-reported rehearsal, not a measured speech-accuracy result. Rehearse the complete steps 1–5, including Send and Listen, before presenting.
