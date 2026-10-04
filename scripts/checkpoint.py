"""Record a verified phase, commit it, and check that GitHub has the commit."""
import argparse
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def git(*args: str) -> str:
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True, encoding='utf-8').strip()

def render(items: list[dict]) -> None:
    lines = [f'# {len(items)}-phase implementation roadmap', '',
             'Every completed phase has an evidence record in `docs/phases/`. Dependencies are the default sequence; document any independent work performed around an external gate. Git history and the remote commit are the synchronization authority.', '',
             '| Phase | Checkpoint | Acceptance | Depends on | Status |',
             '| --- | --- | --- | --- | --- |']
    for p in items:
        deps = ', '.join(f'{i:03}' for i in p['dependencies']) or '—'
        lines.append(f'| {p["id"]:03} | {p["title"]} | {p["acceptance"]} | {deps} | {p["status"]} |')
    (ROOT/'docs/ROADMAP.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('phase', type=int)
    parser.add_argument('--summary', required=True)
    parser.add_argument('--verification', required=True)
    parser.add_argument('--limitations', required=True)
    parser.add_argument('--message', required=True)
    args = parser.parse_args()
    items = json.loads((ROOT/'docs/roadmap.json').read_text(encoding='utf-8'))
    phase = next(p for p in items if p['id'] == args.phase)
    if phase['status'] == 'complete':
        raise SystemExit('Phase already complete; use a new checkpoint or a normal documented repair commit.')
    if git('branch', '--show-current') != 'main':
        raise SystemExit('Expected main. Review branch ownership before committing.')
    changes = git('status', '--short')
    if not changes:
        raise SystemExit('A checkpoint must contain real changes.')
    for line in changes.splitlines():
        path = line[3:].replace('\\', '/')
        if path.endswith('.env') or 'data/raw/' in path or 'data/recordings/' in path:
            raise SystemExit('Private runtime/source material is present; inspect before committing.')
    # Catch source problems before writing a completed checkpoint into the ledger.
    subprocess.run([__import__('sys').executable,'scripts/check_source_boundaries.py'],cwd=ROOT,check=True)
    git('diff','--check')
    git('diff','--cached','--check')
    stamp = datetime.now(timezone.utc).isoformat()
    phase['status'] = 'complete'
    doc = f'''# Phase {args.phase:03} — {phase['title']}

Recorded: {stamp}

## Requirement
{phase['acceptance']}

## Changes
{args.summary}

## Verification actually performed
{args.verification}

## Limits and next step
{args.limitations}

## Change inventory and rollback
The Git commit containing this file is the exact inventory. Revert that commit to roll back this phase, checking dependent changes first. This record describes verified local work; the checkpoint command stops on failed push and compares the remote hash with HEAD. Never treat a failed command as synchronized delivery.
'''
    (ROOT/f'docs/phases/{args.phase:03}.md').write_text(doc, encoding='utf-8')
    (ROOT/'docs/roadmap.json').write_text(json.dumps(items, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    render(items)
    git('add', '--all')
    git('diff', '--cached', '--check')
    print(git('commit', '-m', args.message))
    subprocess.run(['git', 'push', 'origin', 'main'], cwd=ROOT, check=True)
    head = git('rev-parse', 'HEAD')
    remote = git('ls-remote', 'origin', 'refs/heads/main').split()[0]
    if head != remote:
        raise SystemExit('Remote hash differs from HEAD. Do not claim the push is synchronized.')
    print(f'Phase {args.phase:03}: verified GitHub commit {head}')

if __name__ == '__main__':
    main()
