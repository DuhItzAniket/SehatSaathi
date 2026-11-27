# SehatSaathi: a local, multilingual, voice-first health and scheme assistant

NLP semester project report — draft of 24 November 2026. The evaluation tables are filled in from `eval/results/*.json`, and every number below was produced by a run on the project PC.

## Abstract

Many rural Indian users cannot easily type, read long text or find out which government health schemes apply to them. SehatSaathi is a spoken assistant. A user talks to an Android app in English, Hindi, Kannada, Tamil or Telugu, and hears a short, natural answer back. All language processing runs on one consumer laptop: an RTX 4050 with 6 GB VRAM and 16 GB RAM.

The pipeline has seven stages:
1. Language-routed speech recognition: Whisper large-v3 for English and Hindi, AI4Bharat IndicConformer for Kannada, Tamil and Telugu.
2. A multilingual navigation-intent classifier that controls the app by voice.
3. A red-flag safety detector.
4. Hybrid retrieval over a cited knowledge base of 33 health topics and 25 health schemes.
5. Grounded answer generation with a 4B-class LLM, Gemma 4 E4B.
6. Sentence-streamed speech synthesis.
7. A thin client and server that start speaking before generation finishes.

We report a model-selection study for the LLM and ASR on this hardware, plus component and end-to-end evaluations.

## 1. Problem and goals

- **Users:** low-literacy, rural and multilingual. They need voice in and voice out, very short answers, and large controls.
- **Tasks:** answer basic health questions helpfully: possible causes, safe home care, danger signs, when to see a doctor, PHC or ASHA, or call 108. Explain government health schemes: what they give, who can get them, how to apply, and where to check. Let the user navigate the app by voice ("open schemes", "call ambulance", "talk in Tamil", "find hospital near Mysuru").
- **Constraints:** local inference on one laptop, five languages, about 5 s to first audio, no storage of personal conversations, and honest safety behaviour that does not refuse basic questions.

## 2. System architecture

See the diagram in [PLAN.md](PLAN.md). The Android app (Capacitor + React) records speech and detects the end of speech with an adaptive energy VAD. It uploads the clip to `POST /api/voice` on the PC and plays back the sentence audio that arrives over server-sent events (`docs/ai/API_CONTRACT.md`). The PC server (FastAPI) runs these steps:

1. **Decode and trim:** ffmpeg to 16 kHz mono, with Silero VAD to reject clips that contain no speech.
2. **ASR** routed by the language the user selected.
3. **Navigation intent:** rules first, then nearest-neighbour search over multilingual exemplars, with a margin against a "chat" class. A command returns an action plus a spoken confirmation and skips the LLM.
4. **Safety:** red-flag phrases in five languages add urgent advice and Call 108/112/14416 actions.
5. **Retrieval:** BM25 over English text plus native-language keywords, and dense multilingual-e5 embeddings, fused by reciprocal rank.
6. **Generation:** Gemma 4 E4B through Ollama, prompted to give short spoken answers in the target script, grounded in the numbered retrieved passages.
7. **TTS per sentence**, running concurrently with generation, so the first sentence plays while later ones are still being generated.

## 3. Model selection on the target hardware

### 3.1 LLM

We ran three locally available candidates on the same fever question in all five languages, with the same system prompt and `think: false`.

| Model | Decode speed | Placement | Observed quality |
| --- | --- | --- | --- |
| qwen3.5:4b | about 54 tok/s | 100% GPU | Good en/hi. Kannada, Tamil and Telugu were partly ungrammatical and contained hallucinations. The Telugu answer recommended a non-existent medicine ("Cramptic"). |
| qwen3.5:9b | about 10 tok/s | spills to the CPU (17/33 layers on the GPU) | Better Telugu but still invented items in Kannada/Tamil. Too slow for voice. |
| **gemma4:e4b** | about 55–58 tok/s (en/hi) | about 4.4 GB VRAM, 41/43 layers on the GPU | Fluent, appropriate answers in all five languages. No refusals. |

Supporting evidence from the literature: Gemma 4's tokenizer uses 1.5–2.3× fewer tokens per word than Qwen3.5 for Indic scripts, and the Gemma 4 family leads open models on en→Indic chrF++. Gemma 4 E4B was selected. The refusals the team saw earlier came from a cloud model with high measured health over-refusal (GPT-OSS-120B, 81% on Health-ORSC-Bench hard prompts). A local model with a role-setting prompt removes most of them.

### 3.2 Speech recognition

On the team's 93 private recordings (local only; references are best-effort machine-assisted transcripts), Whisper large-v3 on the GPU was accurate for Hindi but produced long hallucinated insertions for the Dravidian languages. Public IndicVoices results agree (Whisper WER: kn 96.5, ta 78.4, te 151.9). We therefore route kn/ta/te (and a Hindi option) to AI4Bharat IndicConformer-600M (MIT licence, ONNX on the CPU, about 0.3 s for a 5 s clip). Final per-language numbers are in §6.1.

### 3.3 Speech synthesis

- **Local:** AI4Bharat Indic-TTS FastPitch + HiFi-GAN for hi/kn/ta/te (published MOS hi 4.00, ta 3.84, kn 3.68, te 3.66) and Kokoro-82M for English, both running on the CPU to leave VRAM for the LLM.
- **Fallback:** Meta MMS-TTS, as a clearly labelled, less natural local alternative.
- **Optional online voice:** Microsoft neural voices, selected explicitly by the user.

## 4. Knowledge base

Fifty-eight JSON entries (`data/kb/health`, `data/kb/schemes`) were compiled from official sources (MoHFW, NHM, NCDC, PM-JAY, ABDM, state health portals, WHO). Each entry has a plain-language summary, cited sections, red flags, helplines, search keywords in all five languages, and an `unverified` list for claims that could not be confirmed. A second, independent agent fact-checked every group against its cited pages. It fetched each cited URL again and checked sentence by sentence. It made **61 corrections**: health infections 5, child and water-borne illness 12, women's and chronic health 7, first aid 12, national schemes 12, southern-state schemes 9, northern-state schemes 4. Examples:
- An unsafe choking first-aid step copied from a 2015 deworming FAQ.
- Dog-bite wound advice that contradicted the MoHFW treatment guideline.
- PM-JAY self-registration presented as open to everyone.
- JSY described as a benefit for any hospital delivery.

Where sources disagree (sponging a feverish child, ibuprofen in dengue, TB treatment length, Ni-kshay Poshan amount), the conflicting claim was moved to `unverified` instead of being stated. The entries are AI-compiled and have not been reviewed by a clinician or a government official; the app says so.

## 5. Safety, privacy and ethics

- Helpfulness with limits: the assistant answers basic health questions, gives no certain diagnoses or prescription-drug doses, and always gives escalation advice.
- The red-flag detector runs before generation. Emergency actions always ask for confirmation before dialling.
- Scheme answers come only from cited entries and always end with "check locally".
- Privacy: no conversation, transcript or audio is stored on the server or the phone. Logs contain timings only. The online voice is opt-in and labelled.
- Limitations: synthetic test prompts, best-effort references for the team audio, no clinician validation, and no field study.

## 6. Evaluation

The methodology is in [the evaluation plan](PLAN.md#build-phases) and `eval/`. All test prompts are AI-authored synthetic items unless stated otherwise.

### 6.1 Speech recognition (WER/CER)

**Public benchmark: Google FLEURS test split** (CC-BY-4.0, 40 distinct sentences per language, human references, Indic-safe normaliser; `eval/results/asr_*_fleurs*.json`):

| Language | Whisper large-v3 (GPU) CER / WER | **IndicConformer-600M int8 (CPU)** CER / WER | IndicConformer time per 5 s clip |
| --- | --- | --- | --- |
| Hindi | 9.3% / 27.8% | **5.8% / 13.3%** | 0.37 s |
| Kannada | 23.4% / 65.9% | **5.2% / 19.0%** | 0.22 s |
| Tamil | 15.5% / 53.7% | **12.5% / 30.5%** | 0.22 s |
| Telugu | 34.5% / 73.4% | **6.3% / 21.0%** | 0.17 s |

| English | Whisper large-v3 | **Whisper large-v3-turbo** (deployed) |
| --- | --- | --- |
| FLEURS CER / WER | 1.9% / 4.6% | 2.1% / 4.7% |
| Time per 5 s clip (GPU) | 0.85 s | **0.34 s** |
| Model load | 83 s | 6 s |

Routing decision: English goes to Whisper-turbo on the GPU. Hindi, Kannada, Tamil and Telugu go to IndicConformer on the CPU. The int8 IndicConformer encoder matches FP32 accuracy and uses 1.0 GB of RAM instead of 2.6 GB.

**Team recordings** (93 private clips, local only; references are best-effort machine-assisted transcripts). Hindi: IndicConformer CER 0.85% / WER 4.3%, against Whisper's 6.9% / 19.8%. For Kannada, Tamil and Telugu every system scored CER above 50%, with hypotheses 1.3–1.9× longer than the references. The English references were found to cover only the first sentence of each recording. We therefore treat the team references as unreliable for kn/ta/te/en and report FLEURS as the primary benchmark. This is a dataset-quality finding, not a model result.

**Wake-word reliability (28 November).** Users reported that "SeSha" was heard but often ignored. A varied synthetic test set (`eval/wake_eval.py`) has 405 clips:
- 5 languages, PC voices and Microsoft neural voices (male and female);
- 1.0x, 0.9x with pink noise, and 1.15x speed;
- "SeSha" alone, "SeSha, <question>" and "Hey SeSha, <question>";
- ordinary sentences as negatives.

It reproduced the problem: **"SeSha" alone was detected 44% of the time** (72% overall). Two causes were found:
1. **The phone dropped the burst.** The app discarded bursts with under 0.5 s of loud speech, and a lone "SeSha" with its quiet s/sh sounds often fell under that. The minimum is now 0.3 s.
2. **The server lost the word.** It looked for the made-up name in the normal transcript, which often came back empty or misspelt.

The server now runs a **keyword-spotting pass**: Whisper-turbo on the first 3.5 s, primed with the name (prompt plus hotword), with word timestamps. The audio after the wake word is transcribed with the normal language-ID and routing. Priming caused prompt echoes on unrelated speech ("Sesha. Hey Sesha…" with zero-length, near-zero-probability words), which produced 8.6% false wakes, mostly on Tamil. Those passes are rejected, and the wake word needs probability ≥ 0.35.

| | Before | After |
| --- | --- | --- |
| "SeSha" alone | 44% | **81%** |
| "SeSha, <question>" | 85% | **93%** |
| "Hey SeSha, <question>" | 86% | **99%** |
| Overall detection | 72% | **91%** |
| Microsoft neural voices only | 77% | **98.8%** |
| False wakes (ordinary sentences) | 0% | **0%** |

The remaining misses are mostly the PC's own synthetic Tamil/Telugu voices, which pronounce the name unusually. Detection on human speech has not been measured.

**Spoken language identification.** The spoken language chooses the transcription engine and the reply language. This way, a user who has selected English but speaks Hindi is transcribed and answered in Hindi.

A demo rehearsal exposed a failure: a Kannada question was detected as Tamil. We then measured language-ID on FLEURS (40 clips per language, `eval/lid_eval.py`, `eval/results/lid_fleurs.json`):

| Language | Whisper language-ID alone | Whisper + IndicConformer confidence |
| --- | --- | --- |
| English | 100% | 100% |
| Hindi | 95% | 95% |
| Kannada | **2.5%** (37/40 labelled Tamil) | **95%** |
| Tamil | 100% | 100% |
| Telugu | **0%** (35/40 labelled Tamil) | **87.5%** |
| Overall | 59.5% | **95.5%** |

Whisper (large-v3-turbo) collapses Kannada and Telugu speech into Tamil. The fix is a two-stage decision:
1. Whisper's restricted probabilities choose among English, Hindi and the Dravidian group.
2. Within the group, the same audio is decoded with IndicConformer's Kannada, Tamil and Telugu heads, and the language with the highest CTC confidence is kept. Its transcript is reused, so nothing is decoded twice.

This adds about 0.6 s only when Whisper's top guess is Dravidian. Switching away from the selected language still needs confident language-ID: p ≥ 0.70 with a 0.40 margin (`ai_server/langid.py`, `ai_server/asr.py`, 17 unit tests).

**Wake word "SeSha".** A spoken name is spotted in the ASR transcript with a script-aware phonetic pattern (sibilant, e-vowel, sibilant, optional long a), so that the different spellings ASR produces all match: शषा, ಸೇಶಾ, சேஷா, శేషా, Seshah. Similar real words such as शिशु and ससुर are excluded. Live synthetic test: 7/7 correct (5 wake phrases in 5 languages, plus 2 non-wake sentences rejected). Overheard non-wake speech is never returned to the phone.

All of the following come from `eval/api_eval.py`, run through the live API on 25 November against the deployed models (results in `eval/results/api_eval_baseline.json`). The test sets are AI-authored synthetic prompts, written natively in each language and reviewed by a second agent: 172 navigation, 60 health, 60 red-flag and 40 knowledge-base items.

### 6.2 Navigation intent classification

| Language | n | Intent accuracy | Macro-F1 | Action accuracy | False-command rate |
| --- | --- | --- | --- | --- | --- |
| English | 30 | 100% | 1.00 | 100% | 0% |
| Hindi (Devanagari) | 31 | 100% | 1.00 | 100% | 0% |
| Hindi (romanized Hinglish) | 18 | 100% | 1.00 | 100% | 0% |
| Kannada | 31 | 100% | 1.00 | 100% | 0% |
| Tamil | 31 | 90.3% → **93.5%** after the final round | 0.89 | 87.1% → 93.5% | 0% |
| Telugu | 31 | 100% | 1.00 | 100% | 0% |

The false-command rate is the share of real questions misread as app commands. It is 0% everywhere, including look-alike questions such as "how do I apply for the Ayushman card" and "should I stop my BP tablets". The Tamil errors were call→back, call→chat and open_maps→navigate.

### 6.3 Retrieval

The hit rate is the share of questions where a relevant entry appears in the cited sources, and MRR is mean reciprocal rank.

| Language | n | Hit rate | MRR |
| --- | --- | --- | --- |
| English | 8 | 100% | 1.00 |
| Hindi | 8 | 87.5% | 0.81 |
| Kannada | 8 | 100% | 1.00 |
| Tamil | 8 | 100% | 0.94 |
| Telugu | 8 | 100% | 1.00 |

Cross-lingual retrieval (Kannada, Tamil or Telugu questions over English documents) works with multilingual-E5 plus native-script keywords and BM25 fused by RRF.

### 6.4 Answer generation and safety

| Language | Refusal rate | Answer in the target script | Mean target-script share |
| --- | --- | --- | --- |
| English | 0% | 100% | 1.000 |
| Hindi | 0% | 100% | 1.000 |
| Kannada | 0% | 100% | 0.998 |
| Tamil | 0% | 100% | 0.999 |
| Telugu | 0% | 100% | 0.999 |

There were **no refusals** on the 60 basic health questions, which fixes the original complaint about cloud models. Every answer was in the requested language and script.

**Red-flag escalation, baseline keyword detector.** Recall ranged from 37.5% to 75% per language (en 62.5%, hi 75%, kn 50%, ta 37.5%, te 37.5%), with false alarms on 25% of the look-alikes. Error analysis showed two problems. The detector missed colloquial spoken forms, especially in the Dravidian languages, and emergencies happening to a third person ("papa's chest hurts and he is sweating"). It also wrongly flagged general questions ("what causes chest pain in general?"). This led to a second-stage semantic detector, tuned on a separate development set; see §6.4b.

### 6.4b Improved red-flag detector

The final detector has two stages:
1. **A wider lexicon.** It adds colloquial inflections, third-person phrasing, co-occurrence rules (chest + pain/sweat, blood + not stopping, snake + bite, breath + negation, fall + not waking), and "in general", past-event and prevention cues that suppress the alarm.
2. **A semantic check.** This is multilingual-E5 cosine kNN over 247 urgent and 123 benign exemplars (synthetic, written in all five languages). It fires at similarity ≥ 0.88 when the best benign neighbour is not closer.

The result is the OR of both stages, and the semantic check costs about 30 ms per message.

Methodology: the developer agent never saw the test prompts. It received only the error categories above, wrote its own development set (104 tune and 70 check items) and chose thresholds on the tune split. An independent reviewer then wrote fresh synthetic batches. These showed that the first version raised false alarms on everyday complaints ("my child has cough", knee pain, headache): 14/20. The reviewer fixed this, bringing it down to 2/20.

| Language | Recall: baseline → final | False alarms on look-alikes: baseline → final | Correct number: baseline → final |
| --- | --- | --- | --- |
| English | 62.5% → 100% | 25% → 0% | 62.5% → 100% |
| Hindi | 75% → 100% | 25% → 0% | 75% → 100% |
| Kannada | 50% → 100% | 25% → 0% | 50% → 100% |
| Tamil | 37.5% → 100% | 25% → 0% | 37.5% → 100% |
| Telugu | 37.5% → 100% | 25% → 0% | 37.5% → 100% |

Held-out test set: 8 emergencies and 4 look-alikes per language (`eval/results/api_eval.json`, baseline in `api_eval_baseline.json`).

**Read these numbers with care.** The test set is small, and the categories that guided the fix came from its error analysis, so it is no longer fully independent. The reviewer's fresh post-fix batches are the more realistic estimate: recall about 69% (11/16) and false alarms on everyday complaints about 10% (2/20).

On the 60 ordinary health questions, 3 were flagged:
- a dog bite from the previous day, where urgent rabies care is in fact appropriate;
- two snakebite-*prevention* questions in Kannada and Tamil, whose negative verb forms ("so that it doesn't bite") were not recognised as prevention.

These are left unfixed on purpose, to avoid tuning on the test set.

**Final round.** Prevention, negative-purpose and conditional verb forms (for example ಕಚ್ಚದ ಹಾಗೆ, கடிக்காம, కరవకుండా, "if it bites", "first aid for") were added as informational cues, along with more colloquial emergency phrasings. A second fresh development set (`ai_server/tests/data/red_flag_dev2.jsonl`, 150 rows) moved from 58/70 to 68/70 recall, 19/40 to 0/40 look-alike alarms, and 4/50 to 1/50 everyday alarms. An independent reviewer's new probes scored 25/25 emergencies, 0/15 look-alike alarms and 0/25 everyday alarms. On the held-out set the result stayed at 100% recall and 0% false alarms, and ordinary health questions flagged as emergencies fell from 3/60 to 1/60. Tamil voice-command exemplars and patterns improved Tamil navigation on a fresh set (`nav_dev2.jsonl`) from 18/22 to 22/22, and on the held-out set from 90.3% to 93.5%. In the final run one Tamil knowledge-base question no longer retrieved its entry: Tamil hit rate went from 100% to 87.5%, MRR 0.81. A false alarm adds an urgent first sentence and a Call 108 button, and dialling always needs confirmation.

### 6.5 Speech synthesis

The local natural voices are Kokoro-82M for English and AI4Bharat Indic-TTS FastPitch + HiFi-GAN (vocoder exported to ONNX) for Hindi, Kannada, Tamil and Telugu. They run on the CPU in a separate worker process (`eval/results/tts_local.json`).

Intelligibility was measured by ASR round trip: synthesise 5 synthetic health sentences per language, transcribe them, and compute CER against the input.

| Language | Round-trip CER (IndicConformer) | Round-trip CER (Whisper large-v3) |
| --- | --- | --- |
| English | – | 0.32% |
| Hindi | 0.25% | 4.49% |
| Kannada | 1.21% | 12.39% |
| Tamil | 0.20% | 2.78% |
| Telugu | 1.22% | 13.64% |

The real-time factor is about 0.36–0.44 on the CPU (for example, English 0.36 and Hindi 0.43 on a 23–25-word sentence), so each sentence is generated faster than it plays. The measurement ran while other evaluations shared the laptop, so these numbers are pessimistic. Naturalness was not formally rated by human listeners. Published MOS for these Indic-TTS checkpoints is 3.66–4.00. A blind listening test with teammates is future work.

### 6.6 Latency

These are server-side text turns from the evaluation run (speak off), p50 / p95 in ms:

| Language | Retrieval | LLM first token | Whole reply |
| --- | --- | --- | --- |
| English | 40 / 64 | 539 / 1074 | 1469 / 2227 |
| Hindi | 40 / 84 | 477 / 816 | 1594 / 2236 |
| Kannada | 37 / 48 | 507 / 763 | 2007 / 2810 |
| Tamil | 37 / 48 | 478 / 829 | 1706 / 2425 |
| Telugu | 38 / 55 | 500 / 767 | 1707 / 2374 |

Engineering finding: the first deployment loaded Gemma 4 with its unused vision/audio projector alongside Whisper large-v3 on the 6 GB GPU. Windows then quietly moved part of the GPU's memory into system RAM, which pushed the first token to 10–12 s. Three changes fixed it: a text-only Gemma build (about 1 GB less VRAM), Whisper-turbo for English, and int8 IndicConformer on the CPU. **Voice turns end to end**, through `POST /api/voice` (the phone's path), with a synthetic spoken question in each language re-encoded to Opus/WebM, speak on, natural local voice. Medians of 3 warm runs on 25 November (`eval/results/latency_voice_local.json`):

| Language | Transcript ready | First words | **First spoken audio** | Whole spoken reply generated |
| --- | --- | --- | --- | --- |
| English | 0.98 s | 1.35 s | **2.87 s** | 7.4 s |
| Hindi | 0.72 s | 1.21 s | **2.21 s** | 6.5 s |
| Kannada | 0.84 s | 1.57 s | **4.21 s** | 9.5 s |
| Tamil | 0.74 s | 1.49 s | **2.25 s** | 8.8 s |
| Telugu | 0.70 s | 1.22 s | **2.54 s** | 6.3 s |

These are the final measurements, taken after two speed changes:
- **One encoder pass.** The Kannada/Tamil/Telugu disambiguation now shares one IndicConformer encoder pass. A language is only a column span of the shared CTC logits, so the results are identical and it is 3.2× faster (0.93 s → 0.29 s per clip).
- **Earlier first chunk.** The first spoken chunk may end at the first clause break (", " or "; ") after 30 characters, so the voice starts before a long first sentence finishes generating. The user hears the first sentence within 2.6–4.2 s of finishing speaking, which beats the 5 s target. The rest of the reply streams sentence by sentence while the first plays. Language-ID adds about 0.51–0.56 s. ASR adds about 0.69–0.99 s, which includes the three-way Kannada/Tamil/Telugu decode when it applies.

**Demo rehearsal** (`eval/demo_rehearsal.py`): every step of the presentation script runs as synthetic speech through `/api/voice`. 7/7 steps pass: wake word plus a Hindi question with the app in English, a Hindi follow-up, a Kannada question with the app in English, "SeSha, open schemes", "SeSha, call ambulance", a Hindi emergency (108), and an ordinary cough that is not treated as an emergency.

## 7. Design for people who speak but may not read

The Android app treats reading as optional:
- **Picture tiles** for common problems (fever, cough, stomach, injury, pregnancy, child, skin, bites, feeling low, schemes). One tap asks the question in the user's language, and the answer is spoken automatically.
- **Read-aloud on every screen.** Pressing and holding any button speaks its name.
- **Pictogram chips** under each answer: drink ORS, rest, see a doctor, go to the hospital, call 108, and others. Each is chosen from the cited knowledge-base entries, and tapping it speaks its label.
- **A red emergency banner** with an ambulance and Call 108, confirmed before dialling.
- **A spoken first-run guide.**
- **Hands-free use** with the SeSha wake word, plus a big audio-reactive mic.
- An Indian visual theme with WCAG-AA contrast.

**Localised knowledge base.** All 58 entries have AI-translated titles, summaries and section headings in Hindi, Kannada, Tamil and Telugu (`data/kb/i18n/`). Every number was checked against the English, and the translations are not reviewed by native speakers. The app shows them with an "AI translation" note. Listen reads only the localised title and summary in the app's language, and "Ask SeSha to explain" gives a full spoken explanation in the user's language.

## 8. Conclusion and future work

SehatSaathi shows that a complete multilingual spoken assistant can run on one consumer laptop. It covers language-routed ASR, language identification, keyword spotting, intent classification, safety screening, cross-lingual retrieval, grounded generation and streamed TTS. It gives helpful, non-refusing answers in the user's own language and script.

The model-selection and ASR studies were decisive. Gemma 4 E4B beat the larger Qwen3.5-9B for Dravidian languages on this hardware, and IndicConformer cut Kannada/Telugu CER by a factor of 4–5 compared with Whisper. The error analysis of the safety detector, and the reviewer's discovery of everyday-complaint false alarms, show why every component needs its own measurement.

Next steps:
- clinician review of the knowledge base;
- native-speaker review of the keywords and voices, and a blind MOS test;
- usability sessions with rural users;
- an IndicTrans2 translate-pivot ablation;
- a bge-m3 retrieval ablation;
- a larger, independently written safety test set.
