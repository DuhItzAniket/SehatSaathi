@echo off
rem SehatSaathi local text-to-speech worker on http://127.0.0.1:8791 (localhost only).
rem Engines: Kokoro-82M (en) and AI4Bharat Indic-TTS FastPitch+HiFi-GAN (hi, kn, ta, te), CPU.
rem Models load in the background after start; poll GET /health until "ready" is true (~40-60 s).
rem Optional overrides (set before calling): SEHAT_TTS_LANGS, SEHAT_TTS_THREADS, SEHAT_TTS_EN_ENGINE,
rem SEHAT_TTS_EN_VOICE, SEHAT_TTS_DEVICE (cpu by default; cuda only if you have spare VRAM).
setlocal
set "ROOT=%~dp0.."
set "PY=%ROOT%\.venv-tts\Scripts\python.exe"
if not exist "%PY%" (
  echo TTS venv not found: %PY%
  echo Create it: py -3.11 -m venv --system-site-packages "%ROOT%\.venv-tts"
  echo then: "%PY%" -m pip install -r "%~dp0requirements-tts.txt" -c "%~dp0constraints-tts.txt"
  exit /b 1
)
if not defined SEHAT_TTS_PORT set "SEHAT_TTS_PORT=8791"
if not defined SEHAT_TTS_THREADS set "SEHAT_TTS_THREADS=8"
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
cd /d "%ROOT%"
"%PY%" -X utf8 "%~dp0tts_worker.py"
endlocal
