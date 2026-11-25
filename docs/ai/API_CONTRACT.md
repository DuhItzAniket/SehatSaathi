# SehatSaathi AI — phone ↔ PC contract (v2)

The Android app (`mobile/`) is a thin, voice-first client. All AI runs on the student's PC in `ai_server/` (FastAPI, port **8790**, bound to `0.0.0.0` only when started in phone mode). The client keeps the short conversation history and sends it with each turn; the server stores no conversation, audio or transcript on disk or in logs.

Language codes: `en`, `hi`, `kn`, `ta`, `te` (English, Hindi, Kannada, Tamil, Telugu).
Voices: `local` (runs on the PC) or `online` (clearly labelled; sends the reply text to Microsoft neural TTS).
Screens: `chat`, `schemes`, `health`, `hospitals`, `emergency`, `settings`.

## Endpoints

### `GET /api/health`
```json
{"status":"ok","version":"2.0.0",
 "llm":{"model":"gemma4:e4b","ready":true},
 "asr":{"engine":"faster-whisper","model":"large-v3","ready":true},
 "tts":{"default":"local","engines":[{"id":"local","label":"PC voice","languages":["en","hi","kn","ta","te"]},{"id":"online","label":"Online natural voice","languages":["en","hi","kn","ta","te"]}]},
 "languages":["en","hi","kn","ta","te"]}
```

### `POST /api/asr?language=kn`
Body: raw audio bytes. `Content-Type` one of `audio/webm`, `audio/ogg`, `audio/mp4`, `audio/aac`, `audio/mpeg`, `audio/wav`. Max 10 MB / 60 s.
Response: `{"text":"...","language":"kn","no_speech":false,"duration_s":3.2,"timing_ms":{"decode":40,"asr":900}}`

### `POST /api/chat` → `text/event-stream`
Request JSON:
```json
{"message":"...","language":"kn","history":[{"role":"user","content":"..."},{"role":"assistant","content":"..."}],
 "speak":true,"voice":"local","screen":"chat"}
```
`history` holds at most 8 items, each at most 2000 characters. `message` is at most 2000 characters.

### `POST /api/voice` → `text/event-stream`
`multipart/form-data` with these fields: `audio` (file), `language`, `history` (JSON string), `speak` (`true`/`false`), `voice`, `screen`. The server runs ASR first, then continues exactly like `/api/chat`. The first event is `transcript`.

Extra `/api/voice` and `/api/chat` field `auto_language` (default `true`): the reply follows the language the person actually used. Speech goes through Whisper language identification, restricted to the five languages. Typed text uses its script, or romanized-Hindi words. The `transcript` event carries `language` (the language used for the reply) and `selected_language`; `done` also carries `language`. The app must use that language, not the selected UI language, when it replays an answer with `/api/tts`.

Extra `/api/voice` field `wake` (`true` in hands-free mode). The server checks whether the transcript starts with the wake word **SeSha** (optionally after "hey"/"ok"), in any supported script: Sesha/Shesha, सेशा/शेषा, ಸೇಶಾ/ಶೇಷಾ, சேஷா/சேசா, శేషా/సేషా.
- Not found: `transcript` `{"text":"","wake":false,...}` then `done` `{"reply":"","wake":false}`. The overheard words are not returned and no LLM runs. The app goes back to waiting for the wake word.
- Found, nothing after it: `transcript` `{"text":"","wake":true,"language":...}`, `intent` `{"intent":"wake"}`, one spoken `sentence` prompt (for example "हाँ जी, बोलिए।"), then `done` `{"wake":true,"awaiting_question":true}`. The app opens live voice mode and listens for the question.
- Found, followed by a question: `transcript` `{"text":"<question without the wake word>","wake":true}`, then the normal answer. The app opens live voice mode and continues the conversation.

### `POST /api/tts`
JSON `{"text":"...","language":"ta","voice":"local"}` → audio bytes (`audio/wav` or `audio/mpeg`). Used for "repeat" / replaying an old answer.

### `GET /api/kb?kind=scheme|health&language=xx`
`{"items":[{"id":"pmjay","kind":"scheme","title":"...","summary":"...","jurisdiction":"India","translated":true,"original_title":"..."}]}`
When `data/kb/i18n/<lang>.json` (or `_<lang>.json`) has a display translation, `title`/`summary` are in that
language, `translated` is true and `original_title` is the English title; otherwise the English text is
returned with `translated: false`. Translations are AI-made and labelled "not reviewed by native speakers".
### `GET /api/kb/{id}?language=xx`
Returns the full knowledge-base entry (see `data/kb/*/*.json`). With a translation, `title`, `summary` and
section `heading`s are localised (`original_title`, `original_heading`, `translated: true`,
`translation_note`, `text_language: "en"`); section text, red flags and helplines stay English. Retrieval
and the model always use the English entries; the i18n packs are never indexed.

## Server-sent events (for `/api/chat` and `/api/voice`)

Each event is `event: <name>\ndata: <json>\n\n`, in this order:

| event | data | notes |
| --- | --- | --- |
| `transcript` | `{"text":"...","language":"kn","no_speech":false}` | `/api/voice` only. If `no_speech` is true, `done` follows immediately. |
| `intent` | `{"intent":"chat"|"navigate"|"call"|"open_maps"|"set_language"|"stop"|"repeat"|"clear"|"back","action":<Action or null>,"confidence":0.0-1.0}` | A voice/typed navigation command produces an action plus a short spoken confirmation instead of an LLM answer. |
| `token` | `{"text":"..."}` | Incremental reply text, already in the target language. |
| `sentence` | `{"index":0,"text":"...","audio":"<base64>","mime":"audio/wav"}` | Only when `speak` is true. Play in index order as they arrive. |
| `sources` | `{"items":[{"id":"...","title":"...","publisher":"...","url":"..."}]}` | Knowledge-base entries used for grounding. |
| `actions` | `{"items":[Action & {"label":"..."}]}` | Suggestion chips, e.g. Call 108 for danger signs or Find hospital. |
| `done` | `{"reply":"full text","emergency":false,"timing_ms":{"asr":0,"retrieval":0,"llm_first_token":0,"tts_first_audio":0,"total":0}}` | Always the last event on success. |
| `error` | `{"code":"llm_unavailable"|"asr_failed"|"tts_failed"|"bad_request","message":"..."}` | Terminal. |

## Actions

```json
{"type":"navigate","screen":"schemes"}
{"type":"call","number":"108"}                       // the app ALWAYS asks for confirmation before dialling
{"type":"open_maps","query":"government hospital near Mysuru"}
{"type":"set_language","language":"ta"}
{"type":"open_kb","id":"pmjay"}
{"type":"stop"}  {"type":"repeat"}  {"type":"clear"}  {"type":"back"}
```

## Safety behaviour (server)

- Red-flag symptoms (e.g. chest pain, not breathing, unconscious, heavy bleeding, snakebite, seizure, stroke signs, severe pregnancy bleeding, suicidal thoughts) set `emergency: true`, put urgent advice first, and add `call` actions (108 / 112, Tele-MANAS 14416 for mental-health crisis).
- The assistant gives general health information and scheme guidance grounded in `data/kb`. It does not diagnose with certainty, prescribe doses or invent eligibility rules, and it tells people when to see a doctor or visit a PHC or ASHA. It answers instead of refusing.
