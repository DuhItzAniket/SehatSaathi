"""Small repository boundary check; not a comprehensive security scanner."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [re.compile(r'(?<![A-Za-z0-9])gsk_[A-Za-z0-9]{32,}'), re.compile(r'AIza[A-Za-z0-9_-]{30,}'), re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
# Exact reviewed source, normalized to LF. See docs/privacy/LANGUAGE_PREFERENCE.md.
# Any edit requires an explicit new review; there is no general storage exemption.
REVIEWED_STORAGE = {
    'frontend/src/languagePreference.ts': '3ea70dea436e77469120147a489ddffceb3d8db8f9dc34505918ab34d289acde',
}


def client_boundary_violations(name: str, text: str) -> list[str]:
    violations = []
    if name.startswith('frontend/src/') and not ('.test.' in name or '/generated/' in name or name == 'frontend/src/test-setup.ts'):
        if name in REVIEWED_STORAGE:
            digest = sha256(text.replace('\r\n', '\n').encode('utf-8')).hexdigest()
            if digest != REVIEWED_STORAGE[name]:
                violations.append(name + ': browser persistence review is stale')
        elif re.search(r'localStorage|sessionStorage|indexedDB|caches\.open', text):
            violations.append(name + ': browser persistence requires review')
        if re.search(r'GROQ_API_KEY|GEMINI_API_KEY|process\.env', text):
            violations.append(name + ': server secret reference in client')
    return violations


def main() -> None:
    violations = []
    for name in subprocess.check_output(['git', 'ls-files'], cwd=ROOT, text=True, encoding='utf-8').splitlines():
        path = ROOT/name
        if not path.is_file():
            continue
        if path.name == '.env' or name.startswith(('data/raw/', 'data/recordings/')) or path.suffix in ('.db', '.sqlite'):
            violations.append(name + ': private runtime file tracked')
        if path.suffix in ('.png', '.webp', '.ico', '.jpg', '.jpeg'):
            continue
        try:
            text = path.read_bytes().decode('utf-8')
        except UnicodeDecodeError:
            violations.append(name + ': text is not UTF-8')
            continue
        if any(pattern.search(text) for pattern in PATTERNS):
            violations.append(name + ': possible credential')
        violations.extend(client_boundary_violations(name, text))
    if violations:
        print('\n'.join(violations))
        raise SystemExit(1)
    print('Tracked source boundary checks passed, including the exact reviewed locale-only storage module.')


if __name__ == '__main__':
    main()
