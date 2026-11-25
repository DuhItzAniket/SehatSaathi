# SehatSaathi: five-minute laptop demonstration

## Current presentation update — 2 November

Use **Start Multilingual Demo.cmd** and the [updated four-page Word guide](demo/SehatSaathi_Team_Demo_Guide_2026-11-02.docx). English, Hindi and Kannada have experimental Groq input; Hinglish is only in the dropdown. Speak, pause about 3.5 seconds and wait for the answer automatically. Manual Stop also submits. Check the recognized question shown with the answer. Tamil remains unavailable.

Rehearse “Hospitals near me”, Hindi “मेरे पास अस्पताल” and, with a Kannada speaker, “ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ”. These fictional examples are not accuracy measurements. Hear the hospital reply, wait for automatic listening, say Bengaluru, then say yes to confirm opening Maps and ending the voice session. No repeated microphone tap is needed. Groq transcribes while the app supplies bounded responses and rules.

Internet and explicit advance consent for the voice conversation are required. Stop immediately with End voice conversation; speech, silence, failure and session caps are explained in the guide. Typing remains available; Start Demo.cmd is a separately selected local English fallback. See [startup and limits](LAPTOP_DEMO.md).

## Historical rehearsal script

The updated Word guide supersedes the manual-Send, optional-English-playback and click-only instructions below.

Prepared and rehearsed 1 November 2026. Use fictional questions only. This is the local development demonstration, not a clinical or multilingual-speech release.

## Before the audience arrives

Open **Start Demo.cmd**, keep its terminal open and use **http://127.0.0.1:8787/** in normal Edge or Chrome. Close old port-5173 layout pages. Select English, clear the conversation and check laptop volume/microphone. Keep power connected. Internet is needed for opening external Maps and source websites, but the installed local speech and answer routes work without a cloud account.

If a demo is already running on 8787, use that tab; do not open a second launcher. If restarting, stop the old terminal with Ctrl+C first. The detailed [laptop runbook](LAPTOP_DEMO.md) covers permission problems and missing prerequisites. A developer can run `.venv/Scripts/python.exe -X utf8 scripts/release_coverage.py` to check today's enabled capabilities and evidence deadlines.

## Presentation sequence

| Time | Say | Do / expected result |
| --- | --- | --- |
| 0:00-0:30 | People should not need to understand a complicated menu or medical vocabulary to ask for help. SehatSaathi starts with speaking or typing. | Show the sphere, typing field, native language names and Indian-inspired artwork. |
| 0:30-1:30 | The words are editable before the question is sent. | In English, tap Speak, agree, allow the microphone, say **Hospitals near me**, then stay quiet for about 3.5 seconds, or tap Stop. Check or edit the transcript. Press **Send and get answer**. Show the hospital-search response and optional place field. |
| 1:30-2:00 | This opens a search; the app has not verified beds or selected a hospital for this person. | Show **Open hospital search**. If internet is available, open it. Return to the app; choose **Listen**, then **Stop audio**. |
| 2:00-2:45 | General information is separate from diagnosing a person's symptoms. | Type **I have fever**, Send, then select **Fever: general adult information**. Expand Sources and show the source and limitations. |
| 2:45-3:30 | Schemes depend on the relevant place and explicit answers. | Choose **Find childbirth support**. Select Uttar Pradesh, start the check and use fictional answers: childbirth/pregnancy, then a government PHC. Show potential match and partial documents. Choose another delivery place to demonstrate the coverage gap. |
| 3:30-4:10 | A person chooses the language. Their location does not decide what they speak. | Choose **हिन्दी** and type **मेरे पास अस्पताल**. Show the Hindi navigation. Explain that English voice is available today; Hindi, Hinglish and Kannada support typing. Area suggestions and language memory are optional. |
| 4:10-4:40 | The app gives an honest next step when it cannot answer. | Switch to English and type **Please diagnose my illness**. Show the limits and care-navigation response. Do not describe it as a generated diagnosis. |
| 4:40-5:00 | The next release needs more verified content and actual language/device evaluation. | Clear and start again. Show that questions and place text disappear. Mention optional language memory separately. |

These are pacing targets, not a measured presentation duration. The current JSY evidence window ends **3 November 2026**. If the check is unavailable, show that state honestly; do not change the date or claim a benefit decision. The two adult-information topics are English/Hinglish only. Do not promise Tamil/Telugu or general free-form medical answers in this build.

## Failure fallback during the presentation

| Situation | Action |
| --- | --- |
| Microphone denied or words incorrect | Choose typing, or edit the transcript before sending. Use **Hospitals near me**. |
| Speech service unavailable | The voice panel explains the limit and offers typing/microphone practice. Practice never claims to transcribe. |
| No matching playback voice / muted laptop | Read the visible response; Listen may be unavailable. No automatic cloud voice is substituted. |
| External Maps/source link cannot load | Return to the app and explain that external sites require internet. Keep demonstrating local responses. |
| API interruption | Keep the draft; reconnect and retry once. Clear cancels the old exchange. Do not repeatedly press Send. |
| Unsupported language or scheme | Show the declared coverage; do not silently translate or switch the person's location. |

## Short technical explanation

The React interface and Python FastAPI backend are served from the same local address. Local Whisper converts English audio into editable text. The backend selects admitted information or navigation and applies deterministic scheme rules. The browser can read supported English answers using an installed voice. For remote phone users we would host the API and speech service behind HTTPS; AWS or Firebase is not required for this laptop demo. The Groq account passed small synthetic text checks, but live cloud chat and cloud microphone processing are not enabled.

## Rehearsal evidence

On 1 November, headless Edge with generated microphone audio completed recording, transcript review, Send, hospital navigation, Listen/Stop UI states and the explicit adult-fever flow. The repeating test clip produced repeated hospital words and still reached navigation; this is not human accuracy evidence. Actual sound quality was not assessed by the automation. The user had separately confirmed real microphone transcription on this laptop on 28 October.

The actual no-speech packaged server on 8788 displayed the unavailable explanation and **I'll type instead**; typing a diagnosis request then returned the bounded care-navigation response. Injected offline/reset/delayed-response tests passed again, including preserved draft, one reply after retry and no late reply after Clear. The expected injected connection-reset console error is recorded, not treated as an unexplained app error. The temporary no-speech server is a verification aid, not the demo URL.

Scheme and Hindi journey evidence is in [Hindi text preview](evaluation/HINDI_TEXT_PREVIEW.md), [release coverage](evaluation/RELEASE_COVERAGE.md) and the packaged HTTP smoke. The broader independent final evaluation (107), human studies and pilot approval are still pending. Preparing this script independently does not mark those studies complete.
