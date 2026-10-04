"""Small repository boundary check; not a comprehensive security scanner."""
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[1]
patterns=[re.compile(r'(?<![A-Za-z0-9])gsk_[A-Za-z0-9]{32,}'),re.compile(r'AIza[A-Za-z0-9_-]{30,}'),re.compile(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]
violations=[]
for name in subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True,encoding='utf-8').splitlines():
    path=ROOT/name
    if not path.is_file():continue
    if path.name=='.env' or name.startswith(('data/raw/','data/recordings/')) or path.suffix in ('.db','.sqlite'):
        violations.append(name+': private runtime file tracked')
    if path.suffix in ('.png','.webp','.ico','.jpg','.jpeg'):continue
    try:text=path.read_bytes().decode('utf-8')
    except UnicodeDecodeError:
        violations.append(name+': text is not UTF-8');continue
    if any(pattern.search(text) for pattern in patterns):violations.append(name+': possible credential')
    if name.startswith('frontend/src/') and not ('.test.' in name or '/generated/' in name):
        if re.search(r'localStorage|sessionStorage|indexedDB|caches\.open',text):violations.append(name+': browser persistence requires review')
        if re.search(r'GROQ_API_KEY|GEMINI_API_KEY|process\.env',text):violations.append(name+': server secret reference in client')
if violations:
    print('\n'.join(violations));raise SystemExit(1)
print('Tracked source boundary checks passed; no matched credential patterns or private client persistence.')
