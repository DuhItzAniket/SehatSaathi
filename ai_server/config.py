"""Environment-driven settings for the SehatSaathi PC AI server."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
ROOT = PACKAGE_DIR.parent

VERSION = "2.0.0"
LANGUAGES: tuple[str, ...] = ("en", "hi", "kn", "ta", "te")
SCREENS: tuple[str, ...] = ("chat", "schemes", "health", "hospitals", "emergency", "settings")
VOICES: tuple[str, ...] = ("local", "online")

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi",
    "kn": "Kannada",
    "ta": "Tamil",
    "te": "Telugu",
}

# Bounds from docs/ai/API_CONTRACT.md
MAX_MESSAGE_CHARS = 2000
MAX_HISTORY_ITEMS = 8
MAX_HISTORY_ITEM_CHARS = 2000
MAX_AUDIO_BYTES = 10 * 1024 * 1024
MAX_AUDIO_SECONDS = 60.0
MAX_TTS_CHARS = 4000
MAX_JSON_BODY_BYTES = 64 * 1024

# sehat-gemma4-text is gemma4:e4b without its vision/audio projector (about 1 GB less VRAM);
# scripts/start_ai_server.py creates it from gemma4:e4b when it is missing.
TEXT_MODEL = "sehat-gemma4-text"
DEFAULT_LLM_FALLBACKS = [TEXT_MODEL, "gemma4:e4b", "qwen3.5:4b"]


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    return default if value is None or value.strip() == "" else value.strip()


def _env_int(name: str, default: int) -> int:
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(_env(name, str(default)))
    except ValueError:
        return default


def _env_list(name: str, default: list[str]) -> list[str]:
    raw = os.environ.get(name)
    if raw is None:
        return list(default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass
class Settings:
    llm_model: str = TEXT_MODEL
    llm_fallbacks: list[str] = field(default_factory=lambda: list(DEFAULT_LLM_FALLBACKS))
    ollama_url: str = "http://127.0.0.1:11434"
    llm_temperature: float = 0.3
    llm_num_ctx: int = 4096
    llm_num_predict: int = 350
    llm_num_predict_indic: int = 520
    # long keep-alive: a demo often idles for more than 30 min, and reloading the model costs 20-40 s
    llm_keep_alive: str = "24h"
    llm_timeout_s: float = 120.0

    asr_model: str = "large-v3-turbo"
    asr_device: str = "cuda"
    asr_compute_type: str = "int8_float16"
    asr_beam_size: int = 5
    asr_timeout_s: float = 45.0
    # CPU Whisper used only when the GPU Whisper misses its deadline (GPU saturated); "" disables
    asr_rescue_model: str = "medium"
    asr_gpu_deadline_s: float = 12.0
    # languages routed to AI4Bharat IndicConformer (speech_workers/indic_asr.py) when its files exist
    asr_indic_langs: list[str] = field(default_factory=lambda: ["hi", "kn", "ta", "te"])

    tts_default: str = "local"
    # cpu by default: torch's cuDNN and CTranslate2's cuDNN (Whisper on CUDA) clash in one process
    # ("Could not load symbol cudnnGetLibConfig" kills the server), so torch models stay on the CPU.
    tts_local_device: str = "cpu"  # cpu | cuda | auto
    pivot_langs: frozenset[str] = frozenset()
    translate_model: str = "facebook/nllb-200-distilled-600M"

    embed_model: str = "intfloat/multilingual-e5-base"
    rag_top_k: int = 4
    intent_threshold: float = 0.87
    intent_margin: float = 0.025
    # semantic red-flag stage (safety.SemanticRedFlags): threshold tuned on tests/data/red_flag_dev.jsonl split=tune;
    # margin 0.01 (not 0.0) after reviewer probes showed everyday complaints ("my child has cough") tying with urgent exemplars
    red_flag_semantic: bool = True
    red_flag_threshold: float = 0.88
    red_flag_margin: float = 0.01

    host: str = "127.0.0.1"
    port: int = 8790

    kb_dir: Path = ROOT / "data" / "kb"
    cache_dir: Path = PACKAGE_DIR / ".cache"
    exemplars_path: Path = PACKAGE_DIR / "data" / "intent_exemplars.json"
    red_flag_exemplars_path: Path = PACKAGE_DIR / "data" / "red_flag_exemplars.json"
    mobile_dist: Path = ROOT / "mobile" / "dist"
    warmup: bool = False

    def num_predict_for(self, language: str) -> int:
        return self.llm_num_predict if language == "en" else max(self.llm_num_predict, self.llm_num_predict_indic)


def load_settings() -> Settings:
    pivot = {lang for lang in _env_list("SEHAT_PIVOT_LANGS", []) if lang in LANGUAGES and lang != "en"}
    return Settings(
        llm_model=_env("SEHAT_LLM_MODEL", TEXT_MODEL),
        llm_fallbacks=_env_list("SEHAT_LLM_FALLBACKS", DEFAULT_LLM_FALLBACKS),
        ollama_url=_env("OLLAMA_URL", _env("SEHAT_OLLAMA_URL", "http://127.0.0.1:11434")).rstrip("/"),
        llm_temperature=_env_float("SEHAT_LLM_TEMPERATURE", 0.3),
        llm_num_ctx=_env_int("SEHAT_LLM_NUM_CTX", 4096),
        llm_num_predict=_env_int("SEHAT_LLM_NUM_PREDICT", 350),
        llm_num_predict_indic=_env_int("SEHAT_LLM_NUM_PREDICT_INDIC", 520),
        llm_keep_alive=_env("SEHAT_LLM_KEEP_ALIVE", "24h"),
        asr_model=_env("SEHAT_ASR_MODEL", "large-v3-turbo"),
        asr_device=_env("SEHAT_ASR_DEVICE", "cuda"),
        asr_compute_type=_env("SEHAT_ASR_COMPUTE_TYPE", "int8_float16"),
        asr_beam_size=_env_int("SEHAT_ASR_BEAM_SIZE", 5),
        asr_timeout_s=_env_float("SEHAT_ASR_TIMEOUT_S", 45.0),
        asr_rescue_model=os.environ.get("SEHAT_ASR_RESCUE_MODEL", "medium").strip(),
        asr_gpu_deadline_s=_env_float("SEHAT_ASR_GPU_DEADLINE_S", 12.0),
        asr_indic_langs=[lang for lang in _env_list("SEHAT_ASR_INDIC_LANGS", ["hi", "kn", "ta", "te"])
                         if lang in LANGUAGES],
        tts_default=_env("SEHAT_TTS_DEFAULT", "local") if _env("SEHAT_TTS_DEFAULT", "local") in VOICES else "local",
        tts_local_device=_env("SEHAT_TTS_DEVICE", "cpu"),
        pivot_langs=frozenset(pivot),
        translate_model=_env("SEHAT_TRANSLATE_MODEL", "facebook/nllb-200-distilled-600M"),
        embed_model=_env("SEHAT_EMBED_MODEL", "intfloat/multilingual-e5-base"),
        rag_top_k=_env_int("SEHAT_RAG_TOP_K", 4),
        intent_threshold=_env_float("SEHAT_INTENT_THRESHOLD", 0.87),
        intent_margin=_env_float("SEHAT_INTENT_MARGIN", 0.025),
        red_flag_semantic=_env("SEHAT_RED_FLAG_SEMANTIC", "1") not in ("0", "false", "no"),
        red_flag_threshold=_env_float("SEHAT_RED_FLAG_THRESHOLD", 0.88),
        red_flag_margin=_env_float("SEHAT_RED_FLAG_MARGIN", 0.01),
        host=_env("SEHAT_HOST", "127.0.0.1"),
        port=_env_int("SEHAT_PORT", 8790),
        kb_dir=Path(_env("SEHAT_KB_DIR", str(ROOT / "data" / "kb"))),
        cache_dir=Path(_env("SEHAT_CACHE_DIR", str(PACKAGE_DIR / ".cache"))),
        mobile_dist=Path(_env("SEHAT_MOBILE_DIST", str(ROOT / "mobile" / "dist"))),
        warmup=_env("SEHAT_WARMUP", "0") in ("1", "true", "yes"),
    )


def normalize_model_name(name: str) -> str:
    name = name.strip()
    return name if ":" in name else f"{name}:latest"


def resolve_llm_model(configured: str, fallbacks: list[str], available: list[str]) -> str | None:
    """Pick the configured model if Ollama has it, else the first fallback it has."""
    have = {normalize_model_name(m) for m in available}
    for candidate in [configured, *fallbacks]:
        if normalize_model_name(candidate) in have:
            return candidate
    return None
