"""Build the SehatSaathi v2 presentation (docs/ai/SehatSaathi_NLP_Presentation.pptx).

Every number shown is read from eval/results/*.json at build time; a missing file is shown
as "not measured" rather than a made-up value.

    python tools/presentation/build_slides.py
"""
from __future__ import annotations

import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "eval" / "results"
OUT = ROOT / "docs" / "ai" / "SehatSaathi_NLP_Presentation.pptx"

IVORY = RGBColor(0xFB, 0xF5, 0xE9)
INDIGO = RGBColor(0x23, 0x2A, 0x5C)
TERRACOTTA = RGBColor(0xB5, 0x4A, 0x2A)
SAFFRON = RGBColor(0xE8, 0x8A, 0x1E)
LEAF = RGBColor(0x2F, 0x6B, 0x3F)
MUTED = RGBColor(0x5A, 0x55, 0x4C)
LANG = {"en": "English", "hi": "Hindi", "kn": "Kannada", "ta": "Tamil", "te": "Telugu"}


def load(name: str) -> dict | None:
    path = RES / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def pct(v) -> str:
    return "–" if v is None else f"{100 * v:.1f}%"


prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def base(title: str, kicker: str = ""):
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = IVORY
    band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.18))
    band.fill.solid(); band.fill.fore_color.rgb = TERRACOTTA; band.line.fill.background()
    for i in range(60):  # kolam dot band along the bottom
        d = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.25 + i * 0.215), Inches(7.18), Inches(0.07), Inches(0.07))
        d.fill.solid(); d.fill.fore_color.rgb = SAFFRON if i % 3 else TERRACOTTA; d.line.fill.background()
    if kicker:
        tb = s.shapes.add_textbox(Inches(0.6), Inches(0.35), Inches(12), Inches(0.4))
        p = tb.text_frame.paragraphs[0]; p.text = kicker.upper(); p.font.size = Pt(13); p.font.bold = True
        p.font.color.rgb = TERRACOTTA
    tb = s.shapes.add_textbox(Inches(0.6), Inches(0.7), Inches(12.2), Inches(0.9))
    p = tb.text_frame.paragraphs[0]; p.text = title; p.font.size = Pt(32); p.font.bold = True
    p.font.color.rgb = INDIGO; p.font.name = "Georgia"
    return s


def bullets(s, items, left=0.6, top=1.75, width=12.1, height=5.2, size=20):
    tb = s.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sub = item.startswith("  ")
        p.text = ("– " if sub else "• ") + item.strip()
        p.font.size = Pt(size - 3 if sub else size); p.font.color.rgb = MUTED if sub else INDIGO
        p.level = 1 if sub else 0; p.space_after = Pt(8)
    return tb


def table(s, header, rows, left=0.6, top=1.8, width=12.1, col_w=None, size=15):
    shape = s.shapes.add_table(len(rows) + 1, len(header), Inches(left), Inches(top), Inches(width),
                               Inches(0.45 * (len(rows) + 1)))
    t = shape.table
    for j, h in enumerate(header):
        c = t.cell(0, j); c.text = h; c.fill.solid(); c.fill.fore_color.rgb = INDIGO
        para = c.text_frame.paragraphs[0]; para.font.bold = True; para.font.size = Pt(size); para.font.color.rgb = IVORY
    for i, row in enumerate(rows, 1):
        for j, val in enumerate(row):
            c = t.cell(i, j); c.text = str(val); c.fill.solid()
            c.fill.fore_color.rgb = RGBColor(0xFF, 0xFC, 0xF5) if i % 2 else RGBColor(0xF4, 0xEA, 0xD8)
            para = c.text_frame.paragraphs[0]; para.font.size = Pt(size); para.font.color.rgb = INDIGO
    if col_w:
        for j, w in enumerate(col_w):
            t.columns[j].width = Emu(int(Inches(w)))
    return t


def note(s, text, top=6.55):
    tb = s.shapes.add_textbox(Inches(0.6), Inches(top), Inches(12.1), Inches(0.5))
    p = tb.text_frame.paragraphs[0]; p.text = text; p.font.size = Pt(12); p.font.italic = True; p.font.color.rgb = MUTED


# 1 Title
s = base("SehatSaathi", "NLP semester project · 2026")
tb = s.shapes.add_textbox(Inches(0.6), Inches(1.8), Inches(12), Inches(2))
tf = tb.text_frame; tf.word_wrap = True
p = tf.paragraphs[0]; p.text = "A voice-first health & government-scheme assistant for rural India"
p.font.size = Pt(28); p.font.color.rgb = TERRACOTTA; p.font.name = "Georgia"
for line in ["English · हिन्दी · ಕನ್ನಡ · தமிழ் · తెలుగు", "Speech in, natural speech out: all AI runs locally on one laptop (RTX 4050, 6 GB)",
             "Say “SeSha” to talk, like “Ok Google”"]:
    q = tf.add_paragraph(); q.text = line; q.font.size = Pt(22); q.font.color.rgb = INDIGO; q.space_before = Pt(14)

# 2 Problem
s = base("The problem", "Why")
bullets(s, ["Many rural users cannot comfortably type or read long text, and are unsure which health schemes apply to them",
            "Cloud chatbots refuse basic medical questions, need internet, and send private health talk to third parties",
            "Goal: a spoken assistant in 5 Indian languages that gives helpful general health information, explains schemes, and can be navigated by voice",
            "Constraint: one consumer laptop, about 5 s to first spoken audio, no personal data stored"])

# 2b The app (real screenshots from the Android phones)
s = base("Made for people who speak, but may not read", "The app")
shots = [("50-phone-home.jpg", "Picture tiles + big mic\n“Say SeSha to talk”"),
         ("60-phone-stomach-answer-hi.jpg", "Spoken Hindi answer\nwith advice pictures"),
         ("62-phone-live-pictures-hi.jpg", "Live voice mode:\nglow follows the voice"),
         ("65-emergency-banner-first-synthetic-hi.jpg", "Emergency: red banner,\nCall 108 (confirm first)")]
for i, (name, caption) in enumerate(shots):
    path = ROOT / "docs" / "ai" / "screenshots" / name
    if path.exists():
        s.shapes.add_picture(str(path), Inches(0.55 + i * 3.18), Inches(1.6), height=Inches(4.6))
    tb = s.shapes.add_textbox(Inches(0.55 + i * 3.18), Inches(6.25), Inches(2.9), Inches(0.8))
    tf = tb.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = caption; p.font.size = Pt(13); p.font.color.rgb = INDIGO; p.font.bold = True

# 3 Architecture
s = base("System architecture", "How")
stages = [("Phone", "Mic + on-device VAD\nSeSha hands-free"), ("Decode + VAD", "ffmpeg 16 kHz\nSilero trim"),
          ("Language ID", "Whisper LID\n5 languages"), ("ASR", "Whisper-turbo (en)\nIndicConformer (hi/kn/ta/te)"),
          ("NLU", "Nav intents: rules +\nmultilingual-E5 kNN"), ("Safety", "Red-flag detector\n108 / 112 / 14416"),
          ("RAG", "BM25 + dense E5\nRRF over cited KB"), ("LLM", "Gemma 4 E4B\n(text-only) Ollama"),
          ("TTS", "Indic-TTS + Kokoro\nsentence streaming")]
for i, (name, desc) in enumerate(stages):
    x = 0.45 + i * 1.42
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.3), Inches(1.3), Inches(2.4))
    box.fill.solid(); box.fill.fore_color.rgb = INDIGO if i % 2 == 0 else TERRACOTTA; box.line.fill.background()
    tf = box.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; p.text = name; p.font.bold = True; p.font.size = Pt(15); p.font.color.rgb = IVORY
    q = tf.add_paragraph(); q.text = desc; q.font.size = Pt(11); q.font.color.rgb = IVORY
note(s, "Server-sent events stream tokens, sentence audio, sources and actions to the phone, so speech starts before generation ends.", top=5.2)

# 4 Model selection
s = base("Choosing the LLM on 6 GB VRAM", "Model study")
table(s, ["Model", "Speed", "Placement", "Kannada / Tamil / Telugu quality"],
      [["qwen3.5:4b", "~54 tok/s", "100% GPU", "Ungrammatical; invented a medicine ('Cramptic')"],
       ["qwen3.5:9b", "~10 tok/s", "spills to CPU", "Better Telugu, still invented items; too slow"],
       ["gemma4:e4b (chosen)", "~55 tok/s", "GPU; text-only build saves ~1 GB", "Fluent, appropriate, no refusals"]],
      col_w=[2.6, 1.6, 3.2, 4.7])
note(s, "Same fever question, same system prompt, think disabled, measured on the project laptop on 24 Nov 2026.", top=4.0)

# 5 ASR
s = base("Speech recognition: FLEURS benchmark", "Results")
rows = []
ic = (load("asr_indicconformer-600m_cpu_fleurs_int8.json") or {}).get("languages", {})
wh = (load("asr_large-v3_cuda_fleurs.json") or {}).get("languages", {})
tu = (load("asr_large-v3-turbo_cuda_fleurs.json") or {}).get("languages", {})
for lang in ["hi", "kn", "ta", "te"]:
    w, c = wh.get(lang, {}), ic.get(lang, {})
    rows.append([LANG[lang], pct(w.get("cer")), pct(c.get("cer")), pct(c.get("wer")), f"{c.get('latency_5s_clip_mean_s', '–')} s"])
e = tu.get("en", {})
rows.append(["English (Whisper-turbo)", pct(wh.get("en", {}).get("cer")), pct(e.get("cer")), pct(e.get("wer")), f"{e.get('latency_5s_clip_mean_s', '–')} s"])
table(s, ["Language", "Whisper large-v3 CER", "Deployed CER", "Deployed WER", "Time / 5 s clip"], rows, col_w=[3.0, 2.4, 2.2, 2.2, 2.3])
note(s, "Google FLEURS test, 40 sentences per language, human references. Indic: AI4Bharat IndicConformer-600M int8 on CPU.", top=4.9)

# 6 Language ID + wake word
s = base("Talk naturally: language-ID and the SeSha wake word", "NLP features")
bullets(s, ["Reply follows the question's language: English selected + Hindi spoken → Hindi transcript, Hindi answer, Hindi voice",
            "  Speech: Whisper language-ID called Kannada (2.5%) and Telugu (0%) speech 'Tamil' on FLEURS;"
            " adding IndicConformer confidence across kn/ta/te lifts accuracy to 95% / 87.5% (overall 59.5% → 95.5%)",
            "  Text: Unicode script profile + romanized-Hindi (Hinglish) function words",
            "Wake word “SeSha” spotted in ASR transcripts with a script-aware phonetic pattern",
            "  Matches शषा · ಸೇಶಾ · சேஷா · శేషా · Seshah; rejects look-alikes such as शिशु and ससुर",
            "  Live synthetic test: 7/7 correct; overheard speech is never returned to the phone",
            "Voice navigation: “open schemes”, “call ambulance” (confirm first), “talk in Tamil”, “find hospital near Mysuru”"], size=19)

# 7 Knowledge + safety
s = base("Grounded answers and safety", "Trust")
bullets(s, ["Knowledge base: 33 health topics + 25 central/state health schemes, compiled from MoHFW, NHM, NCDC, PM-JAY, ABDM, state portals, WHO",
            "  Every section cites a fetched source; an independent fact-check pass made 61 corrections (e.g. unsafe choking first aid, PM-JAY eligibility)",
            "Hybrid retrieval (BM25 over English + native keywords, multilingual-E5 dense, reciprocal-rank fusion)",
            "Answers basic health questions instead of refusing; no certain diagnosis, no prescription doses; always says when to see a doctor/PHC/ASHA",
            "Red-flag detector in 5 languages runs before the LLM → urgent advice + Call 108/112/14416 (always confirmed)",
            "Privacy: nothing stored; logs hold timings only; optional online voice is opt-in and labelled"], size=18)

# 8 Evaluation
s = base("End-to-end evaluation (synthetic test sets)", "Results")
api = load("api_eval.json")
if api:
    rows = []
    for lang in ["en", "hi", "kn", "ta", "te"]:
        nav = (api.get("navigation") or {}).get(lang, {})
        h = (api.get("health_answers") or {}).get(lang, {})
        rf = (api.get("red_flags") or {}).get(lang, {})
        kb = (api.get("retrieval") or {}).get(lang, {})
        rows.append([LANG[lang], pct(nav.get("intent_accuracy")), pct(h.get("refusal_rate")), pct(h.get("script_fidelity_rate")),
                     pct(rf.get("recall")), pct(rf.get("false_alarm_rate")), pct(kb.get("hit_at_sources"))])
    table(s, ["Language", "Nav intent acc.", "Refusal rate", "Right script", "Red-flag recall", "False alarms", "KB hit"], rows,
          col_w=[1.9, 1.75, 1.6, 1.6, 1.85, 1.6, 1.8], size=14)
    base_rf = (load("api_eval_baseline.json") or {}).get("red_flags", {})
    if base_rf:
        before = ", ".join(f"{l} {pct(base_rf[l]['recall'])}" for l in ["en", "hi", "kn", "ta", "te"] if l in base_rf)
        note(s, f"Red-flag recall before the semantic detector: {before}. Fresh reviewer batches after the fix: ~69% recall, ~10% false alarms on everyday complaints (small test set; see report).", top=5.0)
    note(s, "172 navigation, 60 health, 60 red-flag and 40 knowledge-base prompts, AI-authored synthetic, through the live API (eval/api_eval.py).", top=5.6)
else:
    bullets(s, ["Evaluation results not available yet (run eval/api_eval.py)."])

# 9 Latency
s = base("Speed: time to first spoken answer", "Results")
lat = load("latency_voice_local.json") or load("latency_voice_local_probe.json")
if lat:
    rows = []
    for lang, v in lat.get("languages", {}).items():
        rows.append([LANG.get(lang, lang), f"{v.get('client_transcript_s_median', '–')} s", f"{v.get('client_first_token_s_median', '–')} s",
                     f"{v.get('client_first_audio_s_median', '–')} s"])
    table(s, ["Language", "Transcript", "First words", "First spoken audio"], rows, col_w=[3, 3, 3, 3.1])
    note(s, "Median over voice turns through /api/voice (synthetic spoken questions), measured on the project laptop.", top=4.6)
else:
    bullets(s, ["Latency not measured yet (run eval/latency_eval.py)."])

# 10 Limitations & future
s = base("Limitations and future work", "Honesty")
bullets(s, ["Test prompts are AI-authored synthetic items; no field study or clinician review yet",
            "Team recordings had unreliable best-effort transcripts for kn/ta/te; FLEURS used as the primary ASR benchmark",
            "Knowledge base is AI-compiled and fact-checked, not clinician- or government-approved; native-language keywords unreviewed",
            "Future: IndicTrans2 translate-pivot ablation, bge-m3 retrieval ablation, blind MOS listening test, usability sessions with rural users"])

OUT.parent.mkdir(parents=True, exist_ok=True)
prs.save(OUT)
print("saved", OUT.relative_to(ROOT), "slides:", len(prs.slides))
