"""Build and run the laptop demo with an explicitly chosen speech mode."""
import argparse
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.local_transcriber import LocalTranscriber
from backend.app.media import decoder_available


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--speech', choices=['local','groq'], default='local', help='Groq sends consented audio to the configured provider; local supports English')
    parser.add_argument('--port', type=int, default=8787)
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--check', action='store_true', help='Check installed speech prerequisites, then exit')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Use a port between 1024 and 65535.')
    worker = ROOT / ('work/local-speech-venv/Scripts/python.exe' if os.name == 'nt' else 'work/local-speech-venv/bin/python')
    model = ROOT / 'data/models/whisper-tiny'
    npm = shutil.which('npm.cmd') or shutil.which('npm')
    if not npm or not (ROOT / 'frontend/node_modules').is_dir():
        print('Frontend dependencies are missing. Follow docs/OPERATIONS.md first.', flush=True)
        return 1
    if args.speech == 'groq':
        from scripts.demo_cloud import environment as cloud_environment
        try:
            speech_environment = cloud_environment(ROOT)
            ready = decoder_available()
        except (OSError, ValueError):
            print('Groq demo configuration is unavailable. Check docs/evaluation/GROQ_DEMO_SPEECH.md; no provider details or key are printed.', flush=True)
            return 1
        expected_mode, expected_languages = 'cloud', ['en','hi','kn','hi-en']
        print('Selected Groq cloud speech. Internet and recording consent are required; the dated demo budget applies.', flush=True)
    else:
        print('Checking the installed local speech model and audio decoder...', flush=True)
        try:
            ready = decoder_available() and LocalTranscriber(worker, model).preflight()
        except (OSError, ValueError, KeyError):
            ready = False
        speech_environment = {'SEHAT_ENABLE_TRANSCRIPTION':'1', 'SEHAT_SPEECH_ENGINE':'local-whisper',
            'SEHAT_LOCAL_SPEECH_PYTHON':str(worker), 'SEHAT_LOCAL_SPEECH_MODEL':str(model)}
        expected_mode, expected_languages = 'local', ['en']
    if not ready:
        print('Speech prerequisites are not ready. Check the speech setup documentation; no server was started.', flush=True)
        return 1
    if args.check:
        print('Selected speech prerequisites passed. No server or recording was started.', flush=True)
        return 0
    # Refuse occupied ports. Never terminate or silently reuse somebody else's server.
    try:
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', args.port))
    except OSError:
        print(f'Port {args.port} is busy. Press Ctrl+C in your earlier demo terminal or use --port with a free port.', flush=True)
        return 1
    print('Building the app for this demo...', flush=True)
    if subprocess.run([npm, '--prefix', 'frontend', 'run', 'build'], cwd=ROOT).returncode:
        print('Build failed; no demo server was started.', flush=True)
        return 1
    environment = {**os.environ, **speech_environment, 'SEHAT_SERVE_FRONTEND':'1',
                   'SEHAT_ALLOWED_HOSTS':'localhost,127.0.0.1'}
    address = f'http://127.0.0.1:{args.port}'
    process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'backend.app.main:app',
                                '--host', '127.0.0.1', '--port', str(args.port), '--no-access-log'],
                               cwd=ROOT, env=environment,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            if process.poll() is not None:
                print('Demo server stopped during startup. Check the message above.', flush=True)
                return 1
            try:
                with opener.open(address + '/api/capabilities', timeout=2) as response:
                    capabilities = json.load(response)
                if (capabilities.get('transcription_enabled') is True
                        and capabilities.get('transcription_mode') == expected_mode
                        and capabilities.get('transcription_languages') == expected_languages):
                    break
                print('The server did not enable the selected speech mode. Check the demo setup.', flush=True)
                return 1
            except (OSError, ValueError, urllib.error.URLError):
                time.sleep(0.25)
        else:
            print('Demo startup timed out. No background server will be left running.', flush=True)
            return 1
        print(f'\nDemo ready: {address}\nChoose a supported speech language, tap the sphere, agree, then allow the microphone.\n'
              'Speak, then pause for about 3.5 seconds or tap Stop. Your question is sent automatically.\n'
              'Voice mode reads the reply, then listens again. Use End voice conversation to finish.\n'
              'Keep this terminal open. Press Ctrl+C to stop the demo.\n'
              'Speech recognition is experimental; this preview does not diagnose or prescribe.\n', flush=True)
        if not args.no_browser:
            webbrowser.open(address)
        process.wait()
        return process.returncode or 0
    except KeyboardInterrupt:
        print('\nStopping the demo...', flush=True)
        return 0
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    raise SystemExit(main())
