"""Optional local worker: pinned files, bounded pipes, no audio written to disk."""
import asyncio
from contextlib import suppress
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

from backend.app.transcriber import SpeechFailure, Transcript

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'tools/local-speech/model.json'
WORKER = Path(__file__).with_name('local_speech_worker.py')
OUTPUT_LIMIT = 16384


def verify_model(directory: Path) -> None:
    """Compare every required artifact with the checked-in revision manifest."""
    for item in json.loads(MANIFEST.read_text(encoding='utf-8'))['files']:
        path = directory / item['name']
        if path.is_symlink() or path.stat().st_size != item['bytes']:
            raise ValueError('local_model_mismatch')
        with path.open('rb') as handle:
            digest = sha256()
            while block := handle.read(1024 * 1024):
                digest.update(block)
        if digest.hexdigest() != item['sha256']:
            raise ValueError('local_model_mismatch')


def worker_environment() -> dict[str, str]:
    # Do not pass provider keys, approval paths or other app configuration.
    allowed = {'SYSTEMROOT', 'WINDIR', 'PATH', 'TEMP', 'TMP', 'HOME', 'USERPROFILE'}
    env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    env.update(HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
               DO_NOT_TRACK='1', OMP_NUM_THREADS='2', TOKENIZERS_PARALLELISM='false')
    return env


class LocalTranscriber:
    def __init__(self, python: Path, model: Path, *, timeout: float = 25):
        self.python, self.model, self.timeout = python.resolve(), model.resolve(), timeout

    def command(self, *, check: bool = False) -> list[str]:
        return [str(self.python), '-I', '-X', 'utf8', str(WORKER), str(self.model)] + (['--check'] if check else [])

    def preflight(self) -> bool:
        try:
            verify_model(self.model)
            result = subprocess.run(self.command(check=True), input=b'', stdout=subprocess.PIPE,
                                    stderr=subprocess.DEVNULL, timeout=25, env=worker_environment(),
                                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            return result.returncode == 0 and result.stdout == b'ready\n'
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return False

    async def transcribe(self, audio: bytes, mime: str, language: str) -> Transcript:
        if mime != 'audio/wav' or language != 'en' or not 0 < len(audio) <= 4194304:
            raise SpeechFailure('invalid_audio')
        process = None
        try:
            async with asyncio.timeout(self.timeout):
                process = await asyncio.create_subprocess_exec(
                    *self.command(), stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.DEVNULL, env=worker_environment(),
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
                process.stdin.write(audio)
                await process.stdin.drain()
                process.stdin.close()
                output = bytearray()
                while chunk := await process.stdout.read(4096):
                    output.extend(chunk)
                    if len(output) > OUTPUT_LIMIT:
                        raise SpeechFailure('invalid_transcript')
                if await process.wait() != 0:
                    raise SpeechFailure()
                payload = json.loads(output)
                text = payload.get('text') if isinstance(payload, dict) else None
                if not isinstance(text, str) or not text.strip() or len(text) > 2000 or payload.get('language') != 'en':
                    raise SpeechFailure('invalid_transcript')
                return Transcript(text.strip(), 'en')
        except (OSError, ValueError, TimeoutError):
            raise SpeechFailure() from None
        finally:
            # Cancellation and timeout release the CPU worker before the next request.
            if process is not None and process.returncode is None:
                with suppress(ProcessLookupError):
                    process.kill()
                await process.wait()
