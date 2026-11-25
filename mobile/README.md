# SehatSaathi phone app (`mobile/`)

A voice-first health and government-scheme assistant for the phone. It is a thin client: speech recognition, the language model and the spoken replies all run on your PC in `ai_server/` (see `docs/ai/API_CONTRACT.md`). The phone records your question, sends it to the PC, shows the answer as it streams in and plays the spoken reply.

- Languages: English, हिन्दी, ಕನ್ನಡ, தமிழ், తెలుగు (every screen and the voice).
- Screens: Chat (home, with the big mic orb), Schemes, Health, Hospitals, Emergency, and Settings from the header.
- Live voice mode: tap the orb, speak, and stop talking. The app notices the pause, sends your voice, speaks the answer and then listens again. Tap the orb while it speaks to interrupt. Tap **End**, say "stop", or stay silent twice to finish.
- Hands-free: say **"SeSha"** (short for SehatSaathi), like "Ok Google", for example "SeSha, mujhe do dino se bukhar hai". While the app is open and hands-free is on (Settings, or the chip under the mic), the phone waits for a burst of speech with its on-device loudness detector and sends that short clip only to your PC with `wake=true`. If the clip does not start with "SeSha" the PC discards it; otherwise live voice mode opens. The microphone is released whenever a reply plays, live mode records, a sheet is open or the app goes to the background. Hands-free turns on by default once the microphone permission is granted; turning it off releases the microphone.
- Answers follow the language of the question (`auto_language`): ask in Hindi with the app in English and the reply, and Listen, are in Hindi, with a one-tap "Switch app to हिन्दी".
- Voice commands work too: "open schemes", "switch to Tamil", "call ambulance" (always asks "Call 108?" first), "hospital near Mysuru" (opens Google Maps), "repeat", "go back".
- Made for people who speak and understand their language but cannot read or type well:
  - **Picture-first home.** Under "What is troubling you?" there are ten large picture tiles (fever, cough and cold, stomach upset, pain or injury, pregnancy, child's health, skin problem, snake or dog bite, feeling low, government schemes). A tap asks a natural question in the app language (for example "मुझे बुखार है, क्या करूँ?") and the answer is spoken automatically, as if it had been asked by voice. The question bubble shows the picture. Once a conversation has started, the **Pictures** button (four small pictures) beside the mic opens the same tiles in a sheet, so a person who cannot type can always ask the next question by picture.
  - **Press and hold to hear.** Holding any bottom-nav item, tile, emergency number, chip, language, "Call 108?" choice or header button for about half a second speaks its name (a language's name is said in that language); a normal tap still works. Changing the language from the header says the new language aloud. The header speaker reads a short spoken guide of the current screen. Health and scheme cards have their own speaker, and the big **Listen** on a detail page reads the summary, danger signs and sections.
  - **Pictures under answers.** Advice pictograms (drink water and ORS, rest, see a doctor, go to a hospital, vaccine, medicine only on a doctor's advice, scheme card, stop mosquito bites, wash with clean water, healthy food, helpline) come from the knowledge-base entries the answer used (`src/lib/visual.ts`). A tile with one clearly matching entry (fever, cough and cold, stomach upset, pregnancy, feeling low) and "Ask about this" put that entry's pictures first, so the pictures match what was asked even when the search also used other entries. The pictures and the emergency banner use the answer's language (the language the person spoke in), and a tap speaks the label in that language. Emergency answers start with a large red banner with an ambulance and a big **Call 108** button, which still asks "Call 108?" first.
  - **Whole words.** Short labels under pictures and in the bottom menu shrink slightly instead of breaking a long Tamil, Telugu or Kannada word in the middle (`src/lib/useFitText.ts`).
  - **Spoken onboarding.** Tapping a language speaks its name and a welcome in that language ("Namaste, I am SeSha..."). A new voice step explains hands-free and the microphone permission by voice.
  - All pictograms are original drawings in `src/components/Pictograms.tsx`. Spoken UI clips (button names, guides) are cached in memory only; the conversation is never cached or stored.
- Privacy: the conversation lives only in memory while the app is open. Only settings (language, PC address, voice, auto-listen) are saved on the phone. Audio is sent to your PC and never stored on the phone.

## Requirements

- Node.js 20 or newer (tested with Node 25.9).
- For the APK: Android SDK (platform 36, build-tools 35) and a JDK 21. Gradle 8.14 does **not** run on JDK 25 or newer. `scripts/build-apk.mjs` looks for a JDK in `JAVA_HOME_21`, then `%USERPROFILE%\tools\jdk-21`, then `JAVA_HOME`, and sets `JAVA_HOME` only for the Gradle run.

## Commands

```bash
cd mobile
npm install          # once
npm run dev          # http://127.0.0.1:5174, proxies /api to the PC server on :8790
npm run typecheck
npm test             # unit tests (vitest)
npm run build        # typecheck + production build into dist/
npm run android:sync # build + copy dist/ into the Android project
npm run android:apk  # sync + Gradle assembleDebug -> release/SehatSaathi-debug.apk
npm run icons        # regenerate Android icons/splash from public/favicon.svg
```

`npm run android:apk` writes `android/local.properties` from `ANDROID_HOME`, or `%LOCALAPPDATA%\Android\Sdk` on Windows.

## Install on the phone

1. On the phone: Settings → About phone → tap **Build number** 7 times → Developer options → turn on **USB debugging**.
2. Connect the USB cable and accept the "Allow USB debugging?" prompt.
3. On the PC:

   ```bash
   adb devices                                   # the phone should be listed as "device"
   adb install -r release/SehatSaathi-debug.apk
   ```

   You can also copy the APK to the phone and open it (allow "Install unknown apps" for your file manager).

`adb` lives in `%LOCALAPPDATA%\Android\Sdk\platform-tools` if it is not on your PATH.

## Connect the phone to your PC

Start the AI server on the PC first (from the repository root). Check that `http://localhost:8790/api/health` answers in a PC browser.

### Option A: USB cable (most reliable, recommended for the demo)

```bash
adb reverse tcp:8790 tcp:8790
```

In the app: Settings → **Use USB (adb reverse)** (`http://localhost:8790`) → **Test connection**. This is also the default address on the phone. Run `adb reverse` again each time you reconnect the cable. The server can stay bound to localhost.

### Option B: same Wi-Fi or the phone's hotspot

1. Start the server so it listens on the network (phone mode): double-click `Start AI Server.cmd` in the repository root, or run

   ```bash
   .venv-ai\Scripts\python.exe scripts\start_ai_server.py --lan
   ```

   (Without `--lan` the launcher binds to 127.0.0.1 only, which is enough for USB with `adb reverse`.)
2. Allow port 8790 through Windows Defender Firewall for **Private** networks when Windows asks, and make sure the Wi-Fi is set to *Private* on the PC.
3. Find the PC's address: `ipconfig` → "IPv4 Address" of the Wi-Fi adapter (for example `192.168.1.5`). On a phone hotspot it is usually `192.168.43.x` or `10.x.x.x`.
4. In the app: Settings → PC server address → type `192.168.1.5` (the app adds `http://` and `:8790`) → **Test connection**. It shows the AI model and speech engine names when it works.

### Option C: laptop only (demo fallback)

Open `http://localhost:8790` in Chrome on the PC. The server serves this same app from `mobile/dist`, so run `npm run build` first. The page talks to the same address, and the microphone works because `localhost` is a secure origin.

## How it works

| Part | File |
| --- | --- |
| SSE parser for `fetch()` streams (robust to chunk boundaries and split UTF-8) | `src/lib/sse.ts` |
| HTTP client, timeouts, error mapping | `src/lib/api.ts` |
| Conversation engine (in memory, last 6 turns sent as history) | `src/lib/assistant.ts` |
| End-of-speech detection (AnalyserNode energy VAD: 300 ms calibration, onset check, 1.3 s silence, 30 s cap, 8 s no-speech) | `src/lib/vad.ts`, `src/lib/recorder.ts` |
| Live loop: listening → thinking → speaking → listening; barge-in by tap; never records while audio plays | `src/lib/live.ts` |
| Hands-free "SeSha": burst detector (0.5 s min, 1 s silence, 15 s cap), PCM capture with pre-roll to a 16 kHz WAV, wake state machine with 5 s backoff | `src/lib/vad.ts`, `src/lib/burst.ts`, `src/lib/wake.ts` |
| Audio-reactive orb (canvas 2D): mic AnalyserNode while listening, decoded reply clip read at `currentTime` while speaking | `src/lib/meter.ts`, `src/components/VoiceVisual.tsx`, `src/components/Orb.tsx` |
| Original motifs (lotus mark, diya, mandala) and the Indian home theme | `src/components/Motifs.tsx`, `src/styles.css` |
| Ordered sentence audio queue (base64 → Blob → Audio), watchdog for a lost `ended` event | `src/lib/audioQueue.ts` |
| Server actions (navigate, set_language, call with confirmation, open_maps, open_kb, stop, repeat, clear, back) | `src/lib/actions.ts` |
| UI strings in five languages, one typed catalogue | `src/i18n/catalog.ts` |
| Picture tiles, KB id -> advice pictogram table, Listen text for KB pages | `src/lib/visual.ts`, `src/components/PictureHome.tsx`, `src/components/AnswerVisuals.tsx` |
| Press-and-hold hook (500 ms, swallows the following click, cancelled by scrolling) | `src/lib/useLongPress.ts` |
| Label fitting (shrinks to keep words whole, breaks a word only as a last resort) | `src/lib/useFitText.ts` |
| Read-aloud (`useSay`, `useHoldToSay`, header guide button) and in-memory UI clip cache | `src/components/ReadAloud.tsx`, `src/lib/clipCache.ts` |
| Strings for the picture and read-aloud features in five languages | `src/i18n/visual.ts` |
| Settings persistence (only settings) | `src/lib/settings.ts` |
| Android: mic permission, cleartext http, dialer/Maps links, keep screen awake | `android/app/src/main/AndroidManifest.xml`, `MainActivity.java`, `src/lib/native.ts` |

Android notes:

- Capacitor's WebView asks for `RECORD_AUDIO` the first time the app calls `getUserMedia()`. Tap **Allow**. If you denied it, enable it in Android Settings → Apps → SehatSaathi → Permissions → Microphone.
- `MainActivity` turns off "media playback requires a user gesture", so spoken replies can play after the network answers.
- The app page is `https://localhost` inside the WebView. It is allowed to call the PC over plain `http` (`usesCleartextTraffic`, `allowMixedContent`), and the server's CORS settings must allow the origin `https://localhost` (they do in `ai_server/main.py`).
- `tel:` and Google Maps links open outside the app through `@capacitor/app-launcher`. A call always shows a "Call 108?" sheet first.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| "Can't reach your PC — check Wi-Fi/USB" | Is the server running? Open `http://localhost:8790/api/health` on the PC. USB: run `adb reverse tcp:8790 tcp:8790` again. Wi-Fi: server started with `--host 0.0.0.0`, firewall allows port 8790, phone and PC on the same network, address typed correctly. Some public or college Wi-Fi networks block phone-to-PC traffic, so use the phone hotspot or USB instead. |
| "The AI on your PC is not ready yet." | The language model is not loaded. Check that Ollama is running (`ollama list`) and look at the server window. |
| "Please allow the microphone…" | Grant the microphone permission in Android settings, then tap the orb again. |
| The orb keeps listening and never sends | The room is noisy. Tap the orb once when you finish speaking, which sends the recording right away. |
| No voice reply | Check the phone's media volume. Try Settings → Voice → the other voice. "Online natural voice" needs internet on the PC and sends only the reply text to Microsoft. |
| First answer is slow | The PC loads the models on the first request. Ask a warm-up question before the demo. |
| `gradlew` fails with "Unsupported class file major version" | Gradle is running on a JDK that is too new. Install Temurin 21 and set `JAVA_HOME_21`. |
| `adb: device unauthorized` | Unplug and replug the cable, then accept the prompt on the phone. |

Engineering tests use synthetic fixtures only (`src/lib/*.test.ts`).

## Note for a fresh clone

`android/gradle/wrapper/gradle-wrapper.jar` is not kept in Git (the repository's boundary
check accepts only reviewed binary files). After cloning, regenerate it once with
`npx cap sync android` followed by `gradle wrapper --gradle-version 8.14.3` inside
`mobile/android` (or open the folder in Android Studio, which restores it), then run
`npm run android:apk` as usual. The presentation deck is likewise generated:
`python tools/presentation/build_slides.py`.
