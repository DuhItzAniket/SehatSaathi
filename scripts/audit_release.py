"""Offline lock and secret-pattern inventory; prints paths/counts, never matched values."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PATTERNS=[re.compile(p) for p in (r'gsk_[A-Za-z0-9]{32,}',r'AIza[A-Za-z0-9_-]{30,}',
    r'sk-(?:proj-|ant-)[A-Za-z0-9_-]{32,}',r'gh[pousr]_[A-Za-z0-9]{30,}',
    r'github_pat_[A-Za-z0-9_]{30,}',r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----')]


def main():
    tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode('utf-8').split('\0')
    paths=[ROOT/name for name in tracked if name and (ROOT/name).is_file()]
    bundle=list((ROOT/'frontend/dist').rglob('*'))
    assert any(p.suffix=='.js' for p in bundle), 'Build the frontend first'
    failures=[]
    checked=0
    for path in paths+[p for p in bundle if p.is_file()]:
        relative=path.relative_to(ROOT).as_posix()
        if relative.startswith(('data/raw/','data/recordings/','data/models/')) or path.name=='.env':
            failures.append(relative+': private runtime file')
        try:text=path.read_text(encoding='utf-8')
        except UnicodeDecodeError:continue
        checked+=1
        if any(pattern.search(text) for pattern in PATTERNS):failures.append(relative+': credential-like value')
    locks={}
    for name in ('frontend/package-lock.json','tools/contracts/package-lock.json'):
        lock=json.loads((ROOT/name).read_text(encoding='utf-8'))
        for key,pkg in lock['packages'].items():
            if key and not pkg.get('link') and (not pkg.get('version') or not pkg.get('integrity')):
                failures.append(name+': dependency missing version/integrity')
        locks[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    for name in ('requirements.lock','requirements-runtime.lock','tools/local-speech/requirements.lock','tools/sources/requirements.lock'):
        source=(ROOT/name).read_text(encoding='utf-8')
        entries=re.findall(r'^([a-zA-Z0-9_.-]+)==[^\n]+\n((?:[ \t].*\n)*)',source,re.M)
        if not entries or any('--hash=sha256:' not in body for _,body in entries):failures.append(name+': unhashed requirements')
        locks[name]=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    assert not failures, '\n'.join(failures)
    print(json.dumps({'text_files_scanned':checked,'credential_pattern_matches':0,'locks':locks,
        'scope':'tracked source and built client; pattern scan is not proof of absence of all secrets'},indent=2))


if __name__=='__main__':main()
