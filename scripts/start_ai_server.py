"""Start the SehatSaathi PC AI server (ai_server/) for the phone app or a desktop browser.

    .venv-ai\\Scripts\\python.exe scripts\\start_ai_server.py            # this PC only (127.0.0.1)
    .venv-ai\\Scripts\\python.exe scripts\\start_ai_server.py --lan      # also reachable from the phone on Wi-Fi
    .venv-ai\\Scripts\\python.exe scripts\\start_ai_server.py --no-warmup

It checks that Ollama is running (and starts it if it is installed but stopped), that the
language model is pulled and that ffmpeg is on PATH, warms the models up in the background,
and prints the addresses to use. Nothing the user says is logged: only timings and sizes.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass


def say(text: str = "") -> None:
    print(text, flush=True)


def ollama_tags(url: str, timeout: float = 3.0) -> list[str] | None:
    try:
        with urllib.request.urlopen(f"{url}/api/tags", timeout=timeout) as response:  # noqa: S310 - local URL
            data = json.loads(response.read().decode("utf-8"))
        return [m.get("name") or m.get("model") for m in data.get("models", [])]
    except (urllib.error.URLError, OSError, ValueError):
        return None


def find_ollama() -> str | None:
    found = shutil.which("ollama")
    if found:
        return found
    candidate = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
    return str(candidate) if candidate.is_file() else None


def ensure_ollama(url: str) -> list[str] | None:
    tags = ollama_tags(url)
    if tags is not None:
        return tags
    exe = find_ollama()
    is_local = "127.0.0.1" in url or "localhost" in url
    if not exe or not is_local:
        return None
    say(f"Ollama is not running. Starting it: {exe} serve")
    flags = 0
    if os.name == "nt":
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
            subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:
        subprocess.Popen([exe, "serve"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,  # noqa: S603
                         stderr=subprocess.DEVNULL, creationflags=flags, close_fds=True)
    except OSError as exc:
        say(f"  Could not start Ollama ({type(exc).__name__}).")
        return None
    for _ in range(40):
        time.sleep(0.5)
        tags = ollama_tags(url)
        if tags is not None:
            return tags
    return None


def lan_addresses() -> list[str]:
    found: list[str] = []

    def add(ip: str) -> None:
        if ip and ip not in found and not ip.startswith(("127.", "169.254.")) and ":" not in ip:
            found.append(ip)

    try:  # the interface used for outbound traffic (no packet is sent)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            add(s.getsockname()[0])
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            add(info[4][0])
    except OSError:
        pass

    def private(ip: str) -> bool:
        parts = [int(p) for p in ip.split(".")]
        return parts[0] == 10 or (parts[0] == 192 and parts[1] == 168) or (parts[0] == 172 and 16 <= parts[1] <= 31)

    return sorted(found, key=lambda ip: (not ip.startswith("192.168."), not private(ip), ip))


def ensure_text_model(tags: list[str]) -> list[str]:
    """Create sehat-gemma4-text (gemma4:e4b without its vision/audio projector) if it is missing."""
    from ai_server.config import TEXT_MODEL

    names = {t.split(":")[0] if t.endswith(":latest") else t for t in tags}
    if TEXT_MODEL in names or f"{TEXT_MODEL}:latest" in tags:
        return tags
    exe = find_ollama()
    if not exe or not any(t.startswith("gemma4:e4b") for t in tags):
        return tags
    say(f"Creating {TEXT_MODEL} (text-only Gemma 4 E4B, about 1 GB less GPU memory)...")
    try:
        modelfile = subprocess.run([exe, "show", "--modelfile", "gemma4:e4b"], capture_output=True, text=True,
                                   encoding="utf-8", timeout=60, check=True).stdout
        lines = modelfile.splitlines()
        froms = [i for i, line in enumerate(lines) if line.startswith("FROM ")]
        if len(froms) >= 2:  # the second FROM is the multimodal projector
            del lines[froms[1]]
        lines.append("PARAMETER num_ctx 4096")
        path = ROOT / "work" / "ollama" / "sehat-gemma4-text.Modelfile"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        subprocess.run([exe, "create", TEXT_MODEL, "-f", str(path)], capture_output=True, timeout=600, check=True)
        say(f"[ok] Created {TEXT_MODEL}.")
        return tags + [f"{TEXT_MODEL}:latest"]
    except (OSError, subprocess.SubprocessError) as exc:
        say(f"[i] Could not create {TEXT_MODEL} ({type(exc).__name__}); using gemma4:e4b.")
        return tags


TTS_URL = "http://127.0.0.1:8791"


def tts_worker_up() -> bool:
    try:
        with urllib.request.urlopen(f"{TTS_URL}/health", timeout=2) as response:  # noqa: S310 - local URL
            return response.status == 200
    except (urllib.error.URLError, OSError):
        return False


def start_tts_worker() -> subprocess.Popen | None:
    """Start speech_workers/tts_worker.py (natural local voice) unless it is already running."""
    if tts_worker_up():
        say("[ok] Natural voice worker already running.")
        return None
    python = ROOT / ".venv-tts" / "Scripts" / "python.exe"
    if not python.is_file():
        say("[i] .venv-tts not found: the PC voice uses the basic MMS voice.")
        return None
    env = dict(os.environ, SEHAT_TTS_PORT="8791", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    env.setdefault("SEHAT_TTS_THREADS", "8")
    log_path = ROOT / "work" / "tts-worker.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    proc = subprocess.Popen([str(python), "-X", "utf8", str(ROOT / "speech_workers" / "tts_worker.py")],  # noqa: S603
                            cwd=str(ROOT), env=env, stdin=subprocess.DEVNULL, stdout=log_path.open("ab"),
                            stderr=subprocess.STDOUT, creationflags=flags)
    say("[ok] Starting the natural voice worker (Indic-TTS + Kokoro); it loads in about a minute.")
    return proc


def find_adb() -> str | None:
    found = shutil.which("adb")
    if found:
        return found
    candidate = Path(os.environ.get("LOCALAPPDATA", "")) / "Android" / "Sdk" / "platform-tools" / "adb.exe"
    return str(candidate) if candidate.is_file() else None


def adb_reverse(port: int, quiet: bool = False) -> bool:
    adb = find_adb()
    if not adb:
        return False
    try:
        devices = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=10).stdout
        attached = [line.split()[0] for line in devices.splitlines()[1:] if line.strip().endswith("device")]
        if not attached:
            if not quiet:
                say("[i] No phone on USB (adb). Plug it in with USB debugging on, or use Wi-Fi.")
            return False
        subprocess.run([adb, "reverse", f"tcp:{port}", f"tcp:{port}"], capture_output=True, timeout=10, check=True)
        if not quiet:
            say(f"[ok] Phone on USB: forwarded, the app can use http://localhost:{port}")
        return True
    except (OSError, subprocess.SubprocessError):
        return False


def keep_adb_reverse(port: int) -> None:
    """Re-apply adb reverse every few seconds so a replugged phone reconnects by itself."""
    import threading

    def loop() -> None:
        while True:
            time.sleep(8)
            adb_reverse(port, quiet=True)

    threading.Thread(target=loop, name="adb-reverse", daemon=True).start()


def port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the SehatSaathi PC AI server.")
    parser.add_argument("--lan", action="store_true", help="listen on all interfaces so a phone on Wi-Fi can connect")
    parser.add_argument("--no-warmup", action="store_true", help="do not pre-load the models in the background")
    parser.add_argument("--port", type=int, default=None, help="port (default 8790 or SEHAT_PORT)")
    parser.add_argument("--host", default=None, help="explicit bind address (overrides --lan)")
    parser.add_argument("--model", default=None, help="Ollama model (default gemma4:e4b or SEHAT_LLM_MODEL)")
    args = parser.parse_args()

    if args.model:
        os.environ["SEHAT_LLM_MODEL"] = args.model
    os.environ["SEHAT_WARMUP"] = "0" if args.no_warmup else "1"
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

    from ai_server.config import VERSION, load_settings, resolve_llm_model

    settings = load_settings()
    if args.port:
        settings.port = args.port
    settings.host = args.host or ("0.0.0.0" if args.lan else "127.0.0.1")  # noqa: S104 - opt-in phone mode

    say(f"SehatSaathi AI server {VERSION}")
    say("=" * 60)
    problems = 0

    tags = ensure_ollama(settings.ollama_url)
    if tags is None:
        problems += 1
        say(f"[!] Ollama is not reachable at {settings.ollama_url}.")
        say("    Install it from https://ollama.com or start the Ollama app, then restart this server.")
        say("    Voice commands and the knowledge base still work; answers need Ollama.")
    else:
        tags = ensure_text_model(tags)
        model = resolve_llm_model(settings.llm_model, settings.llm_fallbacks, tags)
        if model is None:
            problems += 1
            say(f"[!] Ollama is running but the model {settings.llm_model} is not pulled.")
            say(f"    Run:  ollama pull {settings.llm_model}")
        elif model != settings.llm_model:
            say(f"[i] {settings.llm_model} is not pulled; using the fallback model {model}.")
        else:
            say(f"[ok] Ollama is running with {model}.")

    if shutil.which("ffmpeg") is None:
        problems += 1
        say("[!] ffmpeg is not on PATH. Voice input needs it: winget install Gyan.FFmpeg")
    else:
        say("[ok] ffmpeg found.")

    dist = Path(settings.mobile_dist)
    if (dist / "index.html").is_file():
        say(f"[ok] The app is built ({dist}); it is served at the addresses below.")
    else:
        say("[i] mobile/dist is not built, so http://localhost shows a status page only.")

    if not port_free(settings.host, settings.port):
        say(f"[!] Port {settings.port} is already in use. Is the server already running? Close it or use --port.")
        return 2

    tts_proc = start_tts_worker()
    if tts_proc is not None:
        import atexit

        atexit.register(lambda: tts_proc.poll() is None and tts_proc.terminate())
    adb_reverse(settings.port)
    keep_adb_reverse(settings.port)

    say("")
    say("Open on this PC:   http://localhost:%d" % settings.port)
    if settings.host in ("0.0.0.0", "::"):
        addresses = lan_addresses()
        if addresses:
            for ip in addresses:
                say(f"Phone on Wi-Fi:    http://{ip}:{settings.port}")
        else:
            say("Phone on Wi-Fi:    no LAN address found (connect the PC to Wi-Fi or a hotspot)")
        say("If Windows Firewall asks, allow Python on Private networks.")
    else:
        say("(Local only. Use --lan, or Start AI Server.cmd, to let a phone connect over Wi-Fi.)")
    say(f"Phone over USB:    adb reverse tcp:{settings.port} tcp:{settings.port}   then use http://localhost:{settings.port}")
    say(f"Health check:      http://localhost:{settings.port}/api/health")
    say("Warm-up:           " + ("loading models in the background (first answers may be slower)"
                                if settings.warmup else "off (models load on first use)"))
    say("Online voice:      only when chosen in the app; it sends reply text to Microsoft.")
    say("Press Ctrl+C to stop.")
    say("=" * 60)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                        datefmt="%H:%M:%S")
    for noisy in ("httpx", "httpcore", "urllib3", "huggingface_hub", "filelock", "faster_whisper"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    import uvicorn

    from ai_server.main import create_app

    app = create_app(settings)
    uvicorn.run(app, host=settings.host, port=settings.port, log_level="info", access_log=True,
                timeout_keep_alive=30)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
