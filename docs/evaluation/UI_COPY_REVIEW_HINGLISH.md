# Hinglish interface review — phase 056

Reviewed 9 October 2026 by Codex (AI self-review). Read the full Roman-Hinglish locale and compare interface meanings with phase 055 English. No native reader or rural participant took part; this does not establish audience comprehension. `ui_review` stays `draft`.

## Versions and requirement

- Hinglish locale SHA-256: `663762c84bc8e0ff7ff807dbf6aa22f399bede8802036b737392135a9cd6e1db`.
- English reference SHA-256: `129ce0291799cba2850a43c3ccb0151fc29c28f179e4427d322bb0af45025e58`.
- Original acceptance: “Native readers confirm language and no confusing technical terms”. The user requested AI self-review; the revised checkpoint records AI wording/behavior evidence and preserves the missing audience validation. Human studies remain pending.

## Meaning and control review

| Control or message | Wording choice | Intended English meaning / check |
| --- | --- | --- |
| Introduction | Gol microphone button dabayein | Press the round microphone button; the typing alternative remains explicit. |
| Ready sphere | Bolne ke options kholein | Open speaking options; does not claim recording starts immediately. |
| Stop | Recording rokein | Stop recording, distinct from stopping answer audio. |
| Send | Bhejein | Send; matches the help answer and transcript instructions. |
| Clear | Baatcheet hataakar phir shuru karein | Remove the conversation and start again; effect is explicit. |
| Check words | Apne shabd check karein | Check and fix the written words before Send. Does not claim audio has never been processed. |
| Voice unavailable | Bolkar sawal likhne ki suvidha abhi taiyaar nahi hai | Speech-to-text is unavailable; microphone test and typing are alternatives. |
| Test recording disclosure | Isi device par rehti hai; kahin bheja nahi jaata | Practice stays on the device and does not turn voice into text. |
| Local/cloud recording | Names the computer running the app or Groq | Preserves processing destination; does not imply server-local processing happens on the user's phone. |
| Coverage | Ilaaj nahi bata sakta; yojana ... tay nahi kar sakta | Cannot suggest treatment or decide scheme eligibility; emergency assessment limit retained. |
| Missing answer audio | Chuni hui bhasha mein ... padhkar nahi suna sakta | Cannot read this answer aloud in the chosen language. |
| Permission wait | ... ijazat dein, ya Rehne dein chunein | Allow microphone access or use the actual cancel control. |

Removed “live speech recognition”, “experimental voice typing” and “development preview” from the main interface path. Kept familiar borrowed terms such as microphone, recording, tap, sample and button; whether these are familiar to the intended audience still needs testing. Existing privacy/emergency statements and other answer content were not expanded. Help now names the actual clear action and avoids “sphere”. Hinglish answer playback remains disabled, with no invented Hindi pronunciation or speech-quality result.

## Verification actually performed

- Full local verification passed: 149 backend tests, 32 frontend tests, source/health validators, OpenAPI/generated types, TypeScript and production build.
- New integration test checks a Hinglish sample remains unsent and editable, survives choosing typing, sends with `response_language: hi-en`, and clears its reply/draft. Existing unavailable-Hinglish-speech test still confirms no transcription request.
- Real local API/browser at 360 × 800: select Hinglish, choose sample help, inspect voice dialog, choose typing, check focus on `question` and preserved draft, send, inspect Hinglish help answer, and clear. No microphone permission was granted or recording submitted.
- Browser document language is `hi-Latn-IN`. Phone document width 345 within 360; desktop document width 1265 within 1280. Bhejein stays visible. Visual inspection found wrapped heading/footer text without horizontal overflow.
- Switching back to English restores English controls. Temporary viewport override was reset; preview remains open.

![Hinglish phone layout](../qa/056-hinglish-phone.png)

## Limits and next phase

AI back-translation is not native-reader approval. Regional vocabulary, literacy, real phone keyboards, screen readers and task success remain unmeasured. No Hinglish speech or medical capability was enabled. Phase 057 prepares the emergency source packet; actual official guidance and uncertainty cases must be recorded before later policy work.
